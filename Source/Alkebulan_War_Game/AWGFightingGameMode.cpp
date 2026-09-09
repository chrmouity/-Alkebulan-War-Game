#include "AWGFightingGameMode.h"
#include "Alkebulan_War_Game.h"
#include "AWGEnemyAIController.h"
#include "AWGFighterCharacter.h"
#include "AWGFighterDef.h"
#include "AWGFightingHUD.h"
#include "AWGPlayerController.h"
#include "AWGTerrain.h"
#include "UnrealClient.h"          // FScreenshotRequest
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Kismet/GameplayStatics.h"

AAWGFightingGameMode::AAWGFightingGameMode()
{
	PrimaryActorTick.bCanEverTick = true;

	DefaultPawnClass = nullptr; // we spawn fighters ourselves
	PlayerControllerClass = AAWGPlayerController::StaticClass();
	HUDClass = AAWGFightingHUD::StaticClass();

	// Sensible defaults; DefaultGame.ini overrides these.
	Player1DefPath = FSoftObjectPath(TEXT("/Game/Fighters/Defs/DA_Fighter_Meyo.DA_Fighter_Meyo"));
	Player2DefPath = FSoftObjectPath(TEXT("/Game/Fighters/Defs/DA_Fighter_Panthere.DA_Fighter_Panthere"));
}

