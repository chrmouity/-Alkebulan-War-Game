#include "AWGProjectile.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "AWGFXComponent.h"
#include "AWGFighterCharacter.h"
#include "Alkebulan_War_Game.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

AAWGProjectile::AAWGProjectile()
{
	PrimaryActorTick.bCanEverTick = true;

	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	Collision->InitSphereRadius(60.f);
	Collision->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	RootComponent = Collision;

	MeshComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComp->SetupAttachment(RootComponent);
	MeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	MeshComp->SetCastShadow(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sphere.Succeeded())
	{
		MeshComp->SetStaticMesh(Sphere.Object);
	}

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(RootComponent);
	Light->SetIntensity(9000.f);
	Light->SetAttenuationRadius(600.f);
	Light->SetCastShadows(false);

	Movement = CreateDefaultSubobject<UProjectileMovementComponent>(TEXT("Movement"));
	Movement->InitialSpeed = 1500.f;
	Movement->MaxSpeed = 1500.f;
	Movement->ProjectileGravityScale = 0.f;
	Movement->bRotationFollowsVelocity = false; // we drive the spin ourselves

	InitialLifeSpan = 2.6f;
}

void AAWGProjectile::InitProjectile(AAWGFighterCharacter* InOwner, const FAWGAttack& InAttack,
	const FAWGElementFX& InFX)
{
	OwnerFighter = InOwner;
	Attack = InAttack;
	FX = InFX;

	// The offensive form of the apparition: the creature itself is thrown at the
	// opponent — bigger, heavier and slower than a normal blast, and it tracks
	// hard so it reads as a beast hunting its target.
	bIsApparitionCharge = InAttack.bLaunchesApparition && FX.ApparitionMesh != nullptr;

	UStaticMesh* Chosen = bIsApparitionCharge ? FX.ApparitionMesh.Get() : FX.ProjectileMesh.Get();
	if (Chosen && MeshComp)
	{
		MeshComp->SetStaticMesh(Chosen);
	}

	if (bIsApparitionCharge)
	{
		Speed = 1250.f;
		SpinRate = 0.f;             // a charging beast does not barrel-roll
		HomingTurnRate = 320.f;
		LifeSeconds = 3.2f;
		Collision->SetSphereRadius(130.f);
	}
	else if (FX.Element == EAWGElement::Wind)
	{
		// Vacuum-blade grammar: a small white crescent, VERY fast, spinning
		// flat like a thrown sickle — speed sells the power of wind.
		Speed = 2600.f;
		SpinRate = 1900.f;
		if (UStaticMesh* Crescent = LoadObject<UStaticMesh>(nullptr,
			TEXT("/Game/FX/Cards/SM_Croissant.SM_Croissant")))
		{
			MeshComp->SetStaticMesh(Crescent);
		}
	}
}

