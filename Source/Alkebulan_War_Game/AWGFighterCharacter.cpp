#include "AWGFighterCharacter.h"
#include "Alkebulan_War_Game.h"
#include "AWGProjectile.h"
#include "AWGTerrain.h"
#include "AWGUltimateBeast.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Animation/AnimSequenceBase.h"
#include "AWGAnimInstance.h"
#include "Animation/AnimNotifies/AnimNotifyState.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "AWGCameraShake.h"
#include "AWGFXComponent.h"
#include "EngineUtils.h"
#include "ChaosClothAsset/ClothComponent.h"
#include "ChaosClothAsset/ClothAsset.h"

AAWGFighterCharacter::AAWGFighterCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(42.f, 90.f);

	bUseControllerRotationYaw = false;
	GetCharacterMovement()->bOrientRotationToMovement = false; // we face the opponent
	GetCharacterMovement()->RotationRate = FRotator(0.f, 720.f, 0.f);
	GetCharacterMovement()->JumpZVelocity = 620.f;
	JumpMaxCount = 2;                    // double saut : mobilite Storm
	GetCharacterMovement()->AirControl = 0.6f;
	GetCharacterMovement()->MaxWalkSpeed = 620.f;
	GetCharacterMovement()->BrakingDecelerationWalking = 2400.f;
	GetCharacterMovement()->GravityScale = 1.4f;

	SpringArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("SpringArm"));
	SpringArm->SetupAttachment(RootComponent);
	SpringArm->TargetArmLength = 650.f;
	SpringArm->SocketOffset = FVector(0.f, 0.f, 150.f);
	SpringArm->bUsePawnControlRotation = false;
	SpringArm->bInheritPitch = false;
	SpringArm->bInheritYaw = false;
	SpringArm->bInheritRoll = false;
	SpringArm->bEnableCameraLag = true;
	SpringArm->CameraLagSpeed = 13.f; // keep up with launches: never lose the fighter
	SpringArm->TargetArmLength = 780.f;
	// Keep the probe on so the camera never ends up inside arena geometry, but
	// keep it thin so ordinary props barely disturb the duel framing.
	// A fighting camera NEVER collides: dunes, palms or the invisible arena
	// walls would crush the arm against the player and blind the duel.
	SpringArm->bDoCollisionTest = false;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(SpringArm);
	// Objectif plus serre que les 90 par defaut : les combattants occupent
	// l'ecran, visages et matieres restent apprecies pendant le duel.
	Camera->SetFieldOfView(FovNormal);

	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	FX = CreateDefaultSubobject<UAWGFXComponent>(TEXT("FX"));
	FX->SetupAttachment(RootComponent);

	// Lumiere d'appoint du combattant : quel que soit l'angle du soleil, ses
	// textures restent lisibles (regle du jeu de combat : le personnage prime
	// sur l'eclairage de scene). Sans ombre : cout GPU negligeable.
	FillLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("FillLight"));
	FillLight->SetupAttachment(RootComponent);
	// Placee un peu plus haut et devant : c'est le VISAGE qu'elle doit ouvrir,
	// notamment les peaux foncees a contre-jour. Calibre sur l'exposition EV 12
	// verrouillee — ne pas retoucher sans reprendre toute l'echelle lumineuse.
	FillLight->SetRelativeLocation(FVector(70.f, 0.f, 135.f));
	// 3600 cd MESURES contre le soleil de 8200 lux : en dessous, l'appoint
	// pese moins de 5 % de la lumiere recue et le visage reste une silhouette.
	FillLight->SetIntensity(3600.f);
	FillLight->SetIntensityUnits(ELightUnits::Candelas);
	FillLight->SetAttenuationRadius(460.f);
	FillLight->SetCastShadows(false);
	FillLight->SetLightColor(FLinearColor(1.f, 0.97f, 0.92f));
}

void AAWGFighterCharacter::BeginPlay()
{
	Super::BeginPlay();
	if (Def)
	{
		InitFighter(Def);
	}
}

void AAWGFighterCharacter::InitFighter(UAWGFighterDef* InDef)
{
	if (!InDef)
	{
		return;
	}
	Def = InDef;
	Health = Def->MaxHealth;
	Chakra = Def->MaxChakra;

	if (Def->Mesh)
	{
		GetMesh()->SetSkeletalMesh(Def->Mesh);
		GetMesh()->SetRelativeLocation(FVector(0.f, 0.f, Def->MeshZOffset));
		GetMesh()->SetRelativeRotation(FRotator(0.f, Def->MeshYawOffset, 0.f));
		GetMesh()->SetRelativeScale3D(FVector(Def->MeshScale));
		// Meshy meshes with tiny native units (Meyo: rawH 1.7 scaled x105) keep
		// ref-pose culling bounds far smaller than their animated body — the
		// renderer then culls the fighter MID-MOVE and she "vanishes randomly".
		// Mesure en jeu (Remote Control) : des bounds gonflees font calculer une ombre
		// a l'echelle des bounds, qui noircissait toute l'arene. 1.5 suffit largement
		// a empecher le culling du mesh pendant les attaques amples.
		GetMesh()->SetBoundsScale(1.5f);
		// Mesure en jeu (Remote Control) : l'ombre projetee par le mesh du combattant
		// noircit toute l'arene (materiaux importes translucides -> ombre translucide
		// degeneree). Coupee ici pour rendre le sol lisible ; l'ombre de contact sera
		// refaite proprement avec le cel-shading en phase 2.
		GetMesh()->SetCastShadow(false);
	}
	// Robe simulee (Chaos Cloth) : attachee au mesh, elle suit la pose et
	// balance avec le mouvement. Creee une seule fois par combattant.
	if (Def->RobeCloth && !RobeComp)
	{
		RobeComp = NewObject<UChaosClothComponent>(this, TEXT("RobeCloth"));
		RobeComp->SetupAttachment(GetMesh());
		RobeComp->RegisterComponent();
		RobeComp->SetClothAsset(Def->RobeCloth);
		RobeComp->SetCastShadow(false);
		UE_LOG(LogAWG, Warning, TEXT("%s: robe Chaos Cloth attachee (%s)"),
			*GetName(), *Def->RobeCloth->GetName());
	}

	// Aura corporelle permanente (magma de BurnPanthera) : overlay du pack
	// MAGIC WATER a parametres volcaniques — la voie officielle du pack.
	if (Def->AuraOverlay)
	{
		GetMesh()->SetOverlayMaterial(Def->AuraOverlay);
	}

	GetCharacterMovement()->MaxWalkSpeed = Def->RunSpeed;

	// Frame data lives in the editor, not in code: designers tune every timing
	// in DT_Attacks without recompiling.
	AttackTable = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Attacks.DT_Attacks"));
	UE_LOG(LogAWG, Warning, TEXT("%s: DT_Attacks %s"), *GetName(),
		AttackTable ? TEXT("charge") : TEXT("ABSENT (fallback legacy)"));

	// Preload every row anim for THIS fighter now, with a named log per asset:
	// a corrupt or missing anim shows up here at spawn, never as a mid-fight
	// synchronous load (which is exactly what crashed the first slice run).
	RowAnimCache.Reset();
	if (AttackTable)
	{
		FString Short = Def->GetName();
		Short.RemoveFromStart(TEXT("DA_Fighter_"));
		for (const FName& RowName : AttackTable->GetRowNames())
		{
			if (!RowName.ToString().StartsWith(Short + TEXT("_")))
			{
				continue;
			}
			const FAWGAttackRow* Row =
				AttackTable->FindRow<FAWGAttackRow>(RowName, TEXT("AWG"), false);
			if (!Row)
			{
				continue;
			}
			UE_LOG(LogAWG, Warning, TEXT("  precharge %s -> %s"),
				*RowName.ToString(), *Row->Anim.ToString());
			UAnimSequenceBase* A = Row->Anim.LoadSynchronous();
			UE_LOG(LogAWG, Warning, TEXT("  precharge %s : %s"),
				*RowName.ToString(), A ? TEXT("OK") : TEXT("NULL"));
			if (A)
			{
				RowAnimCache.Add(RowName, A);
			}
		}
	}

	if (FX)
	{
		FX->Configure(Def->FX);
	}

	// One-shot sizing report: bounds-based scaling is unreliable for meshes
	// whose reference pose is not a clean standing pose, so log what we got.
	if (Def->Mesh)
	{
		const FBoxSphereBounds B = Def->Mesh->GetBounds();
		UE_LOG(LogAWG, Warning,
			TEXT("SIZE %-14s mesh=%-28s rawH=%.1f originZ=%.1f scale=%.3f zOff=%.1f -> worldH=%.1f"),
			*Def->DisplayName.ToString(), *Def->Mesh->GetName(),
			B.BoxExtent.Z * 2.f, B.Origin.Z, Def->MeshScale, Def->MeshZOffset,
			B.BoxExtent.Z * 2.f * Def->MeshScale);
	}

	State = EAWGFighterState::Neutral;
	CurrentAnim = nullptr;
	UpdateLocomotionAnim();
}

void AAWGFighterCharacter::PlayAnim(UAnimSequenceBase* Anim, bool bLoop, float Rate)
{
	if (!Anim)
	{
		return;
	}
	if (CurrentAnim == Anim && bLoop)
	{
		// Meme clip deja en boucle : on ne le redemarre pas (ca saccaderait),
		// mais la CADENCE doit suivre — c'est elle qui porte la vitesse reelle
		// et le sens de lecture quand le combattant recule.
		if (UAWGAnimInstance* Fondu = Cast<UAWGAnimInstance>(GetMesh()->GetAnimInstance()))
		{
			Fondu->ReglerCadence(Rate);
			return;
		}
		if (!FMath::IsNearlyEqual(GetMesh()->GetPlayRate(), Rate, 0.01f))
		{
			GetMesh()->SetPlayRate(Rate);
		}
		return;
	}
	// Un clip d'un AUTRE squelette evalue en bouillie : c'est la cause des
	// deformations de Meyo observees quand l'IA la joue. On refuse et on
	// nomme le coupable pour pouvoir recabler l'asset fautif.
	if (USkeletalMesh* SM = GetMesh()->GetSkeletalMeshAsset())
	{
		if (Anim->GetSkeleton() && SM->GetSkeleton()
			&& Anim->GetSkeleton() != SM->GetSkeleton())
		{
			// Squelettes declares COMPATIBLES (BurnPanthera partage la
			// hierarchie de Meyo) : le clip est legitime, on le laisse passer.
			bool bCompatible = false;
			for (const TSoftObjectPtr<USkeleton>& Compat :
				SM->GetSkeleton()->GetCompatibleSkeletons())
			{
				if (Compat.Get() == Anim->GetSkeleton())
				{
					bCompatible = true;
					break;
				}
			}
			if (!bCompatible)
			{
				UE_LOG(LogAWG, Error, TEXT("%s: anim '%s' sur squelette %s mais mesh %s -> refusee"),
					*GetName(), *Anim->GetName(), *Anim->GetSkeleton()->GetName(),
					*SM->GetSkeleton()->GetName());
				return;
			}
		}
	}
	// An additive clip played on a single-node instance evaluates as garbage
	// (the character snaps to a broken T-pose). Keep whatever is playing.
	if (Anim->IsValidAdditive())
	{
		UE_LOG(LogAWG, Warning, TEXT("%s: refusing additive anim '%s' — assign a full-body clip"),
			*GetName(), *Anim->GetName());
		return;
	}
	CurrentAnim = Anim;

	// FONDU ENTRE CLIPS (awg.Fondu 1). Le noeud simple coupe net : c'est ce
	// qui obligeait a faire raccorder chaque clip a 0,000 degre a la main.
	// UAWGAnimInstance melange le clip sortant et le clip entrant, donc les
	// transitions cessent de claquer. La duree vient de la fiche du
	// personnage : chacun fond a SA maniere.
	if (AWGAnim::FonduActif())
	{
		if (GetMesh()->GetAnimationMode() != EAnimationMode::AnimationBlueprint
			|| !Cast<UAWGAnimInstance>(GetMesh()->GetAnimInstance()))
		{
			GetMesh()->SetAnimInstanceClass(UAWGAnimInstance::StaticClass());
			GetMesh()->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		}
		if (UAWGAnimInstance* Fondu = Cast<UAWGAnimInstance>(GetMesh()->GetAnimInstance()))
		{
			const float Duree = Def ? Def->FonduDuree : 0.15f;
			Fondu->JouerClip(Anim, bLoop, Rate, bLoop ? Duree : Duree * 0.5f);
			return;
		}
	}

	GetMesh()->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	GetMesh()->PlayAnimation(Anim, bLoop);
	GetMesh()->SetPlayRate(Rate);
}

void AAWGFighterCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (State == EAWGFighterState::Dead)
	{
		return;
	}

	// LA NOYADE PASSE AVANT TOUT LE RESTE. Pendant la sequence, les deux
	// combattants sont poses image par image ; laisser tourner la locomotion,
	// le confinement de terrain ou le filet anti-chute les arracherait a la
	// scene — le filet, en particulier, rappellerait la victime des qu'elle
	// passe sous le niveau du sol, ce qui est justement le but.
	if (PhaseNoyade != EAWGNoyade::Aucune)
	{
		UpdateNoyade(DeltaTime);
		UpdateDuelCamera(DeltaTime);
		return;
	}
	if (bEstNoye)
	{
		UpdateDuelCamera(DeltaTime);
		return;      // tenu : c'est l'agresseur qui le deplace
	}

	// La locomotion se reevalue CHAQUE frame en etat neutre : c'est elle qui
	// fait passer garde <-> course selon la vitesse reelle. Sans cet appel,
	// aucun evenement ne signalait le debut du deplacement : Meyo glissait
	// fige dans sa pose de garde (bug constate manette en main).
	if (State == EAWGFighterState::Neutral)
	{
		UpdateLocomotionAnim();
	}

	// Safety net: no fighter may ever leave the arena. A knockback that finds a
	// collision hole or clips past the terrain gets snapped back to the sand
	// instead of falling out of the world and "disappearing".
	{
		const FVector Loc = GetActorLocation();
		const float FlatDist = FVector2D(Loc.X, Loc.Y).Size();
		// Void net only: the invisible walls own the horizontal bound, and a
		// horizontal recall would fight any leftover level scripting.
		if (Loc.Z < -400.f)
		{
			const FVector2D Dir2D = (FlatDist > 1.f)
				? FVector2D(Loc.X, Loc.Y) / FlatDist : FVector2D(1.f, 0.f);
			// Drop back INSIDE the flat fight circle, never on its rim.
			const float R = FMath::Min(FlatDist, 800.f);
			SetActorLocation(FVector(Dir2D.X * R, Dir2D.Y * R, 220.f), false,
				nullptr, ETeleportType::TeleportPhysics);
			GetCharacterMovement()->Velocity = FVector::ZeroVector;
			UE_LOG(LogAWG, Warning, TEXT("%s ramene dans l'arene depuis (%.0f %.0f %.0f)"),
				*GetName(), Loc.X, Loc.Y, Loc.Z);
		}
	}

	// Chakra regen
	if (Def)
	{
		Chakra = FMath::Min(Def->MaxChakra, Chakra + Def->ChakraRegen * DeltaTime);
		// At full chakra the fighter's apparition manifests, aimed at the enemy.
		if (FX)
		{
			FX->SetMaxPowerAura(Chakra >= Def->MaxChakra * 0.995f);
			FX->SetFacingTarget(Opponent);
		}
	}

	// Les i-frames sont un ETAT TEMPORAIRE : armees par l'esquive, elles
	// DOIVENT s'eteindre toutes seules — sinon le combattant devient
	// definitivement intouchable apres la touche C (bug mesure).
	if (IFramesRemaining > 0.f)
	{
		IFramesRemaining = FMath::Max(0.f, IFramesRemaining - DeltaTime);
	}
	if (ClashCooldown > 0.f)
	{
		ClashCooldown = FMath::Max(0.f, ClashCooldown - DeltaTime);
	}

	switch (State)
	{
	case EAWGFighterState::Attacking:
		UpdateAttack(DeltaTime);
		break;

	case EAWGFighterState::HitStun:
		StunRemaining -= DeltaTime;
		if (StunRemaining <= 0.f)
		{
			State = EAWGFighterState::Neutral;
			ComboHits = 0;
			UpdateLocomotionAnim();
		}
		break;

	case EAWGFighterState::Dashing:
		DashRemaining -= DeltaTime;
		if (bDodgeOrbit && Opponent && !Opponent->IsDead())
		{
			const FVector VersEnnemi =
				(Opponent->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			DashDirection = FVector::CrossProduct(FVector::UpVector, VersEnnemi)
				* OrbitSign;
			GetCharacterMovement()->Velocity =
				DashDirection * (Def ? Def->RunSpeed * Def->DodgeSpeedMult : 620.f * 4.4f);
			// l'eau du pack suit TOUT le glissement de Meyo
			if (FX && FX->GetElement() == EAWGElement::Water
				&& !UAWGFXComponent::FXCoupe(3))
			{
				OrbitEauAccum += DeltaTime;
				if (OrbitEauAccum >= 0.07f)
				{
					OrbitEauAccum = 0.f;
					if (UNiagaraSystem* Eau = LoadObject<UNiagaraSystem>(nullptr,
						TEXT("/Game/AWG/VFX/NS_AWG_MW_Water_Splash_Small.NS_AWG_MW_Water_Splash_Small")))
					{
						if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
							GetWorld(), Eau, GetActorLocation() - FVector(0, 0, 60.f)))
						{
							NC->SetCastShadow(false);
							UAWGFXComponent::Ephemere(NC, 0.9f);
						}
					}
				}
			}
		}
		AddMovementInput(DashDirection, 1.f);
		if (DashRemaining <= 0.f)
		{
			bDodgeOrbit = false;
		}
		if (DashRemaining <= 0.f)
		{
			GetCharacterMovement()->MaxWalkSpeed = Def ? Def->RunSpeed : 620.f;
			State = EAWGFighterState::Neutral;
		}
		break;

	default:
		break;
	}

	// [Z] African chakra aura: life returns slowly while chakra burns away.
	if (State == EAWGFighterState::Channeling && Def)
	{
		Chakra = FMath::Max(0.f, Chakra - Def->AuraChakraCost * DeltaTime);
		Health = FMath::Min(Def->MaxHealth, Health + Def->AuraHealRate * DeltaTime);
		if (Chakra <= 0.f)
		{
			State = EAWGFighterState::Neutral;
			if (FX)
			{
				FX->SetHealAura(false);
			}
			UpdateLocomotionAnim();
		}
	}

	// Holding the apparition as a shield costs chakra; it drops when spent.
	if (State == EAWGFighterState::Blocking && FX && FX->IsGuardForm())
	{
		Chakra = FMath::Max(0.f, Chakra - 28.f * DeltaTime);
		if (Chakra <= 0.f)
		{
			FX->SetGuardForm(false);
		}
	}

	if (State == EAWGFighterState::Neutral || State == EAWGFighterState::Blocking)
	{
		FaceOpponent(DeltaTime);
		UpdateLocomotionAnim();
	}

	// A press remembered during an attack or stun fires the moment we recover.
	if (State == EAWGFighterState::Neutral)
	{
		EAWGChain Buffered;
		if (ConsumeBufferedChain(Buffered))
		{
			StartChain(Buffered);
		}
	}

	// Apres tout deplacement, avant la camera : elle cadre une position deja
	// valide, sinon elle suivrait un combattant a un endroit ou il n'est plus.
	ConfinerAuTerrain();

	UpdateDuelCamera(DeltaTime);
}

void AAWGFighterCharacter::UpdateDuelCamera(float DeltaTime)
{
	// Only the player-controlled fighter drives its camera.
	if (!SpringArm || !Cast<APlayerController>(GetController()))
	{
		return;
	}

	if (!Camera)
	{
		return;
	}

	// STORM-STYLE DUEL CAMERA: shoulder-biased but duel-framing — behind the
	// player, offset to the side, low and close, aiming at a point between the
	// fighters so BOTH stay readable at any separation. Never collides.
	FVector CamTarget;
	FVector LookAt;

	// CADRAGE DE NOYADE. La camera de duel se place derriere le joueur ; ici
	// elle montrerait un dos et deux silhouettes de trois quarts au ras de
	// l'eau. La scene se regarde DEPUIS LA RIVE, de plain-pied avec la
	// surface : on voit qui tient qui, et on voit l'eau. C'est la seule
	// entorse a la camera de duel, et elle dure moins de trois secondes.
	const AAWGFighterCharacter* Scene = nullptr;
	if (PhaseNoyade != EAWGNoyade::Aucune)
	{
		Scene = this;
	}
	else if (Opponent && Opponent->PhaseNoyade != EAWGNoyade::Aucune)
	{
		Scene = Opponent.Get();
	}
	if (Scene && Scene->Noye)
	{
		const FVector A = Scene->GetActorLocation();
		const FVector B = Scene->Noye->GetActorLocation();
		const FVector Milieu = (A + B) * 0.5f;
		// On se poste du cote TERRE (Y croissant : le lagon est en Y negatif),
		// legerement de biais pour ne pas etre parfaitement de profil.
		const FVector Recul(Milieu.X + 210.f, Milieu.Y + 430.f,
			AWGTerrain::HauteurSurface + 165.f);
		const FVector NouvelleLoc = FMath::VInterpTo(
			Camera->GetComponentLocation(), Recul, DeltaTime, 4.5f);
		const FRotator NouvelleRot = FMath::RInterpTo(
			Camera->GetComponentRotation(),
			(Milieu + FVector(0.f, 0.f, 40.f) - NouvelleLoc).Rotation(),
			DeltaTime, 6.f);
		Camera->SetWorldLocationAndRotation(NouvelleLoc, NouvelleRot);
		return;
	}

	if (Opponent)
	{
		// PREDICTIF : la camera cadre la ou les combattants SERONT, pas ou ils
		// etaient — un dash ne la depasse plus, l'impact reste dans le champ.
		const FVector A = GetActorLocation() + GetVelocity() * 0.18f;
		const FVector B = Opponent->GetActorLocation()
			+ Opponent->GetVelocity() * 0.18f;
		FVector Axis = B - A;
		Axis.Z = 0.f;
		const float Dist = FMath::Max(1.f, Axis.Size());
		const FVector Dir = Axis / Dist;
		const FVector Side = FVector::CrossProduct(FVector::UpVector, Dir);

		// Behind the player along the duel axis, pushed to the side: classic
		// fighting-game three-quarter framing. Plus pres qu'avant : les
		// visages, tissus et textures doivent rester apprecies en jeu.
		const float Back = FMath::Clamp(260.f + Dist * 0.32f, 260.f, 680.f);
		const float Lateral = FMath::Clamp(120.f + Dist * 0.22f, 120.f, 400.f);
		const float Height = FMath::Clamp(130.f + Dist * 0.09f, 130.f, 245.f);
		CamTarget = A - Dir * Back + Side * Lateral + FVector(0, 0, Height);

		// Aim between the fighters, slightly toward the enemy, chest height.
		LookAt = FMath::Lerp(A, B, 0.44f) + FVector(0, 0, 98.f);
	}
	else
	{
		CamTarget = GetActorLocation() - GetActorForwardVector() * 420.f
			+ FVector(0, 0, 180.f);
		LookAt = GetActorLocation() + FVector(0, 0, 90.f);
	}

	// PLANCHER ET ENCEINTE : la camera ne passe jamais sous le sable (la
	// prediction de vitesse d'un combattant projete l'y entrainait) ni dans
	// les dunes (elles sont a faces simples : de l'interieur, l'ecran montre
	// le vide noir sous le decor — LE rectangle noir intermittent, confondu
	// par capture le 10/08).
	CamTarget.Z = FMath::Max(CamTarget.Z, 120.f);
	{
		// L'enceinte de la camera se DEDUIT du terrain, elle n'est plus un
		// nombre a part. Elle deborde de 500 cm parce qu'une camera derriere
		// un combattant acculle au bord doit pouvoir se placer hors de l'aire
		// de jeu ; c'est le balayage ci-dessous qui l'arrete sur les dunes,
		// pas une constante devinee. Avant, 1500 contre 1700 cote terrain :
		// deux verites pour un seul bord.
		constexpr float RayonCamera = AWGTerrain::Rayon + 500.f;
		FVector2D XY(CamTarget.X, CamTarget.Y);
		if (XY.Size() > RayonCamera)
		{
			XY *= RayonCamera / XY.Size();
			CamTarget.X = XY.X; CamTarget.Y = XY.Y;
		}
	}

	// COLLISION DE CAMERA. Les deux garde-fous ci-dessus (plancher, enceinte)
	// sont geometriques : ils supposent une arene ronde et plate. Ils ne
	// protegent de RIEN quand un rocher, une dune ou un pilier se trouve
	// entre le combattant et le point vise — la camera le traversait et
	// l'ecran montrait l'interieur du decor.
	// On balaye donc une sphere du pivot vers la position voulue et on
	// s'arrete au premier obstacle, comme le fait un SpringArm — sauf que
	// notre camera est posee en coordonnees monde, hors du bras.
	{
		const FVector Pivot = GetActorLocation() + FVector(0.f, 0.f, 96.f);
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AWGCamera), false, this);
		Params.AddIgnoredActor(this);
		if (Opponent)
		{
			Params.AddIgnoredActor(Opponent);
		}
		FHitResult Obstacle;
		if (GetWorld()->SweepSingleByChannel(Obstacle, Pivot, CamTarget,
			FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(26.f), Params))
		{
			// Une marge : coller a la paroi ferait clignoter le decor par
			// l'arriere du plan rapproche.
			const FVector Axe = (CamTarget - Pivot).GetSafeNormal();
			CamTarget = Obstacle.Location - Axe * 12.f;
			CamTarget.Z = FMath::Max(CamTarget.Z, 100.f);
		}
	}

	// Quand un obstacle vient de rentrer dans le champ il faut se rapprocher
	// VITE (sinon on le traverse pendant l'interpolation) mais s'en eloigner
	// doucement (sinon la camera saute des qu'on quitte l'ombre du rocher).
	const float Actuelle = FVector::Dist(Camera->GetComponentLocation(),
		GetActorLocation());
	const float Voulue = FVector::Dist(CamTarget, GetActorLocation());
	const float Reactivite = (Voulue < Actuelle) ? 18.f : 6.5f;
	FVector NewLoc = FMath::VInterpTo(Camera->GetComponentLocation(),
		CamTarget, DeltaTime, Reactivite);
	NewLoc.Z = FMath::Max(NewLoc.Z, 120.f);
	const FRotator NewRot = FMath::RInterpTo(Camera->GetComponentRotation(),
		(LookAt - NewLoc).Rotation(), DeltaTime, 7.5f);
	Camera->SetWorldLocationAndRotation(NewLoc, NewRot);

	// EMPHASE D'IMPACT. Le champ se resserre de 15 % a l'instant du coup et
	// se rouvre en un tiers de seconde. Le resserrement est INSTANTANE — un
	// zoom qui monte progressivement arriverait apres le gel et ne se
	// rattacherait plus au choc — tandis que le retour est lisse, sinon
	// l'image claque une seconde fois pour rien.
	if (EmphaseImpact > 0.f)
	{
		EmphaseImpact = FMath::Max(0.f, EmphaseImpact - DeltaTime / 0.33f);
		// Le gel ralentit le temps du personnage : on avance l'emphase sur le
		// temps NON dilate, sinon elle durerait cinquante fois trop longtemps.
		Camera->SetFieldOfView(FovNormal * (1.f - 0.15f * EmphaseImpact));
	}
	else if (!FMath::IsNearlyEqual(Camera->FieldOfView, FovNormal, 0.05f))
	{
		Camera->SetFieldOfView(FovNormal);
	}
}

void AAWGFighterCharacter::FaceOpponent(float DeltaTime)
{
	if (!Opponent || Opponent->IsDead())
	{
		return;
	}
	FVector ToEnemy = Opponent->GetActorLocation() - GetActorLocation();
	ToEnemy.Z = 0.f;
	if (ToEnemy.SizeSquared() < 1.f)
	{
		return;
	}
	const FRotator Target = ToEnemy.Rotation();
	// Vitesse de rotation : souple en temps normal, plus vive pendant le
	// cadrage d'un coup — et d'autant plus vive que l'angle a rattraper est
	// grand, pour qu'une attaque lancee de dos ne parte pas dans le vide
	// sans pour autant faire pivoter le personnage d'un bloc.
	float Vitesse = 10.f;
	if (bCadrageAttaque)
	{
		const float Ecart = FMath::Abs(FMath::FindDeltaAngleDegrees(
			GetActorRotation().Yaw, CibleYaw));
		Vitesse = FMath::GetMappedRangeValueClamped(
			FVector2D(10.f, 120.f), FVector2D(14.f, 26.f), Ecart);
		if (Ecart < 3.f)
		{
			bCadrageAttaque = false;   // cadre : on relache
		}
	}
	const FRotator NewRot = FMath::RInterpTo(GetActorRotation(), Target,
		DeltaTime, Vitesse);
	SetActorRotation(FRotator(0.f, NewRot.Yaw, 0.f));
}

