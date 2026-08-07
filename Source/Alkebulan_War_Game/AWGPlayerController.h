#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "AWGPlayerController.generated.h"

class UInputAction;
class UInputMappingContext;
struct FInputActionValue;

/**
 * Player controller. Builds its Enhanced Input actions and mappings entirely in
 * code so the game needs no input assets.
 *
 * ZQSD/WASD move, Space jump, J/LMB attack, K/RMB power 1, L power 2,
 * Shift dash, S(hold)/Ctrl block. Gamepad equivalents included.
 */
UCLASS()
class ALKEBULAN_WAR_GAME_API AAWGPlayerController : public APlayerController
{
	GENERATED_BODY()

protected:
	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;
	virtual void PlayerTick(float DeltaTime) override;

	/** Cursor + input mode follow the match phase: pointer on the roster
	 *  screen, locked to the game once the fight starts. */
	void SyncInputModeToPhase();
	bool bCursorShown = false;

	UPROPERTY() TObjectPtr<UInputMappingContext> Mapping;
	UPROPERTY() TObjectPtr<UInputAction> MoveAction;
	UPROPERTY() TObjectPtr<UInputAction> JumpAction;
	UPROPERTY() TObjectPtr<UInputAction> AttackAction;
	UPROPERTY() TObjectPtr<UInputAction> Power1Action;
	UPROPERTY() TObjectPtr<UInputAction> Power2Action;
	UPROPERTY() TObjectPtr<UInputAction> DashAction;
	UPROPERTY() TObjectPtr<UInputAction> DodgeAction;
	/** Dernier axe de deplacement recu (direction de l'esquive). */
	FVector2D CachedMoveAxis = FVector2D::ZeroVector;
	UPROPERTY() TObjectPtr<UInputAction> BlockAction;
	UPROPERTY() TObjectPtr<UInputAction> PowerComboAction;   // [L]
	UPROPERTY() TObjectPtr<UInputAction> FatalComboAction;   // [Y]
	UPROPERTY() TObjectPtr<UInputAction> AuraAction;         // [Z]

	void BuildInputAssets();

	void OnMove(const FInputActionValue& Value);
	void OnJump(const FInputActionValue& Value);
	void OnAttack(const FInputActionValue& Value);
	void OnPower1(const FInputActionValue& Value);
	void OnPower2(const FInputActionValue& Value);
	void OnDash(const FInputActionValue& Value);
	void OnDodge(const FInputActionValue& Value);
	void OnPowerCombo(const FInputActionValue& Value);
	void OnFatalCombo(const FInputActionValue& Value);
	void OnAura(const FInputActionValue& Value);
	void OnBlockStart(const FInputActionValue& Value);
	void OnBlockEnd(const FInputActionValue& Value);

	class AAWGFighterCharacter* GetFighter() const;

	/** Non-null only while the roster screen is up. */
	class AAWGFightingGameMode* GetSelectingGameMode() const;

	/** Stops a held stick from scrolling the roster every frame. */
	bool bSelectAxisLatched = false;
};