void AAWGProjectile::BeginPlay()
{
	Super::BeginPlay();

	Collision->OnComponentBeginOverlap.AddDynamic(this, &AAWGProjectile::OnOverlap);

	// Essai comparatif demande : 0 = peau additive, 1 = materiau translucide
	// eclaire d'origine (dont on fait varier le Translucency Lighting Mode).
	// Permet de comparer les options a l'ecran avant de figer le choix.
	static int32 GProjMat = 0;
	static FAutoConsoleVariableRef CVarProjMat(
		TEXT("awg.ProjectileMat"), GProjMat,
		TEXT("0 = additif (peau creature), 1 = translucide eclaire d'origine"));
	UMaterialInterface* const Choix = (GProjMat == 1)
		? UAWGFXComponent::LoadEnergyMaterial()
		: UAWGFXComponent::LoadCreatureMaterial();
	if (UMaterialInterface* Base = Choix)
	{
		MID = UMaterialInstanceDynamic::Create(Base, this);
		MID->SetVectorParameterValue(TEXT("Color"), FX.Color);
		MID->SetScalarParameterValue(TEXT("Opacity"), 1.f);
		// Mesure photo : 4 nits sous l'exposition verrouillee EV 15.8 = un
		// carre NOIR qui vole entre les combattants. Calibre comme le reste.
		MID->SetScalarParameterValue(TEXT("EmissiveNits"), 680.f);
		for (int32 i = 0; i < MeshComp->GetNumMaterials(); ++i)
		{
			MeshComp->SetMaterial(i, MID);
		}
	}
	Light->SetLightColor(FX.Color);

	// EXCLUSIVITE DES PACKS (demande de Chris) : le plan modele est masque,
	// le projectile EST un systeme du pack qui vole (vent : impulsion Wind
	// VFX ; eau : projectile MAGIC WATER).
	MeshComp->SetVisibility(false);
	// (MW_Water_Projectile innocente par re-isolation SANS SD_Shockwave le
	// 10/08 : le carre noir venait de l'onde SPELLDROP des coups simultanes.)
	// (W_Pulse innocente le 10/08 — le carre noir venait de W_Propulsion,
	// confondu par dump moteur pendant les esquives de l'IA.)
	// LAVE (BurnPanthera) : la vraie boule de magma du pack FIRE AND LAVA.
	if (UNiagaraSystem* Visuel = UAWGFXComponent::FXCoupe(4) ? nullptr
		: LoadObject<UNiagaraSystem>(nullptr,
		(FX.Element == EAWGElement::Lava)
			? TEXT("/Game/AWG/VFX/NS_AWG_FL_Projectile_Ball.NS_AWG_FL_Projectile_Ball")
			: ((FX.Element == EAWGElement::Wind)
			? TEXT("/Game/AWG/VFX/NS_AWG_W_Pulse.NS_AWG_W_Pulse")
			: TEXT("/Game/AWG/VFX/NS_AWG_MW_Water_Projectile.NS_AWG_MW_Water_Projectile"))))
	{
		// Attache a la RACINE (echelle 1), PAS au MeshComp : celui-ci est
		// re-echelonne (Target/Longest, jusqu'a x5-9) et PULSE chaque frame —
		// le Niagara attache heritait de cette echelle et ses sprites
		// devenaient des cartes geantes sombres entre les combattants
		// (LE carre noir des combos, confonde le 10/08).
		if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAttached(
			Visuel, Collision, NAME_None, FVector::ZeroVector,
			FRotator::ZeroRotator, EAttachLocation::SnapToTarget, true))
		{
			NC->SetCastShadow(false);
			NC->SetWorldScale3D(FVector(1.f));
		}
	}

	Movement->InitialSpeed = Speed;
	Movement->MaxSpeed = Speed;
	Movement->Velocity = GetActorForwardVector() * Speed;
	SetLifeSpan(LifeSeconds);

	// Meshy props are authored at arbitrary sizes; normalise to a readable
	// on-screen scale instead of trusting the source file.
	if (MeshComp->GetStaticMesh())
	{
		const FBoxSphereBounds B = MeshComp->GetStaticMesh()->GetBounds();
		const float Longest = FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z) * 2.f;
		if (Longest > 1.f)
		{
			const float Target = bIsApparitionCharge ? 380.f
				: ((FX.Element == EAWGElement::Wind) ? 220.f : 180.f);
			BaseScale = FVector(Target / Longest);
			MeshComp->SetWorldScale3D(BaseScale);
		}
	}
}

