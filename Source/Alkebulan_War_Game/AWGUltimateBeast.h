#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AWGFighterDef.h"
#include "AWGUltimateBeast.generated.h"

class AAWGFighterCharacter;
class UCameraComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USkeletalMeshComponent;
class USplineComponent;

/** The staged life of an ultimate: cut like a cinematic, never a straight shot. */
UENUM()
enum class EAWGBeastPhase : uint8
{
	Naissance,      // the power is born out of the caster
	Formation,      // it takes its full shape beside them
	Acceleration,   // it hunts along its spline, banking and weaving
	Frappe,         // jaws/claws out — slow-motion right before contact
	Impact,         // contact: damage, burst, shake
	Dissipation     // it falls apart naturally and the camera hands back
};

/**
 * A summoned creature attack as a full mise-en-scene: spline trajectory born
 * from the caster, organic baked animation, living material, secondary spray,
 * vegetation reacting on its path, and a directed camera with a slow-motion
 * beat before impact. Water rides a high serpentine arc; the storm-panther
 * hugs the ground and pounces.
 */
UCLASS()
class ALKEBULAN_WAR_GAME_API AAWGUltimateBeast : public AActor
{
	GENERATED_BODY()

public:
	AAWGUltimateBeast();

	void InitBeast(AAWGFighterCharacter* InCaster, AAWGFighterCharacter* InTarget,
		const FAWGAttack& InAttack, const FAWGElementFX& InFX);

	virtual void Tick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void EnterPhase(EAWGBeastPhase NewPhase);
	void BuildSpline();
	void UpdateCamera(float DeltaTime);
	void DoImpact();
	void EmitTrail(float DeltaTime);
	void SwayVegetation(float DeltaTime);
	bool CasterIsPlayer() const;

	UPROPERTY() TObjectPtr<USplineComponent> Spline;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
	/** Corps statique : le Leviathan et le souffle de vent sont des meshes
	 *  sculptes, pas des squelettes. Sans lui la creature ne partait jamais. */
	UPROPERTY() TObjectPtr<UStaticMeshComponent> BodyStatic;

	/**
	 * Echine : la tete sculptee ne se deforme pas, donc on lui donne un corps.
	 * Ces segments suivent la trace laissee par la tete avec un retard
	 * croissant — le serpent d'eau ondule reellement le long de son trajet
	 * au lieu de glisser comme un bloc rigide.
	 */
	/** Dragon d'eau du pack MAGIC WATER, attache au corps du Leviathan. */
	UPROPERTY() TObjectPtr<class UNiagaraComponent> DragonFX = nullptr;

	/** Nappe d'eau qui submerge l'arene pendant le Leviathan Supreme. */
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Submersion = nullptr;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> SubmersionMID = nullptr;
	/** Sol de l'arene fige au lancement : la nappe ne suit JAMAIS un
	 *  combattant projete en l'air (sinon elle engloutit la camera). */
	float SolAncreZ = 0.f;

	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Segments;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> SegmentMIDs;
	/** Trace des positions recentes de la tete (la plus recente en tete). */
	TArray<FVector> Trace;
	void ConstruireEchine();
	void MettreAJourEchine(float DeltaTime, float Opacite);
	UPROPERTY() TObjectPtr<UPointLightComponent> Glow;
	UPROPERTY() TObjectPtr<UCameraComponent> Cam;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> MID;
	UPROPERTY() TObjectPtr<AAWGFighterCharacter> Caster;
	UPROPERTY() TObjectPtr<AAWGFighterCharacter> Target;

	FAWGAttack Attack;
	FAWGElementFX FX;
	bool bWater = true;

	EAWGBeastPhase Phase = EAWGBeastPhase::Naissance;
	float PhaseT = 0.f;
	float PathAlpha = 0.f;      // 0..1 along the spline
	float BaseScale = 1.f;
	/** Position de la CIBLE le long de la trajectoire (0..1). La creature
	 *  frappe la, puis continue jusqu'a 1 pour traverser l'adversaire. */
	float AlphaCible = 0.78f;
	float TrailAccum = 0.f;
	float VegScanAccum = 0.f;
	bool bViewTaken = false;
	bool bSlowmo = false;
	bool bImpactDone = false;

	/** Palms shivering in the creature's wake: actor -> seconds of sway left. */
	TMap<TWeakObjectPtr<AActor>, float> Sway;
	TMap<TWeakObjectPtr<AActor>, FRotator> SwayBase;
};