void AAWGFightingGameMode::BeginPlay()
{
	Super::BeginPlay();

	// Find two spawn points; fall back to a fixed duel axis. Stale starts
	// inherited from an older arena (far from the centre or up in the air)
	// would open the round at the edge of the world — refuse them.
	TArray<APlayerStart*> Starts;
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		const FVector L = (*It)->GetActorLocation();
		// Le rayon vient du terrain, seule autorite sur l'aire de jeu. Un
		// point de depart valide doit en plus etre PRATICABLE : depuis que le
		// lagon traverse l'arene, un depart pose sur l'eau ferait apparaitre
		// BurnPanthera la ou elle ne peut pas tenir.
		if (FVector2D(L.X, L.Y).Size() <= AWGTerrain::Rayon
			&& FMath::Abs(L.Z) <= 400.f
			&& AWGTerrain::SolEn(L) == EAWGSol::Sable)
		{
			Starts.Add(*It);
		}
		else
		{
			UE_LOG(LogAWG, Warning, TEXT("PlayerStart hors zone ignore (%.0f %.0f %.0f)"),
				L.X, L.Y, L.Z);
		}
	}
	if (Starts.Num() >= 2)
	{
		Spawn1 = Starts[0]->GetActorTransform();
		Spawn2 = Starts[1]->GetActorTransform();
	}
	else
	{
		// Centre of the flat fight circle, facing each other down the beach.
		Spawn1 = FTransform(FRotator::ZeroRotator, FVector(-350, 0, 140));
		Spawn2 = FTransform(FRotator(0, 180, 0), FVector(350, 0, 140));
	}
	UE_LOG(LogAWG, Warning, TEXT("SPAWNS v3: S1=(%s) S2=(%s) starts_valides=%d"),
		*Spawn1.GetLocation().ToCompactString(), *Spawn2.GetLocation().ToCompactString(),
		Starts.Num());

	// Runtime ground truth on the sun: what the PLAYERS actually see.
	// LISIBILITE DES COMBATTANTS (exposition EV 12 VERROUILLEE, on n'y touche
	// pas) : a 5400 lux la scene restait crepusculaire et les personnages en
	// silhouette (mesure sur captures le 09/08). On remonte la lumiere de
	// SCENE — soleil et skylight — sans changer l'exposition : la luminosite
	// ecran des emissifs Niagara (packs) reste strictement identique.
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
	{
		const FRotator R = (*It)->GetActorRotation();
		float Lux = 0.f;
		if (UDirectionalLightComponent* C =
			Cast<UDirectionalLightComponent>((*It)->GetLightComponent()))
		{
			if (C->Intensity < 8000.f)
			{
				C->SetIntensity(8200.f);
			}
			Lux = C->Intensity;
		}
		UE_LOG(LogAWG, Warning, TEXT("SOLEIL runtime '%s': pitch=%.0f yaw=%.0f roll=%.0f lux=%.0f"),
			*(*It)->GetActorLabel(), R.Pitch, R.Yaw, R.Roll, Lux);
	}
	for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It)
	{
		if (USkyLightComponent* C = (*It)->GetLightComponent())
		{
			if (C->Intensity < 0.8f)
			{
				C->SetIntensity(0.95f);   // ouvre les ombres : visages lisibles
				C->MarkRenderStateDirty();
			}
			UE_LOG(LogAWG, Warning, TEXT("SKYLIGHT runtime: intensite=%.2f"), C->Intensity);
		}
	}

	// Face each other.
	const FVector A = Spawn1.GetLocation(), B = Spawn2.GetLocation();
	Spawn1.SetRotation(FRotationMatrix::MakeFromX((B - A).GetSafeNormal2D()).ToQuat());
	Spawn2.SetRotation(FRotationMatrix::MakeFromX((A - B).GetSafeNormal2D()).ToQuat());

	// Default roster if none is configured.
	if (Roster.Num() == 0)
	{
		Roster.Add(Player1DefPath);
		Roster.Add(Player2DefPath);
	}
	RosterNames.Reset();
	for (int32 i = Roster.Num() - 1; i >= 0; --i)
	{
		if (UAWGFighterDef* D = Cast<UAWGFighterDef>(Roster[i].TryLoad()))
		{
			continue; // keep; names resolved below in order
		}
		UE_LOG(LogAWG, Warning, TEXT("Roster entry missing, dropping: %s"), *Roster[i].ToString());
		Roster.RemoveAt(i);
	}
	for (const FSoftObjectPath& P : Roster)
	{
		UAWGFighterDef* D = Cast<UAWGFighterDef>(P.TryLoad());
		RosterNames.Add(D ? D->DisplayName.ToString() : FString(TEXT("???")));
	}
	UE_LOG(LogAWG, Log, TEXT("Roster: %d fighters"), Roster.Num());

	SelectIndex = 0;
	SetPhase(EAWGMatchPhase::CharacterSelect, 0.f, TEXT("CHOISIS TON COMBATTANT"));

	// -AutoDuel: the automated verification loop starts the fight by itself —
	// captures no longer depend on focus-sensitive key injection.
	if (FParse::Param(FCommandLine::Get(), TEXT("AutoDuel")))
	{
		FTimerHandle Th;
		GetWorldTimerManager().SetTimer(Th, [this]()
		{
			SelectLockout = 0.f;
			ConfirmSelection();
			UE_LOG(LogAWG, Warning, TEXT("AutoDuel: combat lance automatiquement"));
		}, 2.0f, false);

		// -TestSol : l'auto-test de la carte du praticable. Il tourne dans la
		// carte reelle, avec les combattants reellement places, une fois le
		// combat lance — donc apres que les points de depart ont ete valides.
		if (FParse::Param(FCommandLine::Get(), TEXT("TestSol")))
		{
			FTimerHandle ThSol;
			GetWorldTimerManager().SetTimer(ThSol, [this]()
			{
				GEngine->Exec(GetWorld(), TEXT("awg.TestSol"));
			}, 6.0f, false);
		}

		// -Shot : captures moteur PENDANT le combat. `-ExecCmds="HighResShot"`
		// se declenche au chargement, donc sur l'ecran de selection : inutile
		// pour juger un personnage. Trois prises espacees couvrent le neutre,
		// une attaque et une reaction.
		if (FParse::Param(FCommandLine::Get(), TEXT("Shot")))
		{
			// LA CAPTURE SUIT LA PHASE, PAS UN DELAI DEVINE. Deux series de
			// delais fixes (11/16/21 puis 18/24/30) n'ont produit AUCUNE
			// image : l'ecran de selection, l'intro de manche et le rythme
			// de chargement varient d'un lancement a l'autre. On attend donc
			// que le combat soit REELLEMENT en cours, puis on prend une
			// image toutes les deux secondes et demie.
			FTimerHandle ThShot;
			GetWorldTimerManager().SetTimer(ThShot, [this]()
			{
				if (Phase != EAWGMatchPhase::Fighting)
				{
					return;      // pas encore : on repassera
				}
				if (ImagesPrises >= 6)
				{
					return;
				}
				++ImagesPrises;
				// PAS `HighResShot` : la commande console se declenche sans
				// erreur dans un build -game et n'ecrit AUCUN fichier (six
				// declenchements journalises, zero image sur le disque).
				// L'API moteur, elle, ecrit un fichier nomme et le dit.
				const FString Chemin = FPaths::ProjectSavedDir()
					/ TEXT("Captures")
					/ FString::Printf(TEXT("combat_%02d.png"), ImagesPrises);
				FScreenshotRequest::RequestScreenshot(Chemin, false, false);
				UE_LOG(LogAWG, Warning, TEXT("CAPTURE %d -> %s"),
					ImagesPrises, *Chemin);
			}, 2.5f, true, 6.f);
		}

		if (FParse::Param(FCommandLine::Get(), TEXT("TestNoyade")))
		{
			FTimerHandle ThNoy;
			GetWorldTimerManager().SetTimer(ThNoy, [this]()
			{
				GEngine->Exec(GetWorld(), TEXT("awg.TestNoyade"));
			}, 9.0f, false);
		}

		// -TestC : le scenario de non-regression du bug touche C s'arme tout
		// seul une fois le combat lance (aucune dependance au timing externe).
		if (FParse::Param(FCommandLine::Get(), TEXT("TestC")))
		{
			FTimerHandle ThTest;
			GetWorldTimerManager().SetTimer(ThTest, [this]()
			{
				GEngine->Exec(GetWorld(), TEXT("awg.TestC"));
			}, 8.0f, false);
		}

		// The verification loop also drives the PLAYER: a chain attempt at a
		// short, regular cadence, so Meyo's water arts and BurnPanthera's
		// lava arts fire deterministically in front of the capture.
		//
		// MESURE DU 09/09 : a intervalle fixe de 5 s sans condition d'etat,
		// ce declic tombait presque toujours pendant que Fighter1 etait en
		// HitStun (l'IA adverse enchaine des series de 2-4 coups toutes les
		// 0,30 s et ReceiveHit interrompt une attaque en cours sans armure).
		// L'appel bufferisait alors l'entree, qui expirait avant le retour a
		// l'etat neutre (fenetre de 0,2 s) : sur 130 s de duel, Fighter1 =
		// BurnPanthera n'avait declenche AUCUNE attaque aboutie, contre 37
		// pour l'IA. Le ComboChain n'y est pour rien (il est renseigne) — le
		// declic devinait un rythme au lieu d'attendre une ouverture reelle.
		// On verifie donc l'etat avant de tirer, a un rythme assez serre
		// pour saisir les fenetres neutres que l'IA laisse volontairement
		// (posture Souffle) sans pour autant spammer une entree qui serait
		// de toute facon ignoree hors etat neutre.
		FTimerHandle ThPower;
		GetWorldTimerManager().SetTimer(ThPower, [this]()
		{
			if (!Fighter1 || Fighter1->IsDead() || Phase != EAWGMatchPhase::Fighting)
			{
				return;
			}
			if (Fighter1->GetFighterState() != EAWGFighterState::Neutral)
			{
				return;      // tirer maintenant ne ferait que bufferiser dans le vide
			}
			// Alternate the basic string and the power chain so every
			// capture session exercises both attack families.
			static bool bFlip = false;
			bFlip = !bFlip;
			Fighter1->StartChain(bFlip ? EAWGChain::Basic : EAWGChain::Power);
			UE_LOG(LogAWG, Warning, TEXT("AutoDuel: joueur declenche %s"),
				bFlip ? TEXT("combo G") : TEXT("art L"));
		}, 0.4f, true);
	}
}

