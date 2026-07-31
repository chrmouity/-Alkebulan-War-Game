#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "AWGEnemyAIController.generated.h"

/**
 * Simple duel AI: closes distance, throws combo strings up close, mixes in
 * powers, guards and dashes reactively. Decision cadence is timer-based.
 */
UCLASS()
class ALKEBULAN_WAR_GAME_API AAWGEnemyAIController : public AAIController
{
	GENERATED_BODY()

public:
	AAWGEnemyAIController();

	virtual void Tick(float DeltaTime) override;

	/** 0 = passive dummy, 1 = normal, 2 = aggressive. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AWG")
	int32 Difficulty = 1;

protected:
	float DecisionTimer = 0.f;
	float ComboTimer = 0.f;
	int32 ComboPressesLeft = 0;
	float BlockTimer = 0.f;

	void Decide(class AAWGFighterCharacter* Me, class AAWGFighterCharacter* Foe, float Dist);
};
