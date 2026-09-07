#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimNotifies/AnimNotifyState.h"
#include "AWGLimbTrailNotify.generated.h"

class UNiagaraSystem;
class UNiagaraComponent;

/**
 * Trainee de membre — l'effet SUIT l'os sans y etre attache.
 *
 * Mesure du 07/09 qui justifie cette classe : les trainees du pack crachent
 * a la DISTANCE PARCOURUE. Attachee au socket par le notify standard, la
 * trainee ne se deplace pas dans son propre repere : chemin parcouru nul,
 * donc un seul point de ruban et zero eclat.
 *
 *      attachee au socket : Trail 1, Splashes 0, Debris 0, Fire 0
 *      deplacee en monde  : Trail 21, Splashes 17, Debris 24, Fire 29
 *
 * On pose donc l'effet LIBRE dans le monde et on lui donne, chaque image, la
 * position du socket. Le ruban trace alors le vrai trajet du poing ou du
 * pied, exactement comme une trainee de lame suit une arme.
 *
 * Effet de bord bienvenu : un effet non attache n'herite plus de l'echelle
 * de l'os (facteur 104,69 sur ce squelette), donc l'echelle se regle en
 * unites franches.
 */
UCLASS(Blueprintable, meta = (DisplayName = "AWG Trainee de membre"))
class ALKEBULAN_WAR_GAME_API UAWGLimbTrailNotify : public UAnimNotifyState
{
	GENERATED_BODY()

public:
	/** Le systeme Niagara a faire courir le long du membre. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AWG")
	TObjectPtr<UNiagaraSystem> Effet;

	/** L'os suivi : LeftHand, RightFoot... */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AWG")
	FName Socket = NAME_None;

	/** Echelle en unites franches : l'effet n'est pas attache. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AWG")
	float Echelle = 2.f;

	/**
	 * Ecart vers l'exterieur du membre, en centimetres.
	 *
	 * Pose exactement sur l'os, l'effet nait A L'INTERIEUR du corps opaque et
	 * ses particules additives sont masquees par le maillage : mesurees (18 a
	 * 36 particules) mais invisibles. La lame que le C++ pose a 1,10 m DEVANT
	 * la combattante, elle, se voit. On decale donc l'emission hors du corps.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AWG")
	float EcartMembre = 30.f;

	virtual void NotifyBegin(USkeletalMeshComponent* Mesh, UAnimSequenceBase* Anim,
		float TotalDuration, const FAnimNotifyEventReference& Ref) override;
	virtual void NotifyTick(USkeletalMeshComponent* Mesh, UAnimSequenceBase* Anim,
		float FrameDeltaTime, const FAnimNotifyEventReference& Ref) override;
	virtual void NotifyEnd(USkeletalMeshComponent* Mesh, UAnimSequenceBase* Anim,
		const FAnimNotifyEventReference& Ref) override;

private:
	/** Une trainee par maillage : deux combattants peuvent jouer le clip. */
	UPROPERTY(Transient)
	TMap<TWeakObjectPtr<USkeletalMeshComponent>, TWeakObjectPtr<UNiagaraComponent>> Vivantes;
};
