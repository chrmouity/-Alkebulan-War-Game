#include "AWGUltimateBeast.h"
#include "AWGCameraShake.h"
#include "AWGFighterCharacter.h"
#include "AWGFXComponent.h"
#include "AWGTerrain.h"
#include "Alkebulan_War_Game.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SplineComponent.h"
#include "EngineUtils.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	// Phase lengths in seconds — each beat of the cinematic has its own tempo.
	static float PhaseLen(EAWGBeastPhase P)
	{
		switch (P)
		{
		case EAWGBeastPhase::Naissance:    return 0.45f;
		case EAWGBeastPhase::Formation:    return 0.55f;
		case EAWGBeastPhase::Acceleration: return 1.05f;
		case EAWGBeastPhase::Frappe:       return 0.45f;
		case EAWGBeastPhase::Impact:       return 0.28f;
		default:                           return 0.75f;
		}
	}

	static float EaseInOut(float T)
	{
		return T * T * (3.f - 2.f * T);
	}
}

AAWGUltimateBeast::AAWGUltimateBeast()
{
	PrimaryActorTick.bCanEverTick = true;

	Spline = CreateDefaultSubobject<USplineComponent>(TEXT("Spline"));
	RootComponent = Spline;

	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// Une creature translucide de 4 m projette un croissant noir sur le sable :
	// exactement la masse sombre qu'on bannit. Elle s'eclaire, elle n'ombre pas.
	Body->SetCastShadow(false);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Body->SetBoundsScale(1.5f);

	BodyStatic = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyStatic"));
	BodyStatic->SetupAttachment(RootComponent);
	BodyStatic->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyStatic->SetCastShadow(false);
	BodyStatic->SetBoundsScale(1.5f);

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Body);
	Glow->SetIntensity(4.f);
	Glow->SetAttenuationRadius(900.f);
	Glow->SetCastShadows(false);

	Cam = CreateDefaultSubobject<UCameraComponent>(TEXT("Cam"));
	Cam->SetupAttachment(RootComponent);
	Cam->bUsePawnControlRotation = false;

	InitialLifeSpan = 6.f;
}

