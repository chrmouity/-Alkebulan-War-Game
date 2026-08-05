// Outil de diagnostic EN LECTURE SEULE : awg.DiagOs 1 demarre l'enregistrement,
// awg.DiagOs 0 l'arrete. Rien n'est modifie : ni asset, ni animation, ni
// squelette, ni pose, ni reglage de composant. On lit et on ecrit un journal.
//
// Sortie : Saved/Diagnostics/Meyo_BoneTransforms.log

#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/AnimSequenceBase.h"
#include "Components/SkeletalMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/PlatformFileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

#include "AWGFighterCharacter.h"

namespace AWGDiag
{
	static const TCHAR* OsSurveilles[] = {
		TEXT("Root"), TEXT("Hips"),
		TEXT("LeftUpLeg"), TEXT("LeftLeg"), TEXT("LeftFoot"), TEXT("LeftToeBase"),
		TEXT("RightUpLeg"), TEXT("RightLeg"), TEXT("RightFoot"), TEXT("RightToeBase")
	};

	static FTSTicker::FDelegateHandle Handle;
	static FString Tampon;
	static int32 NumFrame = 0;
	static bool bCorruptionSignalee = false;
	static TMap<FName, FVector> DernieresSaines;

	static FString Chemin()
	{
		return FPaths::ProjectSavedDir() / TEXT("Diagnostics") / TEXT("Meyo_BoneTransforms.log");
	}

	static void Ecrire(const FString& Ligne)
	{
		Tampon += Ligne + LINE_TERMINATOR;
		if (Tampon.Len() > 16000)
		{
			FFileHelper::SaveStringToFile(Tampon, *Chemin(),
				FFileHelper::EEncodingOptions::AutoDetect,
				&IFileManager::Get(), EFileWrite::FILEWRITE_Append);
			Tampon.Empty();
		}
	}

	static void Vider()
	{
		if (!Tampon.IsEmpty())
		{
			FFileHelper::SaveStringToFile(Tampon, *Chemin(),
				FFileHelper::EEncodingOptions::AutoDetect,
				&IFileManager::Get(), EFileWrite::FILEWRITE_Append);
			Tampon.Empty();
		}
	}

	/** Liste des anomalies numeriques d'une transform, vide si tout est sain. */
	static FString Anomalies(const FTransform& T)
	{
		TArray<FString> A;
		if (T.ContainsNaN())
		{
			A.Add(TEXT("NaN/Inf"));
		}
		const FVector L = T.GetTranslation();
		if (!FMath::IsFinite(L.X) || !FMath::IsFinite(L.Y) || !FMath::IsFinite(L.Z))
		{
			A.Add(TEXT("translation non finie"));
		}
		const FQuat Q = T.GetRotation();
		const float N = Q.Size();
		if (!FMath::IsNearlyEqual(N, 1.f, 0.01f))
		{
			A.Add(FString::Printf(TEXT("quaternion non normalise (|q|=%.4f)"), N));
		}
		const FVector S = T.GetScale3D();
		if (S.IsNearlyZero())
		{
			A.Add(TEXT("echelle nulle"));
		}
		if (S.X < 0.f || S.Y < 0.f || S.Z < 0.f)
		{
			A.Add(FString::Printf(TEXT("echelle negative (%.3f,%.3f,%.3f)"), S.X, S.Y, S.Z));
		}
		if (S.GetMax() > 100.f)
		{
			A.Add(FString::Printf(TEXT("echelle > 100 (%.1f)"), S.GetMax()));
		}
		if (L.Size() > 10000.f)
		{
			A.Add(FString::Printf(TEXT("translation > 10000 (%.0f)"), L.Size()));
		}
		if (FMath::Abs(T.ToMatrixWithScale().Determinant()) < KINDA_SMALL_NUMBER)
		{
			A.Add(TEXT("matrice non inversible"));
		}
		return FString::Join(A, TEXT(" ; "));
	}

	static USkeletalMeshComponent* TrouverMeyo(UWorld* W)
	{
		if (!W)
		{
			return nullptr;
		}
		for (TActorIterator<AAWGFighterCharacter> It(W); It; ++It)
		{
			USkeletalMeshComponent* C = It->GetMesh();
			if (!C || !C->GetSkinnedAsset())
			{
				continue;
			}
			// Meyo est le mesh issu du pipeline Meshy ; la Panthere vient de Tripo.
			const FString NomAsset = C->GetSkinnedAsset()->GetName();
			if (NomAsset.Contains(TEXT("Meshy_AI_biped")) || NomAsset.Contains(TEXT("MeyoV4")))
			{
				return C;
			}
		}
		return nullptr;
	}

