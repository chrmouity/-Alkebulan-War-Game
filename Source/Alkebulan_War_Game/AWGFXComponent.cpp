#include "AWGFXComponent.h"
#include "TimerManager.h"
#include "Engine/World.h"
#include "UObject/UObjectIterator.h"
#include "Materials/MaterialInstance.h"
#include "Alkebulan_War_Game.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/AnimSequenceBase.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/MeshComponent.h"
#include "Engine/Texture2D.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Character.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

namespace AWGNiagara
{
	// The free packs are the base layer now: professional systems, adapted —
	// never rebuilt. Loaded lazily so a missing pack degrades gracefully.
	static UNiagaraSystem* Load(const TCHAR* Path)
	{
		return LoadObject<UNiagaraSystem>(nullptr, Path);
	}
	static UNiagaraSystem* DirtHit()
	{
		// Copie de diagnostic dont les Sprite Renderers pointent sur notre variante
		// de materiau. Le systeme du pack n'est ni modifie ni supprime : on retombe
		// dessus si la copie est absente.
		if (UNiagaraSystem* Copie = Load(TEXT("/Game/AWG/Duplicated/NS_AWG_Dirt_Explosion_Small_DIAGNOSTIC.NS_AWG_Dirt_Explosion_Small_DIAGNOSTIC")))
		{
			return Copie;
		}
		return Load(TEXT("/Game/NiagaraExamples/FX_Explosions/NS_Dirt_Explosion_Small.NS_Dirt_Explosion_Small"));
	}
	static UNiagaraSystem* MagicWind(const TCHAR* Nom)
	{
		// Systemes du pack Wind VFX, dupliques dans /Game/AWG/VFX.
		return Load(*FString::Printf(
			TEXT("/Game/AWG/VFX/NS_AWG_W_%s.NS_AWG_W_%s"), Nom, Nom));
	}

	static UNiagaraSystem* MagicWater(const TCHAR* Nom)
	{
		// Systemes du pack MAGIC WATER, dupliques dans /Game/AWG/VFX.
		return Load(*FString::Printf(
			TEXT("/Game/AWG/VFX/NS_AWG_MW_%s.NS_AWG_MW_%s"), Nom, Nom));
	}

	static UNiagaraSystem* FireLava(const TCHAR* Nom)
	{
		// Systemes du pack FIRE AND LAVA, dupliques dans /Game/AWG/VFX.
		// Pouvoirs de BurnPanthera EXCLUSIVEMENT (jamais MAGIC WATER pour elle).
		return Load(*FString::Printf(
			TEXT("/Game/AWG/VFX/NS_AWG_FL_%s.NS_AWG_FL_%s"), Nom, Nom));
	}

	/**
	 * Le pack propre a BurnPanthera : memes emetteurs que FIRE AND LAVA —
	 * la regle du projet impose que tout ce qui s'affiche vienne des packs
	 * autorises — mais re-habilles avec SES materiaux, a la palette relevee
	 * dans la reference de Rôshi (coeur 0,99/0,97/0,63, flamme 0,91/0,70/0,27).
	 * On retombe sur le pack d'origine si l'asset manque : jamais d'ecran vide.
	 */
	static UNiagaraSystem* PackBurn(const TCHAR* Chemin, const TCHAR* Secours)
	{
		if (UNiagaraSystem* S = Load(Chemin))
		{
			return S;
		}
		return FireLava(Secours);
	}

	static UNiagaraSystem* FluidSplash()
	{
		// Vraie simulation FLIP 2D (Niagara Fluids) : ecoulement, pression,
		// eclaboussures physiques. Copie du plugin dans /Game/AWG.
		return Load(TEXT("/Game/AWG/VFX/NS_AWG_Fluide_Splash.NS_AWG_Fluide_Splash"));
	}

	static UNiagaraSystem* WindSlash()
	{
		// Copie AWG : trail re-parente sur le master additif. C'etait LUI
		// l'eventail noir (rayon 2617 par instance, instances accumulees).
		if (UNiagaraSystem* Notre = Load(TEXT("/Game/AWG/VFX/NS_AWG_Wind_Slash.NS_AWG_Wind_Slash")))
		{
			return Notre;
		}
		return Load(TEXT("/Game/AWG/VFX/NS_AWG_Wind_Slash.NS_AWG_Wind_Slash"));   // copie assainie
	}
	static UNiagaraSystem* WindWhirlwind()
	{
		return Load(TEXT("/Game/AWG/VFX/NS_AWG_W_Whirlwind.NS_AWG_W_Whirlwind"));   // copie assainie
	}
	static UNiagaraSystem* WindBurst()
	{
		return Load(TEXT("/Game/AWG/VFX/NS_AWG_W_Burst.NS_AWG_W_Burst"));   // copie assainie
	}
	static UNiagaraSystem* WindTornado()
	{
		return Load(TEXT("/Game/AWG/VFX/NS_AWG_W_Tornado.NS_AWG_W_Tornado"));   // copie assainie
	}
	static UNiagaraSystem* WindExplosion()
	{
		return Load(TEXT("/Game/AWG/VFX/NS_AWG_W_Explosion.NS_AWG_W_Explosion"));
	}
}

namespace AWGFX
{
	/** Sockets energy clings to, in strike-priority order. */
	static const FName Limbs[] = { TEXT("r_hand"), TEXT("l_hand"), TEXT("r_foot"), TEXT("l_foot") };
	static const int32 NumLimbs = UE_ARRAY_COUNT(Limbs);

	/** Fallbacks for skeletons that use different naming. */
	static const FName LimbAlts[][3] = {
		{ TEXT("RightHand"), TEXT("hand_r"), TEXT("righthand") },
		{ TEXT("LeftHand"),  TEXT("hand_l"), TEXT("lefthand") },
		{ TEXT("RightFoot"), TEXT("foot_r"), TEXT("rightfoot") },
		{ TEXT("LeftFoot"),  TEXT("foot_l"), TEXT("leftfoot") },
	};

	static constexpr int32 MaxMotes = 420;
	static constexpr int32 MaxClones = 6;

	/** A fighter is 180cm. The apparition should loom without hiding the fight. */
	static constexpr float ApparitionTargetHeight = 320.f;
	/** The coiling creature reads best a little taller than the fighter. */
	static constexpr float CoilTargetHeight = 230.f;

	/** Uniform scale that fits a mesh's longest axis to TargetSize. */
	static float FitFromBounds(const FBoxSphereBounds& B, float TargetSize)
	{
		const float Longest = FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z) * 2.f;
		return (Longest > 1.f) ? TargetSize / Longest : 1.f;
	}

	static float FitScale(const UStaticMesh* Mesh, float TargetSize)
	{
		return Mesh ? FitFromBounds(Mesh->GetBounds(), TargetSize) : 1.f;
	}

	static float FitScale(const USkeletalMesh* Mesh, float TargetSize)
	{
		return Mesh ? FitFromBounds(Mesh->GetBounds(), TargetSize) : 1.f;
	}
}

UMaterialInterface* UAWGFXComponent::LoadEnergyMaterial()
{
	// Authored by the asset pipeline; falls back to an engine material so the
	// effects still show (untinted) if the pipeline has not run yet.
	static const TCHAR* Paths[] = {
		TEXT("/Game/FX/Materials/M_AWG_EnergyLitV2.M_AWG_EnergyLitV2"),
		TEXT("/Game/FX/Materials/M_AWG_EnergyLit.M_AWG_EnergyLit"),
		TEXT("/Game/FX/Materials/M_AWG_EnergyV3.M_AWG_EnergyV3"),
		TEXT("/Game/FX/Materials/M_AWG_EnergyV2.M_AWG_EnergyV2"),
		TEXT("/Game/FX/Materials/M_AWG_Energy.M_AWG_Energy"),
		TEXT("/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial"),
		TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"),
	};
	for (const TCHAR* P : Paths)
	{
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, P))
		{
			return M;
		}
	}
	return nullptr;
}

UMaterialInterface* UAWGFXComponent::LoadCreatureMaterial()
{
	// V2 samples the authored texture pack (flow streaks, foam bands, caustics,
	// wind ribbons) — crisp AAA shapes instead of soft runtime noise.
	static const TCHAR* Paths[] = {
		// Additive toon skin: measured in game, the previous translucent-lit skin
		// rendered the creature as a solid black mass covering the arena.
		TEXT("/Game/FX/Materials/M_AWG_CreatureToon.M_AWG_CreatureToon"),
		TEXT("/Game/FX/Materials/M_AWG_ToonFXV1.M_AWG_ToonFXV1"),
		TEXT("/Game/FX/Materials/M_AWG_CreatureV2.M_AWG_CreatureV2"),
		TEXT("/Game/FX/Materials/M_AWG_CreatureV1.M_AWG_CreatureV1"),
	};
	for (const TCHAR* P : Paths)
	{
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, P))
		{
			return M;
		}
	}
	return LoadEnergyMaterial();
}

UAWGFXComponent::UAWGFXComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics; // follow the animated pose
	bWantsInitializeComponent = true;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sphere.Succeeded())
	{
		SphereMesh = Sphere.Object;
	}
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	if (Plane.Succeeded())
	{
		PlaneMesh = Plane.Object;
	}
}

namespace AWGFX
{
	// Reglages d'effets pilotables depuis la console, sans recompilation.
	//
	// Masquage RETIRE sur decision de Chris : on n'eteint aucun effet de pack,
	// on corrige le rendu par Material Instance chez nous (voir BUGS_OUVERTS.md).
	// awg.Inventaire a nomme les responsables des plaques noires : NS_Wind_Slash
	// (materiau M_Wind_Slash, translucide unlit) et NS_Dirt_Explosion_Small.
	// On les coupe le temps de la passe visuelle, pour disposer d'une image
	// jugeable. Remettre les variables a 0 rejoue les effets et le bug.
	// Note conservee du raisonnement precedent :
	// Leurs plaques sombres venaient de deux causes identifiees par inventaire :
	// les materiaux de refraction (translucides sans emission) et l'absence de
	// SkyLight, qui laissait au noir toute matiere eclairee hors du soleil. Les
	// deux sont corrigees cote assets, pas en eteignant les effets.
	// Ces interrupteurs restent la pour isoler un effet suspect en direct.
	// Mesure en capture : la fumee du pack rend en gris tres sombre sous
	// l'exposition verrouillee du jeu et couvre le sable. Coupee par defaut ;
	// awg.SansPoussiere 0 la remet pour comparaison.
	static bool bDiagSansPoussiere = true;
	static FAutoConsoleVariableRef CVarSansPoussiere(
		TEXT("awg.SansPoussiere"), bDiagSansPoussiere,
		TEXT("1 = ne pas jouer l'explosion de poussiere aux impacts"));
	static bool bDiagSansVent = false;
	static FAutoConsoleVariableRef CVarSansVent(
		TEXT("awg.SansVent"), bDiagSansVent,
		TEXT("1 = ne pas jouer les rafales/slashes de vent Niagara"));
	static bool bDiagSansApparition = false;
	static FAutoConsoleVariableRef CVarSansApparition(
		TEXT("awg.SansApparition"), bDiagSansApparition,
		TEXT("1 = ne pas afficher la creature d'apparition (leviathan / panthere)"));
	// Le compagnon qui planait a cote du combattant est desactive par defaut :
	// la creature ne doit apparaitre que lancee sur l'adversaire.
	static bool bCompagnonFlottant = false;
	static FAutoConsoleVariableRef CVarCompagnon(
		TEXT("awg.CompagnonFlottant"), bCompagnonFlottant,
		TEXT("1 = reafficher la creature qui plane a cote du combattant"));
	static bool bDiagSansTourbillon = false;
	static FAutoConsoleVariableRef CVarSansTourbillon(
		TEXT("awg.SansTourbillon"), bDiagSansTourbillon,
		TEXT("1 = ne pas attacher le tourbillon d'aura"));
	// La trainee de membre de BurnPanthera existe et crache (mesure du 07/09 :
	// 18 a 36 particules pendant le coup), mais elle ne se lit pas encore a
	// l'ecran. Tant que ce n'est pas tranche en jeu, la lame posee devant elle
	// RESTE : sinon on lui retire ce qui se voit sans rien donner en echange.
	static bool bTraineeMembre = false;
	static FAutoConsoleVariableRef CVarTraineeMembre(
		TEXT("awg.TraineeMembre"), bTraineeMembre,
		TEXT("1 = la trainee de membre remplace la lame posee devant le combattant"));
	bool TraineeMembreActive() { return bTraineeMembre; }

