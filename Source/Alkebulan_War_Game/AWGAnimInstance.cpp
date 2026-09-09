#include "AWGAnimInstance.h"

#include "Alkebulan_War_Game.h"
#include "Animation/AnimSequenceBase.h"
#include "Animation/BlendSpace.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimationAsset.h"
#include "Animation/AnimNotifies/AnimNotify.h"
#include "Animation/AnimNotifies/AnimNotifyState.h"
#include "AnimationRuntime.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace AWGAnim
{
	// Actif par defaut depuis la verification en jeu du 07/09 : le test
	// complet passe avec le fondu (aucun plantage, pose correcte, degats
	// appliques), et un fondu ne peut pas etre pire qu'une coupe franche
	// pour le probleme de snapping. `awg.Fondu 0` revient a l'ancien
	// comportement en une commande.
	static bool bFondu = true;
	static FAutoConsoleVariableRef CVarFondu(
		TEXT("awg.Fondu"), bFondu,
		TEXT("1 = les clips se fondent l'un dans l'autre au lieu de couper net"));

	bool FonduActif() { return bFondu; }

	// Actif par defaut, et c'est sans risque : le maillage joue aujourd'hui
	// (V5) ne porte pas d'os de torsion, le pilote ne trouve rien et se tait.
	// Il prendra effet le jour ou le V6 sera importe, sans autre changement.
	static bool bTorsions = true;
	static FAutoConsoleVariableRef CVarTorsions(
		TEXT("awg.Torsions"), bTorsions,
		TEXT("1 = le roulis se repartit sur les os de torsion des membres"));

	bool TorsionsActives() { return bTorsions; }

	static bool bRespiration = true;
	static FAutoConsoleVariableRef CVarRespiration(
		TEXT("awg.Respiration"), bRespiration,
		TEXT("1 = la poitrine se souleve et s'ouvre, la cadence suit l'effort"));

	bool RespirationActive() { return bRespiration; }
}

namespace
{
	/**
	 * L'AXE DES MEMBRES DE CE SQUELETTE.
	 *
	 * Mesure le 09/09 sur les quatre chaines : la translation locale de l'os
	 * enfant, dans le repere de son parent, vaut (0,-1,0) — unanimement. Ce
	 * n'est PAS la convention du mannequin Epic (1,0,0), qui etait posee dans
	 * le Control Rig et qui aurait vrille les membres.
	 */
	const FVector AxeMembre(0.f, -1.f, 0.f);

	/**
	 * La part AXIALE d'une rotation : sa composante autour de l'axe donne.
	 *
	 * C'est la decomposition swing/twist, et elle est indispensable ici.
	 * Recopier telle quelle la rotation du poignet sur l'avant-bras
	 * vrillerait le membre chaque fois que la main se PLIE, alors que seul
	 * son ROULIS doit se propager. On projette donc la partie vectorielle du
	 * quaternion sur l'axe et on renormalise : ce qui reste est le roulis pur.
	 *
	 * Cas degenere : quand la rotation approche 180 degres hors axe, la
	 * projection tend vers zero et le quaternion n'est plus normalisable. On
	 * rend alors l'identite — aucune torsion plutot qu'une torsion inventee.
	 */
	FQuat PartieAxiale(const FQuat& Q, const FVector& Axe)
	{
		const FVector Vec(Q.X, Q.Y, Q.Z);
		const FVector Proj = FVector::DotProduct(Vec, Axe) * Axe;
		FQuat T(Proj.X, Proj.Y, Proj.Z, Q.W);
		const float Norme = T.SizeSquared();
		if (Norme < KINDA_SMALL_NUMBER)
		{
			return FQuat::Identity;
		}
		T.Normalize();
		return T;
	}

