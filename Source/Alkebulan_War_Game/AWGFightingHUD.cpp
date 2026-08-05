#include "AWGFightingHUD.h"
#include "AWGFighterCharacter.h"
#include "AWGFighterDef.h"
#include "AWGFightingGameMode.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "UObject/ConstructorHelpers.h"

void AAWGFightingHUD::DrawBar(float X, float Y, float W, float H, float Pct, const FLinearColor& Fill, bool bRightToLeft)
{
	Pct = FMath::Clamp(Pct, 0.f, 1.f);
	// Backdrop
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.6f), X - 2, Y - 2, W + 4, H + 4);
	DrawRect(FLinearColor(0.15f, 0.15f, 0.15f, 0.9f), X, Y, W, H);
	// Fill anchored to the outer edge (fighting-game style)
	const float FillW = W * Pct;
	const float FillX = bRightToLeft ? X + (W - FillW) : X;
	DrawRect(Fill, FillX, Y, FillW, H);
}

void AAWGFightingHUD::DrawCenteredText(const FString& Text, float CenterX, float Y, float Scale, const FLinearColor& Color)
{
	UFont* Font = GEngine->GetLargeFont();
	float TW, TH;
	GetTextSize(Text, TW, TH, Font, Scale);
	// Shadow
	DrawText(Text, FLinearColor(0, 0, 0, 0.8f), CenterX - TW / 2 + 2, Y + 2, Font, Scale);
	DrawText(Text, Color, CenterX - TW / 2, Y, Font, Scale);
}

void AAWGFightingHUD::DrawFighterPanel(AAWGFighterCharacter* F, bool bLeftSide, int32 Wins, int32 RoundsToWin)
{
	if (!F || !Canvas)
	{
		return;
	}
	const float SW = Canvas->SizeX;
	const float BarW = SW * 0.38f;
	const float Margin = SW * 0.04f;
	const float X = bLeftSide ? Margin : SW - Margin - BarW;

	// Health (green -> red as it empties)
	const float HP = F->GetHealthPct();
	const FLinearColor HealthColor = FMath::Lerp(FLinearColor(0.85f, 0.1f, 0.05f), FLinearColor(0.1f, 0.85f, 0.2f), HP);
	DrawBar(X, 34, BarW, 22, HP, HealthColor, !bLeftSide);

	// Chakra
	DrawBar(bLeftSide ? X : X + BarW * 0.2f, 62, BarW * 0.8f, 12, F->GetChakraPct(), FLinearColor(0.2f, 0.5f, 1.f), !bLeftSide);

	// Name
	const FString Name = F->Def ? F->Def->DisplayName.ToString() : TEXT("???");
	UFont* Font = GEngine->GetLargeFont();
	float TW, TH;
	GetTextSize(Name, TW, TH, Font, 1.2f);
	DrawText(Name, FLinearColor::White, bLeftSide ? X : X + BarW - TW, 10, Font, 1.2f);

	// Round pips
	for (int32 i = 0; i < RoundsToWin; ++i)
	{
		const float PipX = bLeftSide ? X + i * 26 : X + BarW - 18 - i * 26;
		const FLinearColor PipColor = (i < Wins) ? FLinearColor(1.f, 0.85f, 0.1f) : FLinearColor(0.25f, 0.25f, 0.25f);
		DrawRect(PipColor, PipX, 82, 18, 10);
	}

	// Combo counter (own side, under the bars)
	if (F->ComboHits >= 2)
	{
		DrawCenteredText(FString::Printf(TEXT("%d HITS !"), F->ComboHits),
			bLeftSide ? X + BarW * 0.2f : X + BarW * 0.8f, 120, 1.6f, FLinearColor(1.f, 0.6f, 0.1f));
	}
}