void AAWGUltimateBeast::InitBeast(AAWGFighterCharacter* InCaster, AAWGFighterCharacter* InTarget,
	const FAWGAttack& InAttack, const FAWGElementFX& InFX)
{
	Caster = InCaster;
	Target = InTarget;
	Attack = InAttack;
	FX = InFX;
	bWater = (FX.Element == EAWGElement::Water);

	if (FX.ApparitionSkel)
	{
		Body->SetSkeletalMesh(FX.ApparitionSkel);
		if (FX.ApparitionAnim)
		{
			Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);
			Body->PlayAnimation(FX.ApparitionAnim, true);
		}
		const FBoxSphereBounds B = FX.ApparitionSkel->GetBounds();
		const float Longest = FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z) * 2.f;
		BaseScale = (Longest > 1.f) ? (bWater ? 420.f : 360.f) / Longest : 1.f;
	}
	else if (false)
	{
		// Plus AUCUN mesh solide, quel que soit l'element : les creatures sont
		// 100 % Niagara (dragon d'eau / tornade de vent des packs).
		BodyStatic->SetStaticMesh(FX.ApparitionMesh);
		const FBoxSphereBounds B = FX.ApparitionMesh->GetBounds();
		const float Longest = FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z) * 2.f;
		BaseScale = (Longest > 1.f) ? (bWater ? 420.f : 360.f) / Longest : 1.f;
		// la creature regarde sa cible : le museau part vers l'adversaire
		BodyStatic->SetRelativeRotation(FRotator(0.f, 0.f, 0.f));
	}
	else if (bWater)
	{
		BaseScale = 1.f;   // porteur invisible : le dragon Niagara fait la taille
	}

	UMaterialInterface* Base = bWater
		? LoadObject<UMaterialInterface>(nullptr,
			TEXT("/Game/AWG/VFX/M_AWG_EauRealiste.M_AWG_EauRealiste"))
		: UAWGFXComponent::LoadCreatureMaterial();
	if (!Base)
	{
		Base = UAWGFXComponent::LoadCreatureMaterial();
	}
	if (Base)
	{
		MID = UMaterialInstanceDynamic::Create(Base, this);
		// parametres de l'eau realiste (ignores par le materiau energie)
		MID->SetVectorParameterValue(TEXT("Couleur"), FLinearColor(0.10f, 0.44f, 0.88f, 1.f));
		MID->SetScalarParameterValue(TEXT("Nits"), 1000.f);  // mesure : 2200 rendait gris sombre
		// Element identity by physics, not colour: dense flowing water with a
		// dark core; a sand-grey storm whose flesh keeps tearing open.
		MID->SetVectorParameterValue(TEXT("Color"), bWater
			? FX.Color : FLinearColor(0.80f, 0.84f, 0.90f, 1.f));
		MID->SetScalarParameterValue(TEXT("Opacity"), bWater ? 0.92f : 0.85f);
		MID->SetScalarParameterValue(TEXT("FlowSpeed"), bWater ? 1.1f : 3.2f);
		MID->SetScalarParameterValue(TEXT("Foam"), bWater ? 1.f : 0.4f);
		// Exposition verrouillee a EV100 15.8 : sous 1000 nits la creature rend
		// noire. Mesure en jeu : elle apparaissait comme une flaque sombre.
		MID->SetScalarParameterValue(TEXT("EmissiveNits"), bWater ? 700.f : 550.f);
		MID->SetScalarParameterValue(TEXT("TexAmount"), 0.30f);
		for (int32 i = 0; i < Body->GetNumMaterials(); ++i)
		{
			Body->SetMaterial(i, MID);
		}
		for (int32 i = 0; i < BodyStatic->GetNumMaterials(); ++i)
		{
			BodyStatic->SetMaterial(i, MID);
		}

		// spray / torn-air coat riding the same pose
		USkeletalMeshComponent* Shell = NewObject<USkeletalMeshComponent>(this);
		Shell->SetupAttachment(Body);
		Shell->RegisterComponent();
		Shell->SetSkeletalMesh(FX.ApparitionSkel);
		Shell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Shell->SetCastShadow(false);
		Shell->SetLeaderPoseComponent(Body);
		Shell->SetRelativeScale3D(FVector(1.07f));
		UMaterialInstanceDynamic* SM = UMaterialInstanceDynamic::Create(Base, this);
		SM->SetVectorParameterValue(TEXT("Color"), bWater
			? FLinearColor(0.72f, 0.90f, 1.f, 1.f) : FLinearColor(0.88f, 0.90f, 0.92f, 1.f));
		SM->SetScalarParameterValue(TEXT("Opacity"), 0.18f);
		SM->SetScalarParameterValue(TEXT("FlowSpeed"), bWater ? 3.3f : 6.f);
		SM->SetScalarParameterValue(TEXT("Foam"), 1.5f);
		SM->SetScalarParameterValue(TEXT("EmissiveNits"), 230.f);
		SM->SetScalarParameterValue(TEXT("TexAmount"), 0.f);
		SM->SetScalarParameterValue(TEXT("Dissolve"), 0.35f);
		for (int32 i = 0; i < Shell->GetNumMaterials(); ++i)
		{
			Shell->SetMaterial(i, SM);
		}
		// REGLE DE CHRIS : creatures 100 % Niagara. Body et Shell ne sont que
		// des PORTEURS d'animation/trajectoire — leur mesh energie translucide
		// rendait LE grand carre teal a fond noir suivi pendant tout l'ultime
		// (confonde par test dirige awg.Pouvoir 0, 10/08). On les masque sans
		// propager : le dragon Niagara attache reste seul visible.
		Body->SetVisibility(false, false);
		Shell->SetVisibility(false, false);
	}
	Glow->SetLightColor(FX.Color);

	// Sol de l'arene fige au lancement : reference commune de la nappe ET du
	// plancher de la camera d'ultime (eau comme vent).
	SolAncreZ = (Caster ? Caster->GetActorLocation().Z : GetActorLocation().Z) - 92.f;

	// L'ARENE SE SUBMERGE : une nappe d'eau monte du sol pendant l'ultime
	// aquatique et se retire a la dissipation.
	if (bWater && !UAWGFXComponent::FXCoupe(6))
	{
		if (UStaticMesh* Plan = LoadObject<UStaticMesh>(nullptr,
			TEXT("/Engine/BasicShapes/Plane.Plane")))
		{
			Submersion = NewObject<UStaticMeshComponent>(this, TEXT("Submersion"));
			Submersion->SetupAttachment(RootComponent);
			Submersion->RegisterComponent();
			Submersion->SetStaticMesh(Plan);
			Submersion->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Submersion->SetCastShadow(false);
			const FVector PosLanceur = Caster ? Caster->GetActorLocation() : FVector::ZeroVector;
			SolAncreZ = PosLanceur.Z - 92.f;
			Submersion->SetWorldLocation(FVector(0.f, 0.f, PosLanceur.Z - 190.f));
			Submersion->SetWorldScale3D(FVector(80.f, 80.f, 1.f));
			UMaterialInterface* MBase = LoadObject<UMaterialInterface>(nullptr,
				TEXT("/Game/AWG/VFX/M_AWG_EauRealiste.M_AWG_EauRealiste"));
			if (!MBase)
			{
				MBase = UAWGFXComponent::LoadCreatureMaterial();
			}
			if (MBase)
			{
				SubmersionMID = UMaterialInstanceDynamic::Create(MBase, this);
				SubmersionMID->SetVectorParameterValue(TEXT("Couleur"),
					FLinearColor(0.08f, 0.38f, 0.78f, 1.f));
				SubmersionMID->SetScalarParameterValue(TEXT("Nits"), 650.f);
				SubmersionMID->SetVectorParameterValue(TEXT("Color"),
					FLinearColor(0.16f, 0.48f, 0.80f, 1.f));
				SubmersionMID->SetScalarParameterValue(TEXT("Opacity"), 0.55f);
				SubmersionMID->SetScalarParameterValue(TEXT("FlowSpeed"), 2.2f);
				SubmersionMID->SetScalarParameterValue(TEXT("Foam"), 1.6f);
				// 5200 etait un reliquat de l'ancienne exposition EV 15.8 : la
				// passe /14 l'avait manque. Echelle calibree EV 12 : ~500-1000.
				SubmersionMID->SetScalarParameterValue(TEXT("EmissiveNits"), 620.f);
				Submersion->SetMaterial(0, SubmersionMID);
			}
		}
	}

	// MAGIC WATER : le dragon d'eau du pack EST le corps du Leviathan.
	// Il suit la meme trajectoire que la tete sculptee.
	{
		// W_Tornado ECARTE de la bete d'ultime — confondu en isolation propre
		// (awg.Statues + awg.GrilleFX 16, 10/08 : 26 % de noir, fumee autoree
		// sombre). W_Whirlwind, mesure propre, incarne la tempete volante.
		// LAVE : la bete de BurnPanthera EST la tornade volcanique FIRE AND LAVA.
		const bool bLave = (FX.Element == EAWGElement::Lava);
		if (UNiagaraSystem* Dragon = UAWGFXComponent::FXCoupe(5) ? nullptr
			: LoadObject<UNiagaraSystem>(nullptr, bLave
			? TEXT("/Game/AWG/VFX/NS_AWG_FL_Tornado_Lava.NS_AWG_FL_Tornado_Lava")
			: (bWater
			? TEXT("/Game/AWG/VFX/NS_AWG_MW_Water_Dragon.NS_AWG_MW_Water_Dragon")
			: TEXT("/Game/AWG/VFX/NS_AWG_W_Whirlwind.NS_AWG_W_Whirlwind"))))
		{
			DragonFX = UNiagaraFunctionLibrary::SpawnSystemAttached(
				Dragon, BodyStatic, NAME_None, FVector::ZeroVector,
				FRotator::ZeroRotator, EAttachLocation::SnapToTarget, true);
			if (DragonFX)
			{
				DragonFX->SetWorldScale3D(FVector(2.4f));
				DragonFX->SetCastShadow(false);
				// le Leviathan de Chris vit desormais DANS le systeme Niagara
				// (mesh du renderer remplace). ATTENTION : propagate=false —
				// DragonFX est un ENFANT de BodyStatic, le masquer avec son
				// parent cachait tout le dragon (bug constate en jeu).
				BodyStatic->SetVisibility(false, false);
			}
		}
	}

	if ((bWater || FX.Element == EAWGElement::Lava) && !UAWGFXComponent::FXCoupe(6))
	{
		// PLUIE TORRENTIELLE (eau) ou BOMBARDEMENT VOLCANIQUE (lave) :
		// pendant toute la scene, le ciel se dechire au-dessus du champ.
		if (UNiagaraSystem* Pluie = LoadObject<UNiagaraSystem>(nullptr,
			(FX.Element == EAWGElement::Lava)
			? TEXT("/Game/AWG/VFX/NS_AWG_FL_AOE_VolcanicBombardment.NS_AWG_FL_AOE_VolcanicBombardment")
			: TEXT("/Game/AWG/VFX/NS_AWG_MW_Projectile_Shower.NS_AWG_MW_Projectile_Shower")))
		{
			const FVector Centre = (Caster && Target)
				? (Caster->GetActorLocation() + Target->GetActorLocation()) * 0.5f
				: (Caster ? Caster->GetActorLocation() : FVector::ZeroVector);
			if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Pluie, Centre + FVector(0.f, 0.f, 950.f)))
			{
				NC->SetWorldScale3D(FVector(3.0f));
				NC->SetCastShadow(false);
				UAWGFXComponent::Ephemere(NC, 7.5f);   // la pluie couvre TOUTE la scene de l ultime
			}
		}
	}

	// SPELLDROP : le cercle d'invocation s'ouvre sous le lanceur — le rituel
	// qui annonce l'ultime, lisible comme dans les references Storm.
	if (Caster && !UAWGFXComponent::FXCoupe(7))
	{
		if (UNiagaraSystem* Cercle = LoadObject<UNiagaraSystem>(nullptr,
			TEXT("/Game/AWG/VFX/NS_AWG_SD_Invocation.NS_AWG_SD_Invocation")))
		{
			if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				GetWorld(), Cercle,
				Caster->GetActorLocation() - FVector(0.f, 0.f, 86.f)))
			{
				NC->SetCastShadow(false);
				UAWGFXComponent::Ephemere(NC, 2.2f);
			}
		}
	}

	ConstruireEchine();
	BuildSpline();
	EnterPhase(EAWGBeastPhase::Naissance);

	UE_LOG(LogAWG, Warning, TEXT("ULTIME %s: %s lance sa creature (%s) sur %s"),
		bWater ? TEXT("EAU") : TEXT("TEMPETE"),
		Caster ? *Caster->GetName() : TEXT("?"),
		FX.ApparitionSkel ? *FX.ApparitionSkel->GetName() : TEXT("-"),
		Target ? *Target->GetName() : TEXT("?"));

	if (UAWGFXComponent* C = Caster ? Caster->FindComponentByClass<UAWGFXComponent>() : nullptr)
	{
		C->PlayFX(bWater ? TEXT("splash_eau") : TEXT("rugissement"), 1.f, bWater ? 0.65f : 1.f);
	}
}