	/**
	 * La table des torsions. Les noms sont ceux poses par rigger_corps.py.
	 *
	 * Les fractions suivent la position de l'os le long du segment — 1/3 et
	 * 2/3 — parce que c'est la seule repartition qui rende le champ de
	 * rotation LINEAIRE le long du membre. Un os assis a 2/3 qui ne tournerait
	 * que de la moitie du roulis creerait du cisaillement a chaque gradient
	 * de poids : mesure faite, le pic d'etirement passait de x1,66 a x2,11.
	 */
	const FAWGTorsion Torsions[] = {
		// avant-bras : le roulis vient de la main, il croit vers le poignet
		{ TEXT("LeftForeArmTwist1"),  TEXT("LeftHand"),      1.f / 3.f, false },
		{ TEXT("LeftForeArmTwist2"),  TEXT("LeftHand"),      2.f / 3.f, false },
		{ TEXT("RightForeArmTwist1"), TEXT("RightHand"),     1.f / 3.f, false },
		{ TEXT("RightForeArmTwist2"), TEXT("RightHand"),     2.f / 3.f, false },
		// mollet : le roulis vient du pied
		{ TEXT("LeftLegTwist1"),      TEXT("LeftFoot"),      1.f / 3.f, false },
		{ TEXT("LeftLegTwist2"),      TEXT("LeftFoot"),      2.f / 3.f, false },
		{ TEXT("RightLegTwist1"),     TEXT("RightFoot"),     1.f / 3.f, false },
		{ TEXT("RightLegTwist2"),     TEXT("RightFoot"),     2.f / 3.f, false },
		// bras : la peau de l'epaule est retenue, on CONTRE d'autant plus
		// qu'on en est proche
		{ TEXT("LeftArmTwist1"),      TEXT("LeftArm"),       2.f / 3.f, true },
		{ TEXT("LeftArmTwist2"),      TEXT("LeftArm"),       1.f / 3.f, true },
		{ TEXT("RightArmTwist1"),     TEXT("RightArm"),      2.f / 3.f, true },
		{ TEXT("RightArmTwist2"),     TEXT("RightArm"),      1.f / 3.f, true },
		// cuisse : meme raison a la hanche
		{ TEXT("LeftUpLegTwist1"),    TEXT("LeftUpLeg"),     2.f / 3.f, true },
		{ TEXT("LeftUpLegTwist2"),    TEXT("LeftUpLeg"),     1.f / 3.f, true },
		{ TEXT("RightUpLegTwist1"),   TEXT("RightUpLeg"),    2.f / 3.f, true },
		{ TEXT("RightUpLegTwist2"),   TEXT("RightUpLeg"),    1.f / 3.f, true },
	};
}

void FAWGLecteur::Avancer(float Delta)
{
	if (!Clip)
	{
		return;
	}
	const float Duree = Clip->GetPlayLength();
	if (Duree <= 0.f)
	{
		return;
	}
	Temps += Delta * Cadence;
	if (bBoucle)
	{
		// La cadence peut etre NEGATIVE : la course jouee a l'envers quand
		// le combattant recule. Le modulo doit donc marcher dans les deux sens.
		Temps = FMath::Fmod(Temps, Duree);
		if (Temps < 0.f)
		{
			Temps += Duree;
		}
	}
	else
	{
		Temps = FMath::Clamp(Temps, 0.f, Duree);
	}
}

// ---------------------------------------------------------------- proxy

void FAWGAnimProxy::Initialize(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::Initialize(InAnimInstance);
}

void FAWGAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	// Recopie sur le FIL DE JEU : le proxy ne lit jamais l'instance ailleurs.
	if (const UAWGAnimInstance* Inst = Cast<UAWGAnimInstance>(InAnimInstance))
	{
		Entrant = Inst->Entrant;
		Sortant = Inst->Sortant;
		Fondu = Inst->Fondu;
		FonduDuree = Inst->FonduDuree;
		bLocomotion = Inst->bLocomotion;
		VitesseVue = Inst->Vitesse;
	}
}

void FAWGAnimProxy::Update(float DeltaSeconds)
{
	FAnimInstanceProxy::Update(DeltaSeconds);
	// Le temps de la respiration ne se remet JAMAIS a zero : un souffle
	// interrompu a chaque changement de clip se verrait immediatement.
	TempsVie += DeltaSeconds;
	Entrant.Avancer(DeltaSeconds);
	Sortant.Avancer(DeltaSeconds);
	// En locomotion le fondu ne suit pas le temps mais la VITESSE : il est
	// pose a chaque image par JouerLocomotion, on ne le fait pas deriver.
	if (!bLocomotion && Fondu < 1.f && FonduDuree > KINDA_SMALL_NUMBER)
	{
		Fondu = FMath::Min(1.f, Fondu + DeltaSeconds / FonduDuree);
	}
}