	// Inventaire a la demande : liste tout mesh visible du jeu avec son materiau.
	// Sert a nommer precisement un element fautif au lieu de le deviner.
	static void Inventaire()
	{
		int32 n = 0;
		// Itere sur UPrimitiveComponent et non UMeshComponent : UNiagaraComponent
		// n'est PAS un mesh, l'inventaire etait donc aveugle aux effets Niagara.
		for (TObjectIterator<UPrimitiveComponent> It; It; ++It)
		{
			UPrimitiveComponent* C = *It;
			if (!C || !C->GetWorld() || C->GetWorld()->WorldType != EWorldType::Game)
			{
				continue;
			}
			if (!C->IsVisible() || !C->GetOwner())
			{
				continue;
			}
			const FVector L = C->GetComponentLocation();
			const TCHAR* Etat = C->GetOwner()->IsActorBeingDestroyed()
				? TEXT("EN DESTRUCTION") : TEXT("vivant");

			// Un systeme Niagara n'a pas de materiau de slot : on nomme le systeme.
			if (UNiagaraComponent* NC = Cast<UNiagaraComponent>(C))
			{
				UNiagaraSystem* Sys = NC->GetAsset();
				UE_LOG(LogAWG, Warning,
					TEXT("INV rayon=%8.0f NIAGARA %s | systeme=%s | proprio=%s (%s) | actif=%d | pos=(%.0f,%.0f,%.0f)"),
					C->Bounds.SphereRadius,
					*NC->GetName(), Sys ? *Sys->GetName() : TEXT("-"),
					*C->GetOwner()->GetName(), Etat, NC->IsActive() ? 1 : 0,
					L.X, L.Y, L.Z);
				++n;
				continue;
			}

			UMaterialInterface* M = C->GetMaterial(0);
			UMaterialInterface* Base = M;
			while (UMaterialInstance* MI = Cast<UMaterialInstance>(Base))
			{
				Base = MI->Parent;
			}
			UE_LOG(LogAWG, Warning,
				TEXT("INV rayon=%8.0f %s %s | proprio=%s (%s) | pos=(%.0f,%.0f,%.0f) | mat=%s | base=%s"),
				C->Bounds.SphereRadius, *C->GetClass()->GetName(),
				*C->GetName(), *C->GetOwner()->GetName(), Etat,
				L.X, L.Y, L.Z,
				M ? *M->GetName() : TEXT("-"), Base ? *Base->GetName() : TEXT("-"));
			++n;
		}
		UE_LOG(LogAWG, Warning, TEXT("INV total=%d"), n);
	}
	static FAutoConsoleCommand CmdInventaire(
		TEXT("awg.Inventaire"),
		TEXT("liste les meshes visibles avec leur materiau"),
		FConsoleCommandDelegate::CreateStatic(&Inventaire));

	// Measured in game: a Niagara system at attack scale casts a shadow wide
	// enough to black out the entire arena floor, which reads as a rendering
	// fault. Effects light the scene, they never darken it.
	// Substitution de materiau AU NIVEAU DU COMPOSANT : le systeme Niagara du pack
	// et ses materiaux d'origine ne sont jamais modifies. On remplace seulement,
	// a l'execution, le slot fautif par notre copie corrigee.
	static bool bVentSubstitution = true;
	static FAutoConsoleVariableRef CVarVentSub(
		TEXT("awg.VentSubstitution"), bVentSubstitution,
		TEXT("1 = utiliser notre copie corrigee du materiau de slash, 0 = celui du pack"));

	// Les slots de materiau d'un composant Niagara n'existent pas encore a
	// l'instant du spawn (mesure : GetNumMaterials() renvoie 0). Les renderers
	// sont construits a l'activation, donc on substitue a la frame suivante.
	static void AppliquerSubstitution(UNiagaraComponent* C)
	{
		if (!C)
		{
			return;
		}
		static UMaterialInterface* Notre = nullptr;
		if (!Notre)
		{
			Notre = LoadObject<UMaterialInterface>(nullptr,
				TEXT("/Game/AWG/Duplicated/MI_AWG_Wind_Slash_Refraction_fromPack.MI_AWG_Wind_Slash_Refraction_fromPack"));
		}
		if (!Notre)
		{
			UE_LOG(LogAWG, Warning, TEXT("VENT: copie corrigee introuvable"));
			return;
		}
		const int32 N = C->GetNumMaterials();
		UE_LOG(LogAWG, Warning, TEXT("VENT: %d slot(s) sur le composant"), N);
		for (int32 i = 0; i < N; ++i)
		{
			UMaterialInterface* Vu = C->GetMaterial(i);
			UE_LOG(LogAWG, Warning, TEXT("VENT: slot %d = %s"), i,
				Vu ? *Vu->GetName() : TEXT("(vide)"));
			UMaterialInterface* M = C->GetMaterial(i);
			if (M && M->GetName().Contains(TEXT("Wind_Slash_Refraction")))
			{
				C->SetMaterial(i, Notre);
				UE_LOG(LogAWG, Warning,
					TEXT("VENT: slot %d %s -> %s"), i, *M->GetName(), *Notre->GetName());
			}
		}
	}

	// Test comparatif des variantes de fumee (voir DUPLICATIONS.md).
	// 0 = instance du pack, 1 = variante A (faux eclairage), 2 = variante B.
	static int32 GFumeeVariante = 1;
	static FAutoConsoleVariableRef CVarFumee(
		TEXT("awg.FumeeVariante"), GFumeeVariante,
		TEXT("0 = pack, 1 = variante A (faux eclairage), 2 = variante B (eclairage reel)"));

	static void AppliquerFumee(UNiagaraComponent* C)
	{
		if (!C || GFumeeVariante == 0)
		{
			return;
		}
		const TCHAR* Chemin = (GFumeeVariante == 1)
			? TEXT("/Game/AWG/Materials/VFX/MI_AWG_ExplosionRoil_VarianteA.MI_AWG_ExplosionRoil_VarianteA")
			: TEXT("/Game/AWG/Materials/VFX/MI_AWG_ExplosionRoil_VarianteB.MI_AWG_ExplosionRoil_VarianteB");
		UMaterialInterface* Notre = LoadObject<UMaterialInterface>(nullptr, Chemin);
		if (!Notre)
		{
			UE_LOG(LogAWG, Warning, TEXT("FUMEE: variante introuvable %s"), Chemin);
			return;
		}
		TArray<FName> Noms = C->GetMaterialSlotNames();
		const int32 N = C->GetNumMaterials();
		UE_LOG(LogAWG, Warning, TEXT("FUMEE: %d slot(s), %d nom(s) de slot"), N, Noms.Num());
		for (const FName& Nom : Noms)
		{
			UE_LOG(LogAWG, Warning, TEXT("FUMEE: slot nomme '%s'"), *Nom.ToString());
		}
		for (int32 i = 0; i < N; ++i)
		{
			UMaterialInterface* M = C->GetMaterial(i);
			UE_LOG(LogAWG, Warning, TEXT("FUMEE: slot %d = %s"), i,
				M ? *M->GetName() : TEXT("(vide)"));
			if (M && M->GetName().Contains(TEXT("ExplosionRoil")))
			{
				C->SetMaterial(i, Notre);
				UE_LOG(LogAWG, Warning, TEXT("FUMEE: slot %d -> %s"), i, *Notre->GetName());
			}
		}
	}

	static UNiagaraComponent* SubstituerFumee(UNiagaraComponent* C)
	{
		if (!C)
		{
			return C;
		}
		TWeakObjectPtr<UNiagaraComponent> Faible(C);
		if (UWorld* W = C->GetWorld())
		{
			W->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateLambda(
				[Faible]() { if (UNiagaraComponent* NC = Faible.Get()) { AppliquerFumee(NC); } }));
		}
		return C;
	}

	static UNiagaraComponent* SubstituerVent(UNiagaraComponent* C)
	{
		if (!C || !bVentSubstitution)
		{
			return C;
		}
		TWeakObjectPtr<UNiagaraComponent> Faible(C);
		if (UWorld* W = C->GetWorld())
		{
			W->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateLambda(
				[Faible]()
				{
					if (UNiagaraComponent* NC = Faible.Get())
					{
						AppliquerSubstitution(NC);
					}
				}));
		}
		return C;
	}

	// Les systemes du pack bouclent sans fin : spawnes "au monde", ils
	// s'accumulaient par dizaines (mesure : 12+ NS_Wind_Slash actifs, proprietaire
	// WorldSettings). On borne la vie de chaque instance ponctuelle.
	static UNiagaraComponent* Ephemere(UNiagaraComponent* C, float Secondes)
	{
		if (C)
		{
			if (UWorld* W = C->GetWorld())
			{
				TWeakObjectPtr<UNiagaraComponent> Faible(C);
				FTimerHandle H;
				W->GetTimerManager().SetTimer(H, FTimerDelegate::CreateLambda(
					[Faible]()
					{
						if (UNiagaraComponent* NC = Faible.Get())
						{
							NC->Deactivate();
							NC->DestroyComponent();
						}
					}), Secondes, false);
			}
		}
		return C;
	}

	static UNiagaraComponent* NoShadow(UNiagaraComponent* C)
	{
		if (C)
		{
			C->SetCastShadow(false);
		}
		return C;
	}
}

