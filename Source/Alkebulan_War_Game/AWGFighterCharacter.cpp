#include "AWGFighterCharacter.h"
#include "Alkebulan_War_Game.h"
#include "AWGProjectile.h"
#include "AWGUltimateBeast.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Animation/AnimSequenceBase.h"
#include "Kismet/GameplayStatics.h"
#include "AWGCameraShake.h"
#include "AWGFXComponent.h"

AAWGFighterCharacter::AAWGFighterCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(42.f, 90.f);

	bUseControllerRotationYaw = false;
	GetCharacterMovement()->bOrientRotationToMovement = false; // we face the opponent
	GetCharacterMovement()->RotationRate = FRotator(0.f, 720.f, 0.f);
	GetCharacterMovement()->JumpZVelocity = 620.f;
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

	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	FX = CreateDefaultSubobject<UAWGFXComponent>(TEXT("FX"));
	FX->SetupAttachment(RootComponent);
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
		GetMesh()->SetBoundsScale(6.f);

		// STORM CEL-SHADING: the fighter's own base textures, shown crisp with
		// a two-tone anime shadow — readable under ANY lighting or exposure.
		if (UMaterialInterface* Cel = LoadObject<UMaterialInterface>(nullptr,
			TEXT("/Game/FX/Materials/M_AWG_CelPerso.M_AWG_CelPerso")))
		{
			for (int32 i = 0; i < GetMesh()->GetNumMaterials(); ++i)
			{
				UMaterialInterface* Slot = GetMesh()->GetMaterial(i);
				UTexture2D* Base = nullptr;
				if (Slot)
				{
					TArray<UTexture*> Used;
					Slot->GetUsedTextures(Used, EMaterialQualityLevel::Num, true,
						ERHIFeatureLevel::Num, true);
					int64 BestArea = 0;
					for (UTexture* T : Used)
					{
						UTexture2D* T2 = Cast<UTexture2D>(T);
						if (!T2 || !T2->SRGB)
						{
							continue;
						}
						const int64 Area =
							(int64)T2->GetSizeX() * (int64)T2->GetSizeY();
						if (Area > BestArea)
						{
							BestArea = Area;
							Base = T2;
						}
					}
				}
				UMaterialInstanceDynamic* MID =
					UMaterialInstanceDynamic::Create(Cel, this);
				if (Base)
				{
					MID->SetTextureParameterValue(TEXT("BaseTex"), Base);
				}
				GetMesh()->SetMaterial(i, MID);
			}
		}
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
		return; // already looping this one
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
		AddMovementInput(DashDirection, 1.f);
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
	if (Opponent)
	{
		const FVector A = GetActorLocation();
		const FVector B = Opponent->GetActorLocation();
		FVector Axis = B - A;
		Axis.Z = 0.f;
		const float Dist = FMath::Max(1.f, Axis.Size());
		const FVector Dir = Axis / Dist;
		const FVector Side = FVector::CrossProduct(FVector::UpVector, Dir);

		// Behind the player along the duel axis, pushed to the side: classic
		// fighting-game three-quarter framing.
		const float Back = FMath::Clamp(300.f + Dist * 0.35f, 300.f, 820.f);
		const float Lateral = FMath::Clamp(120.f + Dist * 0.22f, 120.f, 420.f);
		const float Height = FMath::Clamp(140.f + Dist * 0.10f, 140.f, 280.f);
		CamTarget = A - Dir * Back + Side * Lateral + FVector(0, 0, Height);

		// Aim between the fighters, slightly toward the enemy, chest height.
		LookAt = FMath::Lerp(A, B, 0.42f) + FVector(0, 0, 95.f);
	}
	else
	{
		CamTarget = GetActorLocation() - GetActorForwardVector() * 420.f
			+ FVector(0, 0, 180.f);
		LookAt = GetActorLocation() + FVector(0, 0, 90.f);
	}

	const FVector NewLoc = FMath::VInterpTo(Camera->GetComponentLocation(),
		CamTarget, DeltaTime, 5.f);
	const FRotator NewRot = FMath::RInterpTo(Camera->GetComponentRotation(),
		(LookAt - NewLoc).Rotation(), DeltaTime, 6.f);
	Camera->SetWorldLocationAndRotation(NewLoc, NewRot);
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
	const FRotator NewRot = FMath::RInterpTo(GetActorRotation(), Target, DeltaTime, 10.f);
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
	if (Speed > 80.f)
	{
		PlayAnim(Def->RunAnim ? Def->RunAnim.Get() : Def->IdleAnim.Get(), true);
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
	// Players move camera-relative; AI moves relative to its facing (toward opponent).
	FRotator Basis = GetActorRotation();
	if (Camera && Cast<APlayerController>(GetController()))
	{
		Basis = FRotator(0.f, Camera->GetComponentRotation().Yaw, 0.f);
	}
	const FVector Fwd = FRotationMatrix(Basis).GetUnitAxis(EAxis::X);
	const FVector Right = FRotationMatrix(Basis).GetUnitAxis(EAxis::Y);
	AddMovementInput(Fwd, Axis.Y);
	AddMovementInput(Right, Axis.X);
}