void AAWGFighterCharacter::UpdateLocomotionAnim()
{
	if (!Def)
	{
		return;
	}
	if (State == EAWGFighterState::Blocking)
	{
		PlayAnim(Def->BlockAnim ? Def->BlockAnim.Get() : Def->IdleAnim.Get(), true);
		return;
	}
	if (GetCharacterMovement()->IsFalling())
	{
		PlayAnim(Def->JumpAnim ? Def->JumpAnim.Get() : Def->IdleAnim.Get(), true);
		return;
	}
	const float Speed = GetVelocity().Size2D();

	// LOCOMOTION INTERPOLEE : on donne au moteur une VITESSE, il tient la
	// pose intermediaire. Marcher, s'arreter, ralentir et accelerer cessent
	// d'etre des etats separes relies par un seuil. Le sens de la foulee
	// reste porte par la cadence : elle se lit a l'envers en marche arriere.
	if (AWGAnim::FonduActif() && Def->LocomotionSpace)
	{
		if (UAWGAnimInstance* Anim = Cast<UAWGAnimInstance>(GetMesh()->GetAnimInstance()))
		{
			const float Vers = Speed > 1.f
				? FVector::DotProduct(GetVelocity().GetSafeNormal2D(),
					GetActorForwardVector())
				: 1.f;
			float Cadence = Def->RunPlayRate;
			// ACCORD VITESSE / FOULEE. Sous la course pleine, le BlendSpace
			// s'en charge : la pose se rapproche du repos, l'amplitude du pas
			// diminue avec la vitesse, la cadence peut rester constante.
			// AU-DESSUS il n'y a plus d'echantillon a melanger — l'amplitude
			// est plafonnee alors que le sol defile plus vite : les pieds
			// patinent. On accelere donc la lecture dans ce seul cas.
			const float Pleine = FMath::Max(Def->RunSpeed, 1.f);
			if (Speed > Pleine)
			{
				Cadence *= FMath::Min(Speed / Pleine, 1.6f);
			}
			if (Vers < -0.35f)
			{
				Cadence = -Cadence;          // elle recule : foulee inversee
			}
			else if (FMath::Abs(Vers) <= 0.35f)
			{
				Cadence *= 0.8f;             // pas chassé, faute de clip dedie
			}
			CurrentAnim = nullptr;           // on quitte le suivi clip-a-clip
			Anim->JouerLocomotion(Def->LocomotionSpace, Speed, Cadence);
			return;
		}
	}

	if (Speed > 80.f)
	{
		// La cadence suit la vitesse reelle : la foulee reste calee au sol et
		// la course gagne l'urgence ninja des references, sans patinage.
		const float Ratio = FMath::Clamp(Speed / FMath::Max(Def->RunSpeed, 1.f),
			0.75f, 1.35f);
		// LA FOULEE SUIT LA DIRECTION : le combattant reste face a l'adversaire,
		// donc reculer en jouant la course avant donnait des appuis a l'envers
		// (signale en jeu le 07/09). En marche arriere on lit le clip A REBOURS,
		// ce qui replace les appuis dans le bon sens ; de cote, on ralentit
		// legerement, faute de clip de pas chasse.
		const float VersAvant = FVector::DotProduct(
			GetVelocity().GetSafeNormal2D(), GetActorForwardVector());
		float Sens = 1.f;
		float Attenuation = 1.f;
		if (VersAvant < -0.35f)
		{
			Sens = -1.f;               // elle recule : la foulee se joue a l'envers
		}
		else if (FMath::Abs(VersAvant) <= 0.35f)
		{
			Attenuation = 0.8f;        // deplacement lateral : foulee plus courte
		}
		PlayAnim(Def->RunAnim ? Def->RunAnim.Get() : Def->IdleAnim.Get(), true,
			Def->RunPlayRate * Ratio * Attenuation * Sens);
	}
	else
	{
		PlayAnim(Def->IdleAnim.Get(), true);
	}
}

// ---------------- Actions ----------------

void AAWGFighterCharacter::DoMove(const FVector2D& Axis)
{
	if (!bActionsEnabled || State != EAWGFighterState::Neutral)
	{
		return;
	}
	// REPERE DU DUEL (convention du genre) : W avance vers l'adversaire, S
	// recule, A/D tournent autour de lui. Le repere camera precedent donnait
	// des directions FLOTTANTES — la camera de duel est decalee sur le cote
	// et suit avec du retard, donc W partait en diagonale et la direction
	// changeait pendant que la camera se replacait (signale en jeu le 07/09).
	// Sans adversaire (ecran de test), on retombe sur le repere camera.
	FRotator Basis = GetActorRotation();
	if (Opponent && !Opponent->IsDead())
	{
		const FVector VersEnnemi =
			(Opponent->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		if (!VersEnnemi.IsNearlyZero())
		{
			Basis = VersEnnemi.Rotation();
		}
	}
	else if (Camera && Cast<APlayerController>(GetController()))
	{
		Basis = FRotator(0.f, Camera->GetComponentRotation().Yaw, 0.f);
	}
	const FVector Fwd = FRotationMatrix(Basis).GetUnitAxis(EAxis::X);
	const FVector Right = FRotationMatrix(Basis).GetUnitAxis(EAxis::Y);
	FVector Voulu = Fwd * Axis.Y + Right * Axis.X;

	// LE REFLEXE DE TERRAIN. Un combattant qui ne marche pas sur l'eau ne
	// s'arrete pas au bord de l'eau : il n'y va pas. La difference se joue
	// ici, dans la COMMANDE, pas dans une correction de position apres coup —
	// corriger apres donne un personnage qui vibre contre un mur invisible ;
	// filtrer avant donne un personnage qui longe la rive.
	// On retire les composantes qui poussent vers le vide et on garde les
	// autres : la commande survit, amputee de sa part impossible.
	if (!Voulu.IsNearlyZero())
	{
		const EAWGElement Element = MonElement();
		const FVector Pos = GetActorLocation();
		constexpr float Sonde = 95.f;      // un demi-pas devant les pieds
		if (!AWGTerrain::Praticable(Pos + Voulu.GetSafeNormal2D() * Sonde, Element))
		{
			FVector Garde = FVector::ZeroVector;
			const FVector EnX(Voulu.X, 0.f, 0.f);
			const FVector EnY(0.f, Voulu.Y, 0.f);
			if (!EnX.IsNearlyZero()
				&& AWGTerrain::Praticable(Pos + EnX.GetSafeNormal2D() * Sonde, Element))
			{
				Garde += EnX;
			}
			if (!EnY.IsNearlyZero()
				&& AWGTerrain::Praticable(Pos + EnY.GetSafeNormal2D() * Sonde, Element))
			{
				Garde += EnY;
			}
			Voulu = Garde;
		}
	}
	AddMovementInput(Voulu, 1.f);
}

// ------------------------------------------------------------- LA NOYADE

bool AAWGFighterCharacter::DeclencherNoyade()
{
	if (!bActionsEnabled || !Def || State != EAWGFighterState::Neutral
		|| PhaseNoyade != EAWGNoyade::Aucune)
	{
		return false;
	}
	// Seule l'eau permet d'emmener quelqu'un sur l'eau.
	if (MonElement() != EAWGElement::Water)
	{
		return false;
	}
	AAWGFighterCharacter* Victime = Opponent;
	if (!Victime || Victime->IsDead() || Victime->EstEnNoyade()
		|| Victime->MonElement() == EAWGElement::Water)
	{
		return false;    // on ne noie pas quelqu'un que l'eau porte aussi
	}
	// Portee de saisie : c'est un corps a corps, pas une projection.
	const FVector MaPos = GetActorLocation();
	if (FVector::Dist2D(MaPos, Victime->GetActorLocation()) > 210.f)
	{
		return false;
	}
	if (Chakra < 30.f)
	{
		return false;
	}

	// LE POINT D'IMMERSION. Il ne suffit pas qu'il y ait de l'eau quelque
	// part : il faut un point du lagon assez loin de la rive pour que la
	// scene se lise, et assez pres pour que la traction reste courte. On
	// avance perpendiculairement au rivage — c'est-a-dire vers les Y
	// negatifs — en verifiant le terrain a chaque pas plutot qu'en
	// supposant que le lagon commence la ou on l'imagine.
	FVector Cible = FVector::ZeroVector;
	bool bTrouve = false;
	for (float Avance = 150.f; Avance <= 1100.f; Avance += 75.f)
	{
		const FVector Essai(MaPos.X, MaPos.Y - Avance, AWGTerrain::HauteurSurface);
		if (AWGTerrain::SolEn(Essai) == EAWGSol::Dehors)
		{
			break;                       // on sortirait de l'arene
		}
		if (AWGTerrain::SolEn(Essai) == EAWGSol::Eau)
		{
			// assez loin DANS l'eau pour ne pas rester les pieds sur la rive
			const FVector Fond(Essai.X, Essai.Y - 260.f, AWGTerrain::HauteurSurface);
			if (AWGTerrain::SolEn(Fond) == EAWGSol::Eau)
			{
				Cible = Fond;
				bTrouve = true;
			}
			break;
		}
	}
	if (!bTrouve)
	{
		return false;    // trop loin du lagon : la noyade n'a pas lieu d'etre
	}

	// LE POINT DE REJET, calcule DES MAINTENANT. La victime doit atterrir sur
	// du sable ; le decider a la fin, en pleine sequence, exposerait a la
	// relacher sur l'eau si la geometrie avait ete mal lue.
	FVector Rejet = FVector(Cible.X, AWGTerrain::RivageY(Cible.X) + 320.f, 90.f);
	if (!AWGTerrain::Praticable(Rejet, Victime->MonElement()))
	{
		Rejet = AWGTerrain::Confiner(Rejet, Victime->MonElement());
		Rejet.Z = 90.f;
	}

	Chakra -= 30.f;
	PhaseNoyade = EAWGNoyade::Saisie;
	TempsPhase = 0.f;
	Noye = Victime;
	NoyadeDepart = MaPos;
	NoyadeCible = Cible;
	NoyadeRejet = Rejet;

	// Les deux sortent du jeu normal. La victime est TENUE : ni entree, ni
	// coup recu d'ailleurs, ni animation de locomotion qui reprendrait la main.
	Victime->bEstNoye = true;
	Victime->State = EAWGFighterState::HitStun;
	Victime->StunRemaining = 4.f;          // recouvre toute la sequence
	Victime->GetCharacterMovement()->StopMovementImmediately();
	Victime->GetCharacterMovement()->SetMovementMode(MOVE_Flying);
	State = EAWGFighterState::Attacking;
	bHasActiveAttack = false;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->SetMovementMode(MOVE_Flying);

	if (FX)
	{
		FX->PlayFX(TEXT("splash_eau"), 0.6f, 1.6f);
	}
	UE_LOG(LogAWG, Warning, TEXT("NOYADE %s emmene %s au lagon (%.0f %.0f)"),
		*GetName(), *Victime->GetName(), Cible.X, Cible.Y);
	return true;
}

void AAWGFighterCharacter::UpdateNoyade(float DeltaTime)
{
	AAWGFighterCharacter* Victime = Noye;
	if (!Victime || Victime->IsDead())
	{
		TerminerNoyade();
		return;
	}
	TempsPhase += DeltaTime;

	// Durees choisies pour que la scene se LISE : trop courte on ne comprend
	// pas ce qui vient de se passer, trop longue on reprend la main trop tard.
	constexpr float DureeSaisie = 0.35f;
	constexpr float DureeTraction = 0.95f;
	constexpr float DureeImmersion = 1.10f;
	constexpr float DureeRejet = 0.45f;

	auto Poser = [](AAWGFighterCharacter* Qui, const FVector& Ou)
	{
		Qui->SetActorLocation(Ou, false, nullptr, ETeleportType::TeleportPhysics);
	};

	switch (PhaseNoyade)
	{
	case EAWGNoyade::Saisie:
	{
		// Elle l'amene contre elle, dos au lagon : la suite doit etre lisible.
		const float T = FMath::Clamp(TempsPhase / DureeSaisie, 0.f, 1.f);
		const FVector Contre = NoyadeDepart
			+ (NoyadeCible - NoyadeDepart).GetSafeNormal2D() * 95.f;
		Poser(Victime, FMath::Lerp(Victime->GetActorLocation(),
			FVector(Contre.X, Contre.Y, NoyadeDepart.Z), T * 0.4f));
		const FVector Vers = (Victime->GetActorLocation() - GetActorLocation());
		if (!Vers.IsNearlyZero())
		{
			SetActorRotation(FRotator(0.f, Vers.Rotation().Yaw, 0.f));
			Victime->SetActorRotation(FRotator(0.f, Vers.Rotation().Yaw + 180.f, 0.f));
		}
		if (TempsPhase >= DureeSaisie)
		{
			PhaseNoyade = EAWGNoyade::Traction;
			TempsPhase = 0.f;
			NoyadeDepart = GetActorLocation();
		}
		break;
	}

	case EAWGNoyade::Traction:
	{
		// Elle glisse sur la surface ; lui est traine juste derriere, deja
		// a demi immerge. C'est le moment ou l'interdit devient visible.
		const float T = FMath::Clamp(TempsPhase / DureeTraction, 0.f, 1.f);
		const float Doux = T * T * (3.f - 2.f * T);
		const FVector Elle = FMath::Lerp(NoyadeDepart, NoyadeCible, Doux);
		Poser(this, FVector(Elle.X, Elle.Y, AWGTerrain::HauteurSurface + 88.f));
		const FVector Derriere = Elle - (NoyadeCible - NoyadeDepart).GetSafeNormal2D() * 110.f;
		Poser(Victime, FVector(Derriere.X, Derriere.Y,
			AWGTerrain::HauteurSurface + 55.f - 25.f * Doux));
		if (FX && FMath::Fmod(TempsPhase, 0.12f) < DeltaTime)
		{
			FX->PlayFX(TEXT("splash_eau"), 0.25f, 1.1f);
		}
		if (TempsPhase >= DureeTraction)
		{
			PhaseNoyade = EAWGNoyade::Immersion;
			TempsPhase = 0.f;
		}
		break;
	}

	case EAWGNoyade::Immersion:
	{
		// Elle le maintient sous la surface, debout sur l'eau. Lui disparait
		// progressivement : c'est la seule fois du jeu ou un combattant passe
		// SOUS le niveau du sol sans etre rappele par le filet de securite.
		const float T = FMath::Clamp(TempsPhase / DureeImmersion, 0.f, 1.f);
		Poser(this, FVector(NoyadeCible.X, NoyadeCible.Y,
			AWGTerrain::HauteurSurface + 88.f));
		Poser(Victime, FVector(NoyadeCible.X, NoyadeCible.Y - 95.f,
			AWGTerrain::HauteurSurface + 30.f - 115.f * T));
		if (FX && FMath::Fmod(TempsPhase, 0.18f) < DeltaTime)
		{
			FX->PlayFX(TEXT("splash_eau"), 0.3f, 0.9f);
		}
		if (TempsPhase >= DureeImmersion)
		{
			PhaseNoyade = EAWGNoyade::Rejet;
			TempsPhase = 0.f;
			// LES DEGATS TOMBENT ICI, par le chemin normal : ReceiveHit porte
			// deja le KO, les reactions et les effets. Les appliquer a la main
			// creerait un second circuit de degats a maintenir.
			FAWGAttack Etreinte;
			Etreinte.Damage = 26.f;
			Etreinte.HitStun = 0.9f;
			Etreinte.Knockback = FVector2D(260.f, 420.f);
			Etreinte.Range = 220.f;
			Victime->bEstNoye = false;   // le coup doit pouvoir le toucher
			Victime->ReceiveHit(this, Etreinte);
		}
		break;
	}

	case EAWGNoyade::Rejet:
	{
		// Il repart sur le sable. Le point a ete choisi a la saisie et
		// verifie praticable : on ne relache jamais quelqu'un sur l'eau.
		const float T = FMath::Clamp(TempsPhase / DureeRejet, 0.f, 1.f);
		const FVector Vol = FMath::Lerp(
			FVector(NoyadeCible.X, NoyadeCible.Y - 95.f, AWGTerrain::HauteurSurface),
			NoyadeRejet, T);
		Poser(Victime, FVector(Vol.X, Vol.Y, Vol.Z + 170.f * FMath::Sin(T * PI)));
		if (TempsPhase >= DureeRejet)
		{
			TerminerNoyade();
		}
		break;
	}

	default:
		TerminerNoyade();
		break;
	}
}

void AAWGFighterCharacter::TerminerNoyade()
{
	if (AAWGFighterCharacter* Victime = Noye)
	{
		Victime->bEstNoye = false;
		Victime->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		// On le repose sur du praticable AVANT de lui rendre la main : sinon
		// sa premiere image de liberte se joue au-dessus de l'eau.
		const FVector Sur = AWGTerrain::Confiner(Victime->GetActorLocation(),
			Victime->MonElement());
		Victime->SetActorLocation(FVector(Sur.X, Sur.Y,
			FMath::Max(Victime->GetActorLocation().Z, 90.f)),
			false, nullptr, ETeleportType::TeleportPhysics);
		if (Victime->State != EAWGFighterState::Dead)
		{
			Victime->StunRemaining = FMath::Min(Victime->StunRemaining, 0.35f);
		}
	}
	Noye = nullptr;
	PhaseNoyade = EAWGNoyade::Aucune;
	TempsPhase = 0.f;
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	if (State != EAWGFighterState::Dead)
	{
		State = EAWGFighterState::Neutral;
	}
	UE_LOG(LogAWG, Warning, TEXT("NOYADE terminee (%s)"), *GetName());
}

EAWGElement AAWGFighterCharacter::MonElement() const
{
	if (FX)
	{
		return FX->GetElement();
	}
	return Def ? Def->FX.Element : EAWGElement::None;
}

void AAWGFighterCharacter::ConfinerAuTerrain()
{
	// Filet de securite, pas regle principale : le filtrage de commande
	// ci-dessus traite le cas normal. Restent les vitesses posees DIRECTEMENT
	// — le dash, le recul d'un coup encaisse, une projection — qui ne passent
	// par aucune commande et sortiraient sinon de l'arene.
	if (State == EAWGFighterState::Dead)
	{
		return;
	}
	const FVector P = GetActorLocation();
	const FVector C = AWGTerrain::Confiner(P, MonElement());
	if (FVector2D(C.X - P.X, C.Y - P.Y).SizeSquared() < 0.25f)
	{
		return;
	}
	SetActorLocation(FVector(C.X, C.Y, P.Z), false, nullptr,
		ETeleportType::TeleportPhysics);

	// On annule la part de vitesse qui poussait dehors, sinon le combattant
	// reste plaque contre le bord a rejouer la meme correction chaque image.
	if (UCharacterMovementComponent* Mvt = GetCharacterMovement())
	{
		const FVector Sortie = FVector(P.X - C.X, P.Y - C.Y, 0.f).GetSafeNormal();
		if (!Sortie.IsNearlyZero())
		{
			const float Part = FVector::DotProduct(Mvt->Velocity, Sortie);
			if (Part > 0.f)
			{
				Mvt->Velocity -= Sortie * Part;
			}
		}
	}
	// UN DASH NE SORT PAS DE L'ARENE : arrive au bord, il se solde au lieu
	// de s'user contre lui. C'est la contrainte demandee, et elle vaut aussi
	// pour la rive — se ruer dans l'eau qu'on ne foule pas est un suicide,
	// donc le geste s'arrete a la limite du praticable.
	if (State == EAWGFighterState::Dashing)
	{
		DashRemaining = FMath::Min(DashRemaining, 0.04f);
	}
}

void AAWGFighterCharacter::DoJump()
{
	if (bActionsEnabled && State == EAWGFighterState::Neutral)
	{
		Jump();
	}
}

void AAWGFighterCharacter::DoDodge(const FVector2D& Axis)
{
	// Esquive laterale : un pas eclair dans la direction tenue, avec
	// invincibilite courte. C'est elle qui casse le rythme attaque-pause.
	if (!bActionsEnabled || !Def || Chakra < 6.f)
	{
		return;
	}
	// fenetre de cancel : une attaque en recuperation peut etre annulee
	const bool bCancel = (State == EAWGFighterState::Attacking && bHasActiveAttack
		&& AttackTime >= ActiveAttackData.ComboCancelTime * AttackDuration);
	if (State != EAWGFighterState::Neutral && !bCancel)
	{
		return;
	}
	if (bCancel)
	{
		FinishAttack();
	}
	Chakra -= 6.f;
	State = EAWGFighterState::Dashing;
	DashRemaining = 0.17f;
	IFramesRemaining = 0.22f;
	// direction : l'axe tenu, en espace camera (X = lateral, Y = vers l'ennemi)
	FVector Fwd = Opponent
		? (Opponent->GetActorLocation() - GetActorLocation()).GetSafeNormal2D()
		: GetActorForwardVector();
	const FVector Side = FVector::CrossProduct(FVector::UpVector, Fwd);
	FVector Dir = Fwd * Axis.Y + Side * Axis.X;
	if (Dir.IsNearlyZero())
	{
		Dir = -Fwd;      // sans direction : petit bond de rupture vers l'arriere
	}
	DashDirection = Dir.GetSafeNormal2D();

	// Esquive (touche C) : LE PAS LATERAL STORM pour les deux combattants —
	// un arc fulgurant AUTOUR de l'adversaire (direction recalculee chaque
	// frame), jamais une ligne droite. Gauche/droite selon la direction tenue.
	//   - Panthere : la duplication (clones de vitesse) jalonne l'arc.
	//   - Meyo : l'eau MAGIC WATER eclabousse le depart et l'enveloppe.
	const bool bEau = (FX && FX->GetElement() == EAWGElement::Water);
	const bool bLave = (FX && FX->GetElement() == EAWGElement::Lava);
	OrbitSign = (FMath::Abs(Axis.X) > 0.15f) ? FMath::Sign(Axis.X) : 1.f;
	bDodgeOrbit = true;
	DashRemaining = 0.28f;
	IFramesRemaining = 0.34f;
	GetCharacterMovement()->MaxWalkSpeed = Def->RunSpeed * Def->DodgeSpeedMult;
	if (Opponent)
	{
		const FVector VersEnnemi =
			(Opponent->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		DashDirection = FVector::CrossProduct(FVector::UpVector, VersEnnemi) * OrbitSign;
	}
	GetCharacterMovement()->Velocity = DashDirection * Def->RunSpeed * Def->DodgeSpeedMult;
	if (FX)
	{
		if (bEau && !UAWGFXComponent::FXCoupe(3))
		{
			if (UNiagaraSystem* Effet = LoadObject<UNiagaraSystem>(nullptr,
				TEXT("/Game/AWG/VFX/NS_AWG_MW_Water_Splash_Small.NS_AWG_MW_Water_Splash_Small")))
			{
				if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
					GetWorld(), Effet, GetActorLocation()))
				{
					NC->SetCastShadow(false);
					UAWGFXComponent::Ephemere(NC, 1.0f);
				}
			}
		}
		// LAVE (BurnPanthera, x2.2) : trainee de feu FIRE AND LAVA sur l'arc.
		if (bLave && !UAWGFXComponent::FXCoupe(3))
		{
			if (UNiagaraSystem* Feu = LoadObject<UNiagaraSystem>(nullptr,
				TEXT("/Game/AWG/VFX/NS_AWG_FL_Fire_SwordTrail.NS_AWG_FL_Fire_SwordTrail")))
			{
				if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAttached(
					Feu, GetMesh(), NAME_None, FVector::ZeroVector,
					FRotator::ZeroRotator, EAttachLocation::SnapToTarget, true))
				{
					NC->SetCastShadow(false);
					UAWGFXComponent::Ephemere(NC, 0.6f);
				}
			}
		}
		if (bEau)
		{
			// FURTIF : pas de fracas — un murmure d'eau, et le splash du pack
			// deja pose au depart accompagne le glissement.
			FX->PlayFX(TEXT("splash_eau"), 0.18f, 1.35f);
		}
		else if (bLave)
		{
			FX->PlayFX(TEXT("impact_coup"), 0.25f, 0.8f);
		}
		else
		{
			FX->OnDashStarted(0.30f);   // la duplication de la Panthere
		}
	}
	UE_LOG(LogAWG, Warning, TEXT("%s PAS LATERAL %s (orbite %s)"), *GetName(),
		bEau ? TEXT("EAU") : TEXT("VENT"), OrbitSign > 0 ? TEXT("droite") : TEXT("gauche"));
	// L'esquive propre au personnage passe avant le dash generique : le
	// cadre impose la regle, le combattant decide du geste.
	if (Def->DodgeAnim)
	{
		PlayAnim(Def->DodgeAnim, false, 1.3f);
	}
	else if (Def->DashAnim)
	{
		PlayAnim(Def->DashAnim, true, 1.6f);
	}
	else if (Def->RunAnim)
	{
		PlayAnim(Def->RunAnim, true, 1.9f);
	}
}