void AAWGFightingGameMode::MoveSelection(int32 Delta)
{
	if (!IsSelecting() || Roster.Num() == 0)
	{
		return;
	}
	SelectIndex = (SelectIndex + Delta + Roster.Num()) % Roster.Num();
}

void AAWGFightingGameMode::ConfirmSelection()
{
	if (!IsSelecting() || Roster.Num() == 0)
	{
		return;
	}
	// A stray keystroke left over from launching the game (or a gamepad resting
	// on a button) used to skip the roster before the player saw it. Ignore
	// confirmations for the first moments the screen is up.
	if (SelectLockout > 0.f)
	{
		return;
	}

	// The player takes the highlighted fighter; the AI takes the next one along
	// so the two are never the same character.
	const FSoftObjectPath PlayerDef = Roster[SelectIndex];
	const FSoftObjectPath AIDef = Roster[(SelectIndex + 1) % Roster.Num()];

	Fighter1 = SpawnFighter(PlayerDef, Spawn1, /*bPlayer=*/true);
	Fighter2 = SpawnFighter(AIDef, Spawn2, /*bPlayer=*/false);

	if (Fighter1 && Fighter2)
	{
		Fighter1->Opponent = Fighter2;
		Fighter2->Opponent = Fighter1;
		Fighter1->OnKO.AddDynamic(this, &AAWGFightingGameMode::HandleKO);
		Fighter2->OnKO.AddDynamic(this, &AAWGFightingGameMode::HandleKO);
	}

	P1Wins = P2Wins = 0;
	RoundNumber = 1;
	StartRound();
}