void UAWGFXComponent::BeginPlay()
{
	Super::BeginPlay();
	EnergyMaterial = LoadEnergyMaterial();
	CardMaterial = LoadObject<UMaterialInterface>(nullptr,
		TEXT("/Game/FX/Materials/M_AWG_CarteAdditive.M_AWG_CarteAdditive"));
	UE_LOG(LogAWG, Warning, TEXT("FX cartes: materiau additif %s"),
		CardMaterial ? TEXT("charge") : TEXT("ABSENT (repli translucide)"));
	LastLimbPos.SetNumZeroed(AWGFX::NumLimbs);
	CroissantMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/FX/Cards/SM_Croissant.SM_Croissant"));
	ArcSheetMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/FX/Cards/SM_ArcSheet.SM_ArcSheet"));
	EtoileMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/FX/Cards/SM_Etoile.SM_Etoile"));
}

void UAWGFXComponent::SpawnCard(const FVector& Loc, const FRotator& Rot,
	const FVector& StartScale, const FVector& EndScale, float Life,
	const FLinearColor& Color, UStaticMesh* Mesh, const FVector& Velocity,
	float SpinRate)
{
	// DESACTIVE (exclusivite des packs, demande de Chris) : les cartes
	// blanches pointues modelisees en code n'existent plus.
	return;
}

void UAWGFXComponent::Configure(const FAWGElementFX& InFX)
{
	FX = InFX;

	// Water churns slowly and heavily; wind rips past. Same material, different
	// flow rate, so the two elements never read the same.
	FlowSpeed = (FX.Element == EAWGElement::Wind) ? 2.40f : 0.85f;

	// Say plainly which visual each power is actually using, so a power that
	// silently falls back to the rigid prop is visible in the log instead of
	// being mistaken for a bad-looking animation.
	UE_LOG(LogAWG, Warning,
		TEXT("FX[%s] element=%d | apparition: skel=%s anim=%s static=%s | coil: skel=%s anim=%s static=%s | projectile: skel=%s anim=%s"),
		*GetOwner()->GetName(), (int32)FX.Element,
		FX.ApparitionSkel ? *FX.ApparitionSkel->GetName() : TEXT("-"),
		FX.ApparitionAnim ? *FX.ApparitionAnim->GetName() : TEXT("-"),
		FX.ApparitionMesh ? *FX.ApparitionMesh->GetName() : TEXT("-"),
		FX.CoilSkel ? *FX.CoilSkel->GetName() : TEXT("-"),
		FX.CoilAnim ? *FX.CoilAnim->GetName() : TEXT("-"),
		FX.CoilMesh ? *FX.CoilMesh->GetName() : TEXT("-"),
		FX.ProjectileSkel ? *FX.ProjectileSkel->GetName() : TEXT("-"),
		FX.ProjectileAnim ? *FX.ProjectileAnim->GetName() : TEXT("-"));

	// Prefer the rigged, self-animating version of each power.
	if (FX.ApparitionSkel && !ApparitionSkelComp)
	{
		UMaterialInstanceDynamic* MID = nullptr;
		ApparitionSkelComp = MakeAnimatedVisual(FX.ApparitionSkel, FX.ApparitionAnim, MID);
		ApparitionMID = MID;
		ApparitionFitScale = AWGFX::FitScale(FX.ApparitionSkel, AWGFX::ApparitionTargetHeight);
	}
	if (FX.CoilSkel && !CoilSkelComp)
	{
		UMaterialInstanceDynamic* MID = nullptr;
		CoilSkelComp = MakeAnimatedVisual(FX.CoilSkel, FX.CoilAnim, MID);
		CoilMID = MID;
		CoilFitScale = AWGFX::FitScale(FX.CoilSkel, AWGFX::CoilTargetHeight);
	}

	// Apparition (giant creature at full chakra) — hidden until triggered.
	if (!ApparitionSkelComp && FX.ApparitionMesh && !ApparitionComp)
	{
		ApparitionComp = NewObject<UStaticMeshComponent>(GetOwner());
		ApparitionComp->SetupAttachment(this);
		ApparitionComp->RegisterComponent();
		ApparitionComp->SetStaticMesh(FX.ApparitionMesh);
		ApparitionFitScale = AWGFX::FitScale(FX.ApparitionMesh, AWGFX::ApparitionTargetHeight);
		ApparitionComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ApparitionComp->SetCastShadow(false);
		ApparitionComp->SetVisibility(false);
		// Mesure en jeu : EnergyMaterial est translucide LIT avec Opacity a 1 ; sur
		// un mesh de cette taille il peint une masse noire. La peau de creature
		// additive donne la meme lecture de volume sans pouvoir produire du noir.
		if (UMaterialInterface* Peau = LoadCreatureMaterial())
		{
			ApparitionMID = UMaterialInstanceDynamic::Create(Peau, this);
			ApparitionMID->SetVectorParameterValue(TEXT("Color"), FX.Color);
			ApparitionMID->SetScalarParameterValue(TEXT("FlowSpeed"), FlowSpeed);
			ApparitionMID->SetScalarParameterValue(TEXT("Foam"), FX.Element == EAWGElement::Water ? 1.f : 0.28f);
			ApparitionMID->SetScalarParameterValue(TEXT("Refract"), FX.Element == EAWGElement::Water ? 0.65f : 0.12f);
			ApparitionMID->SetScalarParameterValue(TEXT("EmissiveNits"), 514.f);
			for (int32 i = 0; i < ApparitionComp->GetNumMaterials(); ++i)
			{
				ApparitionComp->SetMaterial(i, ApparitionMID);
			}
		}
	}

	// Coil (sea-dragon wrapping the fighter while charging).
	if (!CoilSkelComp && FX.CoilMesh && !CoilComp)
	{
		CoilComp = NewObject<UStaticMeshComponent>(GetOwner());
		CoilComp->SetupAttachment(this);
		CoilComp->RegisterComponent();
		CoilComp->SetStaticMesh(FX.CoilMesh);
		CoilFitScale = AWGFX::FitScale(FX.CoilMesh, AWGFX::CoilTargetHeight);
		CoilComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		CoilComp->SetCastShadow(false);
		CoilComp->SetVisibility(false);
		// Mesure en jeu : EnergyMaterial est translucide LIT avec Opacity a 1 ; sur
		// un mesh de cette taille il peint une masse noire. La peau de creature
		// additive donne la meme lecture de volume sans pouvoir produire du noir.
		if (UMaterialInterface* Peau = LoadCreatureMaterial())
		{
			CoilMID = UMaterialInstanceDynamic::Create(Peau, this);
			CoilMID->SetVectorParameterValue(TEXT("Color"), FX.Color);
			CoilMID->SetScalarParameterValue(TEXT("FlowSpeed"), FlowSpeed);
			CoilMID->SetScalarParameterValue(TEXT("Foam"), FX.Element == EAWGElement::Water ? 1.f : 0.28f);
			CoilMID->SetScalarParameterValue(TEXT("Refract"), FX.Element == EAWGElement::Water ? 0.65f : 0.12f);
			CoilMID->SetScalarParameterValue(TEXT("EmissiveNits"), 514.f);
			for (int32 i = 0; i < CoilComp->GetNumMaterials(); ++i)
			{
				CoilComp->SetMaterial(i, CoilMID);
			}
		}
	}
}



UTexture2D* UAWGFXComponent::FindBaseColour(UMaterialInterface* Mat)
{
	if (!Mat)
	{
		return nullptr;
	}
	TArray<UTexture*> Used;
	Mat->GetUsedTextures(Used, EMaterialQualityLevel::Num, true, ERHIFeatureLevel::Num, true);
	UTexture2D* Best = nullptr;
	int64 BestArea = 0;
	for (UTexture* T : Used)
	{
		UTexture2D* T2 = Cast<UTexture2D>(T);
		// Base colour is the sRGB map; normals and packed ORM are linear.
		if (!T2 || !T2->SRGB)
		{
			continue;
		}
		const int64 Area = (int64)T2->GetSizeX() * (int64)T2->GetSizeY();
		if (Area > BestArea)
		{
			BestArea = Area;
			Best = T2;
		}
	}
	return Best;
}

void UAWGFXComponent::ApplyEnergySkin(UMeshComponent* Comp, UMaterialInterface* Energy,
	const FLinearColor& Colour, float InFlowSpeed, bool bWater,
	UMaterialInstanceDynamic*& OutMID, float TexAmount, float EmissiveNits)
{
	if (!Comp || !Energy)
	{
		return;
	}
	// Read the artwork off slot 0 BEFORE overwriting anything.
	UTexture2D* Base = FindBaseColour(Comp->GetMaterial(0));

	OutMID = UMaterialInstanceDynamic::Create(Energy, Comp);
	OutMID->SetVectorParameterValue(TEXT("Color"), Colour);
	OutMID->SetScalarParameterValue(TEXT("FlowSpeed"), InFlowSpeed);
	OutMID->SetScalarParameterValue(TEXT("Foam"), bWater ? 1.f : 0.28f);
	OutMID->SetScalarParameterValue(TEXT("Refract"), bWater ? 0.65f : 0.12f);
	// Large surfaces at full emissive read as white blobs in daylight;
	// only the small droplets earn the hot values.
	OutMID->SetScalarParameterValue(TEXT("EmissiveNits"), EmissiveNits);

	// Storm-style pattern per element: scalloped water bands stream down the
	// serpent, calligraphic ribbon strokes race around the storm-cat.
	{
		const TCHAR* PatPath = bWater
			? TEXT("/Game/FX/Textures/T_ZigzagScroll.T_ZigzagScroll")
			: TEXT("/Game/FX/Textures/T_RibbonStrokes.T_RibbonStrokes");
		if (UTexture2D* Pat = LoadObject<UTexture2D>(nullptr, PatPath))
		{
			OutMID->SetTextureParameterValue(TEXT("PatternTex"), Pat);
		}
		OutMID->SetVectorParameterValue(TEXT("AccentColor"),
			FLinearColor(0.97f, 0.99f, 1.f, 1.f));
		// Wind body: denser stroke coverage and a hotter white so the storm-cat
		// stays BLANC PUR at any distance instead of greying out over the sky.
		OutMID->SetScalarParameterValue(TEXT("UVTile"), bWater ? 1.0f : 1.45f);
		if (!bWater)
		{
			OutMID->SetScalarParameterValue(TEXT("EmissiveNits"), 750.f);
		}
	}
	if (Base)
	{
		OutMID->SetTextureParameterValue(TEXT("BaseTex"), Base);
		OutMID->SetScalarParameterValue(TEXT("TexAmount"), TexAmount);
	}
	for (int32 i = 0; i < Comp->GetNumMaterials(); ++i)
	{
		Comp->SetMaterial(i, OutMID);
	}
}

