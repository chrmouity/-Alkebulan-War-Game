Tu travailles directement dans mon projet Unreal Engine 5.7.

Ta mission est d’AMÉLIORER EN PROFONDEUR L’ARÈNE DE COMBAT PRINCIPALE.

L’arène est une :

# PLAGE TROPICALE 🏝️

Je veux un rendu visuel professionnel, propre, lisible, lumineux, stable et cohérent avec un jeu de combat anime 3D haut de gamme.

La référence de sensation générale est un jeu de combat anime cinématique moderne : couleurs propres, excellente lisibilité, environnement toujours visible, personnages lisibles même pendant des attaques extrêmement puissantes.

IMPORTANT :

Je ne veux PLUS JAMAIS voir apparaître de grandes zones noires, carrés noirs, particules noires, fumée noire involontaire, silhouettes noires ou VFX noirs à cause d’un problème de matériau, d’exposition, de Niagara, de shader, de profondeur, de translucence ou de rendu.

Si un problème de ce type existe actuellement dans l’arène, IDENTIFIE LA CAUSE RÉELLE et corrige-la.

Ne masque pas le problème avec un workaround temporaire.

==================================================

1. ANALYSE AVANT MODIFICATION
   ==================================================

Avant toute modification :

inspecte entièrement la scène actuelle.

Vérifie notamment :

* Directional Light ;
* Sky Light ;
* Sky Atmosphere ;
* Volumetric Clouds ;
* Exponential Height Fog ;
* Post Process Volume ;
* exposure ;
* Lumen ;
* reflections ;
* shadows ;
* Virtual Shadow Maps ;
* Nanite ;
* materials ;
* Niagara ;
* translucency ;
* additive materials ;
* mesh bounds ;
* Niagara bounds ;
* depth sorting ;
* particles ;
* decals ;
* terrain ;
* water ;
* foliage ;
* sand ;
* textures ;
* shader compile warnings ;
* GPU warnings ;
* SM6 compatibility ;
* render settings.

Cherche particulièrement pourquoi certains VFX peuvent devenir NOIRS.

==================================================
2. OBJECTIF DE L’ARÈNE
======================

Je veux une grande plage tropicale naturelle.

Éléments principaux :

* sable blanc / beige clair ;
* océan bleu tropical ;
* eau transparente près de la rive ;
* petites vagues ;
* écume ;
* rochers ;
* petits galets ;
* végétation tropicale ;
* forêt tropicale derrière la plage ;
* palmiers ;
* grands arbres ;
* relief léger ;
* éventuellement petites falaises ou rochers naturels ;
* ciel lumineux.

Mais l’arène doit rester adaptée à un JEU DE COMBAT.

Le décor ne doit pas empêcher :

* la visibilité ;
* la caméra ;
* les déplacements ;
* les dashs ;
* les combos ;
* les attaques massives ;
* les projectiles ;
* les ultimes.

==================================================
3. DIRECTION VISUELLE
=====================

Le rendu doit être :

* propre ;
* net ;
* coloré ;
* anime ;
* légèrement stylisé ;
* contrasté ;
* pas photoréaliste pur ;
* pas gris ;
* pas terne ;
* pas surexposé.

Je veux que le sable, l’eau, les personnages et les VFX soient toujours distinguables.

Le rendu doit sembler cohérent avec un jeu anime cel-shading.

==================================================
4. EXPOSITION — PRIORITÉ ABSOLUE
================================

Stabilise complètement l’exposition.

Je ne veux PAS d’exposition automatique agressive.

Je ne veux pas que l’image devienne :

* noire ;
* très sombre ;
* brûlée ;
* blanche ;
* instable ;

lorsqu’un VFX lumineux apparaît.

Configurer proprement :

Post Process Volume

et éventuellement caméra.

Tester avec :

* Fire VFX ;
* Magma VFX ;
* Water VFX ;
* Wind VFX ;
* Occult Energy ;
* explosions ;
* gros emissive ;
* scènes avec beaucoup de particules.

L’exposition doit rester stable.

==================================================
5. PROBLÈMES DE VFX NOIRS
=========================

Traite tous les cas où un effet apparaît noir.

Inspecte notamment :

Material Blend Mode

Shading Model

Unlit

Additive

Translucent

Masked

Opacity

Emissive

Depth Fade

Scene Depth

Soft Particles

