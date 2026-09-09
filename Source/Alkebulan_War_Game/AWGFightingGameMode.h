#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "UObject/SoftObjectPath.h"
#include "AWGFightingGameMode.generated.h"

class AAWGFighterCharacter;
class UAWGFighterDef;

UENUM(BlueprintType)
enum class EAWGMatchPhase : uint8
{
	/** Roster screen: the player picks who they fight as. */
	CharacterSelect,
	Intro,
	Fighting,
	RoundEnd,
	MatchEnd
};

/**
 * Best-of-3 round-based duel. Spawns both fighters from FighterDef assets whose
 * paths come from config (DefaultGame.ini) or defaults.
 */
UCLASS(Config = Game)
class ALKEBULAN_WAR_GAME_API AAWGFightingGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AAWGFightingGameMode();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	/** Asset paths, configurable without recompiling. */
	UPROPERTY(Config, EditAnywhere, Category = "AWG")
	FSoftObjectPath Player1DefPath;

	UPROPERTY(Config, EditAnywhere, Category = "AWG")
	FSoftObjectPath Player2DefPath;

	UPROPERTY(Config, EditAnywhere, Category = "AWG")
	int32 RoundsToWin = 2;

	UPROPERTY(Config, EditAnywhere, Category = "AWG")
	float RoundSeconds = 99.f;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	EAWGMatchPhase Phase = EAWGMatchPhase::Intro;

	/** Captures deja prises par -Shot, pour ne pas en faire une par tick. */
	int32 ImagesPrises = 0;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	float RoundTimeRemaining = 99.f;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	int32 P1Wins = 0;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	int32 P2Wins = 0;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	int32 RoundNumber = 1;

	/** Announcement text for the HUD ("ROUND 1", "K.O.!", ...). */
	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	FString Announcement;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	TObjectPtr<AAWGFighterCharacter> Fighter1;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	TObjectPtr<AAWGFighterCharacter> Fighter2;

	// ---------------- character select ----------------

	/** Every fighter the player may pick, in roster order. */
	UPROPERTY(Config, EditAnywhere, Category = "AWG")
	TArray<FSoftObjectPath> Roster;

	/** Highlighted entry on the select screen. */
	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	int32 SelectIndex = 0;

	/** Display names of the roster, resolved once for the select screen. */
	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	TArray<FString> RosterNames;

	/** Move the highlight (called by the player controller). */
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void MoveSelection(int32 Delta);

	/** Lock in the highlighted fighter and start the match. */
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void ConfirmSelection();

	bool IsSelecting() const { return Phase == EAWGMatchPhase::CharacterSelect; }

protected:
	/** Grace period after the roster appears, so a stray keypress left over from
	 *  launching the game cannot pick a fighter before it is even read. */
	float SelectLockout = 0.f;

	FTransform Spawn1;
	FTransform Spawn2;
	float PhaseTimer = 0.f;

	UFUNCTION()
	void HandleKO(AAWGFighterCharacter* Victim, AAWGFighterCharacter* Killer);

	AAWGFighterCharacter* SpawnFighter(const FSoftObjectPath& DefPath, const FTransform& At, bool bPlayer);
	void StartRound();
	void EndRound(int32 WinnerIndex); // 0 draw, 1, 2
	void SetPhase(EAWGMatchPhase NewPhase, float Duration, const FString& InAnnouncement);
};