USkeletalMeshComponent* UAWGFXComponent::MakeAnimatedVisual(USkeletalMesh* Mesh,
	UAnimSequenceBase* Anim, UMaterialInstanceDynamic*& OutMID)
{
	if (!Mesh || AWGFX::bDiagSansApparition)
	{
		return nullptr;
	}
	USkeletalMeshComponent* Comp = NewObject<USkeletalMeshComponent>(GetOwner());
	Comp->SetupAttachment(this);
	Comp->RegisterComponent();
	Comp->SetSkeletalMesh(Mesh);
	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// Measured in game: at attack scale the creature's shadow blacks out the whole
	// arena floor, which reads as a rendering fault rather than a shadow.
	Comp->SetCastShadow(false);
	Comp->SetVisibility(false);
	// Keep deforming even when off-screen: these are short, loud effects and a
	// frozen dragon popping back to life is worse than the cost of ticking it.
	Comp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	if (Anim)
	{
		Comp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		Comp->PlayAnimation(Anim, true);   // baked loop from Blender
		UE_LOG(LogAWG, Warning, TEXT("   -> animated visual %s playing %s (%.2fs), mode=%d"),
			*Mesh->GetName(), *Anim->GetName(), Anim->GetPlayLength(),
			(int32)Comp->GetAnimationMode());
	}
	else
	{
		UE_LOG(LogAWG, Warning, TEXT("   -> visual %s has NO animation: it will not deform"),
			*Mesh->GetName());
	}
	// Living-body material: flow UVs stream head-to-tail, waves and dissolve.
	// The element is identified by its physics, not just its colour: water is
	// deep-cored with foam crests; wind is a sand-grey storm that keeps
	// tearing open into ragged energy streams.
	const bool bWater = (FX.Element == EAWGElement::Water);
	const FLinearColor BodyColor = bWater ? FX.Color
		: FLinearColor(0.78f, 0.82f, 0.88f, 1.f);   // tempete claire, pas grise
	ApplyEnergySkin(Comp, LoadCreatureMaterial(), BodyColor, FlowSpeed,
		bWater, OutMID, /*TexAmount=*/0.28f, /*EmissiveNits=*/7200.f);

	// Foam/wind coat: the same skeleton re-skinned 7% larger, driven by the
	// SAME pose, nearly transparent and streaming three times faster — spray
	// racing over the serpent, air ripping around the panther.
	USkeletalMeshComponent* Shell = NewObject<USkeletalMeshComponent>(GetOwner());
	Shell->SetupAttachment(Comp);
	Shell->RegisterComponent();
	Shell->SetSkeletalMesh(Mesh);
	Shell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shell->SetCastShadow(false);
	Shell->SetLeaderPoseComponent(Comp);
	Shell->SetRelativeScale3D(FVector(1.07f));
	Shell->SetVisibility(false);
	if (UMaterialInterface* CM = LoadCreatureMaterial())
	{
		UMaterialInstanceDynamic* SM = UMaterialInstanceDynamic::Create(CM, this);
		SM->SetVectorParameterValue(TEXT("Color"), bWater
			? FLinearColor(0.65f, 0.85f, 1.f, 1.f) : FLinearColor(0.55f, 0.56f, 0.55f, 1.f));
		SM->SetScalarParameterValue(TEXT("Opacity"), 0.12f);
		SM->SetScalarParameterValue(TEXT("FlowSpeed"), FlowSpeed * 3.f);
		SM->SetScalarParameterValue(TEXT("Foam"), 1.2f);
		SM->SetScalarParameterValue(TEXT("EmissiveNits"), 514.f);
		SM->SetScalarParameterValue(TEXT("TexAmount"), 0.f);
		SM->SetScalarParameterValue(TEXT("Dissolve"), 0.30f);
		for (int32 i = 0; i < Shell->GetNumMaterials(); ++i)
		{
			Shell->SetMaterial(i, SM);
		}
	}
	return Comp;
}

USceneComponent* UAWGFXComponent::ApparitionVisual() const
{
	return ApparitionSkelComp ? (USceneComponent*)ApparitionSkelComp : (USceneComponent*)ApparitionComp;
}

USceneComponent* UAWGFXComponent::CoilVisual() const
{
	return CoilSkelComp ? (USceneComponent*)CoilSkelComp : (USceneComponent*)CoilComp;
}

USkeletalMeshComponent* UAWGFXComponent::GetOwnerMesh() const
{
	if (const ACharacter* C = Cast<ACharacter>(GetOwner()))
	{
		return C->GetMesh();
	}
	return GetOwner() ? GetOwner()->FindComponentByClass<USkeletalMeshComponent>() : nullptr;
}

bool UAWGFXComponent::GetLimbLocation(int32 LimbIndex, FVector& Out) const
{
	USkeletalMeshComponent* M = GetOwnerMesh();
	if (!M || !LastLimbPos.IsValidIndex(LimbIndex))
	{
		return false;
	}
	if (M->DoesSocketExist(AWGFX::Limbs[LimbIndex]))
	{
		Out = M->GetSocketLocation(AWGFX::Limbs[LimbIndex]);
		return true;
	}
	for (const FName& Alt : AWGFX::LimbAlts[LimbIndex])
	{
		if (M->DoesSocketExist(Alt))
		{
			Out = M->GetSocketLocation(Alt);
			return true;
		}
	}
	return false;
}

// ------------------------------------------------------------------ motes

FAWGMote* UAWGFXComponent::AcquireMote()
{
	for (FAWGMote& M : Motes)
	{
		if (!M.bActive)
		{
			return &M;
		}
	}
	if (Motes.Num() >= AWGFX::MaxMotes)
	{
		return nullptr; // pool exhausted; drop rather than stall the frame
	}
	FAWGMote NewMote;
	NewMote.Comp = NewObject<UStaticMeshComponent>(GetOwner());
	NewMote.Comp->SetupAttachment(this);
	NewMote.Comp->RegisterComponent();
	NewMote.Comp->SetStaticMesh(SphereMesh);
	NewMote.Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	NewMote.Comp->SetCastShadow(false);
	NewMote.Comp->SetAbsolute(true, true, true); // live in world space
	NewMote.Comp->SetVisibility(false);
	if (EnergyMaterial)
	{
		NewMote.MID = UMaterialInstanceDynamic::Create(EnergyMaterial, this);
		NewMote.Comp->SetMaterial(0, NewMote.MID);
	}
	if (CardMaterial)
	{
		NewMote.CardMID = UMaterialInstanceDynamic::Create(CardMaterial, this);
	}
	Motes.Add(NewMote);
	return &Motes.Last();
}

FAWGMote* UAWGFXComponent::SpawnMote(const FVector& Loc, const FVector& StartScale, const FVector& EndScale,
	float Life, const FLinearColor& Color, const FVector& Velocity, float Gravity,
	float SpinRate, UStaticMesh* Override)
{
	// DESACTIVE (exclusivite des packs) : plus d'eclats/traits proceduraux.
	return nullptr;
}

void UAWGFXComponent::UpdateMotes(float DeltaTime)
{
	for (FAWGMote& M : Motes)
	{
		if (!M.bActive || !M.Comp)
		{
			continue;
		}
		M.Age += DeltaTime;
		const float T = M.Age / M.Life;
		if (T >= 1.f)
		{
			M.bActive = false;
			M.Comp->SetVisibility(false);
			continue;
		}
		M.Velocity.Z -= M.Gravity * DeltaTime;
		M.Comp->AddWorldOffset(M.Velocity * DeltaTime);
		M.Comp->SetWorldScale3D(FMath::Lerp(M.StartScale, M.EndScale, T));
		if (!FMath::IsNearlyZero(M.SpinRate))
		{
			M.Comp->AddLocalRotation(FRotator(0.f, M.SpinRate * DeltaTime, 0.f));
		}
		if (M.MID)
		{
			// Fade out on a curve so the tail lingers, like real spray.
			M.MID->SetScalarParameterValue(TEXT("Opacity"), FMath::Pow(1.f - T, 0.7f));
		}
	}
}

// ------------------------------------------------------------------ clones

void UAWGFXComponent::SpawnClone()
{
	USkeletalMeshComponent* Src = GetOwnerMesh();
	if (!Src || !Src->GetSkeletalMeshAsset())
	{
		return;
	}
	FAWGAfterImage* Slot = nullptr;
	for (FAWGAfterImage& C : Clones)
	{
		if (!C.bActive)
		{
			Slot = &C;
			break;
		}
	}
	if (!Slot)
	{
		if (Clones.Num() >= AWGFX::MaxClones)
		{
			return;
		}
		FAWGAfterImage NewClone;
		NewClone.Comp = NewObject<UPoseableMeshComponent>(GetOwner());
		NewClone.Comp->SetupAttachment(this);
		NewClone.Comp->RegisterComponent();
		NewClone.Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		NewClone.Comp->SetCastShadow(false);
		NewClone.Comp->SetAbsolute(true, true, true);
		Clones.Add(NewClone);
		Slot = &Clones.Last();
	}

	Slot->Comp->SetSkinnedAssetAndUpdate(Src->GetSkeletalMeshAsset(), true);
	Slot->Comp->CopyPoseFromSkeletalComponent(Src);
	Slot->Comp->SetWorldTransform(Src->GetComponentTransform());
	Slot->Comp->SetWorldScale3D(Src->GetComponentScale());

	if (Slot->MIDs.Num() == 0 && EnergyMaterial)
	{
		for (int32 i = 0; i < Slot->Comp->GetNumMaterials(); ++i)
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(EnergyMaterial, this);
			MID->SetVectorParameterValue(TEXT("Color"), FX.Color);
			MID->SetScalarParameterValue(TEXT("FlowSpeed"), FlowSpeed);
			MID->SetScalarParameterValue(TEXT("EmissiveNits"), 25.f);

			// A speed clone must still look like the fighter, so feed the
			// original material's base-colour map into the ghost shader instead
			// of rendering a shapeless slab of element colour.
			if (UMaterialInterface* SrcMat = Src->GetMaterial(i))
			{
				TArray<UTexture*> Used;
				SrcMat->GetUsedTextures(Used, EMaterialQualityLevel::Num, true,
					ERHIFeatureLevel::Num, true);
				UTexture2D* Base = nullptr;
				int64 BestArea = 0;
				for (UTexture* T : Used)
				{
					UTexture2D* T2 = Cast<UTexture2D>(T);
					// The base-colour map is the sRGB one; normals and ORM are linear.
					if (!T2 || !T2->SRGB)
					{
						continue;
					}
					const int64 Area = (int64)T2->GetSizeX() * (int64)T2->GetSizeY();
					if (Area > BestArea)
					{
						BestArea = Area;
						Base = T2;
					}
				}
				if (Base)
				{
					MID->SetTextureParameterValue(TEXT("BaseTex"), Base);
					MID->SetScalarParameterValue(TEXT("TexAmount"), 1.f);
				}
			}
			Slot->Comp->SetMaterial(i, MID);
			Slot->MIDs.Add(MID);
		}
	}
	Slot->Age = 0.f;
	Slot->Life = 0.35f;
	Slot->bActive = true;
	Slot->Comp->SetVisibility(true);
}

void UAWGFXComponent::UpdateClones(float DeltaTime)
{
	for (FAWGAfterImage& C : Clones)
	{
		if (!C.bActive || !C.Comp)
		{
			continue;
		}
		C.Age += DeltaTime;
		const float T = C.Age / C.Life;
		if (T >= 1.f)
		{
			C.bActive = false;
			C.Comp->SetVisibility(false);
			continue;
		}
		for (UMaterialInstanceDynamic* MID : C.MIDs)
		{
			if (MID)
			{
				MID->SetScalarParameterValue(TEXT("Opacity"), (1.f - T) * 0.55f);
			}
		}
	}
}

