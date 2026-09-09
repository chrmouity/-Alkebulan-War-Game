#include "AWGTerrain.h"

namespace AWGTerrain
{
	/**
	 * Le rivage traverse l'aire de jeu. Place trop pres du bord il ne serait
	 * qu'un decor ; place au centre il couperait l'arene en deux. A -450 il
	 * laisse au sable les deux tiers de la surface et donne au lagon une
	 * presence de vrai terrain de jeu.
	 * L'ondulation (250 cm d'amplitude, periode ~24 m) creuse deux criques et
	 * pousse deux avancees de sable : de quoi acculer quelqu'un.
	 */
	float RivageY(float X)
	{
		return -450.f + 250.f * FMath::Sin(X / 380.f);
	}

	EAWGSol SolEn(const FVector& Point)
	{
		if (FVector2D(Point.X, Point.Y).SizeSquared() > Rayon * Rayon)
		{
			return EAWGSol::Dehors;
		}
		return (Point.Y < RivageY(Point.X)) ? EAWGSol::Eau : EAWGSol::Sable;
	}

	bool PeutTenir(EAWGSol Sol, EAWGElement Element)
	{
		switch (Sol)
		{
		case EAWGSol::Sable:
			return true;
		case EAWGSol::Eau:
			// LA REGLE. Elle ne connait qu'une exception, et c'est la maitrise
			// de l'element lui-meme : Meyo marche sur l'eau parce que l'eau lui
			// obeit, pas parce qu'on lui a coche une case.
			return Element == EAWGElement::Water;
		default:
			return false;
		}
	}

	bool Praticable(const FVector& Point, EAWGElement Element)
	{
		return PeutTenir(SolEn(Point), Element);
	}

	FVector Confiner(const FVector& Point, EAWGElement Element)
	{
		FVector P = Point;

		// 1. l'enceinte : on rentre le point dans le disque.
		FVector2D XY(P.X, P.Y);
		const float D = XY.Size();
		if (D > Rayon)
		{
			// une marge : pile sur le bord, la moindre erreur d'arrondi
			// ressortirait a l'image suivante et ferait vibrer le personnage.
			XY *= (Rayon - 4.f) / D;
			P.X = XY.X;
			P.Y = XY.Y;
		}

		// 2. la rive, pour qui ne marche pas sur l'eau. On ne renvoie pas le
		// combattant en arriere — on le repose sur le sable A SA VERTICALE,
		// ce qui le fait GLISSER le long du rivage quand il le longe au lieu
		// de le stopper net.
		if (Element != EAWGElement::Water)
		{
			const float Rive = RivageY(P.X);
			if (P.Y < Rive)
			{
				P.Y = Rive + 2.f;
				// Le pas de cote peut avoir fait sortir du disque : on
				// resserre une seconde fois, sinon un coin de crique laisse
				// echapper le personnage.
				FVector2D Q(P.X, P.Y);
				const float DQ = Q.Size();
				if (DQ > Rayon)
				{
					Q *= (Rayon - 4.f) / DQ;
					P.X = Q.X;
					P.Y = Q.Y;
				}
			}
		}
		return P;
	}

	float EspaceDans(const FVector& Depuis, const FVector& Direction,
		EAWGElement Element, float Max)
	{
		const FVector Dir = Direction.GetSafeNormal2D();
		if (Dir.IsNearlyZero())
		{
			return 0.f;
		}
		// Echantillonnage par pas de 60 cm. Une resolution analytique existe
		// pour le disque mais pas pour le rivage sinusoidal ; a cette echelle
		// (15 tests au plus, une fois par image et par IA) la marche est
		// largement plus economique qu'un lancer de rayon.
		constexpr float Pas = 60.f;
		float Parcouru = 0.f;
		while (Parcouru < Max)
		{
			const float Suivant = FMath::Min(Parcouru + Pas, Max);
			if (!Praticable(Depuis + Dir * Suivant, Element))
			{
				return Parcouru;
			}
			Parcouru = Suivant;
		}
		return Max;
	}
}
