#include "AWGEnemyAIController.h"
#include "AWGFighterCharacter.h"

AAWGEnemyAIController::AAWGEnemyAIController()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AAWGEnemyAIController::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	AAWGFighterCharacter* Me = Cast<AAWGFighterCharacter>(GetPawn());
	if (!Me || Me->IsDead())
	{
		return;
	}
	AAWGFighterCharacter* Foe = Me->Opponent;
	if (!Foe || Foe->IsDead())
	{
		return;
	}

	const float Dist = FVector::Dist2D(Me->GetActorLocation(), Foe->GetActorLocation());

	// Ongoing combo string: mash attack at a human-ish cadence.
	if (ComboPressesLeft > 0)
	{
		ComboTimer -= DeltaTime;
		if (ComboTimer <= 0.f)
		{
			Me->DoAttack();
			ComboPressesLeft--;
			ComboTimer = 0.30f;
		}
	}

	// Hold guard for its scheduled duration.
	if (BlockTimer > 0.f)
	{
		BlockTimer -= DeltaTime;
		if (BlockTimer <= 0.f)
		{
			Me->DoBlockReleased();
		}
	}

	// Approach when out of range.
	if (Dist > 260.f && Me->GetFighterState() == EAWGFighterState::Neutral && BlockTimer <= 0.f)
	{
		Me->DoMove(FVector2D(0.f, 1.f)); // toward opponent: camera-relative fwd is its facing
	}

	DecisionTimer -= DeltaTime;
	if (DecisionTimer <= 0.f)
	{
		DecisionTimer = (Difficulty >= 2) ? 0.55f : 0.9f;
		Decide(Me, Foe, Dist);
	}
}

void AAWGEnemyAIController::Decide(AAWGFighterCharacter* Me, AAWGFighterCharacter* Foe, float Dist)
{
	if (Difficulty <= 0)
	{
		return; // training dummy
	}

	const float Roll = FMath::FRand();

	// Opponent mid-attack and close: chance to guard.
	if (Foe->GetFighterState() == EAWGFighterState::Attacking && Dist < 350.f && Roll < 0.35f)
	{
		Me->DoBlockPressed();
		BlockTimer = 0.7f;
		return;
	}

	if (Dist < 300.f)
	{
		if (Roll < 0.65f)
		{
			ComboPressesLeft = FMath::RandRange(2, 4);
			ComboTimer = 0.f;
		}
		else if (Roll < 0.8f)
		{
			Me->DoPower2();
		}
		else
		{
			Me->DoDashPressed(); // reposition
		}
	}
	else if (Dist < 900.f)
	{
		if (Roll < 0.4f)
		{
			Me->DoDashPressed(); // chakra dash in
		}
		else if (Roll < 0.7f)
		{
			Me->DoPower1(); // ranged jutsu
		}
	}
	else
	{
		if (Roll < 0.5f)
		{
			Me->DoPower1();
		}
	}
}
