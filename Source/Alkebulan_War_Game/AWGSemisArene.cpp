#include "AWGSemisArene.h"

#include "AWGTerrain.h"
#include "Alkebulan_War_Game.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

namespace
{
	/**
	 * Interrupteur du semis. Il sert a DEUX choses :
	 *   - mesurer honnetement ce que le decor coute, en comparant deux
	 *     lancements identiques a ce seul reglage pres ;
	 *   - donner a Chris un moyen de le couper si la machine peine.
	 * Il se lit a la construction de l'acteur, donc AVANT que -ExecCmds ne
	 * s'execute : pour l'A/B il faut le poser en ligne de commande, sous la
	 * forme -ini:Engine:[ConsoleVariables]:awg.Semis=0
	 */
	static int32 GSemis = 1;
	static FAutoConsoleVariableRef CVarSemis(
		TEXT("awg.Semis"), GSemis,
		TEXT("1 = l'arene est habillee (oyat, galets, bois flotte, coquillages)"));

	constexpr const TCHAR* DossierProps = TEXT("/Game/AWG/Arene/Props/");

	/**
	 * Un point ou l'oyat pousse : sur les dunes, cote terre, a bonne distance
	 * de la frange humide. On tire au sort et on REJETTE ce qui ne convient
	 * pas, plutot que de chercher une parametrisation savante du domaine :
	 * la condition est lisible, et c'est elle qu'on relira dans six mois.
	 */
	bool TirerDune(FRandomStream& Alea, FVector& Sortie)
	{
		for (int32 Essai = 0; Essai < 40; ++Essai)
		{
			const float Angle = Alea.FRandRange(0.f, 2.f * PI);
			const float Rayon = Alea.FRandRange(AWGTerrain::Rayon + 150.f, 4200.f);
			const FVector P(FMath::Cos(Angle) * Rayon, FMath::Sin(Angle) * Rayon, 0.f);
			if (P.Y < AWGTerrain::RivageY(P.X) + 500.f)
			{
				continue;      // dans l'eau, ou sur le sable mouille
			}
			Sortie = P;
			return true;
		}
		return false;
	}

	/** Galets : autour de l'arene, jamais dans le lagon. */
	bool TirerGalet(FRandomStream& Alea, FVector& Sortie)
	{
		for (int32 Essai = 0; Essai < 40; ++Essai)
		{
			const float Angle = Alea.FRandRange(0.f, 2.f * PI);
			const float Rayon = Alea.FRandRange(AWGTerrain::Rayon + 120.f, 3800.f);
			const FVector P(FMath::Cos(Angle) * Rayon, FMath::Sin(Angle) * Rayon, 0.f);
			if (P.Y < AWGTerrain::RivageY(P.X))
			{
				continue;
			}
			Sortie = P;
			return true;
		}
		return false;
	}

	/**
	 * Bois flotte : le long du rivage, mais HORS de l'aire de jeu. Un rondin
	 * fait un metre cinquante ; pose sur le terrain de combat il servirait de
	 * mur invisible au moment ou un combattant recule.
	 */
	bool TirerRive(FRandomStream& Alea, FVector& Sortie)
	{
		for (int32 Essai = 0; Essai < 40; ++Essai)
		{
			const float X = Alea.FRandRange(-3200.f, 3200.f);
			const float Y = AWGTerrain::RivageY(X) + Alea.FRandRange(-140.f, 260.f);
			const float D = FMath::Sqrt(X * X + Y * Y);
			if (D < AWGTerrain::Rayon + 120.f || D > 3600.f)
			{
				continue;
			}
			Sortie = FVector(X, Y, 0.f);
			return true;
		}
		return false;
	}

	/**
	 * Coquillages : DANS l'aire de jeu, cote sable. Ce sont les seuls objets
	 * poses sur le terrain de combat, et c'est possible parce qu'ils sont
	 * minuscules et sans collision — ils habillent le sol sous les pieds sans
	 * rien pouvoir gener.
	 */
	bool TirerSableDeJeu(FRandomStream& Alea, FVector& Sortie)
	{
		for (int32 Essai = 0; Essai < 40; ++Essai)
		{
			const float Angle = Alea.FRandRange(0.f, 2.f * PI);
			const float Rayon = Alea.FRandRange(200.f, AWGTerrain::Rayon - 60.f);
			const FVector P(FMath::Cos(Angle) * Rayon, FMath::Sin(Angle) * Rayon, 0.f);
			if (AWGTerrain::SolEn(P) != EAWGSol::Sable
				|| P.Y < AWGTerrain::RivageY(P.X) + 60.f)
			{
				continue;
			}
			Sortie = P;
			return true;
		}
		return false;
	}
}

AAWGSemisArene::AAWGSemisArene()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Racine"));

	auto Creer = [this](const TCHAR* Nom)
	{
		UHierarchicalInstancedStaticMeshComponent* C =
			CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(Nom);
		C->SetupAttachment(RootComponent);
		return C;
	};
	Oyat = Creer(TEXT("Oyat"));
	Galets = Creer(TEXT("Galets"));
	BoisFlotte = Creer(TEXT("BoisFlotte"));
	Coquillages = Creer(TEXT("Coquillages"));
}

