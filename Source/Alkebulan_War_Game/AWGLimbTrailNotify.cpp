#include "AWGLimbTrailNotify.h"

#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Actor.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

namespace
{
	/** Position d'emission : sur l'os, mais pousse HORS du corps. */
	FVector PoseHorsDuCorps(const USkeletalMeshComponent* Mesh, FName Socket,
		float Ecart)
	{
		const FVector Os = Mesh->GetSocketLocation(Socket);
		if (Ecart <= 0.f)
		{
			return Os;
		}
		// Le bassin sert de centre du corps : on s'en ecarte, donc on sort
		// toujours du maillage quel que soit le membre et sa position.
		const FVector Centre = Mesh->GetSocketLocation(TEXT("Hips"));
		FVector Vers = Os - Centre;
		Vers.Z *= 0.35f;              // on privilegie l'ecart lateral
		Vers = Vers.GetSafeNormal();
		return Vers.IsNearlyZero() ? Os : Os + Vers * Ecart;
	}
}

void UAWGLimbTrailNotify::NotifyBegin(USkeletalMeshComponent* Mesh,
	UAnimSequenceBase* Anim, float TotalDuration,
	const FAnimNotifyEventReference& Ref)
{
	Super::NotifyBegin(Mesh, Anim, TotalDuration, Ref);
	if (!Mesh || !Effet || Socket.IsNone() || !Mesh->GetWorld())
	{
		return;
	}
	// Volontairement NON attache : c'est le deplacement dans le monde qui
	// fait vivre la trainee (voir l'entete). L'attacher la ferait taire.
	// Orientation prise sur l'ACTEUR, pas sur l'os. Les rotations d'os de ce
	// rig Meshy sont arbitraires : oriente sur l'os, un systeme qui emet le
	// long de son axe local crachait dans le sol ou derriere la camera, ce
	// qui explique une trainee mesurable (18 a 36 particules) mais invisible.
	// La lame posee par le C++, elle, a toujours utilise la rotation de
	// l'acteur — et elle se voit.
	const FRotator Orientation = Mesh->GetOwner()
		? Mesh->GetOwner()->GetActorRotation()
		: Mesh->GetComponentRotation();
	UNiagaraComponent* Trainee = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
		Mesh->GetWorld(), Effet, PoseHorsDuCorps(Mesh, Socket, EcartMembre),
		Orientation, FVector(Echelle), false, true);
	if (Trainee)
	{
		Vivantes.Add(Mesh, Trainee);
	}
}

void UAWGLimbTrailNotify::NotifyTick(USkeletalMeshComponent* Mesh,
	UAnimSequenceBase* Anim, float FrameDeltaTime,
	const FAnimNotifyEventReference& Ref)
{
	Super::NotifyTick(Mesh, Anim, FrameDeltaTime, Ref);
	if (!Mesh)
	{
		return;
	}
	if (TWeakObjectPtr<UNiagaraComponent>* Trouvee = Vivantes.Find(Mesh))
	{
		if (UNiagaraComponent* Trainee = Trouvee->Get())
		{
			// Le coeur du systeme : la trainee est POSEE sur le membre a
			// chaque image, donc elle parcourt vraiment l'arc du geste.
			// L'orientation suit l'acteur (voir NotifyBegin), pas l'os.
			const FRotator Suivi = Mesh->GetOwner()
				? Mesh->GetOwner()->GetActorRotation()
				: Mesh->GetComponentRotation();
			Trainee->SetWorldLocationAndRotation(
				PoseHorsDuCorps(Mesh, Socket, EcartMembre), Suivi);
		}
	}
}

void UAWGLimbTrailNotify::NotifyEnd(USkeletalMeshComponent* Mesh,
	UAnimSequenceBase* Anim, const FAnimNotifyEventReference& Ref)
{
	Super::NotifyEnd(Mesh, Anim, Ref);
	if (!Mesh)
	{
		return;
	}
	TWeakObjectPtr<UNiagaraComponent> Trouvee;
	if (Vivantes.RemoveAndCopyValue(Mesh, Trouvee))
	{
		if (UNiagaraComponent* Trainee = Trouvee.Get())
		{
			// On coupe l'emission mais on laisse les particules vivre leur
			// fin : couper net ferait disparaitre la trainee d'un coup.
			Trainee->Deactivate();
			Trainee->SetAutoDestroy(true);
		}
	}
}
