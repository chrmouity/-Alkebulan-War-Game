#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "AWGEnemyAIController.generated.h"

class AAWGFighterCharacter;

/**
 * LA LECTURE DU DUEL.
 *
 * Tout ce que l'IA sait de la situation, releve UNE FOIS par image et passe
 * a qui en a besoin. Avant, chaque bout de code recalculait sa propre
 * distance dans son coin et l'angle servait a une seule condition : les
 * decisions ne pouvaient pas etre coherentes entre elles puisqu'elles ne
 * regardaient pas la meme scene.
 */
struct FAWGLectureDuel
{
	/** Ecart au sol, en centimetres. */
	float Distance = 0.f;
	/** De combien de degres je dois tourner pour lui faire face. */
	float Angle = 180.f;
	/** De combien de degres LUI doit tourner : petit = il me vise. */
	float AngleAdverse = 180.f;
	/** Sa hauteur relative a la mienne. */
	float Hauteur = 0.f;
	bool bAdversaireEnLAir = false;
	bool bAdversaireAttaque = false;
	/** Etourdi, canalisant : la fenetre ou une serie passe a coup sur. */
	bool bAdversaireOuvert = false;
	/** Il vient vers moi (>0) ou se derobe (<0), en cm/s le long de l'axe. */
	float VitesseApproche = 0.f;

	/** Centimetres praticables derriere moi avant le bord de l'arene. */
	float EspaceDerriere = 0.f;
	/** Ma portee de frappe reelle, lue sur ma fiche. */
	float MaPortee = 220.f;

	bool bProjectileEntrant = false;
	/** Secondes avant impact du projectile le plus menacant. */
	float TempsImpact = 99.f;
	/** De quel cote s'ecarter pour sortir de sa trajectoire (-1 / +1). */
	float CoteEsquive = 1.f;

	float MaVie = 1.f;
	float SaVie = 1.f;
	float MonChakra = 1.f;
};

/**
 * L'INTENTION COURANTE. Une seule a la fois, tenue un minimum de temps.
 *
 * C'est ce qui remplace la succession de correctifs : au lieu de conditions
 * qui se marchent dessus image par image, l'IA choisit une posture, s'y
 * tient, et n'en change que sur echeance ou sur interruption prioritaire.
 */
UENUM(BlueprintType)
enum class EAWGPosture : uint8
{
	/** Elle observe, a distance de securite. */
	Attente,
	/** Hors de portee : elle se rapproche. */
	Approche,
	/** Elle vient d'arriver a hauteur : elle engage. */
	Engagement,
	/** Une serie est en cours : elle la mene jusqu'au bout. */
	Pression,
	/** Apres une serie : elle souffle. C'est l'anti-boucle. */
	Souffle,
	/** Il frappe : elle garde. */
	Garde,
	/** Projectile ou gros coup : pas de cote. */
	Esquive,
	/** Il est au-dessus d'elle : elle l'attend ou le cueille. */
	AntiAir,
	/** Dos au bord : elle contourne au lieu de reculer dans le vide. */
	Contournement,
	/** Trop loin pour le corps a corps : jeu de projection. */
	Distance
};

/**
 * IA DE DUEL.
 *
 * Trois etapes par image, dans cet ordre, et rien d'autre :
 *   1. Lire()     — releve la geometrie du duel.
 *   2. Choisir()  — en deduit UNE posture (interruptions immediates,
 *                   reelection sur echeance).
 *   3. Executer() — traduit la posture en entrees, les memes que celles du
 *                   joueur. Aucun code de decision ici.
 */
UCLASS()
class ALKEBULAN_WAR_GAME_API AAWGEnemyAIController : public AAIController
{
	GENERATED_BODY()

public:
	AAWGEnemyAIController();

	virtual void Tick(float DeltaTime) override;

	/** 0 = mannequin passif, 1 = normal, 2 = agressif. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AWG")
	int32 Difficulty = 1;

	/** Lisible depuis l'overlay de debogage : ce qu'elle est en train de faire. */
	UPROPERTY(BlueprintReadOnly, Category = "AWG")
	EAWGPosture Posture = EAWGPosture::Attente;

	/** Nom francais de la posture, pour l'affichage de debogage. */
	static FString NomPosture(EAWGPosture P);

protected:
	// --- les trois etapes ---
	FAWGLectureDuel Lire(AAWGFighterCharacter* Me, AAWGFighterCharacter* Foe) const;
	EAWGPosture Choisir(const FAWGLectureDuel& L, AAWGFighterCharacter* Me,
		AAWGFighterCharacter* Foe);
	void Executer(const FAWGLectureDuel& L, AAWGFighterCharacter* Me, float DeltaTime);

	/** Bascule de posture : remet a zero ce qui doit l'etre. */
	void Adopter(EAWGPosture Nouvelle, float DureeMin);

	// --- etat interne, tout en secondes ---
	/** Temps restant avant de pouvoir changer de posture librement. */
	float TenueRestante = 0.f;
	/** Cadence de deliberation : elle ne repense pas sa vie a chaque image. */
	float DecisionTimer = 0.f;

	/** Coups restants dans la serie en cours, et le rythme entre deux. */
	int32 ComboPressesLeft = 0;
	float ComboTimer = 0.f;
	/** Combien de coups la serie comptait : sert a doser le souffle apres. */
	int32 SerieLongueur = 0;

	/** Duree restante de la garde tenue. */
	float BlockTimer = 0.f;

	/** Sens du contournement en cours (-1 gauche, +1 droite). */
	float SensOrbite = 1.f;
	/** Anti-hesitation : on garde le meme sens un moment. */
	float OrbiteRestante = 0.f;

	/** Elle a deja engage depuis son arrivee en portee. */
	bool bEngageDepuisArrivee = false;

	/** Delai avant de pouvoir relancer une esquive (cout en chakra). */
	float RepliEsquive = 0.f;
};
