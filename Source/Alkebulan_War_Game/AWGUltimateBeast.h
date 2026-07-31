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
	float TrailAccum = 0.f;
	float VegScanAccum = 0.f;
	bool bViewTaken = false;
	bool bSlowmo = false;
	bool bImpactDone = false;

	/** Palms shivering in the creature's wake: actor -> seconds of sway left. */
	TMap<TWeakObjectPtr<AActor>, float> Sway;
	TMap<TWeakObjectPtr<AActor>, FRotator> SwayBase;
};