const TArray<FAWGAttack>* AAWGFighterCharacter::GetActiveChainArray() const
{
	if (!Def)
	{
		return nullptr;
	}
	switch (ActiveChain)
	{
	case EAWGChain::Basic: return &Def->ComboChain;
	case EAWGChain::Power: return &Def->PowerCombo;
	case EAWGChain::Fatal: return &Def->FatalCombo;
	default: return nullptr;
	}
}

void AAWGFighterCharacter::StartChain(EAWGChain Chain)
{
	if (!bActionsEnabled || !Def)
	{
		return;
	}

	const TArray<FAWGAttack>* Moves = nullptr;
	switch (Chain)
	{
	case EAWGChain::Basic: Moves = &Def->ComboChain; break;
	case EAWGChain::Power: Moves = &Def->PowerCombo; break;
	case EAWGChain::Fatal: Moves = &Def->FatalCombo; break;
	default: return;
	}
	if (!Moves || Moves->Num() == 0)
	{
		return;
	}

	// Already mid-string: buffer the next hit of the SAME chain. Pressing a
	// different chain key mid-combo is ignored, so the choreography stays clean.
	if (State == EAWGFighterState::Attacking)
	{
		// ~0.2 s input buffer: the press is remembered and consumed at the
		// cancel window (same chain) or on recovery (any chain).
		BufferInput(Chain);
		if (bHasActiveAttack && ActiveChain == Chain && ComboIndex >= 0
			&& ComboIndex + 1 < Moves->Num())
		{
			bComboQueued = true;
		}
		return;
	}
	if (State != EAWGFighterState::Neutral)
	{
		BufferInput(Chain);
		return;
	}

	// The power chain is paid for once, up front.
	if (Chain == EAWGChain::Power)
	{
		if (Chakra < Def->PowerComboChakraCost)
		{
			return;
		}
		Chakra -= Def->PowerComboChakraCost;
	}

	FAWGAttack First = (*Moves)[0];
	ApplyRowOverride(First, Chain, 0);
	StartAttack(First, 0, Chain);
}

FName AAWGFighterCharacter::RowNameFor(EAWGChain Chain, int32 ComboIdx) const
{
	if (!Def)
	{
		return NAME_None;
	}
	// "DA_Fighter_Meyo" -> "Meyo_G1"
	FString Short = Def->GetName();
	Short.RemoveFromStart(TEXT("DA_Fighter_"));
	const TCHAR* C = (Chain == EAWGChain::Basic) ? TEXT("G")
		: (Chain == EAWGChain::Power) ? TEXT("L") : TEXT("Y");
	return FName(*FString::Printf(TEXT("%s_%s%d"), *Short, C, ComboIdx + 1));
}

bool AAWGFighterCharacter::ApplyRowOverride(FAWGAttack& InOut, EAWGChain Chain, int32 ComboIdx)
{
	bRowValid = false;
	if (!AttackTable)
	{
		return false;
	}
	const FName RowName = RowNameFor(Chain, ComboIdx);
	const FAWGAttackRow* Row =
		AttackTable->FindRow<FAWGAttackRow>(RowName, TEXT("AWG"), false);
	if (!Row || Row->TotalFrames() <= 0)
	{
		return false;
	}

	// Designers own the FEEL: every timing below is table-driven at 60 fps and
	// the animation is time-stretched to fit the designed duration exactly.
	// Anims come from the spawn-time cache only — zero mid-fight loads.
	if (const TObjectPtr<UAnimSequenceBase>* Cached = RowAnimCache.Find(RowName))
	{
		InOut.Anim = *Cached;
	}
	if (!InOut.Anim)
	{
		return false;
	}
	const float TotalSec = Row->TotalFrames() / 60.f;
	const float Frames = (float)Row->TotalFrames();
	InOut.Damage = Row->Damage;
	InOut.Knockback = Row->Knockback;
	InOut.Reaction = Row->Reaction;
	InOut.Range = Row->Range;
	InOut.HitStun = Row->HitstunFrames / 60.f;
	InOut.ChakraCost = Row->ChakraCost;
	InOut.HitWindowStart = Row->StartupFrames / Frames;
	InOut.HitWindowEnd = (Row->StartupFrames + Row->ActiveFrames) / Frames;
	InOut.ComboCancelTime = FMath::Clamp(Row->CancelFrame / Frames, 0.f, 1.f);
	InOut.PlayRate = FMath::Max(0.05f,
		InOut.Anim->GetPlayLength() / FMath::Max(0.05f, TotalSec));

	ActiveRow = *Row;
	ActiveRowName = RowName;
	bRowValid = true;
	return true;
}

void AAWGFighterCharacter::BufferInput(EAWGChain Chain)
{
	if (Chain == EAWGChain::None || !GetWorld())
	{
		return;
	}
	FAWGBufferedInput In;
	In.Chain = Chain;
	In.Time = GetWorld()->GetTimeSeconds();
	InputBuffer.Add(In);
	// keep it tiny: expired entries are pruned on consumption
	if (InputBuffer.Num() > 6)
	{
		InputBuffer.RemoveAt(0);
	}
}