	static void EntetePose(USkeletalMeshComponent* C)
	{
		Ecrire(TEXT("================ CONTEXTE ================"));
		USkinnedAsset* Asset = C->GetSkinnedAsset();
		Ecrire(FString::Printf(TEXT("SkeletalMesh   : %s"),
			Asset ? *Asset->GetPathName() : TEXT("-")));
		Ecrire(FString::Printf(TEXT("Echelle comp.  : %s"), *C->GetComponentScale().ToString()));
		Ecrire(FString::Printf(TEXT("Rayon bounds   : %.0f"), C->Bounds.SphereRadius));
		Ecrire(FString::Printf(TEXT("AnimationMode  : %d"), (int32)C->GetAnimationMode()));
		UAnimInstance* Inst = C->GetAnimInstance();
		Ecrire(FString::Printf(TEXT("AnimInstance   : %s"),
			Inst ? *Inst->GetClass()->GetName() : TEXT("aucune")));

		if (UAnimSingleNodeInstance* SN = Cast<UAnimSingleNodeInstance>(Inst))
		{
			UAnimationAsset* A = SN->GetAnimationAsset();
			Ecrire(FString::Printf(TEXT("ANIMATION      : %s"),
				A ? *A->GetPathName() : TEXT("AUCUNE")));
			Ecrire(FString::Printf(TEXT("  classe       : %s"),
				A ? *A->GetClass()->GetName() : TEXT("-")));
			Ecrire(FString::Printf(TEXT("  position     : %.4f s"), SN->GetCurrentTime()));
			Ecrire(FString::Printf(TEXT("  duree        : %.4f s"), SN->GetLength()));
			Ecrire(FString::Printf(TEXT("  play rate    : %.3f"), SN->GetPlayRate()));
			Ecrire(FString::Printf(TEXT("  looping      : %s"), SN->IsLooping() ? TEXT("oui") : TEXT("non")));
			Ecrire(FString::Printf(TEXT("  playing      : %s"), SN->IsPlaying() ? TEXT("oui") : TEXT("non")));
			if (A)
			{
				Ecrire(FString::Printf(TEXT("  skeleton anim: %s"),
					A->GetSkeleton() ? *A->GetSkeleton()->GetPathName() : TEXT("-")));
			}
		}
		if (Asset)
		{
			Ecrire(FString::Printf(TEXT("skeleton mesh  : %s"),
				Asset->GetSkeleton() ? *Asset->GetSkeleton()->GetPathName() : TEXT("-")));
		}
		Ecrire(TEXT("=========================================="));
	}