// ------------------------------------------------------------------ effects

UNiagaraComponent* UAWGFXComponent::Ephemere(UNiagaraComponent* C, float Secondes)
{
	return AWGFX::Ephemere(C, Secondes);
}

void UAWGFXComponent::PlayFX(const TCHAR* Name, float Volume, float Pitch)
{
	const FString Path = FString::Printf(TEXT("/Game/FX/Audio/%s.%s"), Name, Name);
	if (USoundBase* S = LoadObject<USoundBase>(nullptr, *Path))
	{
		UGameplayStatics::PlaySoundAtLocation(this, S, GetComponentLocation(), Volume,
			Pitch * FMath::FRandRange(0.94f, 1.06f));
	}
	else
	{
		UE_LOG(LogAWG, Warning, TEXT("SON introuvable: %s"), *Path);
	}
}

void UAWGFXComponent::OnAttackStarted(float Duration, bool bHeavy, bool bAuthoredLavaFX)
{
	// La maitresse de l'eau s'enveloppe de son element quand elle frappe.
	if (FX.Element == EAWGElement::Water)
	{
		EnveloppeRestante = FMath::Max(EnveloppeRestante, Duration + 0.25f);
	}
	TrailRemaining = Duration;
	bHeavyAttack = bHeavy;
	bLimbPosValid = false;
	PlayFX(TEXT("whoosh_vent"), bHeavy ? 0.7f : 0.45f,
		(FX.Element == EAWGElement::Water) ? 0.85f : 1.1f);

	// VENT : chaque frappe legere de la Panthere claque une impulsion d'air.
	if (FX.Element == EAWGElement::Wind && !bHeavy)
	{
		if (UNiagaraSystem* Pl = AWGNiagara::MagicWind(TEXT("Pulse")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Pl,
				GetOwner()->GetActorLocation()
					+ GetOwner()->GetActorForwardVector() * 100.f + FVector(0, 0, 45.f),
				GetOwner()->GetActorRotation())), Duration + 0.5f);
		}
	}

	// LAVE : chaque frappe de BurnPanthera tranche avec une lame de feu du
	// pack FIRE AND LAVA ; les coups lourds ouvrent la grande entaille.
	//
	// La lame cede la place a la trainee de membre seulement si celle-ci est
	// armee (awg.TraineeMembre 1) : voir la declaration de l'interrupteur.
	const bool bTraineeRemplace = bAuthoredLavaFX && AWGFX::TraineeMembreActive();
	if (FX.Element == EAWGElement::Lava && !bTraineeRemplace && !FXCoupe(12))
	{
		// Son pack a elle : memes emetteurs, mais la palette de Rôshi.
		if (UNiagaraSystem* Lame = bHeavy
				? AWGNiagara::PackBurn(
					TEXT("/Game/FX/NS_BurnPanthera_Magma_Base.NS_BurnPanthera_Magma_Base"),
					TEXT("Fire_Slash_Large"))
				: AWGNiagara::PackBurn(
					TEXT("/Game/VFX/BurnPanthera/Lava/NS_BPX_Lava_Jet.NS_BPX_Lava_Jet"),
					TEXT("Fire_SwordTrail")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Lame,
				GetOwner()->GetActorLocation()
					+ GetOwner()->GetActorForwardVector() * 110.f + FVector(0, 0, 55.f),
				GetOwner()->GetActorRotation())), Duration + 0.6f);
		}
		if (bHeavy)
		{
			if (UNiagaraSystem* Sol = AWGNiagara::PackBurn(
					TEXT("/Game/VFX/BurnPanthera/Magma/NS_BPX_Magma_Impact.NS_BPX_Magma_Impact"),
					TEXT("LargeHit_Ground")))
			{
				AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
					GetWorld(), Sol,
					GetOwner()->GetActorLocation() - FVector(0, 0, 78.f))), 1.4f);
			}
		}
	}

	// MAGIC WATER : chaque frappe de Meyo tranche avec une lame d'eau du pack,
	// et les coups lourds declenchent la grande entaille.
	if (FX.Element == EAWGElement::Water && !FXCoupe(12))
	{
		if (UNiagaraSystem* Lame = AWGNiagara::MagicWater(
				bHeavy ? TEXT("Slash_Large") : TEXT("SwordTrail")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Lame,
				GetOwner()->GetActorLocation()
					+ GetOwner()->GetActorForwardVector() * 110.f + FVector(0, 0, 55.f),
				GetOwner()->GetActorRotation())), Duration + 0.6f);
		}
	}

	// Wind fighters cut the air with the pack's pro slash system.
	if (FX.Element == EAWGElement::Wind && bHeavy && !FXCoupe(12))
	{
		if (UNiagaraSystem* Ra = AWGNiagara::MagicWind(TEXT("Radial")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Ra,
				GetOwner()->GetActorLocation() - FVector(0, 0, 78.f))), 1.3f);
		}
		if (UNiagaraSystem* Slash = AWGFX::bDiagSansVent ? nullptr : AWGNiagara::WindSlash())
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), Slash,
				GetOwner()->GetActorLocation()
					+ GetOwner()->GetActorForwardVector() * 120.f + FVector(0, 0, 40.f),
				GetOwner()->GetActorRotation())), 1.4f);
		}
	}

	// Slash sweep sheet: every committed swing paints a white arc in the air,
	// lying in the swing plane — the signature stroke of the references.
	if (AActor* Own = GetOwner())
	{
		const FVector Fwd = Own->GetActorForwardVector();
		const FVector Side = Own->GetActorRightVector();
		const FRotator SwingRot = FRotationMatrix::MakeFromZX(
			Side * (FMath::RandBool() ? 1.f : -1.f), Fwd).Rotator();
		const FLinearColor ArcCol = (FX.Element == EAWGElement::Water)
			? FLinearColor(0.55f, 0.80f, 1.f, 1.f) : FLinearColor(0.96f, 0.98f, 1.f, 1.f);
		SpawnCard(Own->GetActorLocation() + Fwd * 95.f + FVector(0, 0, 40.f),
			SwingRot, FVector(bHeavy ? 1.6f : 1.1f), FVector(bHeavy ? 3.0f : 2.0f),
			0.26f, ArcCol, ArcSheetMesh.Get(), Fwd * 160.f,
			FMath::FRandRange(-160.f, 160.f));
	}
}

void UAWGFXComponent::OnAttackEnded()
{
	TrailRemaining = 0.f;
}

void UAWGFXComponent::UpdateTrail(float DeltaTime)
{
	if (TrailRemaining <= 0.f)
	{
		return;
	}
	TrailRemaining -= DeltaTime;

	const float Rate = bHeavyAttack ? 0.006f : 0.010f;
	TrailAccum += DeltaTime;
	if (TrailAccum < Rate)
	{
		return;
	}
	TrailAccum = 0.f;

	const bool bWater = (FX.Element == EAWGElement::Water);
	for (int32 i = 0; i < AWGFX::NumLimbs; ++i)
	{
		FVector Pos;
		if (!GetLimbLocation(i, Pos))
		{
			continue;
		}
		// Only the two limbs that actually moved this frame emit, so the ribbon
		// follows the strike instead of haloing the whole body.
		const FVector Prev = bLimbPosValid ? LastLimbPos[i] : Pos;
		const float Speed = (Pos - Prev).Size() / FMath::Max(KINDA_SMALL_NUMBER, DeltaTime);
		LastLimbPos[i] = Pos;
		if (bLimbPosValid && Speed < 90.f)
		{
			continue;
		}

		// Interpolate along the swing so fast strikes still read as a ribbon.
		const int32 Steps = bLimbPosValid ? FMath::Clamp(FMath::CeilToInt(Speed / 220.f), 1, 9) : 1;
		for (int32 s = 0; s < Steps; ++s)
		{
			const FVector P = FMath::Lerp(Prev, Pos, (s + 1.f) / Steps);
			if (bWater)
			{
				// Water clings: droplets that stretch along the motion and fall.
				// Reference scale: fat readable globs, not dew.
				const float Size = FMath::FRandRange(22.f, 42.f) * (bHeavyAttack ? 1.6f : 1.f);
				SpawnMote(P + FMath::VRand() * 4.f,
					FVector(Size * 0.01f), FVector(Size * 0.004f),
					FMath::FRandRange(0.30f, 0.55f), FX.Color,
					FMath::VRand() * 40.f, 260.f);
			}
			else
			{
				// Wind streaks: stretched along the swing, no gravity.
				const FVector Dir = (Pos - Prev).GetSafeNormal();
				const float Len = FMath::FRandRange(0.16f, 0.30f);
				SpawnMote(P, FVector(Len, 0.035f, 0.035f), FVector(Len * 1.6f, 0.005f, 0.005f),
					FMath::FRandRange(0.18f, 0.32f), FX.Color, Dir * 120.f, 0.f);
			}
		}
	}
	bLimbPosValid = true;
}

void UAWGFXComponent::OnPowerStarted(float Duration, bool bUltimate)
{
	if (FXCoupe(2))
	{
		CoilRemaining = Duration;
		CoilDuration = FMath::Max(0.2f, Duration);
		return;
	}
	// TORNADE DE LAVE : le combo de pouvoir de BurnPanthera s'ouvre sur la
	// vraie tornade volcanique du pack FIRE AND LAVA.
	if (FX.Element == EAWGElement::Lava)
	{
		if (UNiagaraSystem* To = AWGNiagara::FireLava(TEXT("Tornado_Lava")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), To,
				GetOwner()->GetActorLocation() - FVector(0, 0, 82.f))),
				Duration + 0.8f);
		}
		CoilRemaining = Duration;
		CoilDuration = FMath::Max(0.2f, Duration);
		return;
	}

	// TORNADE : le combo de pouvoir du vent s'ouvre sur la tornade du pack.
	// (Restauree le 10/08 : son noir venait des sprites de POUSSIERE du pack
	// UE 4.25 — MI_Wind_Dust rend noir suie en 5.7. Corrige a la racine dans
	// la copie : poussieres/roches re-parentees sur l'additif AWG.)
	if (FX.Element == EAWGElement::Wind)
	{
		if (UNiagaraSystem* To = AWGNiagara::MagicWind(TEXT("Tornado")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), To,
				GetOwner()->GetActorLocation() - FVector(0, 0, 82.f))),
				Duration + 0.8f);
		}
	}

	// VORTEX : le combo de pouvoir de l'eau s'ouvre sur un vrai tourbillon.
	if (FX.Element == EAWGElement::Water)
	{
		if (UNiagaraSystem* Vx = AWGNiagara::MagicWater(TEXT("CircularWaves")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Vx,
				GetOwner()->GetActorLocation() - FVector(0, 0, 82.f))),
				Duration + 0.8f);
		}
		// L'eau du pack suffit : les anneaux et le chakra maison sont coupes
		// (demande de Chris — seul MAGIC WATER habille ses pouvoirs).
		return;
	}
	// Water surges deep; the storm-panther announces itself with a roar.
	if (FX.Element == EAWGElement::Wind && bUltimate)
	{
		PlayFX(TEXT("rugissement"), 1.0f, 1.0f);
	}
	else
	{
		PlayFX(TEXT("splash_eau"), 0.9f,
			(FX.Element == EAWGElement::Water) ? 0.7f : 1.15f);
	}

	CoilRemaining = Duration;
	CoilDuration = FMath::Max(0.2f, Duration);
	bCoilUltimate = bUltimate;
	CoilAngle = 0.f;

	if (USceneComponent* C = CoilVisual())
	{
		C->SetVisibility(true, /*bPropagateToChildren=*/true);
	}

	// Gathering burst so the power reads even before the coil forms.
	const FVector Base = GetComponentLocation();
	for (int32 i = 0; i < 26; ++i)
	{
		const FVector Dir = FMath::VRand();
		SpawnMote(Base + Dir * FMath::FRandRange(90.f, 190.f),
			FVector(0.16f), FVector(0.02f), 0.45f, FX.Color,
			-Dir * 320.f, 0.f, 180.f);
	}
}