bool AAWGFighterCharacter::ConsumeBufferedChain(EAWGChain& OutChain)
{
	if (!GetWorld())
	{
		return false;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	for (int32 i = InputBuffer.Num() - 1; i >= 0; --i)
	{
		if (Now - InputBuffer[i].Time > BufferWindow)
		{
			InputBuffer.RemoveAt(i);
		}
	}
	if (InputBuffer.Num() == 0)
	{
		return false;
	}
	OutChain = InputBuffer[0].Chain;
	InputBuffer.RemoveAt(0);
	return true;
}

void AAWGFighterCharacter::ApplyHitstop(int32 Frames)
{
	if (Frames <= 0)
	{
		return;
	}
	// LE GEL EST ASYMETRIQUE, et c'est ce qui fait la difference entre « les
	// deux se figent » et « le coup PORTE ». La victime s'arrete NET ; celui
	// qui frappe garde un filet de mouvement, donc on continue de lire son
	// geste pendant que l'autre encaisse. Les deux au meme ralenti donnaient
	// une pause plate, sans direction.
	const float Seconds = Frames / 60.f;
	CustomTimeDilation = 0.02f;
	if (Opponent)
	{
		Opponent->CustomTimeDilation = 0.001f;   // fige, sans jamais valoir zero
	}
	// L'EMPHASE : le champ de vision se resserre pendant le gel et se
	// rouvre en douceur. C'est le coup de zoom des jeux d'arene ; sans lui
	// le hitstop se sent a la manette mais ne se VOIT pas.
	EmphaseImpact = 1.f;
	FTimerHandle Th;
	GetWorldTimerManager().SetTimer(Th, [this]()
	{
		CustomTimeDilation = 1.f;
		if (Opponent)
		{
			Opponent->CustomTimeDilation = 1.f;
		}
	}, Seconds, false);
}

FString AAWGFighterCharacter::DebugStateName() const
{
	switch (State)
	{
	case EAWGFighterState::Neutral: return TEXT("Neutral");
	case EAWGFighterState::Attacking: return TEXT("Attack");
	case EAWGFighterState::HitStun: return TEXT("HitStun");
	case EAWGFighterState::Blocking: return TEXT("Block");
	case EAWGFighterState::Dashing: return TEXT("Dash");
	case EAWGFighterState::Channeling: return TEXT("Channel");
	case EAWGFighterState::Dead: return TEXT("Dead");
	}
	return TEXT("?");
}

FString AAWGFighterCharacter::DebugAttackInfo() const
{
	if (State != EAWGFighterState::Attacking || !bHasActiveAttack)
	{
		return TEXT("-");
	}
	const float T = (AttackDuration > 0.f) ? AttackTime / AttackDuration : 0.f;
	if (bRowValid)
	{
		const int32 Frame = FMath::FloorToInt(T * ActiveRow.TotalFrames());
		return FString::Printf(TEXT("%s  f%d/%d  (S%d A%d R%d, cancel f%d)"),
			*ActiveRowName.ToString(), Frame, ActiveRow.TotalFrames(),
			ActiveRow.StartupFrames, ActiveRow.ActiveFrames,
			ActiveRow.RecoveryFrames, ActiveRow.CancelFrame);
	}
	return FString::Printf(TEXT("%s (legacy)  t=%.0f%%"),
		*ActiveAttackData.Name.ToString(), T * 100.f);
}

FString AAWGFighterCharacter::DebugBufferInfo() const
{
	if (InputBuffer.Num() == 0 || !GetWorld())
	{
		return TEXT("vide");
	}
	const float Now = GetWorld()->GetTimeSeconds();
	FString S;
	for (const FAWGBufferedInput& In : InputBuffer)
	{
		const TCHAR* C = (In.Chain == EAWGChain::Basic) ? TEXT("G")
			: (In.Chain == EAWGChain::Power) ? TEXT("L") : TEXT("Y");
		S += FString::Printf(TEXT("%s(%.0fms) "), C, (Now - In.Time) * 1000.f);
	}
	return S;
}

void AAWGFighterCharacter::DoAttack()
{
	StartChain(EAWGChain::Basic);
}

void AAWGFighterCharacter::DoPowerCombo()
{
	StartChain(EAWGChain::Power);
}

void AAWGFighterCharacter::DoFatalCombo()
{
	StartChain(EAWGChain::Fatal);
}

void AAWGFighterCharacter::DoAuraToggle()
{
	if (!bActionsEnabled || !Def)
	{
		return;
	}
	// Toggle off.
	if (State == EAWGFighterState::Channeling)
	{
		State = EAWGFighterState::Neutral;
		if (FX)
		{
			FX->SetHealAura(false);
		}
		UpdateLocomotionAnim();
		return;
	}
	if (State != EAWGFighterState::Neutral || Chakra <= 5.f)
	{
		return;
	}
	// Rooting yourself to heal is a real commitment: no moving, no guarding.
	State = EAWGFighterState::Channeling;
	GetCharacterMovement()->StopMovementImmediately();
	if (Def->AuraAnim)
	{
		CurrentAnim = nullptr;
		PlayAnim(Def->AuraAnim, true, 1.f);
	}
	if (FX)
	{
		FX->SetHealAura(true);
	}
}

void AAWGFighterCharacter::DoPower1()
{
	if (!bActionsEnabled || !Def || State != EAWGFighterState::Neutral)
	{
		return;
	}
	if (Chakra < Def->Power1.ChakraCost || !Def->Power1.Anim)
	{
		return;
	}
	Chakra -= Def->Power1.ChakraCost;
	StartAttack(Def->Power1, -1);
}

void AAWGFighterCharacter::DoPower2()
{
	if (!bActionsEnabled || !Def || State != EAWGFighterState::Neutral)
	{
		return;
	}
	// LA NOYADE EST CONTEXTUELLE, pas une touche de plus. Elle prend la place
	// du second pouvoir quand — et seulement quand — la geometrie s'y prete :
	// Meyo, un adversaire que l'eau ne porte pas, a portee de saisie, et un
	// lagon atteignable. Aucune entree nouvelle a apprendre, et l'IA de Meyo
	// la decouvre toute seule puisqu'elle utilise deja ce pouvoir.
	if (DeclencherNoyade())
	{
		return;
	}
	if (Chakra < Def->Power2.ChakraCost || !Def->Power2.Anim)
	{
		return;
	}
	Chakra -= Def->Power2.ChakraCost;
	StartAttack(Def->Power2, -1);
}

void AAWGFighterCharacter::DoDashPressed()
{
	if (!bActionsEnabled || !Def)
	{
		return;
	}
	const bool bAir = GetCharacterMovement()->IsFalling();
	if (bAir && bAirDashUsed)
	{
		return;      // un seul dash aerien par saut
	}
	// fenetre de cancel : le dash annule la recuperation d'une attaque
	const bool bCancel = (State == EAWGFighterState::Attacking && bHasActiveAttack
		&& AttackTime >= ActiveAttackData.ComboCancelTime * AttackDuration);
	if (State != EAWGFighterState::Neutral && !bCancel)
	{
		return;
	}
	if (bCancel)
	{
		FinishAttack();
	}
	if (bAir)
	{
		bAirDashUsed = true;
		if (FX && FX->GetElement() == EAWGElement::Wind)
		{
			if (UNiagaraSystem* Air = LoadObject<UNiagaraSystem>(nullptr,
				TEXT("/Game/AWG/VFX/NS_AWG_W_AirFlow.NS_AWG_W_AirFlow")))
			{
				if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
					GetWorld(), Air, GetActorLocation()))
				{
					NC->SetCastShadow(false);
					UAWGFXComponent::Ephemere(NC, 1.0f);
				}
			}
		}
		// le dash aerien porte : gravite suspendue un instant
		GetCharacterMovement()->Velocity.Z = FMath::Max(
			GetCharacterMovement()->Velocity.Z, 60.f);
	}
	if (Chakra < 10.f)
	{
		return;
	}
	Chakra -= 10.f;
	State = EAWGFighterState::Dashing;
	DashRemaining = 0.28f;
	// Dash toward the opponent (Naruto-style chakra dash) or forward if none.
	if (Opponent && !Opponent->IsDead())
	{
		DashDirection = (Opponent->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	}
	else
	{
		DashDirection = GetActorForwardVector();
	}
	GetCharacterMovement()->MaxWalkSpeed = Def->RunSpeed * 3.2f;
	// Shift joue le dash dedie s'il existe (nage aquatique de Meyo), sinon la
	// course acceleree. La nage n'est branchee que la, jamais en combo.
	if (Def->DashAnim)
	{
		PlayAnim(Def->DashAnim, true, 1.35f);
	}
	else if (Def->RunAnim)
	{
		PlayAnim(Def->RunAnim, true, 1.6f);
	}
	if (FX)
	{
		FX->OnDashStarted(DashRemaining);
	}
}

void AAWGFighterCharacter::DoBlockPressed()
{
	if (!bActionsEnabled || State != EAWGFighterState::Neutral)
	{
		return;
	}
	State = EAWGFighterState::Blocking;
	GetCharacterMovement()->StopMovementImmediately();

	// Guarding at full chakra summons the apparition in its DEFENSIVE form:
	// it coils around its owner and soaks the damage while chakra drains.
	if (FX && FX->HasApparition() && Def && Chakra >= Def->MaxChakra * 0.995f)
	{
		FX->SetGuardForm(true);
	}
	// MUR D'EAU / DOME DE VENT : a jauge haute, la garde dresse l'element.
	if (FX && Def && Chakra >= Def->MaxChakra * 0.6f)
	{
		const bool bEau = (FX->GetElement() == EAWGElement::Water);
		const bool bLave = (FX->GetElement() == EAWGElement::Lava);
		// Garde vent : W_Dome retabli — son carre noir etait la sphere
		// "Refraction_Swirl", neutralisee dans la copie le 10/08 (meme
		// correction que Wind_Slash, deja validee).
		// Garde LAVE : pointes volcaniques FIRE AND LAVA en ligne devant elle.
		if (UNiagaraSystem* Mur = UAWGFXComponent::FXCoupe(8) ? nullptr
			: LoadObject<UNiagaraSystem>(nullptr, bLave
			? TEXT("/Game/AWG/VFX/NS_AWG_FL_AOE_LinearVolcanicSpikes.NS_AWG_FL_AOE_LinearVolcanicSpikes")
			: (bEau
			? TEXT("/Game/AWG/VFX/NS_AWG_MW_Vertical_Wave.NS_AWG_MW_Vertical_Wave")
			: TEXT("/Game/AWG/VFX/NS_AWG_W_Dome.NS_AWG_W_Dome"))))
		{
			const FVector Devant = GetActorLocation()
				+ GetActorForwardVector() * 160.f - FVector(0, 0, 80.f);
			if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Mur, Devant, GetActorRotation()))
			{
				NC->SetCastShadow(false);
				NC->SetWorldScale3D(FVector(0.65f));
				UAWGFXComponent::Ephemere(NC, 2.0f);   // le mur retombe, il ne campe pas
			}
		}
	}
	UpdateLocomotionAnim();
}

void AAWGFighterCharacter::DoBlockReleased()
{
	if (State == EAWGFighterState::Blocking)
	{
		State = EAWGFighterState::Neutral;
		if (FX)
		{
			FX->SetGuardForm(false);
		}
		UpdateLocomotionAnim();
	}
}

// ---------------- Attack playback ----------------

void AAWGFighterCharacter::StartAttack(const FAWGAttack& Attack, int32 InComboIndex,
	EAWGChain InChain)
{
	if (!Attack.Anim)
	{
		return;
	}
	State = EAWGFighterState::Attacking;
	ActiveAttackData = Attack;
	bHasActiveAttack = true;
	ComboIndex = InComboIndex;
	ActiveChain = InChain;
	AttackTime = 0.f;
	AttackDuration = FMath::Max(0.05f, Attack.Anim->GetPlayLength() / FMath::Max(0.05f, Attack.PlayRate));
	bHitApplied = false;
	bProjectileSpawned = false;
	bComboQueued = false;
	GetCharacterMovement()->StopMovementImmediately();

	// Se tourner vers l'adversaire au depart d'un coup — mais PAS d'un bloc.
	// Un pivot instantane donne le tour de tete d'un robot ; on demande donc
	// une orientation cible que le Tick rejoint en interpolant. Au-dela d'un
	// grand angle on accepte un cadrage plus rapide, parce qu'un coup lance
	// dos a l'adversaire ne se lit pas.
	if (Opponent && !Opponent->IsDead())
	{
		FVector ToEnemy = Opponent->GetActorLocation() - GetActorLocation();
		ToEnemy.Z = 0.f;
		if (ToEnemy.SizeSquared() > 1.f)
		{
			CibleYaw = ToEnemy.Rotation().Yaw;
			bCadrageAttaque = true;
		}
	}
	PlayAnim(Attack.Anim, false, Attack.PlayRate);

	// Energy follows the commanded move. [G]/[Y] strikes trail the limbs;
	// every hit of the [L] chain (and single powers, and the counter) also
	// summons the element itself, so pressing the power key ALWAYS shows power.
	if (FX)
	{
		const bool bPower = (InChain == EAWGChain::Power) || (InComboIndex < 0);
		// Un coup dont l'animation porte sa propre trainee de membre n'a plus
		// besoin de la lame de lave posee devant le combattant : sinon les deux
		// se superposent. Les impacts restent pilotes par UpdateAttack /
		// OnHitLanded, on ne touche pas au contact.
		// Attack.Anim peut etre nul (attaque sans clip) : PlayAnim l'accepte,
		// ce test doit l'accepter aussi.
		const bool bAuthoredLavaFX = Attack.Anim
			&& Attack.Anim->Notifies.ContainsByPredicate(
				[](const FAnimNotifyEvent& Event)
				{
					return Event.NotifyStateClass
						&& Event.NotifyStateClass->GetName().StartsWith(TEXT("AWG_Magma_"));
				});
		FX->OnAttackStarted(AttackDuration, bPower || Attack.Damage >= 10.f, bAuthoredLavaFX);
		if (bPower)
		{
			const bool bUltimate = Attack.ChakraCost >= 45.f || Attack.Damage >= 20.f
				|| Attack.bLaunchesApparition;
			FX->OnPowerStarted(AttackDuration, bUltimate);
		}
	}
}