void AAWGSemisArene::Preparer(UHierarchicalInstancedStaticMeshComponent* Comp,
	const TCHAR* CheminMaillage, const TCHAR* CheminMateriau,
	bool bCollision, float DistanceDisparition)
{
	if (!Comp)
	{
		return;
	}
	Comp->ClearInstances();
	UStaticMesh* Maillage = LoadObject<UStaticMesh>(nullptr, CheminMaillage);
	if (!Maillage)
	{
		UE_LOG(LogAWG, Warning, TEXT("SEMIS maillage introuvable : %s"), CheminMaillage);
		return;
	}
	Comp->SetStaticMesh(Maillage);
	if (CheminMateriau)
	{
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, CheminMateriau))
		{
			Comp->SetMaterial(0, Mat);
		}
	}
	// Neuf cents ombres portees d'herbe sur une Iris Xe : la scene s'arrete.
	Comp->SetCastShadow(false);
	Comp->SetCollisionProfileName(bCollision
		? TEXT("BlockAll") : TEXT("NoCollision"));
	// LE reglage qui rend le semis abordable. Au-dela de la seconde distance
	// l'instance n'est plus dessinee du tout ; entre les deux elle s'efface.
	Comp->SetCullDistances(
		static_cast<int32>(DistanceDisparition * 0.65f),
		static_cast<int32>(DistanceDisparition));
}

void AAWGSemisArene::Semer()
{
	Comptes.Reset();
	if (!bActif || GSemis == 0)
	{
		for (UHierarchicalInstancedStaticMeshComponent* C :
			{ Oyat.Get(), Galets.Get(), BoisFlotte.Get(), Coquillages.Get() })
		{
			if (C) { C->ClearInstances(); }
		}
		return;
	}

	Preparer(Oyat, TEXT("/Game/AWG/Arene/Props/SM_Prop_Oyat.SM_Prop_Oyat"),
		TEXT("/Game/AWG/Arene/Props/M_AWG_Oyat.M_AWG_Oyat"), false, 6500.f);
	Preparer(Galets, TEXT("/Game/AWG/Arene/Props/SM_Prop_Rocher.SM_Prop_Rocher"),
		TEXT("/Game/Arena/Beach/Materials/M_AWG_RocheV2.M_AWG_RocheV2"), true, 9000.f);
	Preparer(BoisFlotte,
		TEXT("/Game/AWG/Arene/Props/SM_Prop_BoisFlotte.SM_Prop_BoisFlotte"),
		TEXT("/Game/AWG/Arene/Props/M_AWG_BoisFlotte.M_AWG_BoisFlotte"), true, 9000.f);
	Preparer(Coquillages,
		TEXT("/Game/AWG/Arene/Props/SM_Prop_Coquillage.SM_Prop_Coquillage"),
		TEXT("/Game/Arena/Beach/Materials/M_AWG_SandV3.M_AWG_SandV3"), false, 3200.f);

	FRandomStream Alea(Graine);

	struct FFamille
	{
		UHierarchicalInstancedStaticMeshComponent* Comp;
		const TCHAR* Nom;
		int32 Nombre;
		bool (*Tirer)(FRandomStream&, FVector&);
		float EchelleMin;
		float EchelleMax;
	};
	const FFamille Familles[] = {
		{ Oyat,        TEXT("Oyat"),        900, &TirerDune,        0.8f, 1.9f },
		{ Galets,      TEXT("Galets"),       70, &TirerGalet,       0.9f, 2.8f },
		{ BoisFlotte,  TEXT("BoisFlotte"),   34, &TirerRive,        0.8f, 1.6f },
		{ Coquillages, TEXT("Coquillages"), 190, &TirerSableDeJeu,  0.7f, 1.4f },
	};

	for (const FFamille& F : Familles)
	{
		if (!F.Comp || !F.Comp->GetStaticMesh())
		{
			continue;
		}
		int32 Poses = 0;
		for (int32 i = 0; i < F.Nombre; ++i)
		{
			FVector P;
			if (!F.Tirer(Alea, P))
			{
				continue;
			}
			const float S = Alea.FRandRange(F.EchelleMin, F.EchelleMax);
			const FTransform T(
				FRotator(0.f, Alea.FRandRange(0.f, 360.f), 0.f), P,
				FVector(S, S, S * Alea.FRandRange(0.85f, 1.2f)));
			F.Comp->AddInstance(T);
			++Poses;
		}
		Comptes.Add(FName(F.Nom), Poses);
	}

	UE_LOG(LogAWG, Warning,
		TEXT("SEMIS oyat=%d galets=%d bois=%d coquillages=%d"),
		Comptes.FindRef(TEXT("Oyat")), Comptes.FindRef(TEXT("Galets")),
		Comptes.FindRef(TEXT("BoisFlotte")), Comptes.FindRef(TEXT("Coquillages")));
}

void AAWGSemisArene::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Semer();
}