	static bool Tick(float)
	{
		UWorld* Monde = nullptr;
		if (GEngine)
		{
			for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
			{
				if (Ctx.World() && Ctx.World()->IsGameWorld())
				{
					Monde = Ctx.World();
					break;
				}
			}
		}
		USkeletalMeshComponent* C = TrouverMeyo(Monde);
		if (!C)
		{
			return true;
		}
		if (NumFrame == 0)
		{
			EntetePose(C);
		}
		++NumFrame;

		const FReferenceSkeleton& Ref = C->GetSkinnedAsset()->GetRefSkeleton();
		const TArray<FTransform>& Locaux = C->GetBoneSpaceTransforms();
		const TArray<FTransform>& Composants = C->GetComponentSpaceTransforms();
		const FTransform Monde2 = C->GetComponentTransform();

		float TempsAnim = -1.f;
		FString NomAnim = TEXT("-");
		if (UAnimSingleNodeInstance* SN = Cast<UAnimSingleNodeInstance>(C->GetAnimInstance()))
		{
			TempsAnim = SN->GetCurrentTime();
			NomAnim = SN->GetAnimationAsset() ? SN->GetAnimationAsset()->GetName() : TEXT("AUCUNE");
		}

		Ecrire(FString::Printf(TEXT("--- frame %d | t=%.4f | anim=%s | bounds=%.0f ---"),
			NumFrame, TempsAnim, *NomAnim, C->Bounds.SphereRadius));

		for (const TCHAR* NomOs : OsSurveilles)
		{
			const FName N(NomOs);
			const int32 Idx = Ref.FindBoneIndex(N);
			if (Idx == INDEX_NONE || !Locaux.IsValidIndex(Idx) || !Composants.IsValidIndex(Idx))
			{
				continue;
			}
			const int32 IdxParent = Ref.GetParentIndex(Idx);
			const FName NomParent = (IdxParent != INDEX_NONE)
				? Ref.GetBoneName(IdxParent) : NAME_None;

			const FTransform& TL = Locaux[Idx];
			const FTransform& TC = Composants[Idx];
			const FTransform TW = TC * Monde2;

			const FString AnoL = Anomalies(TL);
			const FString AnoC = Anomalies(TC);

			Ecrire(FString::Printf(
				TEXT("  [%2d] %-13s parent=%-13s | LOCAL t=%s q=%s s=%s | COMPOSANT |t|=%.0f | MONDE |t|=%.0f%s%s"),
				Idx, *N.ToString(), *NomParent.ToString(),
				*TL.GetTranslation().ToCompactString(),
				*TL.GetRotation().Rotator().ToCompactString(),
				*TL.GetScale3D().ToCompactString(),
				TC.GetTranslation().Size(),
				TW.GetTranslation().Size(),
				AnoL.IsEmpty() ? TEXT("") : *FString::Printf(TEXT(" | ANOMALIE LOCALE: %s"), *AnoL),
				AnoC.IsEmpty() ? TEXT("") : *FString::Printf(TEXT(" | ANOMALIE COMPOSANT: %s"), *AnoC)));

			// Premiere corruption : on la signale une seule fois, avec la
			// derniere valeur saine connue pour le meme os.
			const bool bCorrompu = !AnoL.IsEmpty() || !AnoC.IsEmpty()
				|| TC.GetTranslation().Size() > 10000.f;
			if (bCorrompu && !bCorruptionSignalee)
			{
				bCorruptionSignalee = true;
				const FVector* Saine = DernieresSaines.Find(N);
				Ecrire(TEXT(""));
				Ecrire(TEXT("*** PREMIERE_CORRUPTION ***"));
				Ecrire(FString::Printf(TEXT("  frame          : %d"), NumFrame));
				Ecrire(FString::Printf(TEXT("  temps anim     : %.4f s"), TempsAnim));
				Ecrire(FString::Printf(TEXT("  animation      : %s"), *NomAnim));
				Ecrire(FString::Printf(TEXT("  os             : %s"), *N.ToString()));
				Ecrire(FString::Printf(TEXT("  parent         : %s"), *NomParent.ToString()));
				Ecrire(FString::Printf(TEXT("  derniere saine : %s"),
					Saine ? *Saine->ToCompactString() : TEXT("(aucune mesure saine avant)")));
				Ecrire(FString::Printf(TEXT("  valeur locale  : t=%s s=%s"),
					*TL.GetTranslation().ToCompactString(), *TL.GetScale3D().ToCompactString()));
				Ecrire(FString::Printf(TEXT("  valeur composant: |t|=%.0f"), TC.GetTranslation().Size()));
				Ecrire(FString::Printf(TEXT("  anomalie locale : %s"),
					AnoL.IsEmpty() ? TEXT("AUCUNE — la transform locale est saine") : *AnoL));
				Ecrire(FString::Printf(TEXT("  anomalie compo. : %s"),
					AnoC.IsEmpty() ? TEXT("aucune") : *AnoC));
				Ecrire(TEXT("***************************"));
				Ecrire(TEXT(""));
			}
			if (!bCorrompu)
			{
				DernieresSaines.Add(N, TC.GetTranslation());
			}
		}
		return true;
	}

	static void Commande(const TArray<FString>& Args)
	{
		const bool bDemarrer = (Args.Num() == 0) || (Args[0] != TEXT("0"));
		if (bDemarrer)
		{
			if (Handle.IsValid())
			{
				UE_LOG(LogTemp, Warning, TEXT("awg.DiagOs: deja en cours"));
				return;
			}
			NumFrame = 0;
			bCorruptionSignalee = false;
			DernieresSaines.Empty();
			Tampon.Empty();
			IPlatformFile& PF = FPlatformFileManager::Get().GetPlatformFile();
			PF.CreateDirectoryTree(*(FPaths::ProjectSavedDir() / TEXT("Diagnostics")));
			FFileHelper::SaveStringToFile(FString(TEXT("")), *Chemin());
			Handle = FTSTicker::GetCoreTicker().AddTicker(
				FTickerDelegate::CreateStatic(&Tick), 0.f);
			UE_LOG(LogTemp, Warning, TEXT("awg.DiagOs: enregistrement demarre -> %s"), *Chemin());
		}
		else
		{
			if (Handle.IsValid())
			{
				FTSTicker::GetCoreTicker().RemoveTicker(Handle);
				Handle.Reset();
			}
			Vider();
			UE_LOG(LogTemp, Warning,
				TEXT("awg.DiagOs: arrete apres %d frames -> %s"), NumFrame, *Chemin());
		}
	}

	static FAutoConsoleCommand CmdDiagOs(
		TEXT("awg.DiagOs"),
		TEXT("1 = enregistre les transforms d'os de Meyo, 0 = arrete. Lecture seule."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&Commande));
}
