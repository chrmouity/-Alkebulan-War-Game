#include "AWGUltimateBeast.h"
#include "AWGCameraShake.h"
#include "AWGFighterCharacter.h"
#include "AWGFXComponent.h"
#include "Alkebulan_War_Game.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SplineComponent.h"
#include "EngineUtils.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	// Phase lengths in seconds — each beat of the cinematic has its own tempo.
	static float PhaseLen(EAWGBeastPhase P)
	{
		switch (P)
		{
		case EAWGBeastPhase::Naissance:    return 0.45f;
		case EAWGBeastPhase::Formation:    return 0.55f;
		case EAWGBeastPhase::Acceleration: return 1.05f;
		case EAWGBeastPhase::Frappe:       return 0.45f;
		case EAWGBeastPhase::Impact:       return 0.28f;
		default:                           return 0.75f;
		}
	}

	static float EaseInOut(float T)
	{
		return T * T * (3.f - 2.f * T);
	}
}

AAWGUltimateBeast::AAWGUltimateBeast()
{
	PrimaryActorTick.bCanEverTick = true;

	Spline = CreateDefaultSubobject<USplineComponent>(TEXT("Spline"));
	RootComponent = Spline;

	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(true);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Body->SetBoundsScale(5.f);

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Body);
	Glow->SetIntensity(6000.f);
	Glow->SetAttenuationRadius(900.f);
	Glow->SetCastShadows(false);

	Cam = CreateDefaultSubobject<UCameraComponent>(TEXT("Cam"));
	Cam->SetupAttachment(RootComponent);
	Cam->bUsePawnControlRotation = false;

	InitialLifeSpan = 6.f;
}

void AAWGUltimateBeast::InitBeast(AAWGFighterCharacter* InCaster, AAWGFighterCharacter* InTarget,
	const FAWGAttack& InAttack, const FAWGElementFX& InFX)
{
	Caster = InCaster;
	Target = InTarget;
	Attack = InAttack;
	FX = InFX;
	bWater = (FX.Element == EAWGElement::Water);

	if (FX.ApparitionSkel)
	{
		Body->SetSkeletalMesh(FX.ApparitionSkel);
		if (FX.ApparitionAnim)
		{
			Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);
			Body->PlayAnimation(FX.ApparitionAnim, true);
		}
		const FBoxSphereBounds B = FX.ApparitionSkel->GetBounds();
		const float Longest = FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z) * 2.f;
		BaseScale = (Longest > 1.f) ? (bWater ? 420.f : 360.f) / Longest : 1.f;
	}

	if (UMaterialInterface* Base = UAWGFXComponent::LoadCreatureMaterial())
	{
		MID = UMaterialInstanceDynamic::Create(Base, this);
		// Element identity by physics, not colour: dense flowing water with a
		// dark core; a sand-grey storm whose flesh keeps tearing open.
		MID->SetVectorParameterValue(TEXT("Color"), bWater
			? FX.Color : FLinearColor(0.35f, 0.38f, 0.42f, 1.f));
		MID->SetScalarParameterValue(TEXT("Opacity"), bWater ? 0.92f : 0.85f);
		MID->SetScalarParameterValue(TEXT("FlowSpeed"), bWater ? 1.1f : 3.2f);
		MID->SetScalarParameterValue(TEXT("Foam"), bWater ? 1.f : 0.4f);
		MID->SetScalarParameterValue(TEXT("EmissiveNits"), bWater ? 60.f : 80.f);
		MID->SetScalarParameterValue(TEXT("TexAmount"), 0.30f);
		for (int32 i = 0; i < Body->GetNumMaterials(); ++i)
		{
			Body->SetMaterial(i, MID);
		}

		// spray / torn-air coat riding the same pose
		USkeletalMeshComponent* Shell = NewObject<USkeletalMeshComponent>(this);
		Shell->SetupAttachment(Body);
		Shell->RegisterComponent();
		Shell->SetSkeletalMesh(FX.ApparitionSkel);
		Shell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Shell->SetCastShadow(false);
		Shell->SetLeaderPoseComponent(Body);
		Shell->SetRelativeScale3D(FVector(1.07f));
		UMaterialInstanceDynamic* SM = UMaterialInstanceDynamic::Create(Base, this);
		SM->SetVectorParameterValue(TEXT("Color"), bWater
			? FLinearColor(0.65f, 0.85f, 1.f, 1.f) : FLinearColor(0.55f, 0.56f, 0.55f, 1.f));
		SM->SetScalarParameterValue(TEXT("Opacity"), 0.18f);
		SM->SetScalarParameterValue(TEXT("FlowSpeed"), bWater ? 3.3f : 6.f);
		SM->SetScalarParameterValue(TEXT("Foam"), 1.5f);
		SM->SetScalarParameterValue(TEXT("EmissiveNits"), 30.f);
		SM->SetScalarParameterValue(TEXT("TexAmount"), 0.f);
		SM->SetScalarParameterValue(TEXT("Dissolve"), 0.35f);
		for (int32 i = 0; i < Shell->GetNumMaterials(); ++i)
		{
			Shell->SetMaterial(i, SM);
		}
	}
	Glow->SetLightColor(FX.Color);

	BuildSpline();
	EnterPhase(EAWGBeastPhase::Naissance);

	UE_LOG(LogAWG, Warning, TEXT("ULTIME %s: %s lance sa creature (%s) sur %s"),
		bWater ? TEXT("EAU") : TEXT("TEMPETE"),
		Caster ? *Caster->GetName() : TEXT("?"),
		FX.ApparitionSkel ? *FX.ApparitionSkel->GetName() : TEXT("-"),
		Target ? *Target->GetName() : TEXT("?"));

	if (UAWGFXComponent* C = Caster ? Caster->FindComponentByClass<UAWGFXComponent>() : nullptr)
	{
		C->PlayFX(bWater ? TEXT("splash_eau") : TEXT("rugissement"), 1.f, bWater ? 0.65f : 1.f);
	}
}