AAWGFighterCharacter* AAWGFightingGameMode::SpawnFighter(const FSoftObjectPath& DefPath, const FTransform& At, bool bPlayer)
{
	UAWGFighterDef* Def = Cast<UAWGFighterDef>(DefPath.TryLoad());
	if (!Def)
	{
		UE_LOG(LogAWG, Warning, TEXT("FighterDef not found at '%s' — spawning with no visuals"), *DefPath.ToString());
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	AAWGFighterCharacter* F = GetWorld()->SpawnActor<AAWGFighterCharacter>(AAWGFighterCharacter::StaticClass(), At, Params);
	if (!F)
	{
		return nullptr;
	}
	if (Def)
	{
		F->InitFighter(Def);
	}

	if (bPlayer)
	{
		if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
		{
			PC->Possess(F);
		}
	}
	else
	{
		AAWGEnemyAIController* AI = GetWorld()->SpawnActor<AAWGEnemyAIController>();
		if (AI)
		{
			AI->Possess(F);
		}
	}
	return F;
}

void AAWGFightingGameMode::SetPhase(EAWGMatchPhase NewPhase, float Duration, const FString& InAnnouncement)
{
	Phase = NewPhase;
	PhaseTimer = Duration;
	Announcement = InAnnouncement;

	if (NewPhase == EAWGMatchPhase::CharacterSelect)
	{
		SelectLockout = 0.75f;
	}

	// Fighters may only act once the round is live.
	const bool bLive = (NewPhase == EAWGMatchPhase::Fighting);
	if (Fighter1) { Fighter1->SetActionsEnabled(bLive); }
	if (Fighter2) { Fighter2->SetActionsEnabled(bLive); }
}

void AAWGFightingGameMode::StartRound()
{
	if (Fighter1) { Fighter1->ResetForRound(Spawn1); }
	if (Fighter2) { Fighter2->ResetForRound(Spawn2); }
	RoundTimeRemaining = RoundSeconds;
	SetPhase(EAWGMatchPhase::Intro, 2.f, FString::Printf(TEXT("ROUND %d"), RoundNumber));
}

void AAWGFightingGameMode::HandleKO(AAWGFighterCharacter* Victim, AAWGFighterCharacter*)
{
	if (Phase != EAWGMatchPhase::Fighting)
	{
		return;
	}
	EndRound(Victim == Fighter1 ? 2 : 1);
}

void AAWGFightingGameMode::EndRound(int32 WinnerIndex)
{
	if (WinnerIndex == 1) { P1Wins++; }
	else if (WinnerIndex == 2) { P2Wins++; }

	const bool bMatchOver = P1Wins >= RoundsToWin || P2Wins >= RoundsToWin;
	if (bMatchOver)
	{
		FString Winner = (P1Wins > P2Wins)
			? (Fighter1 && Fighter1->Def ? Fighter1->Def->DisplayName.ToString() : TEXT("JOUEUR 1"))
			: (Fighter2 && Fighter2->Def ? Fighter2->Def->DisplayName.ToString() : TEXT("JOUEUR 2"));
		SetPhase(EAWGMatchPhase::MatchEnd, 6.f, FString::Printf(TEXT("%s GAGNE !"), *Winner));
	}
	else
	{
		SetPhase(EAWGMatchPhase::RoundEnd, 3.f, WinnerIndex == 0 ? TEXT("EGALITE") : TEXT("K.O. !"));
	}
}

void AAWGFightingGameMode::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	switch (Phase)
	{
	case EAWGMatchPhase::CharacterSelect:
		SelectLockout = FMath::Max(0.f, SelectLockout - DeltaTime);
		break; // otherwise waits for the player

	case EAWGMatchPhase::Intro:
		PhaseTimer -= DeltaTime;
		if (PhaseTimer <= 0.f)
		{
			SetPhase(EAWGMatchPhase::Fighting, 0.f, TEXT("COMBATTEZ !"));
			PhaseTimer = 1.2f; // announcement lingers briefly
		}
		break;

	case EAWGMatchPhase::Fighting:
		if (PhaseTimer > 0.f)
		{
			PhaseTimer -= DeltaTime;
			if (PhaseTimer <= 0.f)
			{
				Announcement.Empty();
			}
		}
		// -Endurance : banc d'essai infini — chrono gele et vie restauree,
		// le combat ne se termine jamais (mesures/captures longues).
		{
			static const bool bEndurance =
				FParse::Param(FCommandLine::Get(), TEXT("Endurance"));
			if (bEndurance)
			{
				RoundTimeRemaining = 99.f;
				if (Fighter1 && Fighter1->Health < 30.f) { Fighter1->Health = 100.f; }
				if (Fighter2 && Fighter2->Health < 30.f) { Fighter2->Health = 100.f; }
				break;
			}
		}
		RoundTimeRemaining -= DeltaTime;
		if (RoundTimeRemaining <= 0.f)
		{
			// Time out: most health wins the round.
			const float H1 = Fighter1 ? Fighter1->GetHealthPct() : 0.f;
			const float H2 = Fighter2 ? Fighter2->GetHealthPct() : 0.f;
			EndRound(H1 > H2 ? 1 : (H2 > H1 ? 2 : 0));
		}
		break;

	case EAWGMatchPhase::RoundEnd:
		PhaseTimer -= DeltaTime;
		if (PhaseTimer <= 0.f)
		{
			RoundNumber++;
			StartRound();
		}
		break;

	case EAWGMatchPhase::MatchEnd:
		PhaseTimer -= DeltaTime;
		if (PhaseTimer <= 0.f)
		{
			// Back to the roster so the player can switch fighter between matches.
			if (Fighter1) { Fighter1->Destroy(); Fighter1 = nullptr; }
			if (Fighter2) { Fighter2->Destroy(); Fighter2 = nullptr; }
			SetPhase(EAWGMatchPhase::CharacterSelect, 0.f, TEXT("CHOISIS TON COMBATTANT"));
		}
		break;
	}
}