Sort Priority

Niagara Renderer settings

Color values

HDR values

Material Instances

Texture alpha

Premultiplied alpha éventuel

GPU compatibility

Shader errors

Missing textures

Nan / Infinity values.

Si un VFX noir vient d’un matériau mal configuré :

corrige le matériau.

Si cela vient d’un Niagara Renderer :

corrige le Renderer.

Si cela vient de l’exposition :

corrige l’exposition.

Si cela vient du depth sorting :

corrige le sorting.

Si cela vient d’un shader ou d’une texture :

corrige la source.

Je ne veux pas seulement que le problème soit moins visible.

Je veux qu’il disparaisse.

==================================================
6. SABLE — TRÈS IMPORTANT
=========================

Le sable doit être beau ET réactif.

Créer ou améliorer un Master Material de sable.

Il doit présenter :

* variation de couleur ;
* micro détail ;
* grains ;
* roughness ;
* légères variations de hauteur ;
* zones humides près de la mer ;
* différences entre sable sec et sable mouillé.

Mais il doit rester lisible.

==================================================
7. SABLE QUI SE SOULÈVE
=======================

Très important :

quand un personnage :

* dash ;
* court ;
* freine ;
* tombe ;
* atterrit ;
* frappe le sol ;
* glisse ;
* utilise une attaque de vent ;
* déclenche une explosion ;

le sable doit pouvoir SE SOULEVER.

Je veux voir le sable.

Il ne doit jamais devenir noir.

Créer plusieurs Niagara systems si nécessaire :

Sand_Dust_Small

Sand_Dash

Sand_Footstep

Sand_Landing

Sand_Impact

Sand_WindBurst

Sand_HeavyExplosion.

Le sable en suspension doit avoir une couleur cohérente avec le sol.

Exemple :

beige clair

blanc cassé

ocre très léger.

Jamais noir.

==================================================
8. PARTICULES DE SABLE
======================

Les particules de sable doivent pouvoir avoir :

* grains ;
* petits amas ;
* poussière légère ;
* projection directionnelle ;
* turbulence ;
* chute par gravité.

Pour les impacts lourds :

projection du sable

→ nuage court

→ retombée.

Le joueur doit continuer à voir les personnages.

==================================================
9. INTERACTION PERSONNAGE / SOL
===============================

Créer des interactions avec les pieds.

Footsteps très légers.

Course :

petites projections.

Dash :

traînée de sable.

Freinage :

grande projection vers l’avant.

Landing :

anneau court de sable.

Heavy landing :

cratère visuel léger + projection.

==================================================
10. VENT + SABLE
================

Très important pour Panthère Nébuleuse.

Quand il utilise ses pouvoirs de vent :

le sable doit rendre l’air visible.

Exemples :

vent rapide

→ sable entraîné latéralement.

Wind projectile

→ ligne de sable soulevée sur sa trajectoire.

Wind Panther

→ tourbillon de sable léger sous la créature.

Heavy Wind Attack

→ cercle de sable projeté.

Le sable aide à visualiser un pouvoir qui est normalement transparent.

==================================================
11. FEU / MAGMA + SABLE
=======================

Pour BurnPanthera :

le sable doit pouvoir réagir.

Fire impact :

* sable brièvement illuminé ;
* petites particules chaudes.

Magma impact :

* projection de sable ;
* sable légèrement noirci localement ;
* possibilité de vitrification légère visuelle ;
* braises ;
* chaleur.

Mais attention :

la zone brûlée peut être sombre localement.

Elle ne doit jamais devenir une grande masse noire illisible.

==================================================
12. EAU + SABLE
===============

Pour Meyo :

les attaques d’eau doivent mouiller le sable.

Créer une transition temporaire :

Dry Sand

→ Wet Sand.

Le sable mouillé :

* devient légèrement plus sombre ;
* devient plus brillant ;
* mais reste lisible.

Les vagues peuvent laisser une zone humide temporaire.

==================================================
13. MER
=======

Améliore l’océan.

Je veux :

* eau claire ;
* eau tropicale ;
* profondeur visible près de la côte ;
* mousse ;
* petites vagues ;
* reflets ;
* variation de couleur ;
* shoreline propre.

Ne fais pas un océan extrêmement réaliste qui consomme trop de performances.

Le jeu est un jeu de combat.