void UAWGFXComponent::UpdateCoil(float DeltaTime)
{
	USceneComponent* Coil = CoilVisual();
	// Second objet qui planait a cote du combattant. Meme regle que
	// l'apparition : la creature n'existe que lancee sur l'adversaire.
	if (!AWGFX::bCompagnonFlottant)
	{
		if (Coil && Coil->IsVisible())
		{
			Coil->SetVisibility(false, /*bPropagateToChildren=*/true);
		}
		return;
	}
	if (CoilRemaining <= 0.f)
	{
		if (Coil && Coil->IsVisible())
		{
			Coil->SetVisibility(false, /*bPropagateToChildren=*/true);
		}
		return;
	}
	CoilRemaining -= DeltaTime;
	const float T = 1.f - FMath::Clamp(CoilRemaining / CoilDuration, 0.f, 1.f);

	const FVector Base = GetComponentLocation();
	CoilAngle += DeltaTime * (bCoilUltimate ? 520.f : 340.f);

	// The dragon/gust body: a mesh spiralling up around the fighter.
	if (Coil)
	{
		// Orbit clear of the fighter: close enough to read as hers, never so
		// close that it hides her from the camera.
		const float Radius = FMath::Lerp(260.f, 175.f, T);
		const float Height = FMath::Lerp(30.f, 240.f, T);
		const FVector Offset(FMath::Cos(FMath::DegreesToRadians(CoilAngle)) * Radius,
			FMath::Sin(FMath::DegreesToRadians(CoilAngle)) * Radius, Height);
		Coil->SetWorldLocation(Base + Offset);
		// Face along the tangent so it reads as swimming around her.
		Coil->SetWorldRotation(FRotator(0.f, CoilAngle + 90.f, 0.f));
		const float S = CoilFitScale * (bCoilUltimate ? 1.0f : 0.7f)
			* FMath::Lerp(0.35f, 1.0f, FMath::Sin(T * PI));
		Coil->SetWorldScale3D(FVector(S));
		if (CoilMID)
		{
			CoilMID->SetScalarParameterValue(TEXT("Opacity"), FMath::Sin(T * PI) * 0.7f);
		}
	}

	// Trailing body segments so a single mesh still reads as a long creature.
	const int32 Segments = bCoilUltimate ? 5 : 3;
	for (int32 i = 1; i <= Segments; ++i)
	{
		const float A = CoilAngle - i * 26.f;
		const float R = FMath::Lerp(150.f, 55.f, T) * (1.f - i * 0.04f);
		const float H = FMath::Lerp(-40.f, 190.f, T) - i * 22.f;
		const FVector P = Base + FVector(FMath::Cos(FMath::DegreesToRadians(A)) * R,
			FMath::Sin(FMath::DegreesToRadians(A)) * R, H);
		const float Sz = (bCoilUltimate ? 0.24f : 0.17f) * (1.f - i * 0.12f);
		SpawnMote(P, FVector(Sz), FVector(Sz * 0.3f), 0.28f, FX.Color);
	}

	// Ground interaction: a live power disturbs the arena floor beneath it.
	GroundFXAccum += DeltaTime;
	if (GroundFXAccum >= 0.10f)
	{
		GroundFXAccum = 0.f;
		const FVector Feet = Base - FVector(0.f, 0.f, 88.f);
		if (FX.Element == EAWGElement::Water)
		{
			// Splash ring skimming outward, plus a low creeping water mist.
			for (int32 i = 0; i < 3; ++i)
			{
				const float A = FMath::FRandRange(0.f, 2.f * PI);
				const FVector Dir(FMath::Cos(A), FMath::Sin(A), 0.f);
				SpawnMote(Feet + Dir * FMath::FRandRange(60.f, 130.f),
					FVector(0.09f), FVector(0.02f), 0.5f, FX.Color * 1.15f,
					Dir * 260.f + FVector(0.f, 0.f, FMath::FRandRange(120.f, 300.f)),
					900.f);
			}
			SpawnMote(Feet + FVector(FMath::FRandRange(-90.f, 90.f),
					FMath::FRandRange(-90.f, 90.f), 12.f),
				FVector(0.5f, 0.5f, 0.10f), FVector(1.4f, 1.4f, 0.16f), 0.9f,
				FLinearColor(0.75f, 0.85f, 0.95f, 1.f) * 0.45f,
				FVector(0.f, 0.f, 30.f));
		}
		else
		{
			// Sand whipped off the ground, torn leaves and thin air filaments
			// caught in the swirl — the violence of the wind made visible.
			const float A0 = FMath::DegreesToRadians(CoilAngle);
			for (int32 i = 0; i < 2; ++i)
			{
				const float A = A0 + i * PI;
				const FVector Tangent(-FMath::Sin(A), FMath::Cos(A), 0.f);
				SpawnMote(Feet + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * 150.f,
					FVector(0.07f), FVector(0.16f), 0.6f,
					FLinearColor(0.55f, 0.48f, 0.34f, 1.f),
					Tangent * 420.f + FVector(0.f, 0.f, 160.f), 300.f, 200.f);
			}
			if (FMath::FRand() < 0.6f)
			{
				const float A = FMath::FRandRange(0.f, 2.f * PI);
				SpawnMote(Feet + FVector(0.f, 0.f, FMath::FRandRange(40.f, 200.f)),
					FVector(0.10f, 0.05f, 0.008f), FVector(0.06f, 0.03f, 0.005f), 1.1f,
					FLinearColor(0.42f, 0.95f, 0.52f, 1.f),   // vert lisible, pas noir
					FVector(-FMath::Sin(A), FMath::Cos(A), 0.f) * 380.f
						+ FVector(0.f, 0.f, 60.f), 500.f, 720.f);
			}
			if (FMath::FRand() < 0.45f)
			{
				SpawnMote(Base + FVector(0.f, 0.f, FMath::FRandRange(-60.f, 160.f)),
					FVector(0.38f, 0.03f, 0.03f), FVector(0.08f, 0.01f, 0.01f), 0.35f,
					FX.Color * 0.75f, FVector::ZeroVector, 0.f, 900.f);
			}
		}
	}
}

void UAWGFXComponent::OnDashStarted(float Duration)
{
	// Meyo nage : le dash doit se produire DANS son pouvoir d'eau, pas a sec.
	if (FX.Element == EAWGElement::Water)
	{
		PlayFX(TEXT("splash_eau"), 1.0f, 0.9f);
		if (UNiagaraSystem* Onde = AWGNiagara::MagicWater(TEXT("CircularWave_Burst")))
		{
			// bref : l'eau ponctue le dash, elle ne traine pas sur le sable
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Onde,
				GetComponentLocation() - FVector(0, 0, 80.f))), 0.7f);
		}
		// Voile d'eau qui l'enveloppe : elle nage bien DANS son pouvoir,
		// jamais a sec au milieu de l'arene.
		const FVector C = GetComponentLocation();
		const FLinearColor Eau(0.55f, 0.86f, 1.f, 1.f);
		for (int32 i = 0; i < 10; ++i)
		{
			const float A = (float)i / 10.f * 2.f * PI;
			const FVector R(FMath::Cos(A), FMath::Sin(A), 0.f);
			SpawnCard(C + R * 55.f + FVector(0, 0, FMath::FRandRange(-30.f, 70.f)),
				FRotationMatrix::MakeFromZX(R, FVector::UpVector).Rotator(),
				FVector(0.9f), FVector(1.9f), Duration + 0.18f, Eau,
				ArcSheetMesh.Get(), R * 90.f, FMath::FRandRange(-120.f, 120.f));
		}
	}
	else
	{
		PlayFX(TEXT("whoosh_vent"), 0.55f, 1.25f);
		// W_Propulsion retabli : sa sphere "Refraction" (quad noir mesure par
		// dump moteur le 10/08) est neutralisee dans la copie — meme correction
		// que le sprite Refraction de Wind_Slash, deja validee par Chris.
		if (UNiagaraSystem* Pr = FXCoupe(3) ? nullptr : AWGNiagara::MagicWind(TEXT("Propulsion")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Pr, GetComponentLocation() - FVector(0, 0, 70.f),
				GetOwner()->GetActorRotation())), 1.2f);
		}
	}
	DashRemaining = Duration;
	if (FX.Element == EAWGElement::Water)
	{
		EnveloppeRestante = FMath::Max(EnveloppeRestante, Duration + 0.45f);
	}
	CloneAccum = 0.f;
	const FVector Base = GetComponentLocation();
	for (int32 i = 0; i < 14; ++i)
	{
		const FVector Dir = FMath::VRand();
		SpawnMote(Base + Dir * 45.f, FVector(0.22f, 0.05f, 0.05f), FVector(0.5f, 0.005f, 0.005f),
			0.3f, FX.Color, Dir * 260.f);
	}
}

// Masque de bits diagnostic : chaque bit coupe un GROUPE de spawns de FX
// pour isoler le sprite noir intermittent au banc -Endurance. 0 en jeu normal.
static int32 GCoupeFX = 0;
static FAutoConsoleVariableRef CVarCoupeFX(
	TEXT("awg.CoupeFX"), GCoupeFX,
	TEXT("Masque diagnostic : coupe des groupes de FX (voir AWGFXComponent.h)"));

bool UAWGFXComponent::FXCoupe(int32 Bit)
{
	return (GCoupeFX & (1 << Bit)) != 0;
}