bool FAWGAnimProxy::Evaluate(FPoseContext& Output)
{
	if (!Entrant.EstValide())
	{
		Output.ResetToRefPose();
		return true;
	}

	auto Echantillonner = [&Output](const FAWGLecteur& L, FPoseContext& Ctx)
	{
		FAnimationPoseData Donnees(Ctx.Pose, Ctx.Curve, Ctx.CustomAttributes);
		FAnimExtractContext Extraction;
		Extraction.CurrentTime = L.Temps;
		Extraction.bExtractRootMotion = false;
		Extraction.bLooping = L.bBoucle;
		L.Clip->GetAnimationPose(Donnees, Extraction);
	};

	// Fondu termine, ou rien a fondre : une seule evaluation, pas deux.
	if (Fondu >= 1.f || !Sortant.EstValide())
	{
		Echantillonner(Entrant, Output);
		RepartirTorsions(Output);
		Respirer(Output);
		return true;
	}

	FPoseContext PoseEntrante(this);
	FPoseContext PoseSortante(this);
	Echantillonner(Entrant, PoseEntrante);
	Echantillonner(Sortant, PoseSortante);

	FAnimationPoseData Sortie(Output.Pose, Output.Curve, Output.CustomAttributes);
	const FAnimationPoseData A(PoseEntrante.Pose, PoseEntrante.Curve,
		PoseEntrante.CustomAttributes);
	const FAnimationPoseData B(PoseSortante.Pose, PoseSortante.Curve,
		PoseSortante.CustomAttributes);
	// Poids du PREMIER argument : Fondu monte de 0 a 1 vers l'entrant.
	FAnimationRuntime::BlendTwoPosesTogether(A, B, Fondu, Sortie);
	// APRES le melange, jamais avant : la torsion se calcule sur la pose
	// finalement retenue, sinon elle serait elle-meme melangee et diluee.
	RepartirTorsions(Output);
	Respirer(Output);
	return true;
}

void FAWGAnimProxy::Respirer(FPoseContext& Output)
{
	if (!AWGAnim::RespirationActive())
	{
		return;
	}
	const FBoneContainer& Os = Output.Pose.GetBoneContainer();

	// CADENCE ET AMPLITUDE SUIVENT L'EFFORT. Au repos, un souffle lent et
	// ample — c'est lui qui se voit et qui donne la vie. En pleine course,
	// court et rapide. Sans ce lien la respiration serait un decor qui
	// tourne toujours pareil, et l'oeil le repere aussitot.
	const float Effort = FMath::Clamp(VitesseVue / 600.f, 0.f, 1.f);
	const float Cadence = FMath::Lerp(0.26f, 0.72f, Effort);   // Hz
	const float Ampleur = FMath::Lerp(1.0f, 0.62f, Effort);

	const float Phase = TempsVie * Cadence * 2.f * PI;
	// L'inspiration est plus VIVE que l'expiration : un souffle n'est pas une
	// sinusoide. On penche le signal en accentuant la montee.
	const float Brut = FMath::Sin(Phase);
	const float Souffle = Brut >= 0.f
		? FMath::Pow(Brut, 0.75f)
		: -FMath::Pow(-Brut, 1.35f);

	// Degres appliques, du bas du dos vers les epaules. La cage s'ouvre :
	// c'est la poitrine qui bouge le plus, le bassin presque pas.
	struct FSouffle { const TCHAR* Os; float Degres; };
	static const FSouffle Chaine[] = {
		{ TEXT("Spine02"),      0.35f },
		{ TEXT("Spine01"),      0.75f },
		{ TEXT("Spine"),        1.30f },
		{ TEXT("LeftShoulder"), 0.90f },
		{ TEXT("RightShoulder"), 0.90f },
		// La tete COMPENSE : sans elle, le souffle ferait hocher le menton a
		// chaque inspiration et le regard quitterait la cible.
		{ TEXT("neck"),        -1.70f },
	};

	for (const FSouffle& S : Chaine)
	{
		const int32 Idx = Os.GetPoseBoneIndexForBoneName(FName(S.Os));
		if (Idx == INDEX_NONE)
		{
			continue;
		}
		const FCompactPoseBoneIndex C =
			Os.MakeCompactPoseIndex(FMeshPoseBoneIndex(Idx));
		if (C.GetInt() == INDEX_NONE)
		{
			continue;
		}
		const float Deg = S.Degres * Souffle * Ampleur;
		if (FMath::Abs(Deg) < 0.005f)
		{
			continue;
		}
		// Rotation autour de l'axe TRANSVERSE du corps : la cage bascule
		// vers l'arriere a l'inspiration. On l'ajoute a la pose au lieu de
		// la remplacer — un souffle accompagne le geste, il ne l'ecrase pas.
		const FQuat Ajout(FVector(1.f, 0.f, 0.f), FMath::DegreesToRadians(Deg));
		FTransform& T = Output.Pose[C];
		T.SetRotation(T.GetRotation() * Ajout);
		T.NormalizeRotation();
	}
}

