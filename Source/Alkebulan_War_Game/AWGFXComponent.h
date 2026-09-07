#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "AWGFighterDef.h"
#include "AWGFXComponent.generated.h"

class UStaticMesh;
class UStaticMeshComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UPoseableMeshComponent;
class USkeletalMeshComponent;
class USkeletalMesh;
class UAudioComponent;
class USoundBase;

/** One live energy particle, backed by a pooled static mesh component. */
USTRUCT()
struct FAWGMote
{
	GENERATED_BODY()

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Comp = nullptr;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> MID = nullptr;
	// Cards blend additively so a texture's black background disappears instead
	// of covering the arena with an opaque black plate.
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> CardMID = nullptr;

	float Age = 0.f;
	float Life = 0.f;
	FVector StartScale = FVector::OneVector;
	FVector EndScale = FVector::ZeroVector;
	FVector Velocity = FVector::ZeroVector;
	float Gravity = 0.f;
	float SpinRate = 0.f;
	FLinearColor Color = FLinearColor::White;
	bool bActive = false;
};

/** A fading snapshot of the fighter's pose — the ninja speed clone. */
USTRUCT()
struct FAWGAfterImage
{
	GENERATED_BODY()

	UPROPERTY() TObjectPtr<UPoseableMeshComponent> Comp = nullptr;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> MIDs;

	float Age = 0.f;
	float Life = 0.f;
	bool bActive = false;
};

/**
 * Every power visual a fighter has, animated from code so the energy tracks the
 * real attack animation. Water clings and splashes; wind streaks and clones.
 * The effects also sit over the limbs during strikes, which conveniently hides
 * skinning artefacts on the auto-rigged meshes.
 */
UCLASS(ClassGroup = (AWG), meta = (BlueprintSpawnableComponent))
class ALKEBULAN_WAR_GAME_API UAWGFXComponent : public USceneComponent
{
	GENERATED_BODY()

