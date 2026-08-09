#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "AWGFighterDef.h"
#include "AWGAttackData.generated.h"

/**
 * One attack's frame data, editable in the editor without recompiling.
 * All frame counts are at 60 fps reference. Rows are named
 * "<FighterDefName>_<Slot><Index>" e.g. "Meyo_G1", "Panthere_G2".
 *
 * Timeline model: startup -> active -> recovery, total = S+A+R frames.
 * The animation is time-stretched to fit that total, so designers tune the
 * FEEL in the table and the anim follows.
 */
USTRUCT(BlueprintType)
struct FAWGAttackRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Animation asset for this attack (soft ref so the table alone drives it). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Anim")
	TSoftObjectPtr<UAnimSequenceBase> Anim;

	/** Frames before the hit window opens (anticipation). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Frames", meta = (ClampMin = 1))
	int32 StartupFrames = 8;

	/** Frames during which the hit connects. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Frames", meta = (ClampMin = 1))
	int32 ActiveFrames = 4;

	/** Frames after the hit window (vulnerability). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Frames", meta = (ClampMin = 0))
	int32 RecoveryFrames = 14;

	/** Earliest frame at which a buffered input may cancel into the next move. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Frames", meta = (ClampMin = 0))
	int32 CancelFrame = 16;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact")
	float Damage = 8.f;

	/** Frozen frames on contact, applied to BOTH fighters (game feel). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact", meta = (ClampMin = 0))
	int32 HitstopFrames = 5;

	/** Frames the victim cannot act after being hit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact", meta = (ClampMin = 0))
	int32 HitstunFrames = 18;

	/** Frames the victim cannot act after blocking this. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact", meta = (ClampMin = 0))
	int32 BlockstunFrames = 8;

	/** XY = horizontal push, Z (Y component) = vertical pop. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact")
	FVector2D Knockback = FVector2D(220.f, 60.f);

	/** Victim reaction category (Auto = derived from damage/knockback). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact")
	EAWGHitReaction Reaction = EAWGHitReaction::Auto;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact")
	float Range = 250.f;

	/** Chakra: cost to use (0 for normals). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cout")
	float ChakraCost = 0.f;

	int32 TotalFrames() const { return StartupFrames + ActiveFrames + RecoveryFrames; }
};
