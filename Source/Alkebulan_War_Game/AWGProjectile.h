#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AWGFighterDef.h"
#include "AWGProjectile.generated.h"

class UStaticMeshComponent;
class UProjectileMovementComponent;
class USphereComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;

/**
 * An elemental power in flight. Uses the fighter's own FX mesh (water vortex,
 * wind blade) and animates it in code. Two projectiles of different elements
 * that meet annihilate each other into steam.
 */
UCLASS()
class ALKEBULAN_WAR_GAME_API AAWGProjectile : public AActor
{
	GENERATED_BODY()

public:
	AAWGProjectile();

	void InitProjectile(class AAWGFighterCharacter* InOwner, const FAWGAttack& InAttack,
		const FAWGElementFX& InFX);

	virtual void Tick(float DeltaTime) override;

	EAWGElement GetElement() const { return FX.Element; }

	/** Qui l'a lance : l'IA ne doit pas esquiver ses propres tirs. */
	class AAWGFighterCharacter* GetOwnerFighter() const { return OwnerFighter; }

	/** Deja detone : plus une menace. */
	bool EstConsomme() const { return bConsumed; }

	/** Water + wind = steam. Both sides are consumed. */
	void ClashWith(AAWGProjectile* Other);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AWG")
	float Speed = 1500.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AWG")
	float LifeSeconds = 2.6f;

	/** Visual spin, deg/s — a vortex turns on its axis of travel. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AWG")
	float SpinRate = 900.f;

	/**
	 * How hard the blast curves toward the opponent, deg/s. A thrown water
	 * surge keeps following its target instead of flying off into the arena,
	 * so a power always reads as aimed no matter where the fighters stand.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AWG")
	float HomingTurnRate = 220.f;

	/** Target the blast chases. Set from the owner's current opponent. */
	UPROPERTY()
	TObjectPtr<class AAWGFighterCharacter> HomingTarget;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void OnOverlap(UPrimitiveComponent* OverlappedComp, AActor* OtherActor,
		UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep,
		const FHitResult& SweepResult);

	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> Collision;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> MeshComp;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UProjectileMovementComponent> Movement;

	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> MID;
	UPROPERTY() TObjectPtr<class AAWGFighterCharacter> OwnerFighter;

	FAWGAttack Attack;
	FAWGElementFX FX;

	float Age = 0.f;
	bool bConsumed = false;
	/** True when this is the apparition itself charging, not a normal blast. */
	bool bIsApparitionCharge = false;
	/** Scale the mesh settles at once normalised; pulses are applied from this. */
	FVector BaseScale = FVector::OneVector;

	/** Spawn the element's impact effect (splash / gust) and destroy. */
	void Detonate(bool bHit);
};