void FAWGAnimProxy::RepartirTorsions(FPoseContext& Output)
{
	if (!AWGAnim::TorsionsActives())
	{
		return;
	}
	const FBoneContainer& Os = Output.Pose.GetBoneContainer();

	// La resolution des noms coute cher ; on la fait une fois par squelette.
	// Le numero de serie du conteneur change quand le maillage change, ce qui
	// suffit a declencher une nouvelle resolution — y compris le jour ou le
	// V6, porteur des torsions, remplacera le V5 qui n'en a pas.
	const uint16 Serie = Os.GetSerialNumber();
	if (!bTorsionsResolues || Serie != TorsionsSerie)
	{
		TorsionsResolues.Reset();
		TorsionsReglages.Reset();
		for (const FAWGTorsion& T : Torsions)
		{
			const int32 IdxOs = Os.GetPoseBoneIndexForBoneName(T.Os);
			const int32 IdxSrc = Os.GetPoseBoneIndexForBoneName(T.Source);
			if (IdxOs == INDEX_NONE || IdxSrc == INDEX_NONE)
			{
				continue;      // squelette sans torsions : on se tait
			}
			const FCompactPoseBoneIndex C1 =
				Os.MakeCompactPoseIndex(FMeshPoseBoneIndex(IdxOs));
			const FCompactPoseBoneIndex C2 =
				Os.MakeCompactPoseIndex(FMeshPoseBoneIndex(IdxSrc));
			if (C1.GetInt() == INDEX_NONE || C2.GetInt() == INDEX_NONE)
			{
				continue;      // os absent du LOD courant
			}
			TorsionsResolues.Emplace(C1, C2);
			TorsionsReglages.Add(&T);
		}
		TorsionsSerie = Serie;
		bTorsionsResolues = true;
		// Une trace a la resolution, pas a chaque image : sans elle, on ne
		// peut pas distinguer « le pilote tourne et ne trouve rien » de
		// « le pilote ne tourne pas ». Sur le V5 elle annonce 0 sur 16, sur
		// le V6 elle doit annoncer 16.
		UE_LOG(LogTemp, Warning, TEXT("AWG_TORSIONS %d/%d os resolus"),
			TorsionsResolues.Num(), (int32)UE_ARRAY_COUNT(Torsions));
	}
	if (TorsionsResolues.Num() == 0)
	{
		return;
	}

	for (int32 i = 0; i < TorsionsResolues.Num(); ++i)
	{
		const FCompactPoseBoneIndex IdxOs = TorsionsResolues[i].Key;
		const FCompactPoseBoneIndex IdxSrc = TorsionsResolues[i].Value;
		const FAWGTorsion& T = *TorsionsReglages[i];

		// Le roulis de la source EXPRIME DANS LE REPERE DE SON PARENT :
		// Pose = Delta * Repos, donc Delta = Pose * Repos^-1. C'est bien ce
		// repere qu'il faut, puisque l'os de torsion est frere de la source
		// (tous deux enfants du meme segment) : leurs rotations se composent
		// dans le meme espace.
		const FQuat Repos = Os.GetRefPoseTransform(IdxSrc).GetRotation();
		const FQuat Pose = Output.Pose[IdxSrc].GetRotation();
		const FQuat Delta = Pose * Repos.Inverse();

		FQuat Roulis = PartieAxiale(Delta, AxeMembre);
		if (T.bContre)
		{
			Roulis = Roulis.Inverse();
		}
		// Slerp depuis l'identite : c'est la facon correcte de prendre une
		// FRACTION d'une rotation. Multiplier l'angle a la main donnerait un
		// resultat faux des que l'axe n'est pas exactement l'axe du membre.
		const FQuat Applique = FQuat::Slerp(FQuat::Identity, Roulis, T.Part);

		const FTransform& ReposOs = Os.GetRefPoseTransform(IdxOs);
		Output.Pose[IdxOs].SetRotation(Applique * ReposOs.GetRotation());
		Output.Pose[IdxOs].NormalizeRotation();
	}
}

