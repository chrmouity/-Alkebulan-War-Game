#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AWGFighterDef.generated.h"

class UAnimSequenceBase;
class USkeletalMesh;
class UStaticMesh;
class AAWGProjectile;

/** Elemental signature: decides how a fighter's energy behaves and reacts. */
UENUM(BlueprintType)
enum class EAWGElement : uint8
{
	None,
	/** Meyo — fluid, clinging, coils into a sea-dragon, splashes on impact. */
	Water,
	/** Panthere Nebuleuse — fast, streaking, leaves speed clones, roars. */
	Wind,
	/** BurnPanthera — lave/magma/feu volcanique. Ses pouvoirs viennent
	 *  EXCLUSIVEMENT du pack FIRE AND LAVA (copies NS_AWG_FL_*) et des
	 *  materiaux Lava/Magma — jamais de MAGIC WATER (regle de Chris). */
	Lava
};

/**
 * The mesh set that gives an element its look. All of these are plain static
 * meshes; every bit of motion is applied in code so the effects follow the
 * attack animations instead of running on their own timeline.
 */
USTRUCT(BlueprintType)
struct FAWGElementFX
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	EAWGElement Element = EAWGElement::None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	FLinearColor Color = FLinearColor(0.08f, 0.45f, 1.f);

	/** Fired forward by ranged powers (water vortex / wind blade). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	TObjectPtr<UStaticMesh> ProjectileMesh = nullptr;

	/** Coils around the fighter while charging a power (sea-dragon). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	TObjectPtr<UStaticMesh> CoilMesh = nullptr;

	/** Expands at the impact point (splash / gust). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	TObjectPtr<UStaticMesh> BurstMesh = nullptr;

	/** Giant apparition that wraps the fighter at maximum chakra. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	TObjectPtr<UStaticMesh> ApparitionMesh = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float ApparitionScale = 4.f;

	/** Wind-type fighters leave fading pose clones when dashing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	bool bSpeedClones = false;

	// --- Rigged, self-animating versions -----------------------------------
	// A power that only slides through the air reads as a dead prop. These are
	// skinned in Blender with a baked looping deformation (the sea-dragon
	// undulates, the vortex screws around its axis, the beast breathes and
	// lunges). When present they take priority over the static meshes above.

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX|Animated")
	TObjectPtr<USkeletalMesh> ProjectileSkel = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX|Animated")
	TObjectPtr<UAnimSequenceBase> ProjectileAnim = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX|Animated")
	TObjectPtr<USkeletalMesh> CoilSkel = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX|Animated")
	TObjectPtr<UAnimSequenceBase> CoilAnim = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX|Animated")
	TObjectPtr<USkeletalMesh> ApparitionSkel = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX|Animated")
	TObjectPtr<UAnimSequenceBase> ApparitionAnim = nullptr;
};

/** How the victim reacts to a landed hit. Auto = derived from damage/knockback. */
UENUM(BlueprintType)
enum class EAWGHitReaction : uint8
{
	Auto,
	Light,      // petit recul, stun court
	Medium,     // stagger marque
	Heavy,      // gros recul, stun long
	Launch,     // projection verticale (ouvre le combo aerien)
	Knockdown   // mise au sol (finishers)
};

/** One attack in a fighter's move list. Timing is code-driven (no anim notifies needed). */
USTRUCT(BlueprintType)
struct FAWGAttack
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	FName Name = NAME_None;

	/** Reaction category forced on the victim (Auto = thresholds). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	EAWGHitReaction Reaction = EAWGHitReaction::Auto;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	TObjectPtr<UAnimSequenceBase> Anim = nullptr;

	/** Damage dealt on hit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	float Damage = 8.f;

	/** Chakra cost (0 for normal combo hits). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	float ChakraCost = 0.f;

	/** Normalized [0..1] window of the anim during which the hit connects. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	float HitWindowStart = 0.30f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	float HitWindowEnd = 0.60f;

	/** Melee reach in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	float Range = 220.f;

	/** Impulse applied to the victim (forward, up). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	FVector2D Knockback = FVector2D(500.f, 150.f);

	/** Victim hit-stun seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	float HitStun = 0.45f;

	/** Optional projectile fired at this normalized time (<0 = none). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	float ProjectileSpawnTime = -1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	TSubclassOf<AAWGProjectile> ProjectileClass;

	/** Play-rate multiplier for the anim. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	float PlayRate = 1.f;

	/** Fraction of the anim after which the next combo input is accepted. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	float ComboCancelTime = 0.65f;

	/** Camera shake scale on hit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	float HitShake = 1.f;

	/**
	 * Sends the fighter's apparition itself at the opponent instead of a normal
	 * blast — the offensive form of the creature (Panther of the Storm charging).
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attack")
	bool bLaunchesApparition = false;
};

/**
 * Everything that makes one playable fighter: mesh, anim set, move list.
 * Instances are created by the asset pipeline (Python) — one per character.
 */