void AAWGProjectile::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Age += DeltaTime;

	// Curve toward the opponent so a thrown power stays aimed at whatever
	// distance and angle the duel is at when it was released.
	if (HomingTarget && !bConsumed && Movement)
	{
		const FVector ToTarget =
			(HomingTarget->GetActorLocation() + FVector(0.f, 0.f, 40.f) - GetActorLocation());
		if (!ToTarget.IsNearlyZero())
		{
			const FVector Desired = ToTarget.GetSafeNormal();
			const FVector Current = Movement->Velocity.GetSafeNormal();
			// Rotate the velocity a limited amount per second: it arcs, it does
			// not snap, so a well-timed sidestep can still make it miss.
			const float MaxRad = FMath::DegreesToRadians(HomingTurnRate) * DeltaTime;
			const FVector NewDir = FMath::VInterpNormalRotationTo(Current, Desired, DeltaTime, HomingTurnRate);
			Movement->Velocity = NewDir * Movement->Velocity.Size();
			SetActorRotation(NewDir.Rotation());
			(void)MaxRad;
		}
	}

	if (MeshComp)
	{
		// Water drills around its travel axis; the wind sickle pinwheels flat.
		if (FX.Element == EAWGElement::Wind)
		{
			MeshComp->AddLocalRotation(FRotator(0.f, SpinRate * DeltaTime, 0.f));
		}
		else
		{
			MeshComp->AddLocalRotation(FRotator(0.f, 0.f, SpinRate * DeltaTime));
		}

		if (FX.Element == EAWGElement::Water)
		{
			// Water breathes: swells across its section while flying.
			const float S = 1.f + 0.12f * FMath::Sin(Age * 14.f);
			MeshComp->SetWorldScale3D(BaseScale * FVector(1.f, S, S));
		}
		else if (bIsApparitionCharge)
		{
			// The beast lunges: it surges forward in bursts rather than gliding.
			const float Lunge = 1.f + 0.14f * FMath::Sin(Age * 9.f);
			MeshComp->SetWorldScale3D(BaseScale * FVector(Lunge, 1.f, 1.f));
		}
		else if (FX.Element == EAWGElement::Wind)
		{
			// The sickle keeps its crisp shape — a blade never smears.
			MeshComp->SetWorldScale3D(BaseScale);
		}
	}
	if (Light)
	{
		Light->SetIntensity(9000.f * (0.85f + 0.15f * FMath::Sin(Age * 22.f)));
	}
}

void AAWGProjectile::ClashWith(AAWGProjectile* Other)
{
	if (bConsumed || !Other || Other->bConsumed)
	{
		return;
	}
	bConsumed = true;
	Other->bConsumed = true;

	const FVector Mid = (GetActorLocation() + Other->GetActorLocation()) * 0.5f;

	// Both fighters' FX components render the steam so it is visible to either
	// side of the arena even if one projectile is culled.
	if (OwnerFighter)
	{
		if (UAWGFXComponent* C = OwnerFighter->FindComponentByClass<UAWGFXComponent>())
		{
			C->SpawnSteamBurst(Mid, 1.4f);
		}
	}
	if (Other->OwnerFighter)
	{
		if (UAWGFXComponent* C = Other->OwnerFighter->FindComponentByClass<UAWGFXComponent>())
		{
			C->SpawnSteamBurst(Mid, 1.4f);
		}
	}
	UE_LOG(LogAWG, Log, TEXT("Elemental clash: %d vs %d -> steam"),
		(int32)FX.Element, (int32)Other->FX.Element);

	Other->Destroy();
	Destroy();
}

void AAWGProjectile::Detonate(bool bHit)
{
	if (bConsumed)
	{
		return;
	}
	bConsumed = true;
	if (OwnerFighter)
	{
		if (UAWGFXComponent* C = OwnerFighter->FindComponentByClass<UAWGFXComponent>())
		{
			C->OnHitLanded(GetActorLocation());
		}
	}
	Destroy();
}

void AAWGProjectile::OnOverlap(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*,
	int32, bool, const FHitResult&)
{
	if (bConsumed || !OtherActor || OtherActor == this || OtherActor == OwnerFighter)
	{
		return;
	}

	// Element vs element: water and wind cancel into steam.
	if (AAWGProjectile* OtherProj = Cast<AAWGProjectile>(OtherActor))
	{
		if (OtherProj->OwnerFighter != OwnerFighter &&
			OtherProj->GetElement() != FX.Element &&
			OtherProj->GetElement() != EAWGElement::None &&
			FX.Element != EAWGElement::None)
		{
			ClashWith(OtherProj);
		}
		return;
	}

	if (AAWGFighterCharacter* Victim = Cast<AAWGFighterCharacter>(OtherActor))
	{
		Victim->ReceiveHit(OwnerFighter, Attack);
		Detonate(true);
	}
}