void AAWGFighterCharacter::UpdateAttack(float DeltaTime)
{
	if (!bHasActiveAttack)
	{
		FinishAttack();
		return;
	}
	AttackTime += DeltaTime;
	const float T = AttackTime / AttackDuration; // normalized

	// Projectile spawn
	if (!bProjectileSpawned && ActiveAttackData.ProjectileSpawnTime >= 0.f && T >= ActiveAttackData.ProjectileSpawnTime)
	{
		bProjectileSpawned = true;

		// The ultimate is not a projectile: it is a staged cinematic — the
		// creature is born from its caster, hunts along a spline and strikes.
		// La creature peut etre riggee OU sculptee : le Leviathan et le souffle
		// de vent sont des meshes statiques, ils doivent partir eux aussi.
		// Plus aucun mesh solide requis : la creature est 100 % Niagara
		// (dragon d'eau / tempete du pack). Le modele gris est retire.
		if (ActiveAttackData.bLaunchesApparition && Def)
		{
			FActorSpawnParameters BP;
			BP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			BP.Owner = this;
			if (AAWGUltimateBeast* Beast = GetWorld()->SpawnActor<AAWGUltimateBeast>(
				AAWGUltimateBeast::StaticClass(), GetActorLocation(), GetActorRotation(), BP))
			{
				Beast->InitBeast(this, Opponent, ActiveAttackData, Def->FX);
			}
			return;
		}

		UClass* ProjClass = ActiveAttackData.ProjectileClass
			? ActiveAttackData.ProjectileClass.Get()
			: AAWGProjectile::StaticClass();
		const FVector SpawnLoc = GetActorLocation() + GetActorForwardVector() * 100.f + FVector(0, 0, 40.f);
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.Instigator = this;
		Params.Owner = this;
		// Aim at the opponent at the instant of release, then let the blast keep
		// curving toward them — a thrown power must never fly off into nowhere.
		FRotator AimRot = GetActorRotation();
		if (Opponent && !Opponent->IsDead())
		{
			const FVector ToFoe = (Opponent->GetActorLocation() + FVector(0.f, 0.f, 40.f)) - SpawnLoc;
			if (!ToFoe.IsNearlyZero())
			{
				AimRot = ToFoe.Rotation();
			}
		}
		if (AAWGProjectile* Proj = GetWorld()->SpawnActor<AAWGProjectile>(ProjClass, SpawnLoc, AimRot, Params))
		{
			Proj->InitProjectile(this, ActiveAttackData, Def ? Def->FX : FAWGElementFX());
			Proj->HomingTarget = Opponent;
		}
	}

	// Melee hit window
	if (!bHitApplied && ActiveAttackData.ProjectileSpawnTime < 0.f &&
		T >= ActiveAttackData.HitWindowStart && T <= ActiveAttackData.HitWindowEnd)
	{
		// Both strikes live at once: they meet. Neither lands — the fighters are
		// thrown apart in a shower of their two elements. This is what makes a
		// trade read as a real exchange rather than two people phasing through
		// each other.
		if (Opponent && !Opponent->IsDead() && ClashCooldown <= 0.f
			&& Opponent->IsStrikeLive())
		{
			const float ClashDist = FVector::Dist2D(GetActorLocation(), Opponent->GetActorLocation());
			if (ClashDist <= FMath::Max(ActiveAttackData.Range, 260.f))
			{
				UE_LOG(LogAWG, Warning, TEXT("CLASH %s <-> %s dist=%.0f"),
					*GetName(), *Opponent->GetName(), ClashDist);
				const FVector Mid = (GetActorLocation() + Opponent->GetActorLocation()) * 0.5f
					+ FVector(0.f, 0.f, 60.f);
				OnClash(Opponent, Mid);
				Opponent->OnClash(this, Mid);
				return;
			}
		}

		if (Opponent && !Opponent->IsDead())
		{
			const float Dist = FVector::Dist2D(GetActorLocation(), Opponent->GetActorLocation());
			const FVector ToEnemy = (Opponent->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			const float Facing = FVector::DotProduct(GetActorForwardVector(), ToEnemy);
			// HITBOX PRECISE : le coup part du membre qui frappe. On prend le
			// point du squelette (main/pied) le plus proche de l'adversaire ;
			// l'impact visuel et la validation partent de LA, plus du centre.
			FVector PointFrappe = GetActorLocation()
				+ GetActorForwardVector() * 60.f + FVector(0.f, 0.f, 40.f);
			float MeilleureDist = TNumericLimits<float>::Max();
			static const FName Membres[] = {
				TEXT("RightHand"), TEXT("LeftHand"), TEXT("RightFoot"), TEXT("LeftFoot"),
				TEXT("hand_r"), TEXT("hand_l"), TEXT("foot_r"), TEXT("foot_l"),
				// Convention Panthere Nebuleuse (squelette nebuleusepanthere_Skeleton) :
				// aucun des noms ci-dessus n'existe dessus, la precision par membre
				// tombait silencieusement sur le seul fallback de distance racine.
				TEXT("R_Hand"), TEXT("L_Hand"), TEXT("R_Foot"), TEXT("L_Foot") };
			for (const FName& M : Membres)
			{
				if (GetMesh()->GetBoneIndex(M) == INDEX_NONE) { continue; }
				const FVector P = GetMesh()->GetBoneLocation(M);
				const float D = FVector::Dist(P, Opponent->GetActorLocation());
				if (D < MeilleureDist) { MeilleureDist = D; PointFrappe = P; }
			}
			// le membre doit reellement atteindre la capsule adverse (90 u de
			// rayon + tolerance), en plus de la portee de la ligne de frame data
			const bool bContact = (MeilleureDist < 175.f) || (Dist <= ActiveAttackData.Range * 0.55f);
			// POURQUOI CE COUP NE PORTE PAS. Mesure du 09/09 : sur 21 impacts
			// d'une partie, TOUS venaient de Meyo et aucun de BurnPanthera —
			// ses effets de lave ne pouvaient donc pas apparaitre, le code qui
			// les joue n'etant jamais atteint. Sans cette trace on ne sait pas
			// laquelle des trois conditions echoue.
			if (!bHitApplied)
			{
				UE_LOG(LogAWG, Warning,
					TEXT("PORTEE %s : dist %.0f / portee %.0f | face %.2f | "
						 "membre %.0f -> %s%s%s"),
					*GetName(), Dist, ActiveAttackData.Range, Facing,
					MeilleureDist,
					Dist <= ActiveAttackData.Range ? TEXT("") : TEXT("TROP LOIN "),
					Facing > 0.2f ? TEXT("") : TEXT("MAL ORIENTE "),
					bContact ? TEXT("contact") : TEXT("PAS DE CONTACT"));
			}
			if (Dist <= ActiveAttackData.Range && Facing > 0.2f && bContact)
			{
				bHitApplied = true;
				const FVector Impact = PointFrappe * 0.5f
					+ (Opponent->GetActorLocation() + FVector(0.f, 0.f, 30.f)) * 0.5f;
				if (FX)
				{
					FX->OnHitLanded(Impact);
				}
				// Landing this hit can KO the opponent, which ends the round and
				// resets both fighters. ActiveAttackData is a copy, so the rest of
				// this function stays valid either way.
				Opponent->ReceiveHit(this, ActiveAttackData);
				// PRISON AQUEUSE : le dernier maillon du combo de pouvoir d'une
				// maitresse de l'eau enferme l'adversaire dans une sphere d'eau
				// qui prolonge son etourdissement.
				if (FX && ActiveChain == EAWGChain::Power && ComboIndex >= 3
					&& Opponent && !Opponent->IsDead())
				{
					const bool bEau = (FX->GetElement() == EAWGElement::Water);
					const bool bLave = (FX->GetElement() == EAWGElement::Lava);
					// Prison RETABLIE sur MW_Water_Prison : la cellule isolee
					// (awg.GrilleFX 7, 10/08) la montre PROPRE — le carre noir
					// venait de MW_Water_Projectile, pas d'elle.
					// Prison LAVE : cage de pointes volcaniques FIRE AND LAVA.
					if (UNiagaraSystem* Prison = UAWGFXComponent::FXCoupe(9) ? nullptr
						: LoadObject<UNiagaraSystem>(nullptr, bLave
						? TEXT("/Game/AWG/VFX/NS_AWG_FL_Impact_VolcanicSpikes.NS_AWG_FL_Impact_VolcanicSpikes")
						: (bEau
						? TEXT("/Game/AWG/VFX/NS_AWG_MW_Water_Prison.NS_AWG_MW_Water_Prison")
						: TEXT("/Game/AWG/VFX/NS_AWG_W_Whirlwind.NS_AWG_W_Whirlwind"))))
					{
						if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
							GetWorld(), Prison, Opponent->GetActorLocation()))
						{
							NC->SetCastShadow(false);
							NC->SetWorldScale3D(FVector(0.9f));
							UAWGFXComponent::Ephemere(NC, 1.6f);   // la sphere se dissout avec le stun
						}
					}
					Opponent->StunRemaining += 1.25f;
					Opponent->GetCharacterMovement()->StopMovementImmediately();
					UE_LOG(LogAWG, Warning, TEXT("PRISON AQUEUSE sur %s (+1.25 s de stun)"),
						*Opponent->GetName());
				}
				ApplyHitstop(bRowValid ? ActiveRow.HitstopFrames : 5);
				if (!bHasActiveAttack)
				{
					return;
				}
			}
		}
	}

	// Combo cancel: an explicit queue OR a buffered same-chain press taken at
	// the cancel window — both keep the string flowing.
	bool bWantsNext = bComboQueued;
	if (!bWantsNext && ComboIndex >= 0 && T >= ActiveAttackData.ComboCancelTime)
	{
		for (const FAWGBufferedInput& In : InputBuffer)
		{
			if (In.Chain == ActiveChain)
			{
				bWantsNext = true;
				break;
			}
		}
	}
	if (bWantsNext && ComboIndex >= 0 && T >= ActiveAttackData.ComboCancelTime)
	{
		const int32 Next = ComboIndex + 1;
		if (const TArray<FAWGAttack>* Moves = GetActiveChainArray())
		{
			if (Next < Moves->Num())
			{
				InputBuffer.Reset();
				FAWGAttack NextAttack = (*Moves)[Next];
				ApplyRowOverride(NextAttack, ActiveChain, Next);
				StartAttack(NextAttack, Next, ActiveChain);
				return;
			}
		}
	}

	if (T >= 1.f)
	{
		FinishAttack();
	}
}

bool AAWGFighterCharacter::IsStrikeLive() const
{
	if (State != EAWGFighterState::Attacking || !bHasActiveAttack || bHitApplied)
	{
		return false;
	}
	// Only melee strikes clash; a thrown power is handled by the projectiles.
	if (ActiveAttackData.ProjectileSpawnTime >= 0.f)
	{
		return false;
	}
	const float T = AttackTime / AttackDuration;
	return T >= ActiveAttackData.HitWindowStart && T <= ActiveAttackData.HitWindowEnd;
}

void AAWGFighterCharacter::OnClash(AAWGFighterCharacter* Other, const FVector& ClashPoint)
{
	if (!Other)
	{
		return;
	}
	ClashCooldown = 0.6f;
	bHitApplied = true;   // this strike is spent

	// Thrown back and briefly stunned, so a clash costs both fighters tempo.
	const FVector Away = (GetActorLocation() - Other->GetActorLocation()).GetSafeNormal2D();
	LaunchCharacter(Away * 620.f + FVector(0.f, 0.f, 260.f), true, true);

	bHasActiveAttack = false;
	ActiveChain = EAWGChain::None;
	ComboIndex = -1;
	bComboQueued = false;
	State = EAWGFighterState::HitStun;
	StunRemaining = 0.35f;
	ComboHits = 0;

	if (FX)
	{
		FX->OnAttackEnded();
		FX->SpawnClashBurst(ClashPoint, Other->Def ? Other->Def->FX.Color : FLinearColor::White);
	}
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		PC->PlayerCameraManager->StartCameraShake(UAWGHitCameraShake::StaticClass(), 2.2f);
	}
	CurrentAnim = nullptr;
	if (Def && Def->HitReactAnim)
	{
		PlayAnim(Def->HitReactAnim, false, 2.2f);
	}
}

void AAWGFighterCharacter::FinishAttack()
{
	if (FX)
	{
		FX->OnAttackEnded();
	}
	bHasActiveAttack = false;
	ComboIndex = -1;
	ActiveChain = EAWGChain::None;
	bComboQueued = false;
	if (State == EAWGFighterState::Attacking)
	{
		State = EAWGFighterState::Neutral;
	}
	CurrentAnim = nullptr;
	UpdateLocomotionAnim();
}

// ---------------- Damage ----------------