void AAWGUltimateBeast::BeginPlay()
{
	Super::BeginPlay();
}

void AAWGUltimateBeast::ConstruireEchine()
{
	if (bWater || UAWGFXComponent::FXCoupe(5))
	{
		return;   // le dragon Niagara du pack porte le corps : pas de spheres
	}
	// Les creatures riggees (Leviathan, tete de vent) ont un vrai corps qui
	// ondule : l'echine de spheres ne sert que pour un mesh sculpte sans os,
	// sinon elle double la creature d'un chapelet de bulles.
	if (FX.ApparitionSkel)
	{
		return;
	}
	// 26 anneaux : assez pour lire une ondulation continue, assez peu pour
	// tenir sur un GPU integre (ce sont des spheres a 768 triangles).
	static const int32 NbSegments = 26;
	UStaticMesh* Anneau = LoadObject<UStaticMesh>(nullptr,
		TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* Base = UAWGFXComponent::LoadCreatureMaterial();
	if (!Anneau || !Base)
	{
		return;
	}
	for (int32 i = 0; i < NbSegments; ++i)
	{
		UStaticMeshComponent* S = NewObject<UStaticMeshComponent>(this);
		S->SetupAttachment(RootComponent);
		S->RegisterComponent();
		S->SetStaticMesh(Anneau);
		S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		S->SetCastShadow(false);
		S->SetVisibility(false);

		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, this);
		// Le corps s'eclaircit vers la queue : l'oeil suit la tete.
		const float F = (float)i / (float)NbSegments;
		M->SetVectorParameterValue(TEXT("Color"), bWater
			? FLinearColor::LerpUsingHSV(FX.Color,
				FLinearColor(0.80f, 0.94f, 1.f, 1.f), F)
			: FLinearColor::LerpUsingHSV(FLinearColor(0.80f, 0.84f, 0.90f, 1.f),
				FLinearColor(0.95f, 0.96f, 0.98f, 1.f), F));
		M->SetScalarParameterValue(TEXT("Opacity"), bWater ? 0.90f : 0.72f);
		M->SetScalarParameterValue(TEXT("FlowSpeed"), bWater ? 1.6f : 3.4f);
		M->SetScalarParameterValue(TEXT("Foam"), bWater ? 1.3f : 0.5f);
		M->SetScalarParameterValue(TEXT("EmissiveNits"), bWater ? 660.f : 500.f);
		M->SetScalarParameterValue(TEXT("TexAmount"), 0.f);
		for (int32 k = 0; k < S->GetNumMaterials(); ++k)
		{
			S->SetMaterial(k, M);
		}
		Segments.Add(S);
		SegmentMIDs.Add(M);
	}
}

