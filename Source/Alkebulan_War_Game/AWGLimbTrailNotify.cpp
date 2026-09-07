#include "AWGLimbTrailNotify.h"

#include "Components/SkeletalMeshComponent.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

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
	UNiagaraComponent* Trainee = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
		Mesh->GetWorld(), Effet, Mesh->GetSocketLocation(Socket),
		Mesh->GetSocketRotation(Socket), FVector(Echelle), false, true);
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
			Trainee->SetWorldLocationAndRotation(
				Mesh->GetSocketLocation(Socket), Mesh->GetSocketRotation(Socket));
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