void AAWGUltimateBeast::BeginPlay()
{
	Super::BeginPlay();
}

void AAWGUltimateBeast::BuildSpline()
{
	if (!Caster)
	{
		return;
	}
	const FVector A = Caster->GetActorLocation() + FVector(0.f, 0.f, 60.f);
	const FVector B = Target ? Target->GetActorLocation() + FVector(0.f, 0.f, 90.f)
		: A + Caster->GetActorForwardVector() * 900.f;
	const FVector Fwd = (B - A).GetSafeNormal2D();
	const FVector Side = FVector::CrossProduct(Fwd, FVector::UpVector);
	const float Span = FVector::Dist2D(A, B);

	Spline->ClearSplinePoints(false);
	if (bWater)
	{
		// The leviathan rises out of its caster and rides a high serpentine
		// arc — it swims through the air, it is not fired.
		Spline->AddSplinePoint(A, ESplineCoordinateSpace::World, false);
		Spline->AddSplinePoint(A + Fwd * Span * 0.20f - Side * 220.f + FVector(0.f, 0.f, 260.f),
			ESplineCoordinateSpace::World, false);
		Spline->AddSplinePoint(A + Fwd * Span * 0.5f + Side * 260.f + FVector(0.f, 0.f, 430.f),
			ESplineCoordinateSpace::World, false);
		Spline->AddSplinePoint(A + Fwd * Span * 0.8f - Side * 180.f + FVector(0.f, 0.f, 240.f),
			ESplineCoordinateSpace::World, false);
	}
	else
	{
		// The storm-panther swings wide and low, hugging the sand, then rears
		// for the pounce — a big cat's approach, not a missile's.
		Spline->AddSplinePoint(A, ESplineCoordinateSpace::World, false);
		Spline->AddSplinePoint(A + Fwd * Span * 0.25f + Side * 380.f + FVector(0.f, 0.f, 40.f),
			ESplineCoordinateSpace::World, false);
		Spline->AddSplinePoint(A + Fwd * Span * 0.60f + Side * 240.f + FVector(0.f, 0.f, 30.f),
			ESplineCoordinateSpace::World, false);
		Spline->AddSplinePoint(A + Fwd * Span * 0.85f + FVector(0.f, 0.f, 180.f),
			ESplineCoordinateSpace::World, false);
	}
	Spline->AddSplinePoint(B, ESplineCoordinateSpace::World, true);
}