void AAWGUltimateBeast::MettreAJourEchine(float DeltaTime, float Opacite)
{
	if (Segments.Num() == 0)
	{
		return;
	}
	const FVector Tete = (Body->GetNumBones() >= 2)
		? Body->GetComponentLocation() : BodyStatic->GetComponentLocation();

	// La trace n'enregistre un point que si la tete a reellement avance :
	// sinon le corps se tasse sur place pendant les phases immobiles.
	if (Trace.Num() == 0 || FVector::DistSquared(Trace[0], Tete) > 100.f)
	{
		Trace.Insert(Tete, 0);
		if (Trace.Num() > 260)
		{
			Trace.SetNum(220, EAllowShrinking::No);
		}
	}
	if (Trace.Num() < 3)
	{
		return;
	}

	// Rayon du corps : proportionnel a la tete, avec une queue effilee.
	// Mesure en capture : a 0.34 du rayon de la tete, le corps remplissait
	// tout l'ecran et la camera se retrouvait DEDANS. Un serpent doit rester
	// plus mince que sa tete.
	const float RTete = FMath::Max(BodyStatic->Bounds.SphereRadius,
		Body->Bounds.SphereRadius);
	const float Epaisseur = FMath::Clamp(RTete * 0.13f, 18.f, 62.f);
	const float PasTrace = 2.4f;   // points de trace consommes par segment

	for (int32 i = 0; i < Segments.Num(); ++i)
	{
		const float F = (float)i / (float)Segments.Num();
		const int32 Idx = FMath::Min((int32)((i + 1) * PasTrace), Trace.Num() - 1);
		FVector P = Trace[Idx];

		// Ondulation laterale : le corps serpente autour de sa trajectoire.
		const FVector Prec = Trace[FMath::Min(Idx + 1, Trace.Num() - 1)];
		const FVector Dir = (P - Prec).GetSafeNormal();
		if (!Dir.IsNearlyZero())
		{
			const FVector Lat = FVector::CrossProduct(Dir, FVector::UpVector).GetSafeNormal();
			const float Onde = FMath::Sin(GetWorld()->GetTimeSeconds() * 11.f - i * 0.62f);
			P += Lat * Onde * Epaisseur * 0.85f
				+ FVector(0.f, 0.f, FMath::Cos(GetWorld()->GetTimeSeconds() * 9.f
					- i * 0.55f) * Epaisseur * 0.35f);
		}

		// Profil de corps : mince au cou, epais au tronc, effile a la queue.
		const float Profil = FMath::Sin(PI * FMath::Pow(F, 0.72f));
		const float R = Epaisseur * (0.35f + 0.9f * Profil);

		Segments[i]->SetVisibility(Opacite > 0.02f);
		Segments[i]->SetWorldLocation(P);
		Segments[i]->SetWorldScale3D(FVector(R / 50.f));   // sphere de rayon 50
		if (SegmentMIDs.IsValidIndex(i) && SegmentMIDs[i])
		{
			SegmentMIDs[i]->SetScalarParameterValue(TEXT("Opacity"),
				Opacite * (bWater ? 0.90f : 0.72f) * (0.45f + 0.55f * Profil));
		}
	}
}

void AAWGUltimateBeast::BuildSpline()
{
	if (!Caster)
	{
		return;
	}
	const FVector A = Caster->GetActorLocation() + FVector(0.f, 0.f, 60.f);
	const FVector B = Target ? Target->GetActorLocation() + FVector(0.f, 0.f, 90.f)
		: A + Caster->GetActorForwardVector() * 900.f;
	const FVector Fwd = (B - A).GetSafeNormal2D();
	const FVector Side = FVector::CrossProduct(Fwd, FVector::UpVector);
	const float Span = FVector::Dist2D(A, B);

	// Mesure en jeu : avec des decalages en unites FIXES, deux combattants
	// proches (~200 u) envoyaient la creature completement hors cadre. Les
	// ecarts sont donc proportionnels a la distance, avec un plafond doux.
	const float L = FMath::Clamp(Span, 260.f, 1600.f);
	const float Lat = L * 0.22f;    // amplitude laterale de la serpentine
	const float Haut = L * 0.34f;   // hauteur de l'arc

	Spline->ClearSplinePoints(false);
	if (bWater)
	{
		// LEVIATHAN SUPREME : il JAILLIT DU SOL devant sa lanceuse, monte en
		// arc au-dessus du champ de bataille, fond sur la cible et REPLONGE
		// derriere elle. Jamais de flottement sur place.
		const float SolZ = A.Z - 60.f;
		Spline->AddSplinePoint(FVector(A.X, A.Y, SolZ - 320.f) + Fwd * 140.f,
			ESplineCoordinateSpace::World, false);              // sous le sable
		Spline->AddSplinePoint(A + Fwd * Span * 0.18f + FVector(0.f, 0.f, 60.f),
			ESplineCoordinateSpace::World, false);              // l'emergence
		Spline->AddSplinePoint(A + Fwd * Span * 0.50f + Side * Lat * 0.6f
			+ FVector(0.f, 0.f, Haut * 1.15f), ESplineCoordinateSpace::World, false);
	}
	else
	{
		// La panthere de tempete contourne au ras du sable, puis se cabre.
		Spline->AddSplinePoint(A, ESplineCoordinateSpace::World, false);
		Spline->AddSplinePoint(A + Fwd * Span * 0.25f + Side * Lat * 1.4f
			+ FVector(0.f, 0.f, Haut * 0.10f), ESplineCoordinateSpace::World, false);
		Spline->AddSplinePoint(A + Fwd * Span * 0.60f + Side * Lat * 0.9f
			+ FVector(0.f, 0.f, Haut * 0.08f), ESplineCoordinateSpace::World, false);
		Spline->AddSplinePoint(A + Fwd * Span * 0.85f
			+ FVector(0.f, 0.f, Haut * 0.45f), ESplineCoordinateSpace::World, false);
	}
	Spline->AddSplinePoint(B, ESplineCoordinateSpace::World, false);
	// La creature ne s'ARRETE pas sur sa cible : elle la TRAVERSE. Sans ce
	// point de sortie, le corps ne balayait jamais l'adversaire et seule la
	// tete arrivait au contact.
	Spline->AddSplinePoint(B + Fwd * FMath::Max(Span * 0.75f, 420.f)
		+ FVector(0.f, 0.f, bWater ? 120.f : 40.f),
		ESplineCoordinateSpace::World, true);

	// Ou tombe la cible sur la courbe : la frappe s'y produit, la traversee
	// occupe le reste. Sans ce repere, la creature frappait en bout de course.
	const int32 N = Spline->GetNumberOfSplinePoints();
	const float LTot = Spline->GetSplineLength();
	AlphaCible = (LTot > 1.f)
		? FMath::Clamp(Spline->GetDistanceAlongSplineAtSplinePoint(N - 2) / LTot,
			0.35f, 0.92f)
		: 0.78f;
}

