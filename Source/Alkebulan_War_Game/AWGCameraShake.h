#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraShakeBase.h"
#include "Shakes/PerlinNoiseCameraShakePattern.h"
#include "AWGCameraShake.generated.h"

/** Short punchy shake used on melee hits. */
UCLASS()
class ALKEBULAN_WAR_GAME_API UAWGHitCameraShake : public UCameraShakeBase
{
	GENERATED_BODY()

public:
	UAWGHitCameraShake(const FObjectInitializer& ObjectInitializer)
		: Super(ObjectInitializer)
	{
		UPerlinNoiseCameraShakePattern* Pattern = ObjectInitializer.CreateDefaultSubobject<UPerlinNoiseCameraShakePattern>(this, TEXT("Pattern"));
		Pattern->Duration = 0.22f;
		Pattern->BlendInTime = 0.02f;
		Pattern->BlendOutTime = 0.12f;
		Pattern->LocationAmplitudeMultiplier = 1.2f;
		Pattern->LocationFrequencyMultiplier = 28.f;
		Pattern->RotationAmplitudeMultiplier = 1.4f;
		Pattern->RotationFrequencyMultiplier = 24.f;
		SetRootShakePattern(Pattern);
	}
};