void AAWGFighterCharacter::ReceiveHit(AAWGFighterCharacter* Attacker, const FAWGAttack& Attack)
{
	// Esquive parfaite : pendant les i-frames, le coup passe au travers.
	// (temporaire par construction : le Tick eteint IFramesRemaining)
	if (IFramesRemaining > 0.f)
	{
		UE_LOG(LogAWG, Warning, TEXT("[HIT] %s esquive (i-frames restants=%.2fs)"),
			*GetName(), IFramesRemaining);
		return;
	}
	if (State == EAWGFighterState::Dead)
	{
		return;
	}

	float Damage = Attack.Damage;

	// Blocking reduces damage; the apparition's defensive form almost nullifies
	// it, which is what makes holding guard at full chakra worth the drain.
	bool bCounter = false;
	if (State == EAWGFighterState::Blocking)
	{
		Damage *= (FX && FX->IsGuardForm()) ? 0.05f : 0.15f;
		// [Ctrl] A guarded hit buys a riposte, paid for in chakra, using this
		// fighter's own element — same key for everyone, different answer.
		if (Def && Def->CounterAttack.Anim && Chakra >= Def->CounterChakraCost)
		{
			bCounter = true;
		}
	}
	// I-frames while dashing.
	else if (State == EAWGFighterState::Dashing)
	{
		return;
	}

	// --- Categorie de reaction : declaree par l'attaque, sinon derivee ------
	// Light  <9 degats   : petit recul, stun court, recuperation vive
	// Medium <12         : stagger marque
	// Heavy  >=12        : gros recul, stun rallonge
	// Launch : pop vertical fort (Knockback.Y) -> ouvre le combo aerien
	// Knockdown : reserve aux finishers declares dans la table
	EAWGHitReaction Reaction = Attack.Reaction;
	if (Reaction == EAWGHitReaction::Auto)
	{
		if (Attack.Knockback.Y >= 300.f)      { Reaction = EAWGHitReaction::Launch; }
		else if (Attack.Damage >= 12.f)       { Reaction = EAWGHitReaction::Heavy; }
		else if (Attack.Damage >= 9.f)        { Reaction = EAWGHitReaction::Medium; }
		else                                  { Reaction = EAWGHitReaction::Light; }
	}
	// Multiplicateurs par categorie : recul, stun, vitesse du clip de reaction.
	float KnockScale = 1.f, StunScale = 1.f, ReactRate = 2.4f, PopZ = Attack.Knockback.Y;
	switch (Reaction)
	{
	case EAWGHitReaction::Light:     KnockScale = 0.6f; StunScale = 0.85f; ReactRate = 3.0f; break;
	case EAWGHitReaction::Medium:    break;
	case EAWGHitReaction::Heavy:     KnockScale = 1.35f; StunScale = 1.25f; ReactRate = 2.0f; break;
	case EAWGHitReaction::Launch:    KnockScale = 0.9f;  StunScale = 1.5f;  ReactRate = 1.8f;
	                                 PopZ = FMath::Max(PopZ, 430.f); break;
	case EAWGHitReaction::Knockdown: KnockScale = 1.5f;  StunScale = 2.0f;  ReactRate = 1.4f; break;
	default: break;
	}
	// Victime deja en l'air : le coup la maintient en jonglage (Storm).
	if (GetCharacterMovement()->IsFalling() && Reaction != EAWGHitReaction::Launch)
	{
		PopZ = FMath::Max(PopZ, 260.f);
	}

	const float HealthBefore = Health;
	Health = FMath::Max(0.f, Health - Damage);
	static const TCHAR* NomsReac[] = { TEXT("Auto"), TEXT("Light"), TEXT("Medium"),
		TEXT("Heavy"), TEXT("Launch"), TEXT("Knockdown") };
	UE_LOG(LogAWG, Warning,
		TEXT("[HIT] Attacker=%s Victim=%s RawDamage=%.1f FinalDamage=%.1f ")
		TEXT("HealthBefore=%.1f HealthAfter=%.1f State=%s HitStun=%.2f Reaction=%s"),
		Attacker ? *Attacker->GetName() : TEXT("?"), *GetName(),
		Attack.Damage, Damage, HealthBefore, Health, *DebugStateName(),
		Attack.HitStun * StunScale, NomsReac[(int32)Reaction]);

	if (Attacker)
	{
		Attacker->ComboHits++;
		// Knockback away from the attacker
		const FVector Dir = (GetActorLocation() - Attacker->GetActorLocation()).GetSafeNormal2D();
		LaunchCharacter(Dir * Attack.Knockback.X * KnockScale + FVector(0, 0, PopZ), true, true);

		// L'impact grossit avec la categorie : jab discret, heavy qui claque.
		const float Poids =
			(Reaction == EAWGHitReaction::Light) ? 0.7f :
			(Reaction == EAWGHitReaction::Medium) ? 1.f : 1.3f;

		// Camera shake on the attacker's view (player feel)
		if (APlayerController* PC = Cast<APlayerController>(Attacker->GetController()))
		{
			PC->PlayerCameraManager->StartCameraShake(UAWGHitCameraShake::StaticClass(), Attack.HitShake * Poids);
		}

		// Hit-stop: both fighters freeze a few frames on contact. This is what
		// makes a strike feel like it LANDED instead of passing through.
		const float Freeze = FMath::Clamp(
			(0.05f + Attack.Damage * 0.003f) * Poids, 0.04f, 0.16f);
		CustomTimeDilation = 0.05f;
		Attacker->CustomTimeDilation = 0.05f;
		FTimerHandle StopH;
		TWeakObjectPtr<AAWGFighterCharacter> WeakMe(this);
		TWeakObjectPtr<AAWGFighterCharacter> WeakAtk(Attacker);
		GetWorldTimerManager().SetTimer(StopH, FTimerDelegate::CreateLambda([WeakMe, WeakAtk]()
		{
			if (WeakMe.IsValid()) { WeakMe->CustomTimeDilation = 1.f; }
			if (WeakAtk.IsValid()) { WeakAtk->CustomTimeDilation = 1.f; }
		}), Freeze, false);
	}

	if (Health <= 0.f)
	{
		Die(Attacker);
		return;
	}

	if (bCounter && Attacker && !Attacker->IsDead())
	{
		Chakra -= Def->CounterChakraCost;
		State = EAWGFighterState::Neutral;
		if (FX)
		{
			FX->SetGuardForm(false);
		}
		StartAttack(Def->CounterAttack, -1, EAWGChain::None);
		return;
	}

	if (State != EAWGFighterState::Blocking)
	{
		// Interrupt whatever we were doing.
		bHasActiveAttack = false;
		State = EAWGFighterState::HitStun;
		StunRemaining = Attack.HitStun * StunScale;
		if (Def && Def->HitReactAnim)
		{
			// The only non-additive reaction clip available is a full death fall;
			// the play rate scales with the reaction category: vif sur un jab,
			// lourd et lisible sur un heavy/knockdown.
			CurrentAnim = nullptr;
			PlayAnim(Def->HitReactAnim, false, ReactRate);
		}
	}
}

void AAWGFighterCharacter::Die(AAWGFighterCharacter* Killer)
{
	State = EAWGFighterState::Dead;
	bHasActiveAttack = false;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	if (Def && Def->DeathAnim)
	{
		CurrentAnim = nullptr;
		PlayAnim(Def->DeathAnim, false);
	}
	OnKO.Broadcast(this, Killer);
	UE_LOG(LogAWG, Log, TEXT("%s is KO"), *GetName());
}

void AAWGFighterCharacter::ResetForRound(const FTransform& SpawnTransform)
{
	if (Def)
	{
		Health = Def->MaxHealth;
		Chakra = Def->MaxChakra;
	}
	ComboHits = 0;
	// Une noyade en cours quand la manche se termine laisserait les deux
	// combattants en vol, hors du jeu normal, pour toute la manche suivante.
	if (PhaseNoyade != EAWGNoyade::Aucune)
	{
		TerminerNoyade();
	}
	bEstNoye = false;
	State = EAWGFighterState::Neutral;
	bHasActiveAttack = false;
	StunRemaining = 0.f;
	IFramesRemaining = 0.f;
	ClashCooldown = 0.f;
	DashRemaining = 0.f;
	bDodgeOrbit = false;
	CustomTimeDilation = 1.f;
	if (Def)
	{
		GetCharacterMovement()->MaxWalkSpeed = Def->RunSpeed;
	}
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	SetActorTransform(SpawnTransform);
	GetCharacterMovement()->StopMovementImmediately();
	UE_LOG(LogAWG, Warning, TEXT("%s ResetForRound: demande (%s) -> reel (%s)"),
		*GetName(), *SpawnTransform.GetLocation().ToCompactString(),
		*GetActorLocation().ToCompactString());
	CurrentAnim = nullptr;
	UpdateLocomotionAnim();
}

// ---------------------------------------------------------------------------
// Commandes de test. Elles permettent de declencher une action sans clavier
// pour verifier une correction en jeu ; elles ne changent aucune regle.
// ---------------------------------------------------------------------------
namespace AWGTest
{
	static void PourChaqueCombattant(UWorld* Monde, int32 Index,
		TFunctionRef<void(AAWGFighterCharacter*)> Action)
	{
		if (!Monde) { return; }
		int32 i = 0;
		for (TActorIterator<AAWGFighterCharacter> It(Monde); It; ++It)
		{
			if (Index < 0 || Index == i) { Action(*It); }
			++i;
		}
	}

	static FAutoConsoleCommandWithWorldAndArgs CmdPouvoir(
		TEXT("awg.Pouvoir"),
		TEXT("awg.Pouvoir [index] : declenche la creature signature (touche I)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(
			[](const TArray<FString>& Args, UWorld* Monde)
			{
				const int32 Idx = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 0;
				PourChaqueCombattant(Monde, Idx, [](AAWGFighterCharacter* F)
				{
					F->RemplirChakraPourTest();
					F->DoPower1();
					UE_LOG(LogAWG, Warning, TEXT("TEST awg.Pouvoir: %s"), *F->GetName());
				});
			}));

	static FAutoConsoleCommandWithWorldAndArgs CmdCombo(
		TEXT("awg.Combo"),
		TEXT("awg.Combo [index] : enchaine le combo de base"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(
			[](const TArray<FString>& Args, UWorld* Monde)
			{
				const int32 Idx = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 0;
				PourChaqueCombattant(Monde, Idx, [](AAWGFighterCharacter* F)
				{
					F->DoAttack();
				});
			}));

	static FAutoConsoleCommandWithWorldAndArgs CmdGrille(
		TEXT("awg.GrilleFX"),
		TEXT("Affiche tous les systemes AWG en grille pour reperer ceux qui rendent noir"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(
			[](const TArray<FString>& Args, UWorld* Monde)
			{
				static const TCHAR* Noms[] = {
					TEXT("NS_AWG_MW_Water_Splash_Small"), TEXT("NS_AWG_MW_Water_Splash"),
					TEXT("NS_AWG_MW_Hit"), TEXT("NS_AWG_MW_SwordTrail"),
					TEXT("NS_AWG_MW_Slash_Large"), TEXT("NS_AWG_MW_CircularWaves"),
					TEXT("NS_AWG_MW_CircularWave_Burst"), TEXT("NS_AWG_MW_Water_Prison"),
					TEXT("NS_AWG_MW_Vertical_Wave"), TEXT("NS_AWG_MW_Giant_Wave"),
					TEXT("NS_AWG_MW_Water_Dragon"), TEXT("NS_AWG_MW_Projectile_Shower"),
					TEXT("NS_AWG_MW_Water_Projectile"), TEXT("NS_AWG_MW_Buff"),
					TEXT("NS_AWG_W_Pulse"), TEXT("NS_AWG_W_Radial"),
					TEXT("NS_AWG_W_Tornado"), TEXT("NS_AWG_W_Whirlwind"),
					TEXT("NS_AWG_W_Dome"), TEXT("NS_AWG_W_Propulsion"),
					TEXT("NS_AWG_W_WindUpdraft"), TEXT("NS_AWG_W_Explosion"),
					TEXT("NS_AWG_W_AirFlow"), TEXT("NS_AWG_Wind_Slash"),
					TEXT("NS_AWG_SD_Flash"), TEXT("NS_AWG_SD_Shockwave"),
					TEXT("NS_AWG_SD_Invocation"), TEXT("NS_AWG_SD_Charge"),
					// FIRE AND LAVA (BurnPanthera) : indices 28-52
					TEXT("NS_AWG_FL_AOE_ArrowBarrage"), TEXT("NS_AWG_FL_AOE_ConicVolcanicBlast"),
					TEXT("NS_AWG_FL_AOE_DiskImpact"), TEXT("NS_AWG_FL_AOE_LinearVolcanicSpikes"),
					TEXT("NS_AWG_FL_AOE_LinearVolcanicWave"), TEXT("NS_AWG_FL_AOE_Projectiles_Rotating"),
					TEXT("NS_AWG_FL_AOE_Shockwave"), TEXT("NS_AWG_FL_AOE_VolcanicBombardment"),
					TEXT("NS_AWG_FL_Buff"), TEXT("NS_AWG_FL_Fire_Arrow"),
					TEXT("NS_AWG_FL_Fire_SkeletalMesh"), TEXT("NS_AWG_FL_Fire_Slash_Large"),
					TEXT("NS_AWG_FL_Fire_StaticMesh"), TEXT("NS_AWG_FL_Fire_SwordTrail"),
					TEXT("NS_AWG_FL_Footstep_Monster"), TEXT("NS_AWG_FL_Hit"),
					TEXT("NS_AWG_FL_Hit_Arrow"), TEXT("NS_AWG_FL_Impact_Volcanic"),
					TEXT("NS_AWG_FL_Impact_VolcanicSpikes"), TEXT("NS_AWG_FL_LargeHit_Ground"),
					TEXT("NS_AWG_FL_Projectile_Ball"), TEXT("NS_AWG_FL_Projectile_Charging"),
					TEXT("NS_AWG_FL_Projectile_Sharp"), TEXT("NS_AWG_FL_Slash_Impact"),
					TEXT("NS_AWG_FL_Tornado_Lava") };
				const int32 N = UE_ARRAY_COUNT(Noms);
				const int32 ParLigne = 7;
				// La grille se pose DEVANT la camera du joueur : chaque rangee
				// recule, chaque colonne s'ecarte — tout est photographiable.
				FVector Base(0.f, -600.f, 30.f);
				FVector Devant = FVector::ForwardVector, Droite = FVector::RightVector;
				bool bPlace = false;
				for (TActorIterator<AAWGFighterCharacter> ItF(Monde); ItF; ++ItF)
				{
					if (Cast<APlayerController>((*ItF)->GetController()))
					{
						Devant = (*ItF)->GetActorForwardVector().GetSafeNormal2D();
						Droite = FVector::CrossProduct(FVector::UpVector, Devant);
						Base = (*ItF)->GetActorLocation() + Devant * 620.f
							- FVector(0, 0, 60.f);
						bPlace = true;
						break;
					}
				}
				// Sans combattant (ecran de selection) : devant la CAMERA active.
				// C'est le seul contexte SANS AUCUN FX de combat — l'isolation
				// d'une cellule y est incontaminable.
				if (!bPlace)
				{
					if (APlayerController* PCA = Monde->GetFirstPlayerController())
					{
						if (PCA->PlayerCameraManager)
						{
							const FVector CamLoc = PCA->PlayerCameraManager->GetCameraLocation();
							FVector CamDir = PCA->PlayerCameraManager->GetCameraRotation().Vector();
							CamDir.Z = 0.f; CamDir.Normalize();
							Devant = CamDir;
							Droite = FVector::CrossProduct(FVector::UpVector, Devant);
							Base = CamLoc + Devant * 700.f - FVector(0, 0, 120.f);
						}
					}
				}
				// awg.GrilleFX <index> : UNE seule cellule, plein cadre — pour
				// confondre un systeme precis sans le bruit des 27 autres.
				const int32 Seul = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : -1;
				for (int32 i = 0; i < N; ++i)
				{
					if (Seul >= 0 && i != Seul) { continue; }
					const FString Chemin = FString::Printf(
						TEXT("/Game/AWG/VFX/%s.%s"), Noms[i], Noms[i]);
					UNiagaraSystem* Sys = LoadObject<UNiagaraSystem>(nullptr, *Chemin);
					const FVector Pos = (Seul >= 0)
						? Base + Droite * 0.f
						: Base + Droite * (((i % ParLigne) - 3) * 240.f)
							+ Devant * ((i / ParLigne) * 300.f);
					UE_LOG(LogAWG, Warning, TEXT("GRILLE %2d (%s) : (%.0f, %.0f) %s"),
						i, Noms[i], Pos.X, Pos.Y, Sys ? TEXT("ok") : TEXT("ABSENT"));
					if (Sys)
					{
						if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
							Monde, Sys, Pos))
						{
							NC->SetCastShadow(false);
							UAWGFXComponent::Ephemere(NC, 6.f);
						}
					}
				}
			}));