void AAWGUltimateBeast::EnterPhase(EAWGBeastPhase NewPhase)
{
	Phase = NewPhase;
	PhaseT = 0.f;

	UAWGFXComponent* C = Caster ? Caster->FindComponentByClass<UAWGFXComponent>() : nullptr;
	switch (Phase)
	{
	case EAWGBeastPhase::Acceleration:
		if (C)
		{
			C->PlayFX(TEXT("whoosh_vent"), 0.9f, bWater ? 0.8f : 1.1f);
		}
		break;
	case EAWGBeastPhase::Frappe:
		// Slow-motion beat right before the hit lands.
		if (CasterIsPlayer())
		{
			UGameplayStatics::SetGlobalTimeDilation(this, 0.35f);
			bSlowmo = true;
		}
		if (C)
		{
			C->PlayFX(bWater ? TEXT("splash_eau") : TEXT("rugissement"), 1.f, bWater ? 0.8f : 1.2f);
		}
		break;
	case EAWGBeastPhase::Impact:
		if (bSlowmo)
		{
			UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
			bSlowmo = false;
		}
		DoImpact();
		break;
	default:
		break;
	}
}

bool AAWGUltimateBeast::CasterIsPlayer() const
{
	return Caster && Cast<APlayerController>(Caster->GetController()) != nullptr;
}

void AAWGUltimateBeast::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	PhaseT += DeltaTime;

	const float Len = PhaseLen(Phase);
	const float T = FMath::Clamp(PhaseT / Len, 0.f, 1.f);

	// --- travel along the spline, per-phase pacing ---
	switch (Phase)
	{
	case EAWGBeastPhase::Naissance:    PathAlpha = 0.04f * EaseInOut(T); break;
	case EAWGBeastPhase::Formation:    PathAlpha = 0.04f + 0.10f * EaseInOut(T); break;
	case EAWGBeastPhase::Acceleration:
		PathAlpha = 0.14f + (AlphaCible * 0.90f - 0.14f) * (T * T); break;
	case EAWGBeastPhase::Frappe:
		// arrivee exacte sur la cible en fin de phase
		PathAlpha = AlphaCible * 0.90f + AlphaCible * 0.10f * EaseInOut(T); break;
	case EAWGBeastPhase::Impact:
		// LA TRAVERSEE : le corps entier balaie l'adversaire
		PathAlpha = AlphaCible + (1.f - AlphaCible) * EaseInOut(T); break;
	default:                           PathAlpha = 1.f; break;
	}

	const float SplineLen = Spline->GetSplineLength();
	const float DistOnSpline = SplineLen * PathAlpha;
	FVector Pos = Spline->GetLocationAtDistanceAlongSpline(DistOnSpline, ESplineCoordinateSpace::World);
	FVector Tangent = Spline->GetTangentAtDistanceAlongSpline(DistOnSpline, ESplineCoordinateSpace::World).GetSafeNormal();

	// during the hunt, keep re-aiming the tail of the spline at a moving target
	if (Target && Phase == EAWGBeastPhase::Acceleration)
	{
		// L'avant-dernier point EST la cible ; le dernier est la sortie, qu'on
		// repousse au-dela pour que le corps la traverse vraiment.
		const int32 Nb = Spline->GetNumberOfSplinePoints();
		const FVector Cible = Target->GetActorLocation() + FVector(0.f, 0.f, 90.f);
		const FVector Vers = Caster
			? (Cible - Caster->GetActorLocation()).GetSafeNormal2D() : FVector::ForwardVector;
		Spline->SetLocationAtSplinePoint(Nb - 2, Cible,
			ESplineCoordinateSpace::World, false);
		Spline->SetLocationAtSplinePoint(Nb - 1,
			Cible + Vers * 620.f + FVector(0.f, 0.f, bWater ? 120.f : 40.f),
			ESplineCoordinateSpace::World, true);
	}

	// weave and bank while cruising; settle when striking
	const float Weave = (Phase == EAWGBeastPhase::Acceleration)
		? FMath::Sin(GetGameTimeSinceCreation() * (bWater ? 7.f : 10.f)) : 0.f;
	const FVector SideV = FVector::CrossProduct(Tangent, FVector::UpVector);
	Pos += SideV * Weave * (bWater ? 55.f : 35.f);

	FRotator Look = Tangent.Rotation();
	Look.Roll = Weave * (bWater ? 26.f : 14.f);

	// --- grow into existence, dissolve out of it ---
	float ScaleMul = 1.f;
	float Opacity = bWater ? 0.9f : 0.55f;
	if (Phase == EAWGBeastPhase::Naissance)
	{
		ScaleMul = 0.15f + 0.45f * T;
		Opacity *= 0.4f + 0.6f * T;
	}
	else if (Phase == EAWGBeastPhase::Formation)
	{
		ScaleMul = 0.60f + 0.40f * EaseInOut(T);
	}
	else if (Phase == EAWGBeastPhase::Dissipation)
	{
		ScaleMul = 1.f - 0.5f * T;
		Opacity *= (1.f - T);
	}

	Body->SetWorldLocation(Pos);
	Body->SetWorldRotation(Look);
	Body->SetWorldScale3D(FVector(BaseScale * ScaleMul));
	// le corps sculpte suit exactement le meme vol : plus rien ne flotte
	BodyStatic->SetWorldLocation(Pos);
	BodyStatic->SetWorldRotation(Look);
	BodyStatic->SetWorldScale3D(FVector(BaseScale * ScaleMul));
	// L'echine suit la tete : la creature ondule au lieu de glisser en bloc.
	MettreAJourEchine(DeltaTime, Opacity);

	// Submersion : l'eau envahit l'arene pendant la charge, se retire ensuite.
	// ANCREE AU SOL fige au lancement — suivre le Z vivant du lanceur faisait
	// MONTER la nappe avec lui quand il etait projete : la camera passait sous
	// l'eau et l'ecran devenait un grand rectangle sombre (mesure, 10/08).
	if (Submersion && Caster)
	{
		const float SolZ = SolAncreZ;
		float Niveau;
		if (Phase == EAWGBeastPhase::Dissipation)
		{
			Niveau = FMath::Lerp(SolZ + 42.f, SolZ - 190.f, EaseInOut(T));
		}
		else
		{
			const float Avancee = FMath::Clamp(GetGameTimeSinceCreation() / 1.1f, 0.f, 1.f);
			Niveau = FMath::Lerp(SolZ - 190.f, SolZ + 42.f, EaseInOut(Avancee));
		}
		Submersion->SetWorldLocation(FVector(0.f, 0.f, Niveau));
	}
	if (MID)
	{
		MID->SetScalarParameterValue(TEXT("Opacity"), Opacity);
		if (!bWater)
		{
			// surface shiver only: the feline silhouette must never cloud over
			MID->SetScalarParameterValue(TEXT("Dissolve"),
				0.04f + 0.08f * (0.5f + 0.5f * FMath::Sin(GetGameTimeSinceCreation() * 2.3f)));
		}
	}
	if (Glow)
	{
		Glow->SetIntensity(4.f * ScaleMul);
	}

	EmitTrail(DeltaTime);
	SwayVegetation(DeltaTime);
	UpdateCamera(DeltaTime);

	// phase clock
	if (PhaseT >= Len && Phase != EAWGBeastPhase::Dissipation)
	{
		EnterPhase((EAWGBeastPhase)((uint8)Phase + 1));
	}
	else if (Phase == EAWGBeastPhase::Dissipation && PhaseT >= Len)
	{
		Destroy();
	}
}

