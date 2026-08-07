#include "AWGPlayerController.h"
#include "AWGFighterCharacter.h"
#include "AWGFightingGameMode.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"

AAWGFighterCharacter* AAWGPlayerController::GetFighter() const
{
	return Cast<AAWGFighterCharacter>(GetPawn());
}

void AAWGPlayerController::BuildInputAssets()
{
	Mapping = NewObject<UInputMappingContext>(this, TEXT("IMC_Fight"));

	auto MakeAction = [this](const TCHAR* Name, EInputActionValueType Type) -> UInputAction*
	{
		UInputAction* A = NewObject<UInputAction>(this, Name);
		A->ValueType = Type;
		return A;
	};

	MoveAction   = MakeAction(TEXT("IA_FightMove"), EInputActionValueType::Axis2D);
	JumpAction   = MakeAction(TEXT("IA_FightJump"), EInputActionValueType::Boolean);
	AttackAction = MakeAction(TEXT("IA_FightAttack"), EInputActionValueType::Boolean);
	Power1Action = MakeAction(TEXT("IA_FightPower1"), EInputActionValueType::Boolean);
	Power2Action = MakeAction(TEXT("IA_FightPower2"), EInputActionValueType::Boolean);
	DashAction   = MakeAction(TEXT("IA_FightDash"), EInputActionValueType::Boolean);
	DodgeAction  = MakeAction(TEXT("IA_FightDodge"), EInputActionValueType::Boolean);
	BlockAction  = MakeAction(TEXT("IA_FightBlock"), EInputActionValueType::Boolean);
	PowerComboAction = MakeAction(TEXT("IA_FightPowerCombo"), EInputActionValueType::Boolean);
	FatalComboAction = MakeAction(TEXT("IA_FightFatalCombo"), EInputActionValueType::Boolean);
	AuraAction       = MakeAction(TEXT("IA_FightAura"), EInputActionValueType::Boolean);

	// --- Movement: WASD + left stick ---
	// W / Up = +Y (forward). Swizzle puts the boolean key onto the right axis.
	auto MapMoveKey = [this](FKey Key, bool bSwizzle, bool bNegate)
	{
		FEnhancedActionKeyMapping& M = Mapping->MapKey(MoveAction, Key);
		if (bSwizzle)
		{
			M.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(this)); // X -> Y
		}
		if (bNegate)
		{
			M.Modifiers.Add(NewObject<UInputModifierNegate>(this));
		}
	};
	MapMoveKey(EKeys::W, true, false);
	MapMoveKey(EKeys::S, true, true);
	MapMoveKey(EKeys::D, false, false);
	MapMoveKey(EKeys::A, false, true);
	// No AZERTY aliases here: Z is the aura key and Q would sit next to it.
	// WASD plus the arrow keys cover both layouts without clashing.
	// Arrow keys — the roster screen tells the player these work, so they must.
	MapMoveKey(EKeys::Up, true, false);
	MapMoveKey(EKeys::Down, true, true);
	MapMoveKey(EKeys::Right, false, false);
	MapMoveKey(EKeys::Left, false, true);
	Mapping->MapKey(MoveAction, EKeys::Gamepad_Left2D);

	Mapping->MapKey(JumpAction, EKeys::SpaceBar);
	Mapping->MapKey(JumpAction, EKeys::Enter);
	Mapping->MapKey(JumpAction, EKeys::Gamepad_FaceButton_Bottom);

	Mapping->MapKey(AttackAction, EKeys::LeftMouseButton);
	Mapping->MapKey(AttackAction, EKeys::J);
	Mapping->MapKey(AttackAction, EKeys::Gamepad_FaceButton_Left);

	// G declenche la creature signature (Leviathan pour Meyo, souffle de vent
	// pour la Panthere). Le clic gauche reste l'attaque de base.
	Mapping->MapKey(Power1Action, EKeys::G);
	Mapping->MapKey(Power1Action, EKeys::RightMouseButton);
	Mapping->MapKey(Power1Action, EKeys::K);
	Mapping->MapKey(Power1Action, EKeys::I);   // creature signature demandee sur I
	Mapping->MapKey(Power1Action, EKeys::Gamepad_FaceButton_Top);

	Mapping->MapKey(Power2Action, EKeys::MiddleMouseButton);
	Mapping->MapKey(Power2Action, EKeys::Gamepad_FaceButton_Right);

	// Universal slots: same key for every fighter, own choreography each.
	Mapping->MapKey(PowerComboAction, EKeys::L);              // chakra combo
	Mapping->MapKey(PowerComboAction, EKeys::Gamepad_RightTriggerAxis);
	Mapping->MapKey(FatalComboAction, EKeys::Y);              // fatal physical combo
	Mapping->MapKey(FatalComboAction, EKeys::Gamepad_LeftTriggerAxis);
	Mapping->MapKey(AuraAction, EKeys::Z);                    // healing aura
	Mapping->MapKey(AuraAction, EKeys::Gamepad_DPad_Up);

	Mapping->MapKey(DodgeAction, EKeys::C);                   // esquive laterale
	Mapping->MapKey(DodgeAction, EKeys::Gamepad_FaceButton_Right);
	Mapping->MapKey(DashAction, EKeys::LeftShift);
	Mapping->MapKey(DashAction, EKeys::Gamepad_RightShoulder);

	Mapping->MapKey(BlockAction, EKeys::LeftControl);
	Mapping->MapKey(BlockAction, EKeys::Gamepad_LeftShoulder);
}

void AAWGPlayerController::BeginPlay()
{
	Super::BeginPlay();
	BuildInputAssets();

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
		ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		Subsystem->ClearAllMappings();
		Subsystem->AddMappingContext(Mapping, 0);
	}
	SyncInputModeToPhase();
}

void AAWGPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	SyncInputModeToPhase();
}

void AAWGPlayerController::SyncInputModeToPhase()
{
	const bool bSelecting = (GetSelectingGameMode() != nullptr);
	if (bSelecting == bCursorShown)
	{
		return; // already in the right mode
	}
	bCursorShown = bSelecting;

	if (bSelecting)
	{
		// The roster is a menu: give the player a pointer and let clicks through.
		bShowMouseCursor = true;
		FInputModeGameAndUI Mode;
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		Mode.SetHideCursorDuringCapture(false);
		SetInputMode(Mode);
	}
	else
	{
		bShowMouseCursor = false;
		SetInputMode(FInputModeGameOnly());
	}
}

void AAWGPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	// BuildInputAssets may not have run yet (SetupInputComponent precedes BeginPlay).
	if (!Mapping)
	{
		BuildInputAssets();
	}

	if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(InputComponent))
	{
		EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AAWGPlayerController::OnMove);
		EIC->BindAction(JumpAction, ETriggerEvent::Started, this, &AAWGPlayerController::OnJump);
		EIC->BindAction(AttackAction, ETriggerEvent::Started, this, &AAWGPlayerController::OnAttack);
		EIC->BindAction(Power1Action, ETriggerEvent::Started, this, &AAWGPlayerController::OnPower1);
		EIC->BindAction(Power2Action, ETriggerEvent::Started, this, &AAWGPlayerController::OnPower2);
		EIC->BindAction(DashAction, ETriggerEvent::Started, this, &AAWGPlayerController::OnDash);
		EIC->BindAction(DodgeAction, ETriggerEvent::Started, this, &AAWGPlayerController::OnDodge);
		EIC->BindAction(PowerComboAction, ETriggerEvent::Started, this, &AAWGPlayerController::OnPowerCombo);
		EIC->BindAction(FatalComboAction, ETriggerEvent::Started, this, &AAWGPlayerController::OnFatalCombo);
		EIC->BindAction(AuraAction, ETriggerEvent::Started, this, &AAWGPlayerController::OnAura);
		EIC->BindAction(BlockAction, ETriggerEvent::Started, this, &AAWGPlayerController::OnBlockStart);
		EIC->BindAction(BlockAction, ETriggerEvent::Completed, this, &AAWGPlayerController::OnBlockEnd);
	}
}

AAWGFightingGameMode* AAWGPlayerController::GetSelectingGameMode() const
{
	AAWGFightingGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<AAWGFightingGameMode>() : nullptr;
	return (GM && GM->IsSelecting()) ? GM : nullptr;
}

void AAWGPlayerController::OnMove(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	CachedMoveAxis = Axis;   // l'esquive lit la direction tenue

	// On the roster screen the stick browses fighters instead of walking.
	if (AAWGFightingGameMode* GM = GetSelectingGameMode())
	{
		if (FMath::Abs(Axis.X) > 0.6f)
		{
			if (!bSelectAxisLatched)
			{
				GM->MoveSelection(Axis.X > 0.f ? 1 : -1);
				bSelectAxisLatched = true;
			}
		}
		else
		{
			bSelectAxisLatched = false;
		}
		return;
	}

	if (AAWGFighterCharacter* F = GetFighter())
	{
		F->DoMove(Axis);
	}
}

void AAWGPlayerController::OnJump(const FInputActionValue&)
{
	if (AAWGFightingGameMode* GM = GetSelectingGameMode())
	{
		GM->ConfirmSelection();
		return;
	}
	if (AAWGFighterCharacter* F = GetFighter()) { F->DoJump(); }
}

void AAWGPlayerController::OnAttack(const FInputActionValue&)
{
	if (AAWGFightingGameMode* GM = GetSelectingGameMode())
	{
		GM->ConfirmSelection();
		return;
	}
	if (AAWGFighterCharacter* F = GetFighter()) { F->DoAttack(); }
}

void AAWGPlayerController::OnPower1(const FInputActionValue&)
{
	if (AAWGFighterCharacter* F = GetFighter()) { F->DoPower1(); }
}

void AAWGPlayerController::OnPower2(const FInputActionValue&)
{
	if (AAWGFighterCharacter* F = GetFighter()) { F->DoPower2(); }
}

void AAWGPlayerController::OnDodge(const FInputActionValue&)
{
	if (AAWGFighterCharacter* F = GetFighter())
	{
		F->DoDodge(CachedMoveAxis);
	}
}

void AAWGPlayerController::OnDash(const FInputActionValue&)
{
	if (AAWGFighterCharacter* F = GetFighter()) { F->DoDashPressed(); }
}

void AAWGPlayerController::OnPowerCombo(const FInputActionValue&)
{
	if (AAWGFighterCharacter* F = GetFighter()) { F->DoPowerCombo(); }
}

void AAWGPlayerController::OnFatalCombo(const FInputActionValue&)
{
	if (AAWGFighterCharacter* F = GetFighter()) { F->DoFatalCombo(); }
}

void AAWGPlayerController::OnAura(const FInputActionValue&)
{
	if (AAWGFighterCharacter* F = GetFighter()) { F->DoAuraToggle(); }
}

void AAWGPlayerController::OnBlockStart(const FInputActionValue&)
{
	if (AAWGFighterCharacter* F = GetFighter()) { F->DoBlockPressed(); }
}

void AAWGPlayerController::OnBlockEnd(const FInputActionValue&)
{
	if (AAWGFighterCharacter* F = GetFighter()) { F->DoBlockReleased(); }
}