	/** The cinematic ultimate drives sprays and debris through the pool. */
	friend class AAWGUltimateBeast;

public:
	UAWGFXComponent();

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType,
		FActorComponentTickFunction* ThisTickFunction) override;

	/** Apply the fighter's elemental FX set. */
	void Configure(const FAWGElementFX& InFX);

	// ---- events driven by AAWGFighterCharacter ----

	/** Melee string started: energy clings to the striking limbs. */
	void OnAttackStarted(float Duration, bool bHeavy, bool bAuthoredLavaFX = false);
	void OnAttackEnded();

	/** Power started: water coils into a sea-dragon, wind gathers. */
	void OnPowerStarted(float Duration, bool bUltimate);

	/** Chakra dash: streaks and speed clones. */
	void OnDashStarted(float Duration);

	/** A hit connected — splash / gust at the impact point. */
	void OnHitLanded(const FVector& WorldLocation);

	/** Full chakra: the apparition wraps the fighter. */
	void SetMaxPowerAura(bool bOn);

	/**
	 * Defensive form: the creature coils tightly around its owner as a shield
	 * instead of looming ahead of them. Held while the guard key is down.
	 */
	void SetGuardForm(bool bOn) { bGuardForm = bOn; }
	bool IsGuardForm() const { return bGuardForm && AuraBlend > 0.2f; }

	/** True when an apparition mesh is actually available to manifest. */
	bool HasApparition() const { return FX.ApparitionSkel || FX.ApparitionMesh; }

	/** African chakra aura: warm motes rising around the fighter while healing. */
	void SetHealAura(bool bOn);

	/** Audio layer of the VFX rule: short procedural cues, spatialised. */
	void PlayFX(const TCHAR* Name, float Volume = 1.f, float Pitch = 1.f);

	/** Steam: water met wind. Called on both sides of a clash. */
	void SpawnSteamBurst(const FVector& WorldLocation, float Power);

	/** Two strikes met: a shockwave ring plus both fighters' elements colliding. */
	void SpawnClashBurst(const FVector& WorldLocation, const FLinearColor& OtherColor);

	/** Who the fighter is facing. Effects orient themselves toward this. */
	void SetFacingTarget(AActor* InTarget) { FacingTarget = InTarget; }

	EAWGElement GetElement() const { return FX.Element; }
	const FAWGElementFX& GetFX() const { return FX; }

	/** Borne la duree de vie d'une instance Niagara (helper public). */
	static class UNiagaraComponent* Ephemere(class UNiagaraComponent* C, float Secondes);

	/** DIAGNOSTIC (awg.CoupeFX, masque de bits) : vrai si ce groupe de FX est
	 *  coupe pour la mesure. 0=impacts elementaires 1=SD_Shockwave 2=ouverture
	 *  combo L 3=esquive C 4=projectile 5=dragon ultime 6=pluie ultime
	 *  7=invocation+vague ultime 8=garde 9=prison 10=soin 11=sillage course. */
	static bool FXCoupe(int32 Bit);

	/** Shared with projectiles so every effect uses the same energy look. */
	static UMaterialInterface* LoadEnergyMaterial();

	/** Living-body material for the summoned creatures (flow UVs, dissolve). */
	static UMaterialInterface* LoadCreatureMaterial();

	/**
	 * The biggest sRGB map on a material — its base colour. Used to keep a mesh's
	 * own artwork visible through the energy shader instead of replacing it with
	 * flat colour.
	 */
	static UTexture2D* FindBaseColour(UMaterialInterface* Mat);

	/**
	 * Swap a mesh over to the energy material while preserving its own texture,
	 * so a power still looks like scales or fur rather than a coloured blob.
	 */
	static void ApplyEnergySkin(class UMeshComponent* Comp, UMaterialInterface* Energy,
		const FLinearColor& Colour, float FlowSpeed, bool bWater,
		UMaterialInstanceDynamic*& OutMID, float TexAmount = 0.75f,
		float EmissiveNits = 2200.f);