UCLASS(BlueprintType)
class ALKEBULAN_WAR_GAME_API UAWGFighterDef : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	TObjectPtr<USkeletalMesh> Mesh = nullptr;

	/** Tissu Chaos Cloth (robe de Meyo). Simule par-dessus le mesh du corps ;
	 *  la piece rigide correspondante doit avoir ete retiree du mesh. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	TObjectPtr<class UChaosClothAsset> RobeCloth = nullptr;

	/** Overlay corporel permanent (aura magma de BurnPanthera : instance
	 *  derivee de MI_WaterOverlay_Aura_Magic du pack MAGIC WATER). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	TObjectPtr<class UMaterialInterface> AuraOverlay = nullptr;

	/** Uniform scale applied to the mesh component. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	float MeshScale = 1.f;

	/** Z offset of the mesh inside the capsule (usually -capsule half height). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	float MeshZOffset = -90.f;

	/** Yaw offset so the mesh faces +X of the actor (most FBX imports need -90). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	float MeshYawOffset = -90.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	float MaxHealth = 100.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	float MaxChakra = 100.f;

	/** Chakra regenerated per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	float ChakraRegen = 6.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter")
	float RunSpeed = 620.f;

	/** Multiplicateur de vitesse de la teleportation courte (touche C).
	 *  4.4 = comportement VERROUILLE de Meyo et Panthere (ne pas changer) ;
	 *  BurnPanthera = 2.2 (moitie de Panthere, demande de Chris). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stats")
	float DodgeSpeedMult = 4.4f;

	// --- Locomotion anims ---
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequenceBase> IdleAnim = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequenceBase> RunAnim = nullptr;

	// Nervosite de la foulee. Meyo court plus vif que la Panthere : c'est ce
	// qui lui donne sa prestance de kunoichi sans changer son clip.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	float RunPlayRate = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequenceBase> JumpAnim = nullptr;

	// Anim jouee sur la touche Shift uniquement. Pour Meyo c'est la nage
	// dans son pouvoir d'eau ; elle ne doit apparaitre nulle part ailleurs.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequenceBase> DashAnim = nullptr;

	// Esquive (touche C) : chaque combattant esquive A SA FACON. Le cadre
	// impose la regle — pas lateral, i-frames, cout en chakra — le
	// personnage decide du geste. BurnPanthera plonge bas comme un felin,
	// Meyo se deplace en glissant, la Panthere disparait en vitesse.
	// Vide : on retombe sur DashAnim puis sur la course, comme avant.
	// Le COMPORTEMENT de l'esquive n'est pas touche : il est verrouille.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequenceBase> DodgeAnim = nullptr;

	/**
	 * Locomotion interpolee PROPRE AU PERSONNAGE : au lieu de basculer du
	 * repos a la course a un seuil, le moteur tient la pose intermediaire
	 * correspondant a la vitesse. C'est ce qui relie marcher, s'arreter,
	 * ralentir et accelerer. Vide : on retombe sur l'ancien bascule.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<class UBlendSpace> LocomotionSpace = nullptr;

	// Duree du fondu entre deux clips, en secondes. C'est un trait de
	// CARACTERE, pas un reglage technique : BurnPanthera enchaine sec et
	// felin, Meyo lie ses gestes, la Panthere passe presque sans transition.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims",
		meta = (ClampMin = "0.0", ClampMax = "0.6"))
	float FonduDuree = 0.15f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequenceBase> HitReactAnim = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequenceBase> BlockAnim = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Anims")
	TObjectPtr<UAnimSequenceBase> DeathAnim = nullptr;

	// --- Move list ---
	/** Ground combo chain, played in sequence on repeated attack presses. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves")
	TArray<FAWGAttack> ComboChain;

	/** Special power 1 (chakra projectile / jutsu). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves")
	FAWGAttack Power1;

	/** Special power 2 (big melee / ultimate). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves")
	FAWGAttack Power2;

	// --- Universal action slots -------------------------------------------
	// Every fighter answers the same keys, but fills each slot with its own
	// choreography and its own element. Same grammar, different vocabulary.

	/** [L] Chain that spends chakra: strikes laced with the fighter's power. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves|Universal")
	TArray<FAWGAttack> PowerCombo;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves|Universal")
	float PowerComboChakraCost = 40.f;

	/** [Y] Fatal combo: pure physical finisher, no chakra spent, no powers. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves|Universal")
	TArray<FAWGAttack> FatalCombo;

	/** [Ctrl] Riposte fired when a guarded hit lands, using the fighter's element. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves|Universal")
	FAWGAttack CounterAttack;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves|Universal")
	float CounterChakraCost = 20.f;

	/** [Z] African chakra aura: health returns slowly while chakra burns. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves|Universal")
	TObjectPtr<UAnimSequenceBase> AuraAnim = nullptr;

	/** Health per second regained while the aura is up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves|Universal")
	float AuraHealRate = 4.5f;

	/** Chakra per second the aura consumes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves|Universal")
	float AuraChakraCost = 12.f;

	/** Elemental look and behaviour of this fighter's energy. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	FAWGElementFX FX;
};