void AAWGUltimateBeast::UpdateCamera(float DeltaTime)
{
	if (!CasterIsPlayer())
	{
		return;
	}
	APlayerController* PC = Cast<APlayerController>(Caster->GetController());
	if (!PC)
	{
		return;
	}

	const FVector BodyPos = Body->GetComponentLocation();
	FVector CamPos;
	FVector LookAt;

	switch (Phase)
	{
	case EAWGBeastPhase::Naissance:
	{
		// low close-up on the caster as the power is born out of them
		const FVector F = Caster->GetActorForwardVector();
		const FVector S = FVector::CrossProduct(F, FVector::UpVector);
		CamPos = Caster->GetActorLocation() + F * 260.f + S * 160.f + FVector(0.f, 0.f, 60.f);
		LookAt = Caster->GetActorLocation() + FVector(0.f, 0.f, 110.f);
		break;
	}
	case EAWGBeastPhase::Formation:
	{
		// pull out to frame caster and creature together
		const FVector F = Caster->GetActorForwardVector();
		const FVector S = FVector::CrossProduct(F, FVector::UpVector);
		CamPos = Caster->GetActorLocation() - F * 240.f + S * 420.f + FVector(0.f, 0.f, 240.f);
		LookAt = (Caster->GetActorLocation() + BodyPos) * 0.5f + FVector(0.f, 0.f, 80.f);
		break;
	}
	case EAWGBeastPhase::Acceleration:
	{
		// Camera de poursuite : reculee et decalee sur le cote pour cadrer le
		// serpent ENTIER et sa cible, jamais depuis l'interieur du corps.
		const FVector Tang = Body->GetForwardVector();
		const FVector Cote = FVector::CrossProduct(Tang, FVector::UpVector).GetSafeNormal();
		CamPos = BodyPos - Tang * 760.f + Cote * 430.f + FVector(0.f, 0.f, 330.f);
		LookAt = Target ? Target->GetActorLocation() + FVector(0.f, 0.f, 80.f)
			: BodyPos + Tang * 600.f;
		break;
	}
	default:
	{
		// side shot on the victim for the strike, the impact and the falloff
		const FVector Base = Target ? Target->GetActorLocation() : BodyPos;
		const FVector Away = (BodyPos - Base).GetSafeNormal2D();
		const FVector S = FVector::CrossProduct(Away, FVector::UpVector);
		CamPos = Base + S * 480.f + Away * 160.f + FVector(0.f, 0.f, 170.f);
		LookAt = (Base + BodyPos) * 0.5f + FVector(0.f, 0.f, 70.f);
		break;
	}
	}

	// LA CAMERA NE PASSE JAMAIS SOUS LE SOL : pendant la naissance/acceleration
	// la bete voyage SOUS le sable — la suivre plongeait l'ecran dans le vide
	// noir sous le decor (LE grand rectangle noir des ultimes, confondu par
	// capture le 10/08 : mer vue de dessous + dalle en silhouette).
	// ... et bien AU-DESSUS de la ligne de submersion (+42) : la raser en
	// incidence rasante remplissait l'ecran de sa face sombre (mesure).
	CamPos.Z = FMath::Max(CamPos.Z, SolAncreZ + 280.f);
	// ... ni dans les dunes. Le rayon se LIT sur le terrain au lieu d'etre
	// recopie : le commentaire disait deja 1700 alors que le nombre disait
	// 1500, et c'est exactement ainsi qu'une arene finit par avoir trois
	// bords differents selon qui la regarde.
	{
		FVector2D XY(CamPos.X, CamPos.Y);
		if (XY.Size() > AWGTerrain::Rayon)
		{
			XY *= AWGTerrain::Rayon / XY.Size();
			CamPos.X = XY.X; CamPos.Y = XY.Y;
		}
	}
	Cam->SetWorldLocation(FMath::VInterpTo(Cam->GetComponentLocation(), CamPos, DeltaTime, 7.f));
	Cam->SetWorldRotation(FMath::RInterpTo(Cam->GetComponentRotation(),
		(LookAt - Cam->GetComponentLocation()).Rotation(), DeltaTime, 8.f));

	if (!bViewTaken)
	{
		bViewTaken = true;
		Cam->SetWorldLocation(CamPos);
		Cam->SetWorldRotation((LookAt - CamPos).Rotation());
		PC->SetViewTargetWithBlend(this, 0.25f);
	}
	if (Phase == EAWGBeastPhase::Dissipation && PhaseT > 0.25f && bViewTaken)
	{
		// hand the camera back to gameplay
		PC->SetViewTargetWithBlend(Caster, 0.45f);
		bViewTaken = false;
	}
}