==================================================
14. SHORELINE
=============

La ligne de rivage doit être particulièrement propre.

Créer :

* mousse animée ;
* variation wet/dry ;
* petites vagues ;
* eau qui monte légèrement sur le sable.

Évite les transitions brutales entre mer et terrain.

==================================================
15. ENVIRONNEMENT TROPICAL
==========================

Améliorer la végétation.

Je veux :

* palmiers ;
* végétation tropicale ;
* grands arbres ;
* buissons ;
* plantes ;
* quelques rochers.

Mais conserver une zone centrale de combat dégagée.

La végétation doit encadrer l’arène.

Pas envahir le champ de combat.

==================================================
16. MOUVEMENT DE LA VÉGÉTATION
==============================

Ajouter un léger mouvement naturel.

Vent léger.

Feuilles.

Palmiers.

Mais éviter un mouvement excessif qui distrait.

Pendant les attaques de vent puissantes :

la végétation proche peut réagir temporairement davantage.

==================================================
17. LUMIÈRE
===========

Créer une lumière tropicale agréable.

Je veux une scène lumineuse avec :

* soleil clair ;
* ombres propres ;
* lumière du ciel ;
* bonne lecture des volumes.

Le visage et le corps des personnages doivent rester visibles dans toutes les orientations.

Éviter :

* personnages totalement noirs à contre-jour ;
* ombres totalement bouchées ;
* surexposition.

==================================================
18. SKYLIGHT
============

Configurer correctement le Sky Light.

Éviter les zones excessivement sombres.

Vérifier que les personnages et VFX reçoivent un éclairage cohérent.

==================================================
19. SHADOWS
===========

Les ombres doivent être nettes mais pas trop dures.

Tester particulièrement :

* personnages ;
* sable ;
* arbres ;
* gros VFX ;
* fumée ;
* Niagara meshes.

Pas de gros artefacts noirs.

==================================================
20. FOG
=======

La brume doit rester très légère.

Je ne veux pas une plage tropicale noyée dans le brouillard.

Utilise le fog uniquement pour :

* profondeur ;
* horizon ;
* atmosphère.

==================================================
21. POST PROCESS
================

Configurer un Post Process global stable.

Objectifs :

* contraste contrôlé ;
* saturation anime ;
* couleurs propres ;
* bloom limité ;
* exposition stable ;
* highlights non brûlés ;
* shadows non bouchées.

Le bloom doit améliorer :

* feu ;
* magma ;
* eau énergie ;
* énergie occulte ;

sans cacher les détails.

==================================================
22. CEL-SHADING COMPATIBILITY
=============================

L’environnement doit être compatible avec la DA cel-shading des personnages.

Même si le décor possède plus de détails que les personnages :

le rendu ne doit pas sembler appartenir à deux jeux différents.

Créer une cohérence visuelle via :

* contrastes ;
* saturation ;
* roughness ;
* lighting ;
* tonemapping ;
* contours si le projet utilise ce système.

==================================================
23. RÉSOLUTION DES TEXTURES
===========================

Inspecte toutes les textures principales de l’arène.

Vérifie :

* résolution ;
* compression ;
* mipmaps ;
* anisotropic filtering ;
* texture streaming ;
* virtual textures si approprié.

Évite les textures floues à courte distance.

En particulier :

* sable ;
* rochers ;
* troncs ;
* sol humide ;
* shoreline.

==================================================
24. QUALITÉ D’IMAGE
===================

Inspecter :

* anti-aliasing ;
* TSR ;
* screen percentage ;
* temporal ghosting ;
* motion blur ;
* sharpness ;
* upscaling.

Je veux une image NETTE.

Les personnages en mouvement rapide doivent rester lisibles.

Éviter un motion blur excessif.

==================================================
25. MOTION BLUR
===============

Le motion blur doit être très contrôlé.

Les attaques rapides peuvent utiliser leurs propres trails et after-images.

Ne rends pas toute l’image floue avec le motion blur général.

==================================================
26. NIAGARA TRANSLUCENCY
========================

Vérifier tous les VFX existants dans l’arène.

Particulièrement :

* fumée ;
* eau ;
* feu ;
* poussière ;
* sable ;
* vent ;
* splash.

Inspecter les problèmes de :

overdraw ;

sorting ;

opacity ;

depth ;

black particles ;

incorrect shading.