void AAWGFightingHUD::DrawHUD()
{
	Super::DrawHUD();

	AAWGFightingGameMode* GM = GetWorld()->GetAuthGameMode<AAWGFightingGameMode>();
	if (!GM || !Canvas)
	{
		return;
	}

	// ---- roster screen ----
	if (GM->Phase == EAWGMatchPhase::CharacterSelect)
	{
		const float CX = Canvas->SizeX * 0.5f;
		DrawRect(FLinearColor(0.02f, 0.03f, 0.06f, 0.85f), 0, 0, Canvas->SizeX, Canvas->SizeY);
		DrawCenteredText(TEXT("CHOISIS TON COMBATTANT"), CX, Canvas->SizeY * 0.16f, 3.0f,
			FLinearColor(1.f, 0.85f, 0.2f));

		const int32 N = GM->RosterNames.Num();
		const float RowY = Canvas->SizeY * 0.38f;

		// Hovering a row selects it, so the mouse works as well as the keys.
		float MX = 0.f, MY = 0.f;
		const bool bHasMouse = GetOwningPlayerController()
			&& GetOwningPlayerController()->GetMousePosition(MX, MY);
		if (bHasMouse)
		{
			for (int32 i = 0; i < N; ++i)
			{
				const float Y = RowY + i * 56.f;
				if (MX >= CX - 300.f && MX <= CX + 300.f && MY >= Y - 6.f && MY <= Y + 40.f)
				{
					GM->SelectIndex = i;
					break;
				}
			}
		}

		for (int32 i = 0; i < N; ++i)
		{
			const bool bSel = (i == GM->SelectIndex);
			const float Y = RowY + i * 56.f;
			if (bSel)
			{
				DrawRect(FLinearColor(1.f, 0.85f, 0.2f, 0.18f), CX - 300.f, Y - 6.f, 600.f, 46.f);
			}
			DrawCenteredText(GM->RosterNames[i], CX, Y, bSel ? 2.2f : 1.6f,
				bSel ? FLinearColor(1.f, 0.95f, 0.5f) : FLinearColor(0.65f, 0.65f, 0.7f));
		}

		DrawCenteredText(TEXT("SOURIS  survoler  |  A / D  ou  FLECHES  —  changer"),
			CX, Canvas->SizeY - 110.f, 1.2f, FLinearColor(0.85f, 0.85f, 0.9f));
		DrawCenteredText(TEXT("CLIC GAUCHE  ou  ESPACE  ou  ENTREE  —  valider"),
			CX, Canvas->SizeY - 78.f, 1.3f, FLinearColor(1.f, 0.9f, 0.4f));
		DrawCenteredText(TEXT("L'IA prendra le combattant suivant du roster"),
			CX, Canvas->SizeY - 44.f, 1.0f, FLinearColor(0.6f, 0.6f, 0.65f));
		return;
	}

	DrawFighterPanel(GM->Fighter1, true, GM->P1Wins, GM->RoundsToWin);
	DrawFighterPanel(GM->Fighter2, false, GM->P2Wins, GM->RoundsToWin);

	// Timer
	const int32 Secs = FMath::Max(0, FMath::CeilToInt(GM->RoundTimeRemaining));
	DrawCenteredText(FString::Printf(TEXT("%d"), Secs), Canvas->SizeX * 0.5f, 26, 2.2f,
		Secs <= 10 ? FLinearColor(1.f, 0.25f, 0.15f) : FLinearColor::White);

	// Announcement
	if (!GM->Announcement.IsEmpty())
	{
		DrawCenteredText(GM->Announcement, Canvas->SizeX * 0.5f, Canvas->SizeY * 0.38f, 3.4f,
			FLinearColor(1.f, 0.85f, 0.2f));
	}

	// Controls hint during intro
	if (GM->Phase == EAWGMatchPhase::Intro)
	{
		DrawCenteredText(TEXT("WASD bouger | Clic G attaque | G creature | Clic D pouvoir | L ultime | Shift dash | Ctrl garde | Espace saut"),
			Canvas->SizeX * 0.5f, Canvas->SizeY - 46, 1.f, FLinearColor(0.9f, 0.9f, 0.9f));
	}
}