// ------------------------------------------------------------- instance

FAnimInstanceProxy* UAWGAnimInstance::CreateAnimInstanceProxy()
{
	return new FAWGAnimProxy(this);
}

void UAWGAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete InProxy;
}

void UAWGAnimInstance::JouerClip(UAnimSequenceBase* Clip, bool bBoucle,
	float Cadence, float Duree)
{
	if (!Clip)
	{
		return;
	}
	// Meme clip deja en tete : on ne le redemarre pas, ca saccaderait. On
	// se contente d'ajuster la cadence, qui porte la vitesse et le sens.
	if (Entrant.Clip == Clip && Entrant.bBoucle && bBoucle)
	{
		Entrant.Cadence = Cadence;
		return;
	}
	bLocomotion = false;           // un coup reprend la main sur la marche
	EspaceCourant = nullptr;
	Sortant = Entrant;             // l'ancien s'efface en fondu
	Entrant.Clip = Clip;
	Entrant.Temps = 0.f;
	Entrant.Cadence = Cadence;
	Entrant.bBoucle = bBoucle;
	FonduDuree = FMath::Max(0.f, Duree);
	Fondu = (FonduDuree > KINDA_SMALL_NUMBER && Sortant.EstValide()) ? 0.f : 1.f;
}

void UAWGAnimInstance::JouerLocomotion(UBlendSpace* Espace, float VitesseCible,
	float Cadence)
{
	if (!Espace)
	{
		return;
	}
	const TArray<FBlendSample>& Echantillons = Espace->GetBlendSamples();
	if (Echantillons.Num() < 2)
	{
		return;
	}

	// Lissage : le personnage ne passe pas de l'arret a la course en une
	// image. C'est ce qui relie accelerer, ralentir et s'arreter au lieu
	// d'en faire trois etats separes.
	const float Delta = GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.016f;
	const float Reactivite = 6.f;   // plus haut = demarrage plus sec
	VitesseLissee = FMath::FInterpTo(VitesseLissee, VitesseCible, Delta, Reactivite);

	// Les deux echantillons qui encadrent la vitesse.
	int32 Bas = 0;
	int32 Haut = Echantillons.Num() - 1;
	for (int32 i = 0; i < Echantillons.Num() - 1; ++i)
	{
		const float A = Echantillons[i].SampleValue.X;
		const float B = Echantillons[i + 1].SampleValue.X;
		if (VitesseLissee >= A && VitesseLissee <= B)
		{
			Bas = i;
			Haut = i + 1;
			break;
		}
	}
	const float XA = Echantillons[Bas].SampleValue.X;
	const float XB = Echantillons[Haut].SampleValue.X;
	const float Part = (XB - XA) > KINDA_SMALL_NUMBER
		? FMath::Clamp((VitesseLissee - XA) / (XB - XA), 0.f, 1.f)
		: 0.f;

	UAnimSequenceBase* ClipBas = Echantillons[Bas].Animation;
	UAnimSequenceBase* ClipHaut = Echantillons[Haut].Animation;
	if (!ClipBas || !ClipHaut)
	{
		return;
	}

	// Le poids du premier argument du melange va a l'ENTRANT : on met donc
	// l'echantillon haut en entrant et le bas en sortant.
	if (Entrant.Clip != ClipHaut)
	{
		Entrant.Clip = ClipHaut;
		Entrant.Temps = 0.f;
		Entrant.bBoucle = true;
	}
	if (Sortant.Clip != ClipBas)
	{
		Sortant.Clip = ClipBas;
		Sortant.Temps = 0.f;
		Sortant.bBoucle = true;
	}
	Entrant.Cadence = Cadence;
	Sortant.Cadence = Cadence;
	Fondu = Part;
	bLocomotion = true;
	EspaceCourant = Espace;
}