void AAWGUltimateBeast::EnterPhase(EAWGBeastPhase NewPhase)
{
	Phase = NewPhase;
	PhaseT = 0.f;

	UAWGFXComponent* C = Caster ? Caster->FindComponentByClass<UAWGFXComponent>() : nullptr;
	switch (Phase)
	{
	case EAWGBeastPhase::Acceleration:
		if (C)
		{
			C->PlayFX(TEXT("whoosh_vent"), 0.9f, bWater ? 0.8f : 1.1f);
		}
		break;
	case EAWGBeastPhase::Frappe:
		// Slow-motion beat right before the hit lands.
		if (CasterIsPlayer())
		{
			UGameplayStatics::SetGlobalTimeDilation(this, 0.35f);
			bSlowmo = true;
		}
		if (C)
		{
			C->PlayFX(bWater ? TEXT("splash_eau") : TEXT("rugissement"), 1.f, bWater ? 0.8f : 1.2f);
		}
		break;
	case EAWGBeastPhase::Impact:
		if (bSlowmo)
		{
			UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
			bSlowmo = false;
		}
		DoImpact();
		break;
	default:
		break;
	}
}

bool AAWGUltimateBeast::CasterIsPlayer() const
{
	return Caster && Cast<APlayerController>(Caster->GetController()) != nullptr;
}

void AAWGUltimateBeast::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	PhaseT += DeltaTime;

	const float Len = PhaseLen(Phase);
	const float T = FMath::Clamp(PhaseT / Len, 0.f, 1.f);

	// --- travel along the spline, per-phase pacing ---
	switch (Phase)
	{
	case EAWGBeastPhase::Naissance:    PathAlpha = 0.04f * EaseInOut(T); break;
	case EAWGBeastPhase::Formation:    PathAlpha = 0.04f + 0.10f * EaseInOut(T); break;
	case EAWGBeastPhase::Acceleration: PathAlpha = 0.14f + 0.62f * (T * T); break;
	case EAWGBeastPhase::Frappe:       PathAlpha = 0.76f + 0.24f * T; break;
	default:                           PathAlpha = 1.f; break;
	}

	const float SplineLen = Spline->GetSplineLength();
	const float DistOnSpline = SplineLen * PathAlpha;
	FVector Pos = Spline->GetLocationAtDistanceAlongSpline(DistOnSpline, ESplineCoordinateSpace::World);
	FVector Tangent = Spline->GetTangentAtDistanceAlongSpline(DistOnSpline, ESplineCoordinateSpace::World).GetSafeNormal();

	// during the hunt, keep re-aiming the tail of the spline at a moving target
	if (Target && Phase == EAWGBeastPhase::Acceleration)
	{
		Spline->SetLocationAtSplinePoint(Spline->GetNumberOfSplinePoints() - 1,
			Target->GetActorLocation() + FVector(0.f, 0.f, 90.f), ESplineCoordinateSpace::World, true);
	}

	// weave and bank while cruising; settle when striking
	const float Weave = (Phase == EAWGBeastPhase::Acceleration)
		? FMath::Sin(GetGameTimeSinceCreation() * (bWater ? 7.f : 10.f)) : 0.f;
	const FVector SideV = FVector::CrossProduct(Tangent, FVector::UpVector);
	Pos += SideV * Weave * (bWater ? 55.f : 35.f);

	FRotator Look = Tangent.Rotation();
	Look.Roll = Weave * (bWater ? 26.f : 14.f);

	// --- grow into existence, dissolve out of it ---
	float ScaleMul = 1.f;
	float Opacity = bWater ? 0.9f : 0.55f;
	if (Phase == EAWGBeastPhase::Naissance)
	{
		ScaleMul = 0.15f + 0.45f * T;
		Opacity *= 0.4f + 0.6f * T;
	}
	else if (Phase == EAWGBeastPhase::Formation)
	{
		ScaleMul = 0.60f + 0.40f * EaseInOut(T);
	}
	else if (Phase == EAWGBeastPhase::Dissipation)
	{
		ScaleMul = 1.f - 0.5f * T;
		Opacity *= (1.f - T);
	}

	Body->SetWorldLocation(Pos);
	Body->SetWorldRotation(Look);
	Body->SetWorldScale3D(FVector(BaseScale * ScaleMul));
	if (MID)
	{
		MID->SetScalarParameterValue(TEXT("Opacity"), Opacity);
		if (!bWater)
		{
			// surface shiver only: the feline silhouette must never cloud over
			MID->SetScalarParameterValue(TEXT("Dissolve"),
				0.04f + 0.08f * (0.5f + 0.5f * FMath::Sin(GetGameTimeSinceCreation() * 2.3f)));
		}
	}
	if (Glow)
	{
		Glow->SetIntensity(6000.f * ScaleMul);
	}

	EmitTrail(DeltaTime);
	SwayVegetation(DeltaTime);
	UpdateCamera(DeltaTime);

	// phase clock
	if (PhaseT >= Len && Phase != EAWGBeastPhase::Dissipation)
	{
		EnterPhase((EAWGBeastPhase)((uint8)Phase + 1));
	}
	else if (Phase == EAWGBeastPhase::Dissipation && PhaseT >= Len)
	{
		Destroy();
	}
}

