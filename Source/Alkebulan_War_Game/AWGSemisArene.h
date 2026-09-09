#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AWGSemisArene.generated.h"

class UHierarchicalInstancedStaticMeshComponent;

/**
 * L'HABILLAGE DE L'ARENE, SEME PAR REGLE.
 *
 * C'est ce que PCG produit au bout de sa chaine : des instances partageant
 * un maillage, posees selon des conditions. On le fait ici plutot que dans
 * un graphe PCG pour deux raisons mesurees le 08/09 :
 *
 *   - PCG n'expose aucune classe a Python ; un graphe s'assemble a la souris
 *     dans l'editeur, qui doit rester ferme pour que le C++ compile ;
 *   - surtout, un graphe PCG recopierait la regle de terrain dans ses propres
 *     noeuds. Ici le semis interroge AWGTerrain — LE MEME code que celui qui
 *     empeche un combattant d'entrer dans le lagon. Il ne peut donc pas poser
 *     un rocher la ou le jeu croit du praticable : les deux ne peuvent pas
 *     diverger, puisqu'il n'y a qu'une source.
 *
 * NANITE : hors sujet sur ce materiel. Il exige SM6 et le GPU retombe en
 * D3D11/SM5. Ce qui s'execute vraiment, et qui rend le semis abordable,
 * c'est l'instanciation (un seul appel de dessin par type) doublee d'une
 * distance de disparition.
 */
UCLASS()
class ALKEBULAN_WAR_GAME_API AAWGSemisArene : public AActor
{
	GENERATED_BODY()

public:
	AAWGSemisArene();

	virtual void OnConstruction(const FTransform& Transform) override;

	/** Graine fixe : le semis est le meme a chaque lancement et a chaque ouverture. */
	UPROPERTY(EditAnywhere, Category = "AWG")
	int32 Graine = 31;

	/** Coupe tout le semis d'un coup, pour comparer les performances. */
	UPROPERTY(EditAnywhere, Category = "AWG")
	bool bActif = true;

	/** Nombre d'instances reellement posees, par famille. Lisible apres coup. */
	UPROPERTY(VisibleAnywhere, Category = "AWG")
	TMap<FName, int32> Comptes;

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Oyat;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Galets;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UHierarchicalInstancedStaticMeshComponent> BoisFlotte;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Coquillages;

	/** Charge maillage et materiau, regle ombres, collision et disparition. */
	void Preparer(UHierarchicalInstancedStaticMeshComponent* Comp,
		const TCHAR* CheminMaillage, const TCHAR* CheminMateriau,
		bool bCollision, float DistanceDisparition);

	void Semer();
};
