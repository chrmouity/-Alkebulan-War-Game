#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "AWGFightingHUD.generated.h"

/**
 * Canvas HUD: health/chakra bars, round pips, timer, combo counter,
 * announcements. Pure code, no widget assets.
 */
UCLASS()
class ALKEBULAN_WAR_GAME_API AAWGFightingHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

protected:
	void DrawBar(float X, float Y, float W, float H, float Pct, const FLinearColor& Fill, bool bRightToLeft);
	void DrawFighterPanel(class AAWGFighterCharacter* F, bool bLeftSide, int32 Wins, int32 RoundsToWin);
	void DrawCenteredText(const FString& Text, float CenterX, float Y, float Scale, const FLinearColor& Color);
};
