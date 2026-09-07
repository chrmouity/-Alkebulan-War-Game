#include "AWGAnimInstance.h"

#include "Animation/AnimSequenceBase.h"
#include "Animation/BlendSpace.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimationAsset.h"
#include "AnimationRuntime.h"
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
	}
}

void FAWGAnimProxy::Update(float DeltaSeconds)
{
	FAnimInstanceProxy::Update(DeltaSeconds);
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
	return true;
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

void UAWGAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	// Le proxy fait avancer SA copie ; on avance aussi la notre pour que
	// le jeu puisse lire la position du clip (fenetres de coup, notifies).
	Entrant.Avancer(DeltaSeconds);
	Sortant.Avancer(DeltaSeconds);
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