void AAWGUltimateBeast::DoImpact()
{
	if (bImpactDone)
	{
		return;
	}
	bImpactDone = true;

	UAWGFXComponent* C = Caster ? Caster->FindComponentByClass<UAWGFXComponent>() : nullptr;
	const FVector At = (Body->GetNumBones() >= 2)
		? Body->GetComponentLocation() : BodyStatic->GetComponentLocation();

	// Le rayon d'impact suit la taille reelle de la creature : un Leviathan de
	// 4 m ne doit pas rater sa cible pour 30 cm.
	const float Portee = FMath::Max(420.f,
		(Body->GetNumBones() >= 2 ? Body : (USceneComponent*)BodyStatic)
			->Bounds.SphereRadius * 1.2f);
	if (Target && !Target->IsDead()
		&& FVector::Dist(At, Target->GetActorLocation()) < Portee)
	{
		Target->ReceiveHit(Caster, Attack);
		// La cible est REELLEMENT emportee : sans ca l'impact ne se lit pas,
		// seule la barre de vie bougeait.
		// Emportee DANS le sens de passage du corps : elle est balayee par la
		// creature, pas repoussee par une explosion.
		FVector Sens = (Body->GetNumBones() >= 2 ? Body : (USceneComponent*)BodyStatic)
			->GetForwardVector().GetSafeNormal2D();
		if (Sens.IsNearlyZero() && Caster)
		{
			Sens = (Target->GetActorLocation() - Caster->GetActorLocation()).GetSafeNormal2D();
		}
		Target->LaunchCharacter(Sens * 1150.f + FVector(0.f, 0.f, 560.f), true, true);
	}
	if (C)
	{
		C->OnHitLanded(At);
		C->SpawnClashBurst(At, FLinearColor::White);
		C->PlayFX(TEXT("impact_coup"), 1.f, 0.8f);
		// Impact d'ultime LAVE : la vague volcanique lineaire FIRE AND LAVA.
		if (UNiagaraSystem* Vague = UAWGFXComponent::FXCoupe(7) ? nullptr
			: LoadObject<UNiagaraSystem>(nullptr,
			(FX.Element == EAWGElement::Lava)
			? TEXT("/Game/AWG/VFX/NS_AWG_FL_AOE_LinearVolcanicWave.NS_AWG_FL_AOE_LinearVolcanicWave")
			: (bWater
			? TEXT("/Game/AWG/VFX/NS_AWG_MW_Giant_Wave.NS_AWG_MW_Giant_Wave")
			: TEXT("/Game/AWG/VFX/NS_AWG_W_Explosion.NS_AWG_W_Explosion"))))
		{
				if (UNiagaraComponent* NC = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
					GetWorld(), Vague, At, (Target && Caster)
						? (Target->GetActorLocation() - Caster->GetActorLocation()).Rotation()
						: FRotator::ZeroRotator))
				{
					NC->SetCastShadow(false);
					NC->SetWorldScale3D(FVector(1.15f));
					UAWGFXComponent::Ephemere(NC, 3.2f);
				}
		}
		// (simulation FLIP retiree : domaine 2D = carre noir sous EV 15.8 ;
		//  la Giant_Wave et le splash MAGIC WATER portent l'explosion)

		// La scene d'impact, lisible de loin : une colonne qui jaillit du sol
		// sous la cible, une couronne au sol, et une gerbe qui retombe.
		const FVector Sol(At.X, At.Y,
			(Target ? Target->GetActorLocation().Z : At.Z) - 88.f);
		const FLinearColor Teinte = bWater
			? FLinearColor(0.55f, 0.85f, 1.f, 1.f)
			: FLinearColor(0.92f, 0.94f, 0.96f, 1.f);
		// la colonne (monumentale : c'est l'Ultimate)
		for (int32 i = 0; i < 26; ++i)
		{
			const float A = FMath::FRandRange(0.f, 2.f * PI);
			const float Rr = FMath::FRandRange(0.f, 110.f);
			C->SpawnCard(Sol + FVector(FMath::Cos(A) * Rr, FMath::Sin(A) * Rr, 10.f),
				FRotator(0.f, FMath::RadiansToDegrees(A), 0.f),
				FVector(0.8f, 0.3f, 0.3f), FVector(1.4f, 3.4f, 3.4f),
				0.85f, Teinte, C->GetArcSheetMesh(),
				FVector(0.f, 0.f, FMath::FRandRange(700.f, 1250.f)),
				FMath::FRandRange(-120.f, 120.f));
		}
		// la couronne au sol
		for (int32 i = 0; i < 30; ++i)
		{
			const float A = (float)i / 18.f * 2.f * PI;
			const FVector R(FMath::Cos(A), FMath::Sin(A), 0.f);
			C->SpawnMote(Sol + R * 60.f + FVector(0, 0, 12.f),
				FVector(0.16f), FVector(0.03f), 0.75f, Teinte,
				R * FMath::FRandRange(560.f, 1000.f) + FVector(0, 0, 260.f), 1150.f);
		}
		// la gerbe qui retombe
		for (int32 i = 0; i < 22; ++i)
		{
			const float A = FMath::FRandRange(0.f, 2.f * PI);
			const FVector Dir(FMath::Cos(A) * 0.6f, FMath::Sin(A) * 0.6f,
				FMath::FRandRange(1.2f, 2.4f));
			C->SpawnMote(Sol + FVector(0, 0, 40.f), FVector(0.09f), FVector(0.02f),
				1.15f, Teinte, Dir.GetSafeNormal() * FMath::FRandRange(420.f, 900.f),
				1300.f);
		}
	}
	if (CasterIsPlayer())
	{
		if (APlayerController* PC = Cast<APlayerController>(Caster->GetController()))
		{
			PC->PlayerCameraManager->StartCameraShake(UAWGHitCameraShake::StaticClass(), 3.0f);
		}
	}
}

