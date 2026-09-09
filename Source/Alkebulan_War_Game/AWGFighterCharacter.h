#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AWGFighterDef.h"
#include "AWGAttackData.h"
#include "AWGFighterCharacter.generated.h"

class UDataTable;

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

/**
 * LA NOYADE. Un combattant qui ne marche pas sur l'eau ne peut pas s'y
 * rendre : le terrain le lui interdit. Il n'existe donc qu'UNE facon pour
 * lui de s'y retrouver — y etre emmene par quelqu'un que l'eau porte.
 *
 * Ce n'est pas un coup de plus. C'est la conclusion de la regle : si Meyo
 * dispose d'un tiers d'arene interdit aux autres, elle doit pouvoir s'en
 * servir contre eux, sinon l'avantage n'est qu'une zone de fuite.
 *
 * Quatre temps, enchaines sans reprise de controle : elle saisit, elle
 * traine sur l'eau, elle immerge, elle rejette sur le sable.
 */
UENUM(BlueprintType)
enum class EAWGNoyade : uint8
{
	Aucune,
	/** Elle l'agrippe : les deux se figent, elle l'amene contre elle. */
	Saisie,
	/** Elle glisse sur le lagon en le tirant. */
	Traction,
	/** Elle le maintient sous la surface. */
	Immersion,
	/** Elle le renvoie sur la terre ferme. */
	Rejet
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

/** One buffered command: what the player asked for, and when. */
struct FAWGBufferedInput
{
	EAWGChain Chain = EAWGChain::None;
	float Time = 0.f;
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
	// Exposees a la reflexion pour pouvoir etre declenchees en test automatise
	// via le Remote Control, sans passer par le clavier.
	void DoMove(const FVector2D& Axis);
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void DoJump();
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void DoAttack();          // [G] physical combo
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void DoPowerCombo();      // [L] chakra-laced combo
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void DoFatalCombo();      // [Y] physical finisher, no chakra
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void DoAuraToggle();      // [Z] African chakra aura, heals slowly
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void DoPower1();
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void DoPower2();
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void DoDashPressed();
	/** Esquive laterale avec i-frames ; cancel de recuperation autorise. */
	void DoDodge(const FVector2D& Axis);
	/** Test uniquement : remplit le chakra pour verifier un pouvoir en jeu. */
	void RemplirChakraPourTest() { if (Def) { Chakra = Def->MaxChakra; } }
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

	/**
	 * L'element qu'il maitrise. Il decide de ce qu'il peut fouler : seul un
	 * maitre de l'eau marche sur le lagon. Lu par le terrain et par l'IA.
	 */
	EAWGElement MonElement() const;

	/**
	 * Tente la noyade. Rend vrai si elle s'engage. Refuse si l'eau n'est pas
	 * son element, si l'adversaire la maitrise aussi, s'il est trop loin, ou
	 * s'il n'y a pas de lagon atteignable — la geometrie decide, pas le hasard.
	 */
	bool DeclencherNoyade();

	/** Vrai pendant toute la sequence, pour l'agresseur comme pour la victime. */
	bool EstEnNoyade() const
	{
		return PhaseNoyade != EAWGNoyade::Aucune || bEstNoye;
	}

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

	/** Robe simulee Chaos Cloth (Meyo). */
	UPROPERTY() TObjectPtr<class UChaosClothComponent> RobeComp = nullptr;
	/** Appoint lumineux du personnage : textures lisibles sous tout angle. */
	UPROPERTY() TObjectPtr<class UPointLightComponent> FillLight = nullptr;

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

