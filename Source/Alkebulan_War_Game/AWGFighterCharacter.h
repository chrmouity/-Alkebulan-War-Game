#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AWGFighterDef.h"
#include "AWGFighterCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;
class UAnimSequenceBase;

UENUM(BlueprintType)
enum class EAWGFighterState : uint8
{
	Neutral,      // idle / run / air
	Attacking,
	HitStun,
	Blocking,
	Dashing,
	/** African chakra aura up: healing slowly, rooted and exposed. */
	Channeling,
	Dead
};

/** Which chain the fighter is currently working through. */
UENUM(BlueprintType)
enum class EAWGChain : uint8
{
	None,
	/** [G] plain physical combo */
	Basic,
	/** [L] chakra-laced combo */
	Power,
	/** [Y] fatal physical finisher */
	Fatal
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAWGOnFighterKO, class AAWGFighterCharacter*, Victim, class AAWGFighterCharacter*, Killer);

/**
 * Arena fighter pawn (player and AI). All animation is driven in code via
 * single-node playback, all attack timing via normalized time windows.
 */
UCLASS()
class ALKEBULAN_WAR_GAME_API AAWGFighterCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AAWGFighterCharacter();

	virtual void Tick(float DeltaTime) override;
	virtual void BeginPlay() override;

	/** Apply a fighter definition (mesh, anims, stats). Called by the game mode after spawn. */
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void InitFighter(UAWGFighterDef* InDef);

	// --- Actions (called by player controller or AI) ---
	void DoMove(const FVector2D& Axis);
	void DoJump();
	void DoAttack();          // [G] physical combo
	void DoPowerCombo();      // [L] chakra-laced combo
	void DoFatalCombo();      // [Y] physical finisher, no chakra
	void DoAuraToggle();      // [Z] African chakra aura, heals slowly
	void DoPower1();
	void DoPower2();
	void DoDashPressed();
	void DoBlockPressed();
	void DoBlockReleased();

	// --- Combat ---
	void ReceiveHit(AAWGFighterCharacter* Attacker, const FAWGAttack& Attack);

	UFUNCTION(BlueprintPure, Category = "AWG")
	float GetHealthPct() const { return Def ? Health / Def->MaxHealth : 0.f; }

	UFUNCTION(BlueprintPure, Category = "AWG")
	float GetChakraPct() const { return Def ? Chakra / Def->MaxChakra : 0.f; }

	UFUNCTION(BlueprintPure, Category = "AWG")
	bool IsDead() const { return State == EAWGFighterState::Dead; }

	EAWGFighterState GetFighterState() const { return State; }

	/** Reset for a new round. */
	void ResetForRound(const FTransform& SpawnTransform);

	/** True while this fighter's current strike is live and could connect. */
	bool IsStrikeLive() const;

	/** Both fighters struck at once: bounce apart instead of trading damage. */
	void OnClash(AAWGFighterCharacter* Other, const FVector& ClashPoint);

	/** While false, all actions are ignored (round intro, KO, match end). */
	void SetActionsEnabled(bool bEnabled) { bActionsEnabled = bEnabled; }

	UPROPERTY(BlueprintAssignable, Category = "AWG")
	FAWGOnFighterKO OnKO;

	/** The fighter this one faces (lock-on target). Set by the game mode. */
	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	TObjectPtr<AAWGFighterCharacter> Opponent;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	TObjectPtr<UAWGFighterDef> Def;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	float Health = 100.f;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	float Chakra = 100.f;

	/** Hits landed in the current combo (for HUD). */
	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	int32 ComboHits = 0;

	USpringArmComponent* GetSpringArm() const { return SpringArm; }
	UCameraComponent* GetCamera() const { return Camera; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "AWG")
	TObjectPtr<class UAWGFXComponent> FX;

protected:
	UPROPERTY(VisibleAnywhere, Category = "AWG")
	TObjectPtr<USpringArmComponent> SpringArm;

	UPROPERTY(VisibleAnywhere, Category = "AWG")
	TObjectPtr<UCameraComponent> Camera;

	EAWGFighterState State = EAWGFighterState::Neutral;
	bool bActionsEnabled = false;

	// Current attack playback. Held BY VALUE: landing a hit can KO the
	// opponent, which ends the round and resets this fighter mid-swing — a
	// pointer into Def->ComboChain would be cleared under our feet.
	FAWGAttack ActiveAttackData;
	bool bHasActiveAttack = false;
	/** Which universal chain is running, so the next press continues it. */
	EAWGChain ActiveChain = EAWGChain::None;
	int32 ComboIndex = -1;          // index within the active chain (-1 for single powers)
	float AttackTime = 0.f;         // seconds into the attack anim
	float AttackDuration = 0.1f;
	bool bHitApplied = false;
	bool bProjectileSpawned = false;
	bool bComboQueued = false;      // next combo press buffered during cancel window

	float StunRemaining = 0.f;
	/** Stops a single exchange from resolving as a clash more than once. */
	float ClashCooldown = 0.f;
	float DashRemaining = 0.f;
	FVector DashDirection = FVector::ZeroVector;

	// Single-node anim helper
	UPROPERTY()
	TObjectPtr<UAnimSequenceBase> CurrentAnim;
	void PlayAnim(UAnimSequenceBase* Anim, bool bLoop, float Rate = 1.f);

	void StartAttack(const FAWGAttack& Attack, int32 InComboIndex,
		EAWGChain InChain = EAWGChain::Basic);

	/** The chain currently driving the combo, or null for single moves. */
	const TArray<FAWGAttack>* GetActiveChainArray() const;

public:
	/** Shared entry point for the three combo keys (public: the -AutoDuel
	 * verification loop drives the player's power chain deterministically). */
	void StartChain(EAWGChain Chain);

private:
	void FinishAttack();
	void UpdateAttack(float DeltaTime);
	void UpdateLocomotionAnim();
	void UpdateDuelCamera(float DeltaTime);
	void FaceOpponent(float DeltaTime);
	void Die(AAWGFighterCharacter* Killer);
};