void UAWGFXComponent::OnHitLanded(const FVector& WorldLocation)
{
	const bool bWater = (FX.Element == EAWGElement::Water);

	// TRACE D'IMPACT. Chris ne voit ni feu ni lave en jeu alors que le chemin
	// existe. Trois causes ont ete eliminees par lecture : son element vaut
	// bien Lava (3, lu au journal), aucun effet de vent n'est atteignable
	// (les deux sont gardes par Element == Wind), et awg.CoupeFX vaut 0.
	// Reste a savoir si les systemes se CREENT. Sans cette trace on ne peut
	// pas distinguer « rien ne se cree » de « ca se cree et ca ne rend rien »
	// — et ces deux pannes n'ont pas la meme correction.
	{
		static const TCHAR* Noms[] = {
			TEXT("/Game/AWG/VFX/NS_AWG_FL_AOE_Shockwave.NS_AWG_FL_AOE_Shockwave"),
			TEXT("/Game/AWG/VFX/NS_AWG_FL_Hit.NS_AWG_FL_Hit"),
			TEXT("/Game/AWG/VFX/NS_AWG_FL_Impact_Volcanic.NS_AWG_FL_Impact_Volcanic"),
		};
		FString Etat;
		for (const TCHAR* N : Noms)
		{
			const UNiagaraSystem* S = LoadObject<UNiagaraSystem>(nullptr, N);
			Etat += FString::Printf(TEXT("%s=%s "),
				*FString(N).RightChop(FString(N).Find(TEXT("NS_")) + 3),
				S ? TEXT("charge") : TEXT("ABSENT"));
		}
		UE_LOG(LogAWG, Warning,
			TEXT("IMPACT element=%d coupe=%d | %s"),
			(int32)FX.Element, FXCoupe(0) || FXCoupe(1) ? 1 : 0, *Etat);
	}

	PlayFX(TEXT("impact_coup"), 1.0f, 1.0f);
	if (bWater)
	{
		PlayFX(TEXT("splash_eau"), 0.6f, 1.0f);
	}

	// IMPACTS 100 % PACKS ELEMENTAIRES (regle de Chris) : eau = MAGIC WATER,
	// vent = Wind VFX. Aucune carte maison, aucun SPELLDROP ici.
	auto Jouer = [&](const TCHAR* Chemin, float Duree, float Echelle)
	{
		if (UNiagaraSystem* Sys = LoadObject<UNiagaraSystem>(nullptr, Chemin))
		{
			if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Sys, WorldLocation))
			{
				NC->SetCastShadow(false);
				NC->SetWorldScale3D(FVector(Echelle));
				AWGFX::Ephemere(NC, Duree);
			}
		}
	};
	// L'impact montre L'ELEMENT d'abord (eau = MAGIC WATER, vent = Wind VFX),
	// souligne par l'onde SPELLDROP comme dans la version validee de 17h47.
	// (SD_Shockwave innocente le 10/08 : sa cellule isolee etait contaminee
	// par le W_Propulsion des esquives de l'IA, confondu ensuite par dump.)
	// LAVE : son onde vient de SON pack, pas du SPELLDROP gris — l'onde
	// generique diluait son identite volcanique (constate en jeu le 07/09 :
	// anneau gris dominant, eclats rouges noyes). AOE_Shockwave mesure plus
	// LUMINEUX que le decor (0,97 % de noir contre 3,76 % de fond).
	if (FX.Element == EAWGElement::Lava)
	{
		if (!FXCoupe(1))
		{
			Jouer(TEXT("/Game/AWG/VFX/NS_AWG_FL_AOE_Shockwave.NS_AWG_FL_AOE_Shockwave"),
				1.1f, 1.0f);
		}
	}
	else if (!FXCoupe(1))
	{
		Jouer(TEXT("/Game/AWG/VFX/NS_AWG_SD_Shockwave.NS_AWG_SD_Shockwave"), 1.0f, 1.0f);
	}
	if (FXCoupe(0))
	{
		return;
	}
	// LAVE (BurnPanthera) : impact volcanique du pack FIRE AND LAVA.
	if (FX.Element == EAWGElement::Lava)
	{
		Jouer(TEXT("/Game/AWG/VFX/NS_AWG_FL_Hit.NS_AWG_FL_Hit"), 1.4f, 1.0f);
		// et la coulee incandescente qui reste au sol apres le coup
		Jouer(TEXT("/Game/AWG/VFX/NS_AWG_FL_Impact_Volcanic.NS_AWG_FL_Impact_Volcanic"),
			1.6f, 0.85f);
		return;
	}
	if (bWater)
	{
		// MW_Hit ecarte : son fond de flipbook est NOIR dans le pack lui-meme
		// (flagrant delit en capture, etat d'origine, EV 12). L'eclaboussure
		// du meme pack porte l'element.
		Jouer(TEXT("/Game/AWG/VFX/NS_AWG_MW_Water_Splash_Small.NS_AWG_MW_Water_Splash_Small"),
			1.6f, 1.0f);
	}
	else
	{
		// W_Pulse innocente (le carre venait de W_Propulsion, confondu par
		// Composition de la version validee 17h47 : W_Pulse + W_Radial.
		// (Radial restaure le 10/08 : ses roches/poussieres noires sont
		// corrigees a la racine — M_AWG_FumeeVent, textures du pack, gain EV 12.)
		Jouer(TEXT("/Game/AWG/VFX/NS_AWG_W_Pulse.NS_AWG_W_Pulse"), 1.2f, 1.0f);
		Jouer(TEXT("/Game/AWG/VFX/NS_AWG_W_Radial.NS_AWG_W_Radial"), 1.3f, 0.9f);
	}
}

void UAWGFXComponent::SetHealAura(bool bOn)
{
	// SOIN DE BRAISE (BurnPanthera) : le buff du pack FIRE AND LAVA.
	if (bOn && !FXCoupe(10) && FX.Element == EAWGElement::Lava)
	{
		if (UNiagaraSystem* Buff = AWGNiagara::FireLava(TEXT("Buff")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAttached(
				Buff, this, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator,
				EAttachLocation::SnapToTarget, true)), 3.5f);
		}
	}
	if (bOn && !FXCoupe(10) && FX.Element == EAWGElement::Wind)
	{
		if (UNiagaraSystem* Up = AWGNiagara::MagicWind(TEXT("WindUpdraft")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAttached(
				Up, this, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator,
				EAttachLocation::SnapToTarget, true)), 3.5f);
		}
	}
	if (bOn && !FXCoupe(10) && FX.Element == EAWGElement::Water)
	{
		// MW_Buff RETABLI a la demande de Chris (10/08) : l'eau de Meyo etait
		// saine manette en main — le noir venait du pack VENT (autore UE 4.25).
		if (UNiagaraSystem* Buff = AWGNiagara::MagicWater(TEXT("Buff")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAttached(
				Buff, this, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator,
				EAttachLocation::SnapToTarget, true)), 3.5f);
		}
	}
	if (bHealAura == bOn)
	{
		return;
	}
	bHealAura = bOn;

	if (bOn)
	{
		if (USoundBase* S = LoadObject<USoundBase>(nullptr,
			TEXT("/Game/FX/Audio/aura_chakra.aura_chakra")))
		{
			AuraSound = UGameplayStatics::SpawnSoundAttached(S, this, NAME_None,
				FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, 0.7f);
		}
	}
	else if (AuraSound)
	{
		AuraSound->FadeOut(0.4f, 0.f);
		AuraSound = nullptr;
	}
}

void UAWGFXComponent::SpawnSteamBurst(const FVector& WorldLocation, float Power)
{
	PlayFX(TEXT("vapeur_clash"), 0.9f, 1.0f);
	// Water meeting wind: a pale, slow, rising cloud — visibly different from
	// either element so the clash reads instantly.
	const FLinearColor Steam(0.92f, 0.95f, 0.98f, 1.f);
	const int32 Count = FMath::Clamp(FMath::RoundToInt(34.f * Power), 14, 60);
	for (int32 i = 0; i < Count; ++i)
	{
		const FVector Dir = FMath::VRand() + FVector(0, 0, 1.1f);
		const float Size = FMath::FRandRange(0.16f, 0.34f) * Power;
		SpawnMote(WorldLocation + FMath::VRand() * 30.f,
			FVector(Size * 0.35f), FVector(Size * 1.9f),
			FMath::FRandRange(0.7f, 1.25f), Steam,
			Dir.GetSafeNormal() * FMath::FRandRange(70.f, 190.f), -60.f);
	}
}

void UAWGFXComponent::SpawnClashBurst(const FVector& WorldLocation, const FLinearColor& OtherColor)
{
	// A hard white core where the strikes meet...
	SpawnMote(WorldLocation, FVector(0.05f), FVector(1.1f), 0.22f,
		FLinearColor(1.f, 0.98f, 0.85f));

	// ...an expanding shock ring...
	if (FX.BurstMesh)
	{
		SpawnMote(WorldLocation, FVector(0.08f), FVector(1.5f), 0.34f,
			FLinearColor(1.f, 0.95f, 0.8f), FVector::ZeroVector, 0.f, 220.f, FX.BurstMesh);
	}

	// ...and both elements thrown outward, so you see whose power met whose.
	for (int32 i = 0; i < 46; ++i)
	{
		const FVector Dir = FMath::VRand();
		const FLinearColor C = (i % 2 == 0) ? FX.Color : OtherColor;
		SpawnMote(WorldLocation, FVector(FMath::FRandRange(0.10f, 0.20f)), FVector(0.02f),
			FMath::FRandRange(0.30f, 0.60f), C,
			Dir.GetSafeNormal() * FMath::FRandRange(420.f, 1000.f), 420.f, 260.f);
	}
}

void UAWGFXComponent::SetMaxPowerAura(bool bOn)
{
	// bit 13 : coupe TOUT le chemin aura de pleine jauge, y compris le
	// tourbillon deja attache (le cvar SansTourbillon ne detruisait pas un
	// composant existant — test invalide, corrige ici).
	if (FXCoupe(13))
	{
		if (AuraWindComp)
		{
			AuraWindComp->DestroyComponent();
			AuraWindComp = nullptr;
		}
		if (USceneComponent* A = ApparitionVisual())
		{
			A->SetVisibility(false, true);
		}
		bAuraOn = bOn;
		return;
	}
	if (bAuraOn == bOn)
	{
		return;
	}
	bAuraOn = bOn;
	if (bOn)
	{
		if (USceneComponent* A = ApparitionVisual())
		{
			A->SetVisibility(true, /*bPropagateToChildren=*/true);

			// LAVE : a pleine puissance, BurnPanthera se charge du buff
			// volcanique du pack FIRE AND LAVA (braises montantes).
			if (FX.Element == EAWGElement::Lava && !AuraWindComp)
			{
				if (UNiagaraSystem* Braise = AWGNiagara::FireLava(TEXT("Buff")))
				{
					AuraWindComp = AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAttached(
						Braise, A, NAME_None, FVector::ZeroVector,
						FRotator::ZeroRotator,
						EAttachLocation::SnapToTarget, /*bAutoDestroy=*/false));
				}
			}
			// The storm-cat manifests INSIDE a real whirlwind (wind pack).
			if (FX.Element == EAWGElement::Wind && !AuraWindComp)
			{
				if (UNiagaraSystem* Whirl = AWGFX::bDiagSansTourbillon ? nullptr : AWGNiagara::WindWhirlwind())
				{
					AuraWindComp = AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAttached(
						Whirl, A, NAME_None, FVector::ZeroVector,
						FRotator::ZeroRotator,
						EAttachLocation::SnapToTarget, /*bAutoDestroy=*/false));
				}
			}
		}
		if (AuraWindComp)
		{
			AuraWindComp->Activate(true);
		}
	}
	else if (AuraWindComp)
	{
		AuraWindComp->Deactivate();
	}
}

