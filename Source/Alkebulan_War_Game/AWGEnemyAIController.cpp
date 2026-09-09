#include "AWGEnemyAIController.h"
#include "AWGFighterCharacter.h"
#include "AWGProjectile.h"
#include "AWGTerrain.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EngineUtils.h"

FString AAWGEnemyAIController::NomPosture(EAWGPosture P)
{
	switch (P)
	{
	case EAWGPosture::Attente:       return TEXT("Attente");
	case EAWGPosture::Approche:      return TEXT("Approche");
	case EAWGPosture::Engagement:    return TEXT("Engagement");
	case EAWGPosture::Pression:      return TEXT("Pression");
	case EAWGPosture::Souffle:       return TEXT("Souffle");
	case EAWGPosture::Garde:         return TEXT("Garde");
	case EAWGPosture::Esquive:       return TEXT("Esquive");
	case EAWGPosture::AntiAir:       return TEXT("AntiAir");
	case EAWGPosture::Contournement: return TEXT("Contournement");
	case EAWGPosture::Distance:      return TEXT("Distance");
	}
	return TEXT("?");
}

AAWGEnemyAIController::AAWGEnemyAIController()
{
	PrimaryActorTick.bCanEverTick = true;
}

// ---------------------------------------------------------------- 1. LIRE

FAWGLectureDuel AAWGEnemyAIController::Lire(AAWGFighterCharacter* Me,
	AAWGFighterCharacter* Foe) const
{
	FAWGLectureDuel L;

	const FVector MaPos = Me->GetActorLocation();
	const FVector SaPos = Foe->GetActorLocation();
	FVector Vers = SaPos - MaPos;
	Vers.Z = 0.f;
	L.Distance = Vers.Size();
	const FVector VersN = Vers.GetSafeNormal();

	// Angles : celui que JE dois rattraper, et celui qu'IL doit rattraper.
	// Le second dit si je suis dans son dos — la meilleure occasion du jeu.
	if (!VersN.IsNearlyZero())
	{
		L.Angle = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(
			FVector::DotProduct(VersN, Me->GetActorForwardVector()), -1.f, 1.f)));
		L.AngleAdverse = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(
			FVector::DotProduct(-VersN, Foe->GetActorForwardVector()), -1.f, 1.f)));
	}

	L.Hauteur = SaPos.Z - MaPos.Z;
	if (const UCharacterMovementComponent* SonMvt = Foe->GetCharacterMovement())
	{
		L.bAdversaireEnLAir = SonMvt->IsFalling();
	}

	const EAWGFighterState SonEtat = Foe->GetFighterState();
	L.bAdversaireAttaque = (SonEtat == EAWGFighterState::Attacking);
	L.bAdversaireOuvert = (SonEtat == EAWGFighterState::HitStun
		|| SonEtat == EAWGFighterState::Channeling);

	// Vitesse le long de l'axe du duel : positive s'il fond sur moi.
	L.VitesseApproche = VersN.IsNearlyZero()
		? 0.f : -FVector::DotProduct(Foe->GetVelocity(), VersN);

	// L'ESPACE DISPONIBLE, au sens de CE COMBATTANT. Reculer n'a de sens que
	// s'il y a un derriere, et le derriere de BurnPanthera n'est pas celui de
	// Meyo : le lagon porte l'une et pas l'autre. C'est la meme carte du
	// praticable que consulte le personnage quand il refuse d'y entrer, donc
	// l'IA ne peut pas decider d'un recul que son corps refusera ensuite.
	const EAWGElement MonElement = Me->MonElement();
	L.EspaceDerriere = AWGTerrain::EspaceDans(MaPos, -VersN, MonElement);

	if (Me->Def)
	{
		// LA PORTEE VIENT DE LA DONNEE, pas d'une constante : chaque
		// combattant a ses allonges. Une valeur en dur ferait engager
		// BurnPanthera a la distance de Meyo — le cadre est commun, les
		// mouvements ne le sont pas.
		if (Me->Def->ComboChain.Num() > 0)
		{
			L.MaPortee = FMath::Max(120.f, Me->Def->ComboChain[0].Range);
		}
		L.MaVie = Me->GetHealthPct();
		L.MonChakra = Me->GetChakraPct();
	}
	L.SaVie = Foe->GetHealthPct();

	// LE PROJECTILE EN APPROCHE. On ne regarde pas « y a-t-il un projectile »
	// mais « celui-ci me tombe-t-il dessus, et dans combien de temps » : c'est
	// la seule lecture qui permette de choisir le bon moment pour s'ecarter.
	if (const UWorld* W = GetWorld())
	{
		for (TActorIterator<AAWGProjectile> It(W); It; ++It)
		{
			AAWGProjectile* P = *It;
			if (!P || P->EstConsomme() || P->GetOwnerFighter() == Me)
			{
				continue;
			}
			FVector VersMoi = MaPos - P->GetActorLocation();
			VersMoi.Z = 0.f;
			const float D = VersMoi.Size();
			if (D < 1.f || D > 1400.f)
			{
				continue;
			}
			const FVector Vitesse = P->GetVelocity();
			const float Rapproche = FVector::DotProduct(Vitesse, VersMoi / D);
			if (Rapproche < 200.f)
			{
				continue;      // il s'eloigne ou passe a cote lentement
			}
			// Ecart lateral au point le plus proche : sous un rayon de corps,
			// il me touche. Au-dela, inutile de gaspiller une esquive.
			const FVector Dir = Vitesse.GetSafeNormal2D();
			const float Ecart = Dir.IsNearlyZero()
				? 0.f : FVector::CrossProduct(Dir, -VersMoi / D).Size() * D;
			const bool bVise = (P->HomingTarget == Me) || (Ecart < 140.f);
			if (!bVise)
			{
				continue;
			}
			const float T = D / FMath::Max(1.f, Rapproche);
			if (T < L.TempsImpact)
			{
				L.bProjectileEntrant = true;
				L.TempsImpact = T;
				// S'ecarter DU COTE OU IL Y A DE LA PLACE. Esquiver vers le
				// lagon quand on ne marche pas dessus, c'est troquer un coup
				// contre une noyade : la meme carte tranche.
				const FVector Lateral = FVector::CrossProduct(FVector::UpVector, Dir);
				L.CoteEsquive = (AWGTerrain::EspaceDans(MaPos, Lateral, MonElement, 400.f)
					>= AWGTerrain::EspaceDans(MaPos, -Lateral, MonElement, 400.f))
					? 1.f : -1.f;
			}
		}
	}

	return L;
}

