#pragma once

#include "CoreMinimal.h"
#include "AWGFighterDef.h"

/**
 * LE TERRAIN COMME REGLE DE DUEL.
 *
 * Unreal ne sait pas de lui-meme ou un combattant a le droit de poser le
 * pied. La reponse habituelle est un maillage de navigation ; elle ne
 * convient pas ici, parce que ce jeu n'appelle aucun pathfinding : l'IA
 * pilote son personnage aux entrees directes, comme le joueur, et c'est
 * volontaire — passer par un `MoveTo` insererait une latence entre
 * l'intention et le geste, ce qu'un jeu de combat ne pardonne pas.
 *
 * Ce qu'il faut n'est donc pas un chemin, mais une CARTE DU PRATICABLE,
 * interrogeable en un calcul, sans lancer de rayon, par :
 *   - le personnage, pour que ses deplacements glissent le long du bord
 *     au lieu de le franchir ;
 *   - le dash, pour qu'aucune ruee ne sorte de l'arene ;
 *   - l'IA, pour qu'elle ne recule jamais dans un espace qui n'existe pas.
 *
 * Un seul endroit repond a la question, trois consommateurs l'interrogent.
 *
 * L'EAU N'EST PAS DU DECOR. Le lagon fait partie de l'aire de jeu. Celui
 * qui maitrise l'eau y marche ; les autres ne le peuvent pas et leur corps
 * refuse d'y entrer — c'est un reflexe, pas un message d'erreur. La seule
 * facon pour un non-nageur de s'y retrouver est d'y etre EMMENE.
 *
 * ATTENTION : les constantes ci-dessous decrivent la geometrie reelle de
 * l'arene. Elles doivent rester d'accord avec Pipeline/arene/lagon.py, qui
 * batit le maillage a partir des memes nombres. Toute modification se fait
 * des deux cotes.
 */

UENUM(BlueprintType)
enum class EAWGSol : uint8
{
	/** Sable ferme : tout le monde y tient debout. */
	Sable,
	/** Lagon : seul un maitre de l'eau y marche. */
	Eau,
	/** Au-dela de l'aire de jeu. */
	Dehors
};

namespace AWGTerrain
{
	/** Rayon de l'aire de jeu, sable et lagon confondus. */
	constexpr float Rayon = 1700.f;

	/** Hauteur de la surface : le lagon affleure, aucune marche a franchir. */
	constexpr float HauteurSurface = 0.f;

	/**
	 * Le rivage. Une droite serait lisible mais morte ; on lui donne une
	 * respiration sinusoidale, assez large pour dessiner des avancees de
	 * sable et des criques ou se coincer. La MEME formule sert au maillage.
	 */
	ALKEBULAN_WAR_GAME_API float RivageY(float X);

	/** Ce qu'il y a sous ce point. */
	ALKEBULAN_WAR_GAME_API EAWGSol SolEn(const FVector& Point);

	/** Cet element peut-il tenir debout la-dessus ? */
	ALKEBULAN_WAR_GAME_API bool PeutTenir(EAWGSol Sol, EAWGElement Element);

	/** Raccourci : ce point porte-t-il ce combattant ? */
	ALKEBULAN_WAR_GAME_API bool Praticable(const FVector& Point, EAWGElement Element);

	/**
	 * Ramene un point vise dans le praticable, EN GLISSANT le long du bord
	 * plutot qu'en s'y ecrasant. Un combattant qui longe le rivage doit
	 * continuer d'avancer, pas se figer contre une paroi invisible.
	 */
	ALKEBULAN_WAR_GAME_API FVector Confiner(const FVector& Point, EAWGElement Element);

	/**
	 * Distance praticable depuis un point dans une direction, plafonnee.
	 * C'est la lecture dont l'IA a besoin pour savoir si elle a la place
	 * de reculer — le bord de l'arene ET la rive comptent comme des murs.
	 */
	ALKEBULAN_WAR_GAME_API float EspaceDans(const FVector& Depuis,
		const FVector& Direction, EAWGElement Element, float Max = 900.f);
}