==================================================
27. FIXED BOUNDS
================

Vérifier les bounds de tous les effets Niagara.

Éviter :

* disparition soudaine ;
* clipping ;
* effets gigantesques invisibles ;
* bounds absurdes ;
* artefacts de caméra.

==================================================
28. GPU PARTICLES
=================

Vérifier la stabilité des GPU particles.

Si certaines particules provoquent des artefacts :

identifier pourquoi.

Ne pas simplement les convertir toutes en CPU sans raison.

==================================================
29. COLLISIONS PARTICULES
=========================

Le sable, les gouttes et certains débris doivent pouvoir interagir avec le terrain lorsque pertinent.

Mais ne gaspille pas énormément de performance.

Utiliser collisions seulement là où elles apportent réellement quelque chose.

==================================================
30. IMPACTS AU SOL
==================

Créer un système commun pour les impacts.

Input :

Location

Normal

SurfaceType

AttackType

Power.

Selon l’attaque :

Sand Impact

Water Impact

Magma Impact

Wind Impact

Acid Impact.

Le terrain doit toujours rester lisible après l’impact.

==================================================
31. DECALS
==========

Utiliser des decals temporairement pour :

* brûlures ;
* zones mouillées ;
* impacts ;
* traces.

Les decals doivent être :

* propres ;
* temporaires ;
* optimisés.

Éviter les decals noirs énormes.

==================================================
32. TEST AVEC LES TROIS PERSONNAGES
===================================

Tester l’arène avec :

BURNPANTHERA

MEYO

PANTHÈRE NÉBULEUSE.

Tester notamment :

BurnPanthera Magma Punch

BurnPanthera Fireball

Meyo Water Armor

Meyo Water Weapon

Meyo Wave

Meyo Water Dragon

Panthère Nébuleuse High-Speed Dash

Wind Panther

Wind Projectiles

Occult Green Beam

Acid Rain.

L’arène doit rester lisible dans tous ces cas.

==================================================
33. STRESS TEST VFX
===================

Faire également un stress test.

Lancer plusieurs effets simultanément.

Par exemple :

magma explosion

*

water dragon

*

sand particles

*

wind particles.

Observer :

* exposition ;
* FPS ;
* black artifacts ;
* transparency ;
* sorting ;
* overdraw.

Corriger les problèmes.

==================================================
34. RÉSOLUTION DU PROBLÈME NOIR
===============================

Priorité absolue.

À la fin du travail :

je ne dois plus rencontrer de VFX noirs involontaires.

Crée si nécessaire une checklist de validation automatique ou manuelle.

Pour chaque Niagara :

* aucun particle color = noir involontaire ;
* aucun material manquant ;
* aucun emissive invalide ;
* aucune texture alpha incorrecte ;
* aucun shader error ;
* aucun depth problem ;
* aucun sorting catastrophique ;
* aucun NaN.

==================================================
35. ENVIRONMENT VFX PALETTE
===========================

Créer une palette cohérente.

Sand:

beige / ivoire / léger ocre.

Water:

bleu / cyan / blanc.

Foam:

blanc.

Vegetation:

vert tropical.

Rock:

gris clair / beige.

Éviter que les FX environnementaux deviennent noir/gris foncé sauf :

fumée réellement voulue

ou

surface réellement brûlée.

==================================================
36. PERFORMANCE
===============

Maintenir de bonnes performances.

Profiler :

GPU

CPU

Niagara

materials

translucency

shadows

Lumen

foliage.

Éviter d’améliorer la qualité simplement en doublant le coût de rendu.

==================================================
37. SCALABILITY
===============

Créer des réglages si nécessaire :

Epic / Hero

High

Medium

Low.

Mais la version cible doit être visuellement forte.

==================================================
38. TEST CAMÉRA
===============

Tester l’arène depuis la vraie caméra de combat.

Pas uniquement depuis l’éditeur.

Vérifier :

* niveau de détail ;
* horizon ;
* végétation ;
* clipping ;
* lisibilité du sable ;
* eau ;
* VFX ;
* personnages.

==================================================
39. TEST DE JOUR
================

La scène principale doit fonctionner en environnement tropical lumineux.

Si des variations d’éclairage existent :

ne laisse jamais la scène devenir illisible.

==================================================
40. PAS DE DÉCOR GÉNÉRIQUE
==========================