// ------------------------------------------------------------- 2. CHOISIR

void AAWGEnemyAIController::Adopter(EAWGPosture Nouvelle, float DureeMin)
{
	if (Posture != Nouvelle)
	{
		Posture = Nouvelle;
		// On ne quitte une serie qu'en la soldant : sinon les coups restants
		// se declencheraient plus tard, hors contexte.
		if (Nouvelle != EAWGPosture::Pression && Nouvelle != EAWGPosture::Engagement)
		{
			ComboPressesLeft = 0;
		}
	}
	TenueRestante = FMath::Max(TenueRestante, DureeMin);
}

EAWGPosture AAWGEnemyAIController::Choisir(const FAWGLectureDuel& L,
	AAWGFighterCharacter* Me, AAWGFighterCharacter* Foe)
{
	// --- INTERRUPTIONS : elles passent avant la tenue de posture, parce
	// qu'elles repondent a quelque chose qui arrive MAINTENANT. ---

	// Un projectile qui va toucher dans moins d'un tiers de seconde : on
	// s'ecarte. Plus tot serait de la voyance, plus tard serait trop tard.
	if (L.bProjectileEntrant && L.TempsImpact < 0.34f && RepliEsquive <= 0.f
		&& L.MonChakra > 0.08f && Me->GetFighterState() == EAWGFighterState::Neutral)
	{
		Adopter(EAWGPosture::Esquive, 0.30f);
		return Posture;
	}

	// Il frappe, je suis dans le rayon du coup : garder. La probabilite tient
	// lieu de temps de reaction — une IA qui garde toujours est injouable.
	if (L.bAdversaireAttaque && L.Distance < L.MaPortee + 130.f && BlockTimer <= 0.f
		&& Posture != EAWGPosture::Garde && ComboPressesLeft <= 0
		&& Me->GetFighterState() == EAWGFighterState::Neutral)
	{
		const float Vigilance = (Difficulty >= 2) ? 0.55f : 0.3f;
		if (FMath::FRand() < Vigilance)
		{
			Adopter(EAWGPosture::Garde, 0.45f);
			return Posture;
		}
	}

	// --- TENUE : hors interruption, on ne change pas d'avis en cours de route.

	if (ComboPressesLeft > 0)
	{
		return Posture;                 // la serie va jusqu'a son terme
	}
	if (TenueRestante > 0.f || DecisionTimer > 0.f)
	{
		return Posture;
	}
	DecisionTimer = (Difficulty >= 2) ? 0.45f : 0.75f;

	// --- REELECTION, du plus contraignant au plus libre. ---

	// Elle souffle encore : rien d'offensif ne peut etre elu.
	if (Posture == EAWGPosture::Souffle && TenueRestante > 0.f)
	{
		return Posture;
	}

	// Il est en l'air au-dessus de moi : frapper au sol ne toucherait rien.
	if (L.bAdversaireEnLAir && L.Hauteur > 110.f && L.Distance < 520.f)
	{
		Adopter(EAWGPosture::AntiAir, 0.4f);
		return Posture;
	}

	// Dos au bord et lui devant : contourner, pas reculer.
	if (L.EspaceDerriere < 220.f && L.Distance < 420.f)
	{
		if (OrbiteRestante <= 0.f)
		{
			SensOrbite = (FMath::FRand() < 0.5f) ? -1.f : 1.f;
			OrbiteRestante = 0.9f;
		}
		Adopter(EAWGPosture::Contournement, 0.5f);
		return Posture;
	}

	// A hauteur, de face : elle engage. C'est LA regle demandee — attaquer
	// en arrivant, pas a la deliberation suivante.
	const bool bAHauteur = (L.Distance <= L.MaPortee + 60.f) && (L.Angle < 65.f);
	if (bAHauteur)
	{
		// Ouvert (etourdi, canalisant) : serie longue. Sinon serie courte,
		// pour rester capable de reagir.
		SerieLongueur = L.bAdversaireOuvert ? FMath::RandRange(3, 4)
			: FMath::RandRange(2, 3);
		ComboPressesLeft = SerieLongueur;
		ComboTimer = 0.f;
		bEngageDepuisArrivee = true;
		Adopter(EAWGPosture::Engagement, 0.2f);
		return Posture;
	}

	// Hors de portee mais a portee de course.
	if (L.Distance < 900.f)
	{
		bEngageDepuisArrivee = false;
		// Il se derobe vite : le dash rattrape, la course non.
		if (L.VitesseApproche < -180.f && L.MonChakra > 0.25f
			&& FMath::FRand() < 0.5f)
		{
			Me->DoDashPressed();
		}
		Adopter(EAWGPosture::Approche, 0.35f);
		return Posture;
	}

	// Loin : jeu de projection, et on avance quand meme.
	bEngageDepuisArrivee = false;
	Adopter(EAWGPosture::Distance, 0.6f);
	return Posture;
}

