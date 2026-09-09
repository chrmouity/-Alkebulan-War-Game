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

/**
 * Une torsion : quel os la porte, de quel roulis il herite, et combien.
 *
 * POURQUOI UN PILOTE EST NECESSAIRE
 *
 * Les seize os de torsion du rig (deux par segment de membre) sont des
 * ENFANTS du segment, sans piste d'animation. Poses seuls, ils ne bougent
 * jamais et n'apportent donc rien — la mesure qui montrait l'effondrement
 * du membre divise par quatre les faisait tourner A LA MAIN. C'est ce
 * pilote qui reproduit ce mouvement en jeu.
 *
 * DEUX SENS OPPOSES, ET C'EST L'ANATOMIE QUI LES IMPOSE
 *
 *   - Avant-bras et mollet : le roulis vient de l'EXTREMITE. La peau du
 *     poignet tourne avec la main, celle du coude ne tourne pas. Les
 *     torsions SUIVENT donc le roulis de l'os suivant, d'autant plus
 *     qu'elles en sont proches.
 *   - Bras et cuisse : le roulis vient de l'ARTICULATION AMONT. La peau
 *     du coude suit l'avant-bras, celle de l'epaule est retenue par le
 *     deltoide. Les torsions CONTRENT donc le roulis du segment, d'autant
 *     plus qu'elles sont proches de l'epaule.
 *
 * Un seul reglage — `bContre` — separe les deux familles.
 */
struct FAWGTorsion
{
	FName Os;          // l'os de torsion a piloter
	FName Source;      // l'os dont on lit le roulis
	float Part = 0.f;  // fraction du roulis appliquee
	bool bContre = false;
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

	/** Vitesse recopiee du fil de jeu : elle donne l'essoufflement. */
	float VitesseVue = 0.f;
	/** Temps accumule, pour la respiration. Il ne se remet jamais a zero. */
	float TempsVie = 0.f;

private:
	/**
	 * LA RESPIRATION. Un combattant immobile qui ne respire pas est une
	 * statue — c'est ce qui trahit le plus vite qu'on regarde un pantin.
	 *
	 * Elle s'ajoute A LA POSE, apres le melange des clips : elle ne remplace
	 * aucune animation et ne peut donc pas casser un geste. La cage se souleve
	 * et s'ouvre, les epaules montent d'un rien, la tete compense pour que le
	 * regard ne bouge pas — un souffle ne fait pas hocher la tete.
	 *
	 * La cadence suit l'effort : lente au repos, courte et rapide apres une
	 * course. C'est ce lien qui rend le souffle credible plutot que
	 * decoratif.
	 */
	void Respirer(FPoseContext& Output);

	/**
	 * Repartit le roulis sur les os de torsion, apres le melange des poses.
	 *
	 * Sans effet si le squelette n'en porte pas : le maillage joue
	 * aujourd'hui (V5) n'a que les doigts. La fonction se tait alors au lieu
	 * d'avertir, pour que l'arrivee du V6 n'exige aucun autre changement.
	 */
	void RepartirTorsions(FPoseContext& Output);

	/** Indices resolus une fois par squelette. Vide = pas de torsions. */
	TArray<TPair<FCompactPoseBoneIndex, FCompactPoseBoneIndex>> TorsionsResolues;
	TArray<const FAWGTorsion*> TorsionsReglages;
	/** Sur quel squelette la resolution a ete faite. */
	uint16 TorsionsSerie = 0;
	bool bTorsionsResolues = false;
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

	// ---- declenchement manuel des AnimNotify ----
	//
	// Ce fil d'animation ne passe par AUCUN graphe (AnimGraph) : il fait
	// avancer le temps d'un clip a la main (voir Avancer()) et melange deux
	// poses lui-meme. Le moteur ne declenche les AnimNotify (traineees de
	// membre, sons, tout ce qui se pose sur un clip dans Persona) que pour
	// les fils d'animation qui passent par une evaluation de noeud standard
	// (Sequence Player) — le notre n'en a pas, donc sans ce qui suit, AUCUNE
	// notify ne se declenche jamais en jeu, quel que soit le personnage.
	// Corrige le 09/09 : DeclencherNotifies() compare la position du clip
	// Entrant a chaque FAnimNotifyEvent et appelle NotifyBegin/Tick/End a la
	// main. Verifie en jeu : NS_BP_MagmaLimbTrail nait bien au bon socket et
	// au bon instant sur BurnPanthera.
	void DeclencherNotifies();
	void FermerNotifiesOuverts();

	/** Notifies-etat actuellement ouverts sur le clip Entrant (NotifyBegin
	 *  appele, NotifyEnd pas encore) — pour les refermer proprement si le
	 *  clip change ou si le combattant sort de la fenetre avant la fin. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<class UAnimNotifyState>> NotifiesOuverts;

	/** Le clip sur lequel NotifiesOuverts et TempsNotifiesPrecedent portent. */
	UPROPERTY(Transient)
	TObjectPtr<UAnimSequenceBase> ClipNotifiesPrecedent = nullptr;

	float TempsNotifiesPrecedent = 0.f;

	friend struct FAWGAnimProxy;
};