void UAWGAnimInstance::ReglerCadence(float Cadence)
{
	Entrant.Cadence = Cadence;
}

void UAWGAnimInstance::FermerNotifiesOuverts()
{
	USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	for (UAnimNotifyState* Etat : NotifiesOuverts)
	{
		if (Etat && Mesh)
		{
			FAnimNotifyEventReference Ref;
			Etat->NotifyEnd(Mesh, ClipNotifiesPrecedent, Ref);
		}
	}
	NotifiesOuverts.Reset();
}

void UAWGAnimInstance::DeclencherNotifies()
{
	USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	if (!Mesh)
	{
		return;
	}

	UAnimSequenceBase* Clip = Entrant.Clip;
	if (Clip != ClipNotifiesPrecedent)
	{
		// Le clip a change : on referme ce qui tournait sur l'ancien avant
		// d'ouvrir sur le nouveau, sinon une trainee reste orpheline en jeu
		// (visible en garde ou apres un coup annule).
		FermerNotifiesOuverts();
		TempsNotifiesPrecedent = 0.f;
		ClipNotifiesPrecedent = Clip;
	}
	if (!Clip)
	{
		return;
	}

	const float Avant = TempsNotifiesPrecedent;
	const float Apres = Entrant.Temps;
	if (Apres < Avant)
	{
		// Bouclage (locomotion jouee a l'envers) ou reprise du meme clip a
		// zero (coup rejoue) : on referme proprement plutot que de deviner
		// un parcours a l'envers que ce fil ne gere pas.
		FermerNotifiesOuverts();
		TempsNotifiesPrecedent = Apres;
		return;
	}

	for (const FAnimNotifyEvent& Evt : Clip->Notifies)
	{
		const float Debut = Evt.GetTriggerTime();
		FAnimNotifyEventReference Ref;
		if (UAnimNotifyState* EtatNotify = Evt.NotifyStateClass)
		{
			const float Fin = Debut + Evt.GetDuration();
			const bool bDoitEtreOuvert = (Apres >= Debut && Apres < Fin);
			const bool bDejaOuvert = NotifiesOuverts.Contains(EtatNotify);
			if (bDoitEtreOuvert && !bDejaOuvert)
			{
				EtatNotify->NotifyBegin(Mesh, Clip, Fin - Debut, Ref);
				NotifiesOuverts.Add(EtatNotify);
			}
			else if (bDoitEtreOuvert && bDejaOuvert)
			{
				EtatNotify->NotifyTick(Mesh, Clip, Apres - Avant, Ref);
			}
			else if (!bDoitEtreOuvert && bDejaOuvert)
			{
				EtatNotify->NotifyEnd(Mesh, Clip, Ref);
				NotifiesOuverts.Remove(EtatNotify);
			}
		}
		else if (UAnimNotify* NotifSimple = Evt.Notify)
		{
			if (Avant < Debut && Apres >= Debut)
			{
				NotifSimple->Notify(Mesh, Clip, Ref);
			}
		}
	}
	TempsNotifiesPrecedent = Apres;
}

void UAWGAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	// Le proxy fait avancer SA copie ; on avance aussi la notre pour que
	// le jeu puisse lire la position du clip (fenetres de coup, notifies).
	Entrant.Avancer(DeltaSeconds);
	Sortant.Avancer(DeltaSeconds);
	DeclencherNotifies();
	if (!bLocomotion && Fondu < 1.f && FonduDuree > KINDA_SMALL_NUMBER)
	{
		Fondu = FMath::Min(1.f, Fondu + DeltaSeconds / FonduDuree);
		if (Fondu >= 1.f)
		{
			Sortant = FAWGLecteur();
		}
	}

	if (const ACharacter* Perso = Cast<ACharacter>(TryGetPawnOwner()))
	{
		const FVector V = Perso->GetVelocity();
		Vitesse = V.Size2D();
		VersAvant = Vitesse > 1.f
			? FVector::DotProduct(V.GetSafeNormal2D(), Perso->GetActorForwardVector())
			: 1.f;
		if (const UCharacterMovementComponent* Mvt = Perso->GetCharacterMovement())
		{
			bEnLAir = Mvt->IsFalling();
		}
	}
}
