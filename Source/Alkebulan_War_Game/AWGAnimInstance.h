#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AWGAnimInstance.generated.h"

/**
 * Instance d'animation ecrite EN C++, sans graphe a cabler.
 *
 * POURQUOI
 * Le jeu jouait ses clips en noeud simple (`PlayAnimation`), donc SANS AUCUN
 * FONDU : la derniere image d'un coup devait etre exactement la premiere du
 * suivant, d'ou tout le systeme de poses de liaison fait main dans Blender.
 * Et rien ne melangeait le repos a la course : ca claquait.
 *
 * Un Animation Blueprint reglerait cela, mais son graphe ne se cable pas par
 * script : `EdGraphPin` n'est pas expose et aucune fonction d'ajout de noeud
 * n'existe. Chris ne pouvant pas cabler un graphe a la main, la logique est
 * donc ecrite ici, en code.
 *
 * COMMENT
 * Deux lecteurs de clip tournent en parallele — celui qui entre et celui qui
 * sort — et le proxy melange leurs deux poses selon une transition. Changer
 * de clip ne coupe plus : il fond.
 *
 * L'IDENTITE RESTE PROPRE A CHAQUE COMBATTANT : ce cadre ne decide d'aucun
 * geste. Il recoit les clips et les durees de fondu, qui viennent de la
 * fiche du personnage. BurnPanthera peut fondre vite et sec comme un felin,
 * Meyo lentement et lie, la Panthere presque pas.
 */

class UAnimSequenceBase;

namespace AWGAnim
{
	/**
	 * Interrupteur du fondu : `awg.Fondu 1`.
	 * A 0 le jeu joue comme avant, en coupe franche — aucune regression
	 * possible tant qu'on n'a pas compare les deux en jeu.
	 */
	ALKEBULAN_WAR_GAME_API bool FonduActif();
}

/** L'etat d'un lecteur de clip, partage entre le jeu et le fil d'animation. */
USTRUCT()
struct FAWGLecteur
{
	GENERATED_BODY()

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequenceBase> Clip = nullptr;

	float Temps = 0.f;
	float Cadence = 1.f;
	bool bBoucle = true;

	void Avancer(float Delta);
	bool EstValide() const { return Clip != nullptr; }
};

/** Le proxy : il tourne hors du fil de jeu, il ne touche a rien d'autre. */
USTRUCT()
struct FAWGAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FAWGAnimProxy() = default;
	explicit FAWGAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void Initialize(UAnimInstance* InAnimInstance) override;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void Update(float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	/** Recopie de l'etat, faite sur le fil de jeu dans PreUpdate. */
	FAWGLecteur Entrant;
	FAWGLecteur Sortant;
	float Fondu = 1.f;          // 1 = entierement sur l'entrant
	float FonduDuree = 0.15f;
	bool bLocomotion = false;   // le fondu suit la vitesse, pas le temps
};

UCLASS()
class ALKEBULAN_WAR_GAME_API UAWGAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/**
	 * Joue un clip en fondu depuis celui en cours.
	 * @param Duree  duree du fondu en secondes ; 0 = coupe franche.
	 */
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void JouerClip(UAnimSequenceBase* Clip, bool bBoucle, float Cadence,
		float Duree = 0.15f);

	/**
	 * Locomotion INTERPOLEE, au lieu de basculer d'un clip a l'autre.
	 *
	 * Le moteur recevait un seuil : sous X on joue le repos, au-dessus la
	 * course. Marcher, s'arreter, ralentir et accelerer n'etaient donc pas
	 * relies. Ici on lui donne une VITESSE, et il tient la pose intermediaire
	 * correspondante en melangeant les deux echantillons qui l'encadrent.
	 *
	 * La vitesse est elle-meme lissee : le personnage ne passe pas de 0 a
	 * 700 en une image, il accelere. C'est ce lissage qui rend le demarrage
	 * et l'arret naturels.
	 */
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void JouerLocomotion(class UBlendSpace* Espace, float VitesseCible,
		float Cadence = 1.f);

	/** Le clip actuellement en tete, pour eviter de le relancer. */
	UFUNCTION(BlueprintPure, Category = "AWG")
	UAnimSequenceBase* ClipCourant() const { return Entrant.Clip; }

	UFUNCTION(BlueprintPure, Category = "AWG")
	float PositionCourante() const { return Entrant.Temps; }

	/** Cadence du clip en tete : la locomotion s'en sert pour la vitesse. */
	UFUNCTION(BlueprintCallable, Category = "AWG")
	void ReglerCadence(float Cadence);

	// --- variables lues par un futur graphe, et par le proxy ---
	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	float Vitesse = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	float VersAvant = 1.f;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	bool bEnLAir = false;

	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	bool bEnGarde = false;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

private:
	UPROPERTY(Transient)
	FAWGLecteur Entrant;

	UPROPERTY(Transient)
	FAWGLecteur Sortant;

	float Fondu = 1.f;
	float FonduDuree = 0.15f;

	/** En locomotion le fondu n'avance pas avec le temps : il suit la vitesse. */
	bool bLocomotion = false;

	UPROPERTY(Transient)
	TObjectPtr<class UBlendSpace> EspaceCourant = nullptr;

	/** Vitesse lissee : c'est elle qui relie accelerer, ralentir et s'arreter. */
	float VitesseLissee = 0.f;

	friend struct FAWGAnimProxy;
};