protected:
	UPROPERTY() FAWGElementFX FX;

	UPROPERTY() TObjectPtr<UStaticMesh> SphereMesh = nullptr;
	/** Flat card for Storm-style splash shards (billboarded in UpdateMotes). */
	UPROPERTY() TObjectPtr<UStaticMesh> PlaneMesh = nullptr;
	/** Storm building blocks: crescent blade, slash sweep sheet, impact star. */
	UPROPERTY() TObjectPtr<UStaticMesh> CroissantMesh = nullptr;
	UPROPERTY() TObjectPtr<UStaticMesh> ArcSheetMesh = nullptr;
	UPROPERTY() TObjectPtr<UStaticMesh> EtoileMesh = nullptr;
	UPROPERTY() TObjectPtr<UMaterialInterface> EnergyMaterial = nullptr;
	UPROPERTY() TObjectPtr<UMaterialInterface> CardMaterial = nullptr;

	UPROPERTY() TArray<FAWGMote> Motes;
	UPROPERTY() TArray<FAWGAfterImage> Clones;

	/** Sillage aquatique : Meyo est une maitresse de l'eau, l'element doit
	 *  vivre sous ses pieds et autour d'elle en permanence, pas seulement
	 *  quand elle frappe (references Tobirama / Yagura). */
	float SillageAccum = 0.f;
	float SillagePhase = 0.f;
	/** Duree restante de l'enveloppe d'eau (temps forts uniquement). */
	float EnveloppeRestante = 0.f;
	void UpdateSillageEau(float DeltaTime);

	UPROPERTY() TObjectPtr<UStaticMeshComponent> ApparitionComp = nullptr;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ApparitionMID = nullptr;

	UPROPERTY() TObjectPtr<UStaticMeshComponent> CoilComp = nullptr;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> CoilMID = nullptr;

	// Rigged variants. When a power ships with a skeleton and a baked loop we
	// drive these instead, so the mesh itself deforms rather than just moving.
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> ApparitionSkelComp = nullptr;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> CoilSkelComp = nullptr;

	/** Whichever component is actually representing each effect this run. */
	USceneComponent* ApparitionVisual() const;
	USceneComponent* CoilVisual() const;

	/** Builds a looping, self-animating visual; returns null if no skel mesh. */
	USkeletalMeshComponent* MakeAnimatedVisual(USkeletalMesh* Mesh, UAnimSequenceBase* Anim,
		UMaterialInstanceDynamic*& OutMID);

	/** Source meshes are authored at arbitrary sizes; these normalise them to a
	 *  readable on-screen height instead of trusting the exported scale. */
	float ApparitionFitScale = 1.f;
	float CoilFitScale = 1.f;

	/** The opponent. Apparitions face it; nothing points into empty arena. */
	UPROPERTY() TObjectPtr<AActor> FacingTarget = nullptr;

	/** Feeds the material's FlowSpeed: water is slow and heavy, wind is quick. */
	float FlowSpeed = 0.35f;

	// --- state ---
	float TrailRemaining = 0.f;
	float TrailAccum = 0.f;
	bool bHeavyAttack = false;
	TArray<FVector> LastLimbPos;
	bool bLimbPosValid = false;

	float CoilRemaining = 0.f;
	float CoilDuration = 1.f;
	bool bCoilUltimate = false;
	float CoilAngle = 0.f;

	float DashRemaining = 0.f;
	float CloneAccum = 0.f;

	bool bAuraOn = false;
	bool bGuardForm = false;
	bool bHealAura = false;

	/** Looping chakra hum while the heal aura channels. */
	UPROPERTY() TObjectPtr<UAudioComponent> AuraSound = nullptr;

	/** Pro Niagara layers (free packs are the base, never rebuilt):
	 *  whirlwind wrapping the manifested apparition, airflow bound to the
	 *  striking hands — effects FOLLOW the skeleton, they never orbit. */
	UPROPERTY() TObjectPtr<class UNiagaraComponent> AuraWindComp = nullptr;
	UPROPERTY() TArray<TObjectPtr<class UNiagaraComponent>> LimbWindComps;
	float HealAuraAccum = 0.f;
	float AuraBlend = 0.f;
	float AuraPulse = 0.f;
	float GroundFXAccum = 0.f;
	float SecondaryFXAccum = 0.f;

	// --- helpers ---
	USkeletalMeshComponent* GetOwnerMesh() const;
	bool GetLimbLocation(int32 LimbIndex, FVector& Out) const;

	FAWGMote* AcquireMote();
	FAWGMote* SpawnMote(const FVector& Loc, const FVector& StartScale, const FVector& EndScale,
		float Life, const FLinearColor& Color,
		const FVector& Velocity = FVector::ZeroVector,
		float Gravity = 0.f, float SpinRate = 0.f, UStaticMesh* Override = nullptr);

public:
	/** Storm card with an EXPLICIT orientation (slash arcs, impact stars...). */
	void SpawnCard(const FVector& Loc, const FRotator& Rot, const FVector& StartScale,
		const FVector& EndScale, float Life, const FLinearColor& Color,
		UStaticMesh* Mesh, const FVector& Velocity = FVector::ZeroVector,
		float SpinRate = 0.f);
	UStaticMesh* GetCroissantMesh() const { return CroissantMesh; }
	UStaticMesh* GetEtoileMesh() const { return EtoileMesh; }
	UStaticMesh* GetArcSheetMesh() const { return ArcSheetMesh; }

private:
	void UpdateMotes(float DeltaTime);

	void SpawnClone();
	void UpdateClones(float DeltaTime);

	void UpdateTrail(float DeltaTime);
	void UpdateCoil(float DeltaTime);
	void UpdateAura(float DeltaTime);
};