void AAWGUltimateBeast::UpdateCamera(float DeltaTime)
{
	if (!CasterIsPlayer())
	{
		return;
	}
	APlayerController* PC = Cast<APlayerController>(Caster->GetController());
	if (!PC)
	{
		return;
	}

	const FVector BodyPos = Body->GetComponentLocation();
	FVector CamPos;
	FVector LookAt;

	switch (Phase)
	{
	case EAWGBeastPhase::Naissance:
	{
		// low close-up on the caster as the power is born out of them
		const FVector F = Caster->GetActorForwardVector();
		const FVector S = FVector::CrossProduct(F, FVector::UpVector);
		CamPos = Caster->GetActorLocation() + F * 260.f + S * 160.f + FVector(0.f, 0.f, 60.f);
		LookAt = Caster->GetActorLocation() + FVector(0.f, 0.f, 110.f);
		break;
	}
	case EAWGBeastPhase::Formation:
	{
		// pull out to frame caster and creature together
		const FVector F = Caster->GetActorForwardVector();
		const FVector S = FVector::CrossProduct(F, FVector::UpVector);
		CamPos = Caster->GetActorLocation() - F * 240.f + S * 420.f + FVector(0.f, 0.f, 240.f);
		LookAt = (Caster->GetActorLocation() + BodyPos) * 0.5f + FVector(0.f, 0.f, 80.f);
		break;
	}
	case EAWGBeastPhase::Acceleration:
	{
		// chase cam riding just behind and above the beast
		const FVector Tang = Body->GetForwardVector();
		CamPos = BodyPos - Tang * 420.f + FVector(0.f, 0.f, 170.f);
		LookAt = Target ? Target->GetActorLocation() + FVector(0.f, 0.f, 80.f)
			: BodyPos + Tang * 600.f;
		break;
	}
	default:
	{
		// side shot on the victim for the strike, the impact and the falloff
		const FVector Base = Target ? Target->GetActorLocation() : BodyPos;
		const FVector Away = (BodyPos - Base).GetSafeNormal2D();
		const FVector S = FVector::CrossProduct(Away, FVector::UpVector);
		CamPos = Base + S * 480.f + Away * 160.f + FVector(0.f, 0.f, 170.f);
		LookAt = (Base + BodyPos) * 0.5f + FVector(0.f, 0.f, 70.f);
		break;
	}
	}

	Cam->SetWorldLocation(FMath::VInterpTo(Cam->GetComponentLocation(), CamPos, DeltaTime, 7.f));
	Cam->SetWorldRotation(FMath::RInterpTo(Cam->GetComponentRotation(),
		(LookAt - Cam->GetComponentLocation()).Rotation(), DeltaTime, 8.f));

	if (!bViewTaken)
	{
		bViewTaken = true;
		Cam->SetWorldLocation(CamPos);
		Cam->SetWorldRotation((LookAt - CamPos).Rotation());
		PC->SetViewTargetWithBlend(this, 0.25f);
	}
	if (Phase == EAWGBeastPhase::Dissipation && PhaseT > 0.25f && bViewTaken)
	{
		// hand the camera back to gameplay
		PC->SetViewTargetWithBlend(Caster, 0.45f);
		bViewTaken = false;
	}
}

void AAWGUltimateBeast::DoImpact()
{
	if (bImpactDone)
	{
		return;
	}
	bImpactDone = true;

	UAWGFXComponent* C = Caster ? Caster->FindComponentByClass<UAWGFXComponent>() : nullptr;
	const FVector At = Body->GetComponentLocation();

	if (Target && !Target->IsDead()
		&& FVector::Dist(At, Target->GetActorLocation()) < 420.f)
	{
		Target->ReceiveHit(Caster, Attack);
	}
	if (C)
	{
		C->OnHitLanded(At);
		C->SpawnClashBurst(At, FLinearColor::White);
		C->PlayFX(TEXT("impact_coup"), 1.f, 0.8f);
	}
	if (CasterIsPlayer())
	{
		if (APlayerController* PC = Cast<APlayerController>(Caster->GetController()))
		{
			PC->PlayerCameraManager->StartCameraShake(UAWGHitCameraShake::StaticClass(), 3.0f);
		}
	}
}