Ne transforme pas la scène en plage tropicale Marketplace générique.

Conserve l’identité visuelle existante du projet.

Améliore :

* composition ;
* matériaux ;
* éclairage ;
* interaction ;
* lisibilité ;
* rendu.

==================================================
41. ZONE CENTRALE DE COMBAT
===========================

La zone principale doit rester relativement plate et large.

Éviter :

* obstacles bloquant les combos ;
* arbres au milieu ;
* gros rochers gênants ;
* collisions inutiles.

Les éléments naturels doivent principalement créer :

cadre

profondeur

atmosphère.

==================================================
42. TRACES DES COMBATS
======================

Le terrain peut temporairement montrer l’intensité du combat.

Exemples :

traces de dash ;

sable déplacé ;

zones mouillées ;

petites brûlures ;

résidus de magma ;

impacts.

Mais les traces doivent se nettoyer progressivement.

==================================================
43. WATER DRAGON + BEACH
========================

Test spécifique :

quand Meyo invoque le Water Dragon :

le dragon peut aspirer ou entraîner visuellement un peu d’eau / mousse / sable humide.

Mais ne crée pas un système physique extrêmement lourd.

L’illusion visuelle suffit.

==================================================
44. WIND PANTHER + BEACH
========================

Test spécifique :

la Wind Panther doit être mieux visible grâce au décor.

Son déplacement doit :

* déplacer le sable ;
* agiter les palmiers proches ;
* créer des lignes de poussière ;
* perturber légèrement l’eau si elle passe près du rivage.

==================================================
45. MAGMA + BEACH
=================

Test spécifique :

le magma doit illuminer localement le sable.

Le contraste doit être spectaculaire.

Mais l’exposition globale ne doit PAS devenir sombre.

==================================================
46. SABLE EN AIR — RÈGLE ABSOLUE
================================

Le sable qui se soulève doit TOUJOURS être visible.

Il doit conserver une teinte sable.

Même :

devant un VFX très lumineux ;

dans une ombre ;

avec du bloom ;

avec une explosion ;

avec une caméra différente.

Il ne doit jamais devenir une masse noire.

==================================================
47. MODE DEBUG
==============

Créer si utile un petit debug mode permettant de tester :

Exposure

VFX

Sand

Lighting

Bounds

Translucency

Overdraw

Particle Count.

Cela facilitera les futures corrections.

==================================================
48. DEFINITION OF DONE
======================

L’arène est considérée terminée seulement si :

* la plage paraît professionnelle ;
* le sable est net ;
* l’océan est propre ;
* le rivage est naturel ;
* la végétation est crédible ;
* l’exposition est stable ;
* les personnages restent visibles ;
* les VFX restent visibles ;
* aucun VFX involontairement noir n’apparaît ;
* le sable projeté est visible ;
* les interactions élémentaires fonctionnent ;
* la caméra de combat fonctionne correctement ;
* la scène reste performante.

==================================================
49. ORDRE DE TRAVAIL
====================

Travaille dans cet ordre :

PHASE 1

Audit technique complet.

PHASE 2

Corriger définitivement les problèmes noirs / exposure / materials / Niagara.

PHASE 3

Améliorer éclairage et Post Process.

PHASE 4

Améliorer le sable.

PHASE 5

Créer les réactions de sable.

PHASE 6

Améliorer mer + shoreline.

PHASE 7

Améliorer végétation et environnement.

PHASE 8

Tester BurnPanthera / Meyo / Panthère Nébuleuse.

PHASE 9

Stress test.

PHASE 10

Polish et optimisation.

==================================================
50. PRIORITÉ FINALE
===================

La priorité absolue n’est pas simplement :

"rendre la plage plus jolie".

Je veux :

**UNE ARÈNE DE COMBAT TROPICALE PROFESSIONNELLE, LISIBLE, RÉACTIVE ET TECHNIQUEMENT STABLE.**

Le décor doit rendre les pouvoirs plus beaux.

Le sable doit rendre les mouvements plus lisibles.

L’eau doit réagir aux combats.

Les VFX doivent rester propres.

Et je ne veux PLUS JAMAIS qu’un VFX, une particule ou une mauvaise exposition transforme une partie de l’écran en noir sans raison.

Commence maintenant par AUDITER la scène et déterminer précisément la cause des artefacts noirs avant d’améliorer le reste.