// ------------------------------------------------------------ 3. EXECUTER

void AAWGEnemyAIController::Executer(const FAWGLectureDuel& L,
	AAWGFighterCharacter* Me, float DeltaTime)
{
	const bool bLibre = (Me->GetFighterState() == EAWGFighterState::Neutral);

	switch (Posture)
	{
	case EAWGPosture::Approche:
		if (bLibre)
		{
			// Legere derive laterale : une approche en ligne droite est
			// previsible et se fait contrer. Elle arrive de trois quarts.
			Me->DoMove(FVector2D(SensOrbite * 0.25f, 1.f));
		}
		break;

	case EAWGPosture::Engagement:
	case EAWGPosture::Pression:
		if (ComboPressesLeft > 0)
		{
			ComboTimer -= DeltaTime;
			if (ComboTimer <= 0.f)
			{
				Me->DoAttack();
				ComboPressesLeft--;
				ComboTimer = 0.30f;
				if (ComboPressesLeft <= 0)
				{
					// LE SOUFFLE. Une serie longue coute une pause longue :
					// c'est ce qui rend l'echange respirable et rend la
					// contre-attaque du joueur possible.
					const float Base = (Difficulty >= 2) ? 0.55f : 0.95f;
					Adopter(EAWGPosture::Souffle, Base + 0.12f * SerieLongueur);
				}
				else
				{
					Posture = EAWGPosture::Pression;
				}
			}
		}
		break;

	case EAWGPosture::Souffle:
		// Elle ne reste pas plantee : elle reprend un demi-pas de distance
		// si elle a la place, sinon elle tourne autour.
		if (bLibre)
		{
			if (L.EspaceDerriere > 260.f && L.Distance < L.MaPortee)
			{
				Me->DoMove(FVector2D(SensOrbite * 0.4f, -0.55f));
			}
			else
			{
				Me->DoMove(FVector2D(SensOrbite * 0.7f, 0.f));
			}
		}
		break;

	case EAWGPosture::Garde:
		if (BlockTimer <= 0.f)
		{
			Me->DoBlockPressed();
			BlockTimer = 0.55f;
		}
		break;

	case EAWGPosture::Esquive:
		if (RepliEsquive <= 0.f)
		{
			Me->DoDodge(FVector2D(L.CoteEsquive, 0.f));
			RepliEsquive = 1.1f;
		}
		break;

	case EAWGPosture::AntiAir:
		if (bLibre)
		{
			// Se placer sous lui et cueillir la descente : on attend qu'il
			// redescende dans la portee plutot que de frapper le vide.
			if (L.Distance > L.MaPortee)
			{
				Me->DoMove(FVector2D(0.f, 0.6f));
			}
			else if (L.Hauteur < 140.f)
			{
				Me->DoAttack();
			}
		}
		break;

	case EAWGPosture::Contournement:
		if (bLibre)
		{
			Me->DoMove(FVector2D(SensOrbite, 0.15f));
		}
		break;

	case EAWGPosture::Distance:
		if (bLibre)
		{
			Me->DoMove(FVector2D(0.f, 1.f));
			if (L.MonChakra > 0.3f && FMath::FRand() < 1.2f * DeltaTime)
			{
				Me->DoPower1();
			}
		}
		break;

	case EAWGPosture::Attente:
	default:
		break;
	}
}