	static FAutoConsoleCommandWithWorldAndArgs CmdEsquive(
		TEXT("awg.Esquive"),
		TEXT("awg.Esquive [index] [x] [y] : esquive/teleport dans la direction donnee"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(
			[](const TArray<FString>& Args, UWorld* Monde)
			{
				const int32 Idx = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 0;
				const float X = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 1.f;
				const float Y = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 0.f;
				PourChaqueCombattant(Monde, Idx, [X, Y](AAWGFighterCharacter* F)
				{
					F->RemplirChakraPourTest();
					F->DoDodge(FVector2D(X, Y));
				});
			}));

	// Scenario de non-regression du bug touche C : degats avant C, i-frames
	// PENDANT C, degats APRES C. Verdict lisible dans le log ("TESTC").
	// AUTO-TEST DU TERRAIN. Il ne verifie pas une transcription Python de la
	// regle : il interroge le code que le jeu execute vraiment, dans la carte
	// vraiment chargee, avec les combattants vraiment places. Verdict dans le
	// journal, prefixe "TESTSOL", une ligne par point de controle.
	static FAutoConsoleCommandWithWorldAndArgs CmdTestSol(
		TEXT("awg.TestSol"),
		TEXT("awg.TestSol : verifie la carte du praticable, l'eau, le confinement"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(
			[](const TArray<FString>& Args, UWorld* Monde)
			{
				if (!Monde) { return; }
				int32 Reussis = 0, Total = 0;
				auto Verifier = [&Reussis, &Total](const TCHAR* Quoi, bool bOk)
				{
					++Total;
					if (bOk) { ++Reussis; }
					UE_LOG(LogAWG, Warning, TEXT("TESTSOL %-46s %s"),
						Quoi, bOk ? TEXT("OK") : TEXT("ECHEC"));
				};

				// 1. la carte elle-meme
				Verifier(TEXT("centre de l'arene = sable"),
					AWGTerrain::SolEn(FVector(0, 0, 0)) == EAWGSol::Sable);
				Verifier(TEXT("plein sud = lagon"),
					AWGTerrain::SolEn(FVector(0, -1200, 0)) == EAWGSol::Eau);
				Verifier(TEXT("au-dela du rayon = dehors"),
					AWGTerrain::SolEn(FVector(0, 0, 0)
						+ FVector(AWGTerrain::Rayon + 50.f, 0, 0)) == EAWGSol::Dehors);
				Verifier(TEXT("le rivage ondule (deux X, deux Y differents)"),
					!FMath::IsNearlyEqual(AWGTerrain::RivageY(-1200.f),
						AWGTerrain::RivageY(1200.f), 1.f));

				// 2. la regle d'element
				Verifier(TEXT("l'eau porte le maitre de l'eau"),
					AWGTerrain::Praticable(FVector(0, -1200, 0), EAWGElement::Water));
				Verifier(TEXT("l'eau ne porte pas la lave"),
					!AWGTerrain::Praticable(FVector(0, -1200, 0), EAWGElement::Lava));
				Verifier(TEXT("l'eau ne porte pas le vent"),
					!AWGTerrain::Praticable(FVector(0, -1200, 0), EAWGElement::Wind));
				Verifier(TEXT("le sable porte tout le monde"),
					AWGTerrain::Praticable(FVector(0, 800, 0), EAWGElement::Lava)
					&& AWGTerrain::Praticable(FVector(0, 800, 0), EAWGElement::Water));

				// 3. le confinement : idempotent, et il ramene bien au praticable
				const FVector Dehors(0.f, -1400.f, 0.f);
				const FVector Rentre = AWGTerrain::Confiner(Dehors, EAWGElement::Lava);
				Verifier(TEXT("confiner ramene la lave sur le sable"),
					AWGTerrain::Praticable(Rentre, EAWGElement::Lava));
				Verifier(TEXT("confiner est idempotent"),
					AWGTerrain::Confiner(Rentre, EAWGElement::Lava)
						.Equals(Rentre, 0.5f));
				const FVector Loin(3000.f, -3000.f, 0.f);
				Verifier(TEXT("confiner rentre un point tres exterieur"),
					AWGTerrain::Praticable(
						AWGTerrain::Confiner(Loin, EAWGElement::Lava),
						EAWGElement::Lava));
				Verifier(TEXT("confiner ne bouge pas un point deja valide"),
					AWGTerrain::Confiner(FVector(0, 800, 0), EAWGElement::Lava)
						.Equals(FVector(0, 800, 0), 0.5f));

				// 4. l'espace disponible, tel que l'IA le lit
				Verifier(TEXT("espace nul vers le lagon pour qui n'y marche pas"),
					AWGTerrain::EspaceDans(FVector(0, -300, 0),
						FVector(0, -1, 0), EAWGElement::Lava) < 200.f);
				Verifier(TEXT("espace non nul vers le lagon pour Meyo"),
					AWGTerrain::EspaceDans(FVector(0, -300, 0),
						FVector(0, -1, 0), EAWGElement::Water) > 600.f);

				// 5. les combattants places dans la carte reelle
				int32 Combattants = 0;
				for (TActorIterator<AAWGFighterCharacter> It(Monde); It; ++It)
				{
					AAWGFighterCharacter* F = *It;
					++Combattants;
					const FVector P = F->GetActorLocation();
					const bool bOk = AWGTerrain::Praticable(P, F->MonElement());
					++Total;
					if (bOk) { ++Reussis; }
					UE_LOG(LogAWG, Warning,
						TEXT("TESTSOL %-46s %s  (%s a %.0f %.0f, sol=%d)"),
						TEXT("combattant sur un sol qui le porte"),
						bOk ? TEXT("OK") : TEXT("ECHEC"), *F->GetName(),
						P.X, P.Y, (int32)AWGTerrain::SolEn(P));
				}
				Verifier(TEXT("deux combattants trouves"), Combattants == 2);

				UE_LOG(LogAWG, Warning, TEXT("TESTSOL VERDICT %d/%d"), Reussis, Total);
			}));

	// AUTO-TEST DE LA NOYADE. Elle ne se declenche jamais toute seule dans un
	// duel automatique : il faut Meyo, un adversaire que l'eau ne porte pas,
	// une saisie a bout portant ET le lagon a moins de onze metres. On pose
	// donc la situation, on declenche, et on regarde ce qui se passe reellement
	// — y compris a la fin, quand la victime doit se retrouver sur du sable.
	static FAutoConsoleCommandWithWorldAndArgs CmdTestNoyade(
		TEXT("awg.TestNoyade"),
		TEXT("awg.TestNoyade : place Meyo au bord du lagon et declenche la noyade"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(
			[](const TArray<FString>& Args, UWorld* Monde)
			{
				if (!Monde) { return; }
				AAWGFighterCharacter* Eau = nullptr;
				AAWGFighterCharacter* Terre = nullptr;
				for (TActorIterator<AAWGFighterCharacter> It(Monde); It; ++It)
				{
					AAWGFighterCharacter* F = *It;
					if (F->MonElement() == EAWGElement::Water) { Eau = F; }
					else { Terre = F; }
				}
				if (!Eau || !Terre)
				{
					UE_LOG(LogAWG, Warning,
						TEXT("TESTNOYADE IGNORE : pas de maitre de l'eau en piste "
							 "(il faut Meyo contre un autre element)"));
					return;
				}

				// Les poser sur le sable, tout pres de la rive. On part de la
				// rive et on remonte : le point doit etre praticable pour LUI.
				const float X = 0.f;
				const float YRive = AWGTerrain::RivageY(X);
				const FVector PosEau(X, YRive + 120.f, 120.f);
				const FVector PosTerre(X, YRive + 230.f, 120.f);
				Eau->SetActorLocation(PosEau, false, nullptr,
					ETeleportType::TeleportPhysics);
				Terre->SetActorLocation(PosTerre, false, nullptr,
					ETeleportType::TeleportPhysics);
				Eau->Chakra = 100.f;
				Eau->SetActionsEnabled(true);
				Terre->SetActionsEnabled(true);
				UE_LOG(LogAWG, Warning,
					TEXT("TESTNOYADE mise en place : %s a Y=%.0f, %s a Y=%.0f, rive a %.0f"),
					*Eau->GetName(), PosEau.Y, *Terre->GetName(), PosTerre.Y, YRive);

				const bool bLance = Eau->DeclencherNoyade();
				UE_LOG(LogAWG, Warning, TEXT("TESTNOYADE 1/3 declenchement : %s"),
					bLance ? TEXT("OK") : TEXT("ECHEC (refuse)"));
				if (!bLance) { return; }

				const float VieAvant = Terre->Health;
				TWeakObjectPtr<AAWGFighterCharacter> WE(Eau), WT(Terre);
				FTimerHandle Th;
				Monde->GetTimerManager().SetTimer(Th, [WE, WT, VieAvant]()
				{
					if (!WE.IsValid() || !WT.IsValid()) { return; }
					AAWGFighterCharacter* E = WE.Get();
					AAWGFighterCharacter* T = WT.Get();
					const bool bFini = !E->EstEnNoyade() && !T->EstEnNoyade();
					UE_LOG(LogAWG, Warning,
						TEXT("TESTNOYADE 2/3 sequence terminee : %s"),
						bFini ? TEXT("OK") : TEXT("ECHEC (encore en cours)"));
					const FVector P = T->GetActorLocation();
					const bool bSurSable =
						AWGTerrain::Praticable(P, T->MonElement());
					UE_LOG(LogAWG, Warning,
						TEXT("TESTNOYADE 3/3 victime rendue au sable : %s "
							 "(a %.0f %.0f, sol=%d, vie %.1f -> %.1f)"),
						bSurSable ? TEXT("OK") : TEXT("ECHEC"), P.X, P.Y,
						(int32)AWGTerrain::SolEn(P), VieAvant, T->Health);
					UE_LOG(LogAWG, Warning, TEXT("TESTNOYADE VERDICT %d/3"),
						1 + (bFini ? 1 : 0) + (bSurSable ? 1 : 0));
				}, 3.6f, false);
			}));

	static FAutoConsoleCommandWithWorldAndArgs CmdTestC(
		TEXT("awg.TestC"),
		TEXT("awg.TestC : coup avant C -> C -> coup pendant i-frames -> coup apres C, verdict"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(
			[](const TArray<FString>& Args, UWorld* Monde)
			{
				if (!Monde) { return; }
				AAWGFighterCharacter* F = nullptr;
				for (TActorIterator<AAWGFighterCharacter> It(Monde); It; ++It)
				{
					F = *It; break;
				}
				if (!F || !F->Opponent)
				{
					UE_LOG(LogAWG, Error, TEXT("TESTC: combattants introuvables"));
					return;
				}
				FAWGAttack Coup;
				Coup.Damage = 5.f;
				Coup.HitStun = 0.2f;
				Coup.Knockback = FVector2D(120.f, 60.f);

				// 1) AVANT C : le coup doit faire des degats
				const float V0 = F->Health;
				F->ReceiveHit(F->Opponent, Coup);
				UE_LOG(LogAWG, Warning, TEXT("TESTC 1/4 avant-C : %.1f -> %.1f : %s"),
					V0, F->Health,
					F->Health < V0 ? TEXT("OK") : TEXT("ECHEC (aucun degat)"));

				TWeakObjectPtr<AAWGFighterCharacter> W(F);
				FTimerManager& TM = Monde->GetTimerManager();

				// 2) a 0.6 s : la touche C (apres la fin du hit stun)
				FTimerHandle Th1;
				TM.SetTimer(Th1, FTimerDelegate::CreateLambda([W]()
				{
					if (!W.IsValid()) { return; }
					W->RemplirChakraPourTest();
					// Un refus d'esquive sans motif ne s'explique pas : on dit
					// dans quel etat elle etait et ce qu'il lui restait a subir.
					const EAWGFighterState EtatAvant = W->GetFighterState();
					W->DoDodge(FVector2D(1.f, 0.f));
					UE_LOG(LogAWG, Warning,
						TEXT("TESTC 2/4 touche C : %s (etat avant l'esquive = %d)"),
						W->GetFighterState() == EAWGFighterState::Dashing
							? TEXT("esquive prise") : TEXT("ECHEC (esquive refusee)"),
						static_cast<int32>(EtatAvant));
				}), 0.6f, false);

				// 3) a 0.75 s : coup PENDANT les i-frames -> doit etre esquive
				FTimerHandle Th2;
				TM.SetTimer(Th2, FTimerDelegate::CreateLambda([W, Coup]()
				{
					if (!W.IsValid() || !W->Opponent) { return; }
					const float V = W->Health;
					W->ReceiveHit(W->Opponent, Coup);
					UE_LOG(LogAWG, Warning, TEXT("TESTC 3/4 pendant C : %.1f -> %.1f : %s"),
						V, W->Health,
						W->Health == V ? TEXT("OK (i-frames actives)")
									   : TEXT("ECHEC (touche pendant l'esquive)"));
				}), 0.75f, false);

				// 4) a 2.0 s : coup APRES C -> les degats DOIVENT repasser
				FTimerHandle Th3;
				TM.SetTimer(Th3, FTimerDelegate::CreateLambda([W, Coup]()
				{
					if (!W.IsValid() || !W->Opponent) { return; }
					const float V = W->Health;
					W->ReceiveHit(W->Opponent, Coup);
					UE_LOG(LogAWG, Warning, TEXT("TESTC 4/4 apres C : %.1f -> %.1f : %s"),
						V, W->Health,
						W->Health < V ? TEXT("OK — BUG C CORRIGE")
									  : TEXT("ECHEC — TOUJOURS INVULNERABLE APRES C"));
				}), 2.0f, false);
			}));

	// Fige les combattants (plus d'attaques ni d'esquives IA) : l'arene
	// eclairee devient un banc d'essai propre pour isoler un FX.
	static FAutoConsoleCommandWithWorldAndArgs CmdStatues(
		TEXT("awg.Statues"),
		TEXT("awg.Statues [0|1] : gele/degele toutes les actions des combattants"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(
			[](const TArray<FString>& Args, UWorld* Monde)
			{
				const bool bGel = Args.Num() == 0 || FCString::Atoi(*Args[0]) != 0;
				PourChaqueCombattant(Monde, -1, [bGel](AAWGFighterCharacter* F)
				{
					F->SetActionsEnabled(!bGel);
					F->GetCharacterMovement()->StopMovementImmediately();
				});
				UE_LOG(LogAWG, Warning, TEXT("STATUES %s"), bGel ? TEXT("ON") : TEXT("OFF"));
			}));

	static FAutoConsoleCommandWithWorldAndArgs CmdDash(
		TEXT("awg.Nage"),
		TEXT("awg.Nage [index] : declenche le dash aquatique (touche Shift)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(
			[](const TArray<FString>& Args, UWorld* Monde)
			{
				const int32 Idx = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 0;
				PourChaqueCombattant(Monde, Idx, [](AAWGFighterCharacter* F)
				{
					F->RemplirChakraPourTest();
					F->DoDashPressed();
				});
			}));
}