void AAWGUltimateBeast::EmitTrail(float DeltaTime)
{
	UAWGFXComponent* C = Caster ? Caster->FindComponentByClass<UAWGFXComponent>() : nullptr;
	if (!C)
	{
		return;
	}
	TrailAccum += DeltaTime;
	if (TrailAccum < 0.05f)
	{
		return;
	}
	TrailAccum = 0.f;

	// Le Leviathan et le souffle de vent sont des meshes sculptes : ils n'ont
	// aucun os. On echantillonne alors le long de leur volume, sinon le sillage
	// ne partait jamais et la scene restait vide.
	FVector BodyP;
	const int32 NumB = Body->GetNumBones();
	if (NumB >= 2)
	{
		BodyP = Body->GetBoneLocation(Body->GetBoneName(FMath::RandRange(1, NumB - 1)));
	}
	else
	{
		const FVector C0 = BodyStatic->GetComponentLocation();
		const FVector Fwd = BodyStatic->GetForwardVector();
		const FVector Side = BodyStatic->GetRightVector();
		const float R = BodyStatic->Bounds.SphereRadius;
		BodyP = C0 + Fwd * FMath::FRandRange(-R * 0.6f, R * 0.6f)
			+ Side * FMath::FRandRange(-R * 0.25f, R * 0.25f)
			+ FVector(0.f, 0.f, FMath::FRandRange(-R * 0.2f, R * 0.3f));
	}

	if (bWater)
	{
		// spray, droplets and a low mist sheet under the flying serpent
		C->SpawnMote(BodyP, FVector(0.06f), FVector(0.015f), 0.8f, FX.Color * 1.1f,
			FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), -0.6f) * 160.f, 950.f);
		if (FMath::FRand() < 0.5f)
		{
			C->SpawnMote(FVector(BodyP.X, BodyP.Y, Caster->GetActorLocation().Z - 70.f),
				FVector(0.5f, 0.5f, 0.08f), FVector(1.1f, 1.1f, 0.12f), 0.8f,
				FLinearColor(0.75f, 0.85f, 0.95f, 1.f) * 0.4f, FVector(0.f, 0.f, 25.f));
		}
	}
	else
	{
		// the storm sheds debris, dust and torn air
		C->SpawnMote(BodyP, FVector(0.38f, 0.03f, 0.03f), FVector(0.06f, 0.01f, 0.01f), 0.4f,
			FX.Color * 0.8f, FVector::ZeroVector, 0.f, 900.f);
		C->SpawnMote(BodyP + FVector(0, 0, -30.f), FVector(0.08f), FVector(0.20f), 0.6f,
			FLinearColor(0.94f, 0.88f, 0.74f, 1.f),   // sable clair, jamais sombre
			FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), 0.4f) * 260.f, 250.f, 400.f);
	}
}

void AAWGUltimateBeast::SwayVegetation(float DeltaTime)
{
	VegScanAccum += DeltaTime;
	const FVector At = Body->GetComponentLocation();

	if (VegScanAccum >= 0.25f)
	{
		VegScanAccum = 0.f;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			AActor* A = *It;
			if (!A->GetActorLabel().StartsWith(TEXT("Beach_Palmier")))
			{
				continue;
			}
			if (FVector::Dist2D(A->GetActorLocation(), At) < 1600.f && !Sway.Contains(A))
			{
				Sway.Add(A, 1.4f);
				SwayBase.Add(A, A->GetActorRotation());
			}
		}
	}

	for (auto It = Sway.CreateIterator(); It; ++It)
	{
		AActor* A = It->Key.Get();
		if (!A)
		{
			It.RemoveCurrent();
			continue;
		}
		It->Value -= DeltaTime;
		const FRotator Base = SwayBase.FindRef(It->Key);
		if (It->Value <= 0.f)
		{
			A->SetActorRotation(Base);
			SwayBase.Remove(It->Key);
			It.RemoveCurrent();
			continue;
		}
		// palms whip in the creature's wake, then settle
		const float Amp = 6.5f * FMath::Min(1.f, It->Value);
		const float W = GetGameTimeSinceCreation() * 9.f;
		FRotator R = Base;
		R.Roll += Amp * FMath::Sin(W);
		R.Pitch += 0.5f * Amp * FMath::Sin(W * 1.3f);
		A->SetActorRotation(R);
	}
}

void AAWGUltimateBeast::EndPlay(const EEndPlayReason::Type Reason)
{
	// never leave the world in a bent state
	for (auto& P : SwayBase)
	{
		if (AActor* A = P.Key.Get())
		{
			A->SetActorRotation(P.Value);
		}
	}
	if (bSlowmo)
	{
		UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
	}
	if (bViewTaken && Caster)
	{
		if (APlayerController* PC = Cast<APlayerController>(Caster->GetController()))
		{
			PC->SetViewTargetWithBlend(Caster, 0.3f);
		}
	}
	Super::EndPlay(Reason);
}