void AAWGFighterCharacter::DoJump()
{
	if (bActionsEnabled && State == EAWGFighterState::Neutral)
	{
		Jump();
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
	// Both fighters freeze for a few frames on contact: the blow WEIGHS.
	const float Seconds = Frames / 60.f;
	CustomTimeDilation = 0.05f;
	if (Opponent)
	{
		Opponent->CustomTimeDilation = 0.05f;
	}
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
	if (Chakra < Def->Power2.ChakraCost || !Def->Power2.Anim)
	{
		return;
	}
	Chakra -= Def->Power2.ChakraCost;
	StartAttack(Def->Power2, -1);
}

void AAWGFighterCharacter::DoDashPressed()
{
	if (!bActionsEnabled || State != EAWGFighterState::Neutral || !Def)
	{
		return;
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
	if (Def->RunAnim)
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

	// Snap toward the opponent when starting a melee string.
	if (Opponent && !Opponent->IsDead())
	{
		FVector ToEnemy = Opponent->GetActorLocation() - GetActorLocation();
		ToEnemy.Z = 0.f;
		if (ToEnemy.SizeSquared() > 1.f)
		{
			SetActorRotation(FRotator(0.f, ToEnemy.Rotation().Yaw, 0.f));
		}
	}
	PlayAnim(Attack.Anim, false, Attack.PlayRate);

	// Energy follows the commanded move. [G]/[Y] strikes trail the limbs;
	// every hit of the [L] chain (and single powers, and the counter) also
	// summons the element itself, so pressing the power key ALWAYS shows power.
	if (FX)
	{
		const bool bPower = (InChain == EAWGChain::Power) || (InComboIndex < 0);
		FX->OnAttackStarted(AttackDuration, bPower || Attack.Damage >= 10.f);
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
		if (ActiveAttackData.bLaunchesApparition && Def && Def->FX.ApparitionSkel)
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
			if (Dist <= ActiveAttackData.Range && Facing > 0.2f)
			{
				bHitApplied = true;
				const FVector Impact = (GetActorLocation() + Opponent->GetActorLocation()) * 0.5f
					+ FVector(0.f, 0.f, 30.f);
				if (FX)
				{
					FX->OnHitLanded(Impact);
				}
				// Landing this hit can KO the opponent, which ends the round and
				// resets both fighters. ActiveAttackData is a copy, so the rest of
				// this function stays valid either way.
				Opponent->ReceiveHit(this, ActiveAttackData);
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

	Health = FMath::Max(0.f, Health - Damage);

	if (Attacker)
	{
		Attacker->ComboHits++;
		// Knockback away from the attacker
		const FVector Dir = (GetActorLocation() - Attacker->GetActorLocation()).GetSafeNormal2D();
		// Vertical pop capped: juggles stay readable, never stratospheric.
		LaunchCharacter(Dir * Attack.Knockback.X
			+ FVector(0, 0, FMath::Min(Attack.Knockback.Y, 320.f)), true, true);

		// Camera shake on the attacker's view (player feel)
		if (APlayerController* PC = Cast<APlayerController>(Attacker->GetController()))
		{
			PC->PlayerCameraManager->StartCameraShake(UAWGHitCameraShake::StaticClass(), Attack.HitShake);
		}

		// Hit-stop: both fighters freeze a few frames on contact. This is what
		// makes a strike feel like it LANDED instead of passing through.
		const float Freeze = FMath::Clamp(0.05f + Attack.Damage * 0.003f, 0.05f, 0.14f);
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
		StunRemaining = Attack.HitStun;
		if (Def && Def->HitReactAnim)
		{
			// The only non-additive reaction clip available is a full death fall;
			// play it fast so only the initial recoil reads, as a stagger.
			CurrentAnim = nullptr;
			PlayAnim(Def->HitReactAnim, false, 2.4f);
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
	State = EAWGFighterState::Neutral;
	bHasActiveAttack = false;
	StunRemaining = 0.f;
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	SetActorTransform(SpawnTransform);
	GetCharacterMovement()->StopMovementImmediately();
	UE_LOG(LogAWG, Warning, TEXT("%s ResetForRound: demande (%s) -> reel (%s)"),
		*GetName(), *SpawnTransform.GetLocation().ToCompactString(),
		*GetActorLocation().ToCompactString());
	CurrentAnim = nullptr;
	UpdateLocomotionAnim();
}