	/**
	 * Cadrage d'attaque : au depart d'un coup on ne PIVOTE PLUS d'un bloc
	 * vers l'adversaire — ca donnait un tour de tete de robot. On note la
	 * direction visee et FaceOpponent la rejoint en interpolant, plus vite
	 * que d'habitude pour qu'un coup lance de trois quarts reste lisible.
	 */
	float CibleYaw = 0.f;
	bool bCadrageAttaque = false;
	/**
	 * Emphase d'impact : 1 au moment du coup, retombe a 0. Elle resserre le
	 * champ de vision pendant le gel puis le rouvre. Le hitstop se SENT a la
	 * manette ; c'est elle qui le fait VOIR.
	 */
	float EmphaseImpact = 0.f;
	/** Champ de vision de repos. Pose une seule fois, au constructeur. */
	static constexpr float FovNormal = 78.f;
	/** Stops a single exchange from resolving as a clash more than once. */
	float ClashCooldown = 0.f;
	float DashRemaining = 0.f;
	/** Esquive : invincibilite courte. Dash aerien : un seul par saut. */
	float IFramesRemaining = 0.f;
	bool bAirDashUsed = false;
	/** Pas lateral Storm : arc autour de l'adversaire, sens gauche/droite. */
	bool bDodgeOrbit = false;
	float OrbitSign = 1.f;
	float OrbitEauAccum = 0.f;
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

	/** Queue a command for ~0.2 s: consumed at cancel windows and on recovery. */
	void BufferInput(EAWGChain Chain);

	// ---- debug overlay (F1) read-only access ----
	FString DebugStateName() const;
	FString DebugAttackInfo() const;   // row name + frame x/total (S/A/R)
	FString DebugBufferInfo() const;
	bool IsRowAttackActive() const { return bRowValid; }

private:
	/** Frame-data table (DT_Attacks): every timing editable without recompile. */
	UPROPERTY() TObjectPtr<UDataTable> AttackTable;
	/** Row anims preloaded at spawn: NEVER LoadSynchronous mid-fight. */
	UPROPERTY() TMap<FName, TObjectPtr<UAnimSequenceBase>> RowAnimCache;
	FAWGAttackRow ActiveRow;
	FName ActiveRowName;
	bool bRowValid = false;
	float AttackFrameF = 0.f;   // current frame at 60 fps reference

	TArray<FAWGBufferedInput> InputBuffer;
	static constexpr float BufferWindow = 0.2f;

	/** Row name convention: "<Short>_<G|L|Y><index+1>", e.g. "Meyo_G1". */
	FName RowNameFor(EAWGChain Chain, int32 ComboIdx) const;
	/** Overlay the DataTable row onto a legacy attack; false -> pure legacy. */
	bool ApplyRowOverride(FAWGAttack& InOut, EAWGChain Chain, int32 ComboIdx);
	void ApplyHitstop(int32 Frames);
	bool ConsumeBufferedChain(EAWGChain& OutChain);
	void FinishAttack();
	void UpdateAttack(float DeltaTime);
	void UpdateLocomotionAnim();
	void UpdateDuelCamera(float DeltaTime);
	void FaceOpponent(float DeltaTime);
	/** Le reflexe de terrain : on ne reste pas ou l'on ne tient pas. */
	void ConfinerAuTerrain();

	// ---- la noyade ----
	/** Avance la sequence. Appele par l'AGRESSEUR seulement ; il pilote les deux. */
	void UpdateNoyade(float DeltaTime);
	/** Rend la main aux deux combattants, quelle qu'ait ete l'issue. */
	void TerminerNoyade();

	EAWGNoyade PhaseNoyade = EAWGNoyade::Aucune;
	float TempsPhase = 0.f;
	/** Sur l'agresseur : qui il noie. */
	UPROPERTY() TObjectPtr<AAWGFighterCharacter> Noye = nullptr;
	/** Sur la victime : elle est tenue, elle ne decide plus de rien. */
	bool bEstNoye = false;
	/** Points de la trajectoire, calcules une fois a la saisie. */
	FVector NoyadeDepart = FVector::ZeroVector;
	FVector NoyadeCible = FVector::ZeroVector;
	FVector NoyadeRejet = FVector::ZeroVector;
	void Die(AAWGFighterCharacter* Killer);
};