// ------------------------------------------------------------------ TICK

void AAWGEnemyAIController::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	AAWGFighterCharacter* Me = Cast<AAWGFighterCharacter>(GetPawn());
	if (!Me || Me->IsDead())
	{
		return;
	}
	AAWGFighterCharacter* Foe = Me->Opponent;
	if (!Foe || Foe->IsDead())
	{
		return;
	}

	// Les minuteurs s'ecoulent en un seul endroit : plus de compteur oublie
	// dans une branche que la logique ne traverse pas.
	TenueRestante = FMath::Max(0.f, TenueRestante - DeltaTime);
	DecisionTimer = FMath::Max(0.f, DecisionTimer - DeltaTime);
	OrbiteRestante = FMath::Max(0.f, OrbiteRestante - DeltaTime);
	RepliEsquive = FMath::Max(0.f, RepliEsquive - DeltaTime);
	if (BlockTimer > 0.f)
	{
		BlockTimer -= DeltaTime;
		if (BlockTimer <= 0.f)
		{
			Me->DoBlockReleased();
		}
	}

	const FAWGLectureDuel L = Lire(Me, Foe);

	if (Difficulty <= 0)
	{
		return;              // mannequin d'entrainement : elle lit, elle agit pas
	}

	Choisir(L, Me, Foe);
	Executer(L, Me, DeltaTime);
}