void UAWGFXComponent::UpdateSillageEau(float DeltaTime)
{
	// Les couches de cartes maison dessinaient des formes geometriques
	// bizarres autour de Meyo (retire a la demande de Chris). L'eau qui
	// accompagne ses deplacements vient du pack MAGIC WATER : une vraie
	// eclaboussure a chaque appui de course, rien d'autre.
	// LAVE : BurnPanthera laisse une empreinte incandescente a chaque appui
	// (Footstep_Monster du pack FIRE AND LAVA).
	const bool bSillageLave = (FX.Element == EAWGElement::Lava);
	if (FX.Element != EAWGElement::Water && !bSillageLave)
	{
		return;
	}
	AActor* Own = GetOwner();
	if (!Own)
	{
		return;
	}
	const float Vitesse = Own->GetVelocity().Size2D();
	if (Vitesse < 80.f)
	{
		SillageAccum = 0.f;
		return;
	}
	SillageAccum += DeltaTime;
	// une eclaboussure par appui : cadence calee sur la foulee du jog
	if (SillageAccum >= 0.30f && !FXCoupe(11))
	{
		SillageAccum = 0.f;
		if (UNiagaraSystem* Pas = bSillageLave
			? AWGNiagara::FireLava(TEXT("Footstep_Monster"))
			: AWGNiagara::MagicWater(TEXT("Water_Splash_Small")))
		{
			AWGFX::Ephemere(AWGFX::NoShadow(UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Pas,
				Own->GetActorLocation() - FVector(0, 0, 86.f))), 1.1f);
		}
	}
}

void UAWGFXComponent::UpdateAura(float DeltaTime)
{
	const float Target = bAuraOn ? 1.f : 0.f;
	AuraBlend = FMath::FInterpTo(AuraBlend, Target, DeltaTime, 3.f);
	if (AuraBlend < 0.01f)
	{
		if (USceneComponent* A = ApparitionVisual())
		{
			if (A->IsVisible())
			{
				A->SetVisibility(false, /*bPropagateToChildren=*/true);
			}
		}
		return;
	}
	AuraPulse += DeltaTime;

	// The creature's BODY must stay readable at every instant — the storm only
	// shivers at the surface, it never erodes the silhouette into a cloud.
	if (ApparitionMID && FX.Element == EAWGElement::Wind)
	{
		ApparitionMID->SetScalarParameterValue(TEXT("Dissolve"),
			0.04f + 0.08f * (0.5f + 0.5f * FMath::Sin(AuraPulse * 1.9f)));
	}

	// Le compagnon qui planait a cote du combattant est coupe : la creature
	// n'existe plus que lancee sur l'adversaire (touche I). Plus rien ne
	// flotte dans le vide.
	if (!AWGFX::bCompagnonFlottant)
	{
		if (USceneComponent* A = ApparitionVisual())
		{
			if (A->IsVisible())
			{
				A->SetVisibility(false, /*bPropagateToChildren=*/true);
			}
		}
		return;
	}

	if (USceneComponent* Appar = ApparitionVisual())
	{
		const FVector Base = GetComponentLocation();
		FVector Forward = GetOwner() ? GetOwner()->GetActorForwardVector() : FVector::ForwardVector;
		if (FacingTarget)
		{
			const FVector ToFoe = (FacingTarget->GetActorLocation() - Base).GetSafeNormal2D();
			if (!ToFoe.IsNearlyZero())
			{
				Forward = ToFoe;
			}
		}
		const float BaseScale = ApparitionFitScale * FMath::Max(0.5f, FX.ApparitionScale * 0.25f);

		if (bGuardForm)
		{
			// Defensive form: coiled tightly around its owner, circling as a
			// shield. Denser and closer than the looming stance.
			const float Spin = AuraPulse * 150.f;
			const float Wobble = 1.f + 0.09f * FMath::Sin(AuraPulse * 7.f);
			Appar->SetWorldLocation(Base + FVector(0.f, 0.f, 90.f));
			Appar->SetWorldRotation(FRotator(0.f, Spin, 0.f));
			Appar->SetWorldScale3D(FVector(BaseScale * 0.75f * AuraBlend * Wobble));
			if (ApparitionMID)
			{
				ApparitionMID->SetScalarParameterValue(TEXT("Opacity"), AuraBlend * 0.85f);
			}
		}
		else
		{
			// Offensive stance, driven by the baked animation's own phases so
			// the creature's travel matches what its body is doing: it swims or
			// prowls beside its owner, rears back in anticipation, darts at the
			// enemy exactly when the jaw or claws snap, then glides back.
			float Phase = 0.f;
			if (USkeletalMeshComponent* SkelC = Cast<USkeletalMeshComponent>(Appar))
			{
				if (UAnimSingleNodeInstance* Inst = SkelC->GetSingleNodeInstance())
				{
					const float Len = Inst->GetLength();
					if (Len > 0.f)
					{
						Phase = Inst->GetCurrentTime() / Len;
					}
				}
			}
			auto Window = [](float T, float A, float B)
			{
				if (T <= A || T >= B) { return 0.f; }
				const float U = (T - A) / (B - A);
				const float S = (U < 0.3f) ? U / 0.3f : (U > 0.7f ? (1.f - U) / 0.3f : 1.f);
				return S * S * (3.f - 2.f * S);
			};

			const FVector Side = FVector::CrossProduct(Forward, FVector::UpVector);
			const bool bWater = (FX.Element == EAWGElement::Water);

			// cruising path beside the owner (weaves while swimming/prowling)
			const float Weave = FMath::Sin(AuraPulse * (bWater ? 1.6f : 2.3f));
			FVector Pos = Base + Forward * 60.f + Side * (150.f + 70.f * Weave)
				+ FVector(0.f, 0.f, 430.f + 40.f * FMath::Sin(AuraPulse * 2.1f));

			// anticipation: pull back and rise
			const float Rear = Window(Phase, 0.50f, 0.68f);
			Pos += (-Forward * 140.f + FVector(0.f, 0.f, 90.f)) * Rear;
			// strike/swipe: dart hard toward the enemy
			const float Strike = Window(Phase, bWater ? 0.66f : 0.76f, bWater ? 0.82f : 0.92f);
			if (FacingTarget)
			{
				const FVector Prey = FacingTarget->GetActorLocation() + FVector(0.f, 0.f, 160.f);
				Pos = FMath::Lerp(Pos, Prey, Strike * 0.55f);
			}

			// bank into the motion instead of standing bolt upright
			FRotator Look = Forward.Rotation();
			Look.Roll = 14.f * Weave * (1.f - Strike);
			Look.Pitch = -18.f * Strike + 6.f * Rear;

			const float Breathe = 1.f + 0.05f * FMath::Sin(AuraPulse * 3.4f) + 0.06f * Rear;
			Appar->SetWorldLocation(Pos);
			Appar->SetWorldRotation(Look);
			Appar->SetWorldScale3D(FVector(BaseScale * AuraBlend * Breathe));
			if (ApparitionMID)
			{
				ApparitionMID->SetScalarParameterValue(TEXT("Opacity"), AuraBlend * (0.85f + 0.10f * Strike));
			}

			// secondary life: water drips off the swimming body; the panther's
			// lunge rips sand off the ground beneath it.
			SecondaryFXAccum += DeltaTime;
			if (SecondaryFXAccum >= 0.09f)
			{
				SecondaryFXAccum = 0.f;
				if (USkeletalMeshComponent* SkelC = Cast<USkeletalMeshComponent>(Appar))
				{
					const int32 NumB = SkelC->GetNumBones();
					if (NumB > 2)
					{
						const FName Bone = SkelC->GetBoneName(FMath::RandRange(1, NumB - 1));
						const FVector BodyP = SkelC->GetBoneLocation(Bone);
						if (bWater)
						{
							SpawnMote(BodyP, FVector(0.05f), FVector(0.015f), 0.7f,
								FX.Color * 1.1f, FVector(0.f, 0.f, -40.f), 980.f);
						}
						else if (Strike > 0.3f)
						{
							SpawnMote(FVector(BodyP.X, BodyP.Y, Base.Z - 80.f),
								FVector(0.10f), FVector(0.22f), 0.5f,
								FLinearColor(0.55f, 0.48f, 0.34f, 1.f),
								FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), 0.6f) * 240.f,
								300.f, 300.f);
						}
					}
				}
			}
		}
	}

	// Constant churn of energy around the fighter while empowered — placeholder
	// so the empowered state still reads when no apparition mesh is assigned.
	if (FMath::Fmod(AuraPulse, 0.05f) < DeltaTime)
	{
		const FVector Base = GetComponentLocation();
		const FVector Dir = FMath::VRand();
		SpawnMote(Base + Dir * FMath::FRandRange(40.f, 110.f),
			FVector(0.09f), FVector(0.015f), 0.5f, FX.Color,
			FVector(0, 0, 150.f) + Dir * 40.f);
	}
}

void UAWGFXComponent::TickComponent(float DeltaTime, ELevelTick TickType,
	FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	UpdateTrail(DeltaTime);
	UpdateCoil(DeltaTime);
	UpdateAura(DeltaTime);
	UpdateSillageEau(DeltaTime);

	if (DashRemaining > 0.f)
	{
		DashRemaining -= DeltaTime;
		if (FX.bSpeedClones)
		{
			CloneAccum += DeltaTime;
			if (CloneAccum >= 0.055f)
			{
				CloneAccum = 0.f;
				SpawnClone();
			}
		}
		// Speed streaks pouring off the body.
		const FVector Base = GetComponentLocation();
		for (int32 i = 0; i < 2; ++i)
		{
			const FVector Off(FMath::FRandRange(-30.f, 30.f), FMath::FRandRange(-30.f, 30.f),
				FMath::FRandRange(-70.f, 80.f));
			SpawnMote(Base + Off, FVector(0.30f, 0.04f, 0.04f), FVector(0.75f, 0.003f, 0.003f),
				0.26f, FX.Color, -GetOwner()->GetActorForwardVector() * 380.f);
		}
	}

	// African chakra aura: a warm column of motes rising around the fighter,
	// deliberately gold rather than elemental so healing never reads as an attack.
	if (bHealAura)
	{
		HealAuraAccum += DeltaTime;
		if (HealAuraAccum >= 0.035f)
		{
			HealAuraAccum = 0.f;
			const FVector Base = GetComponentLocation();
			const float Angle = FMath::FRandRange(0.f, 360.f);
			const float Radius = FMath::FRandRange(35.f, 75.f);
			const FVector P = Base + FVector(FMath::Cos(FMath::DegreesToRadians(Angle)) * Radius,
				FMath::Sin(FMath::DegreesToRadians(Angle)) * Radius,
				FMath::FRandRange(-85.f, -40.f));
			const FLinearColor Gold(1.f, 0.72f, 0.22f, 1.f);
			SpawnMote(P, FVector(0.055f), FVector(0.012f),
				FMath::FRandRange(0.8f, 1.3f), Gold,
				FVector(0.f, 0.f, FMath::FRandRange(150.f, 260.f)));
		}
	}

	UpdateMotes(DeltaTime);
	UpdateClones(DeltaTime);
}