void AAWGUltimateBeast::EmitTrail(float DeltaTime)
{
	UAWGFXComponent* C = Caster ? Caster->FindComponentByClass<UAWGFXComponent>() : nullptr;
	if (!C)
	{
		return;
	}
	TrailAccum += DeltaTime;
	if (TrailAccum < 0.05f)
	{
		return;
	}
	TrailAccum = 0.f;

	const int32 NumB = Body->GetNumBones();
	if (NumB < 2)
	{
		return;
	}
	const FVector BodyP = Body->GetBoneLocation(Body->GetBoneName(FMath::RandRange(1, NumB - 1)));

	if (bWater)
	{
		// spray, droplets and a low mist sheet under the flying serpent
		C->SpawnMote(BodyP, FVector(0.06f), FVector(0.015f), 0.8f, FX.Color * 1.1f,
			FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), -0.6f) * 160.f, 950.f);
		if (FMath::FRand() < 0.5f)
		{
			C->SpawnMote(FVector(BodyP.X, BodyP.Y, Caster->GetActorLocation().Z - 70.f),
				FVector(0.5f, 0.5f, 0.08f), FVector(1.1f, 1.1f, 0.12f), 0.8f,
				FLinearColor(0.75f, 0.85f, 0.95f, 1.f) * 0.4f, FVector(0.f, 0.f, 25.f));
		}
	}
	else
	{
		// the storm sheds debris, dust and torn air
		C->SpawnMote(BodyP, FVector(0.38f, 0.03f, 0.03f), FVector(0.06f, 0.01f, 0.01f), 0.4f,
			FX.Color * 0.8f, FVector::ZeroVector, 0.f, 900.f);
		C->SpawnMote(BodyP + FVector(0, 0, -30.f), FVector(0.08f), FVector(0.20f), 0.6f,
			FLinearColor(0.5f, 0.44f, 0.32f, 1.f),
			FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), 0.4f) * 260.f, 250.f, 400.f);
	}
}

void AAWGUltimateBeast::SwayVegetation(float DeltaTime)
{
	VegScanAccum += DeltaTime;
	const FVector At = Body->GetComponentLocation();

	if (VegScanAccum >= 0.25f)
	{
		VegScanAccum = 0.f;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			AActor* A = *It;
			if (!A->GetActorLabel().StartsWith(TEXT("Beach_Palmier")))
			{
				continue;
			}
			if (FVector::Dist2D(A->GetActorLocation(), At) < 1600.f && !Sway.Contains(A))
			{
				Sway.Add(A, 1.4f);
				SwayBase.Add(A, A->GetActorRotation());
			}
		}
	}

	for (auto It = Sway.CreateIterator(); It; ++It)
	{
		AActor* A = It->Key.Get();
		if (!A)
		{
			It.RemoveCurrent();
			continue;
		}
		It->Value -= DeltaTime;
		const FRotator Base = SwayBase.FindRef(It->Key);
		if (It->Value <= 0.f)
		{
			A->SetActorRotation(Base);
			SwayBase.Remove(It->Key);
			It.RemoveCurrent();
			continue;
		}
		// palms whip in the creature's wake, then settle
		const float Amp = 6.5f * FMath::Min(1.f, It->Value);
		const float W = GetGameTimeSinceCreation() * 9.f;
		FRotator R = Base;
		R.Roll += Amp * FMath::Sin(W);
		R.Pitch += 0.5f * Amp * FMath::Sin(W * 1.3f);
		A->SetActorRotation(R);
	}
}

void AAWGUltimateBeast::EndPlay(const EEndPlayReason::Type Reason)
{
	// never leave the world in a bent state
	for (auto& P : SwayBase)
	{
		if (AActor* A = P.Key.Get())
		{
			A->SetActorRotation(P.Value);
		}
	}
	if (bSlowmo)
	{
		UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
	}
	if (bViewTaken && Caster)
	{
		if (APlayerController* PC = Cast<APlayerController>(Caster->GetController()))
		{
			PC->SetViewTargetWithBlend(Caster, 0.3f);
		}
	}
	Super::EndPlay(Reason);
}
