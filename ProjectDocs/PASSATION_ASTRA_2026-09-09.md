# PASSATION → ASTRA — Alkebulan War Game — 09/09/2026

Base : commits `1c88009`, `64a4e03`, `6a3d5d3` sur `main`. Arbre propre.
Ce document remplace `PASSATION_ASTRA_2026-09-08.md` pour l'etat courant ;
l'ancien reste utile pour les pieges d'outillage.

Regle de lecture : tout ce qui suit est soit une **mesure**, soit
explicitement signale comme non verifie. Les verdicts renvoient a des tests
rejouables.

---

## 1. Ce qui a change dans le jeu

### Le terrain est devenu une regle de duel

L'arene est coupee par un **lagon occupant 34 % de l'aire de jeu**. Avant,
la mer se trouvait a 41 m du centre, soit 26 m au-dela du rayon jouable :
un fond d'ecran que personne ne pouvait atteindre.

`AWGTerrain` est l'autorite unique sur ce qui porte un combattant. Cinq
consommateurs l'interrogent, **aucun ne recopie sa regle** :

| consommateur | usage |
|---|---|
| `DoMove` | ampute la commande de sa composante impossible |
| `ConfinerAuTerrain` | filet pour les vitesses posees directement (dash, recul) |
| `AWGEnemyAIController::Lire` | espace derriere, cote d'esquive |
| `AAWGSemisArene` | ne seme rien de bloquant sur l'aire de combat |
| `AWGFightingGameMode` | refuse un point de depart pose sur l'eau |

Constantes partagees, dupliquees **volontairement** dans
`Pipeline/arene/lagon.py` avec assertions croisees a cinq abscisses :

    Rayon jouable   1700 cm
    RivageY(X)      -450 + 250 * sin(X / 380)     [centimetres]
    Surface d'eau   Z = 0

**La regle d'element** : seul `EAWGElement::Water` tient sur le lagon. Ce
n'est pas un mur — la commande est filtree AVANT `AddMovementInput`, donc
un combattant qui longe la rive continue d'avancer au lieu de se figer.

**Verdict `awg.TestSol` : 17/17**, dans la carte reelle avec les
combattants reellement places.

### Le NavMesh est abandonne, et c'est un choix

Toutes les projections renvoyaient `None`. Diagnostic : ce jeu n'appelle
aucun pathfinding — l'IA pilote aux entrees directes, comme le joueur, et
c'est volontaire (un `MoveTo` insere une latence entre l'intention et le
geste). Le besoin reel — « que l'IA comprenne ou elle peut se deplacer » —
est couvert par `AWGTerrain`.
**Ne pas y reinvestir sans changer ce choix d'architecture.**

### La noyade cinematique

Saisie 0,35 s → Traction 0,95 s → Immersion 1,10 s → Rejet 0,45 s, camera
dediee depuis la rive. Toutes les conditions sont geometriques, aucune
aleatoire. Le point d'immersion est trouve **par sondage du terrain** et le
point de rejet verifie praticable **des la saisie**, jamais a la fin.

Declenchee par `DoPower2` selon le contexte : aucune entree nouvelle a
apprendre, et l'IA de Meyo la decouvre seule.

**Verdict `awg.TestNoyade` : 3/3.** Vie 82,5 → 56,5, victime rendue sur du
sable.

### L'IA reconstruite en systeme

Cinq minuteurs independants et des `if` disperses sont remplaces par
**lecture → posture → execution** :

- `FAWGLectureDuel` releve une fois par image : distance, **mon angle ET le
  sien** (donc « suis-je dans son dos »), hauteur, adversaire en l'air,
  vitesse d'approche signee, espace praticable derriere, portee lue sur
  `Def->ComboChain[0].Range` (donnee, pas constante), projectile entrant
  avec temps avant impact et cote d'esquive ;
- dix postures tenues un minimum de temps, interruptions prioritaires pour
  projectile et garde ;
- **l'anti-boucle est une posture** (`Souffle`), dosee sur la longueur de
  la serie qui vient de s'achever.

### Camera et impact

- **Collision** : balayage de sphere 26 cm sur `ECC_Camera`. Rapprochement
  rapide (18), eloignement lent (6,5) — sinon la camera saute des qu'on
  quitte l'ombre d'un rocher.
- **Emphase d'impact** : champ resserre de 15 % **instantanement**, rouvert
  en 0,33 s. Instantane est obligatoire : progressif, le zoom arrive apres
  le gel et ne se rattache plus au choc.
- **Hitstop asymetrique** : agresseur 0,02, victime 0,001 (etait 0,05/0,05).
- **Rayon unifie** : `AWGTerrain::Rayon` remplace trois `1500.f` en dur. Le
  commentaire d'`AWGUltimateBeast` disait deja 1700 pendant que le nombre
  disait 1500.

### Habillage de l'arene

`AAWGSemisArene` : **1194 instances**, 21 076 triangles, **4 appels de
dessin**. Oyat 900, galets 70, bois flotte 34, coquillages 190.

En C++ et non en PCG pour deux raisons mesurees : PCG n'expose **aucune
classe a Python** (zero classe `PCG*` en commandlet) ; et surtout un graphe
PCG **recopierait** la regle de terrain dans ses noeuds au lieu de
l'interroger. Greffons PCG et ControlRig neanmoins actives pour la suite.

---

## 2. Le rig de BurnPanthera

### 90 os

24 d'origine + 30 doigts + 20 orteils + 16 torsions.
`Pipeline/mains/out/SK_BurnPantheraV6_corps.fbx`.
Le maillage joue est actuellement `SK_BurnPantheraV5_mains` (54 os :
doigts seulement) — **le V6 n'est pas encore importe**.

### Les torsions marchent, et la premiere mesure disait le contraire

Quatre mesures d'etirement d'arete donnaient les torsions PIRES. L'instrument
etait mal choisi : un os de torsion ne limite pas l'etirement, il empeche
l'**effondrement** du membre. Mesure de la perte de rayon :

| roulis | sans torsion | avec | gain |
|---|---|---|---|
| avant-bras G 90° | 15,6 % | 5,5 % | +10,1 pt |
| avant-bras D 90° | **22,5 %** | 4,8 % | **+17,8 pt** |
| mollet 45° | 5,6 % | 0,8 % | +4,8 pt |
| cuisse 30° | 1,9 % | 0,3 % | +1,6 pt |

Le profil est plus parlant que le pic. Sans torsion :
`0,0 0,0 0,0 0,2 5,0 15,6` — tout concentre avant le poignet, le pincement
en papier de bonbon. Avec : `2,6 4,1 5,5 0,0 0,0 0,0` — etale, et **zero a
l'articulation**.

### La ponderation : traiter la classe, pas les cas

Chercher les dechirures une par une a coute cinq iterations : capture a
distance (eliminee, sommet le plus lointain a 1,6 cm), frontiere des
sommets traites, melange entre doigts, seuil dur devenu lui-meme la cause,
choix de la chaine. Progression x31 → x25 → x23 → x23.

Le probleme n'etait pas UNE cause mais une CLASSE : deux voisins aux poids
trop differents etirent l'arete qui les joint, quelle qu'en soit l'origine.
Six passes de lissage, somme des poids conservee : **x23,2 → x4,0**.

Un defaut de normalisation trouve au passage : en n'ecrivant que les
stations non nulles, le parent conservait son poids alors que toute son
influence devait passer aux torsions — un sommet portait `RightUpLeg=0,79`
ET `RightUpLegTwist2=0,54`. Le lissage ne pouvait rien y faire : il
**conserve** la somme, donc il preservait l'erreur.

### Import verifie

| controle | resultat |
|---|---|
| geometrie source vs exportee | 74 689 sommets, 149 998 triangles — identique |
| 25 os d'origine : parents | 0 changement |
| **46 clips** lies au squelette | **0,0000 en deplacement et en rotation** |

Protocole : releve des poses AVANT import (6 instants × 25 pistes × 46
clips), import, releve APRES, comparaison.

---

## 3. Control Rig — trois defauts trouves, trois corriges

### Le rig n'etait pas sur le bon squelette

`CR_BurnPantheraV2` etait bati sur `SK_BurnPantheraV2_Skeleton` ; le jeu
joue `SK_BurnPantheraV4_Skeleton`. Rebranche : **26 → 56 os, 22 controles
conserves, zero perdu**.

### Les controles IK etaient decales d'un os

    LeftFoot_IK_ctrl  etait a la position de LeftHand
    LeftKnee_PV_ctrl  etait a la position de LeftFoot

D'ou la deformation extreme : l'effecteur tirait le pied vers la poitrine,
et le pole demandait au genou de pointer vers un point situe **sur l'axe
meme de la jambe** — direction degeneree ou le solveur bascule. Aucune
valeur de Z n'aurait pu corriger cela.

Huit controles poses par calcul geometrique sur la pose de reference, avec
la direction de flexion **recoupee** par une methode independante (la
direction du pied) : accord 0,849 a gauche, 0,789 a droite. Relecture :
**8/8, ecart 0,0**.

### L'axe primaire etait celui du mannequin Epic

Le solveur declarait `PrimaryAxis = (1,0,0)`. Mesure sur les quatre
chaines — direction de l'os enfant dans le repere local du parent —
**(0,-1,0), unanime**. Corrige partout, y compris sur le solveur existant.

### Ce qui n'etait PAS un probleme

La crainte des doubles transformations ne se materialise pas : le solveur
etait deja **en fin de chaine**, apres les 20 `Set Transform`. L'ordre FK
puis IK souhaite etait celui en place ; il a simplement ete prolonge.

Chaine finale :
`… → Set Transform_18 → IK jambe G → IK jambe D → IK bras G → IK bras D`

Compile sans erreur RigVM.

---

## 4. La trainee de membre : cause trouvee apres onze hypotheses

Onze hypotheses avaient ete eliminees, **toutes sur le rendu**. La cause
etait en amont : le notify `AWGLimbTrailNotify` n'etait pose sur **aucune
des 570 animations** du projet. Le systeme Niagara existait, la classe C++
fonctionnait, rien ne les reliait — et les relier demande d'ouvrir chaque
clip a la souris.

Pose sur les **9 clips de frappe**, effet et socket verifies par relecture.
Le membre n'est pas devine : parcours de chaque extremite pendant la
fenetre de frappe, en espace composant.

    Balayage   -> pied droit, 241 contre 50 pour le suivant
    Poing1     -> main droite ; Poing2 -> main gauche (l'enchainement alterne)

---

## 5. ⚠️ Corrections a mes propres affirmations

Trois choses que j'ai annoncees et qui etaient fausses. A connaitre pour ne
pas s'appuyer dessus.

1. **« Les 25 os d'origine ont la meme pose de repos, 0 ecart »** — le
   controle utilisait `get_socket_transform` sur un composant non
   enregistre, qui rend l'identite. Les deux cotes valaient zero :
   l'egalite etait vraie sans rien prouver. **La verification des 46 clips,
   elle, reste valide** (elle passe par `get_bone_pose_for_time`).

2. **« Zero notify de trainee pose »** annonce comme une decouverte — le
   script avalait une exception (`notifies` est une propriete PROTEGEE) et
   sautait chaque animation. La conclusion s'est averee juste, mais par
   accident. L'API correcte est `get_animation_notify_events`.

3. **« Inserer un os est sans effet si les positions de repos mondiales
   sont preservees »** — faux. Unreal stocke des transformations locales
   absolues ; une insertion decale la pose de la transformation de repos de
   l'os insere. Astra avait raison. Les 30 doigts ne posent pas ce probleme
   (ce sont des ENFANTS), mais toute insertion dans la colonne exigera de
   reecrire les pistes (`T' = Repos(N)^-1 . T`).

---

## 6. Performance — le point le plus important

**La variance de cette machine est de ±4 a 5 FPS de mediane entre deux
lancements strictement identiques.**

| configuration | mediane | GPU | fil jeu |
|---|---|---|---|
| avec habillage (1re passe) | 52,2 | — | — |
| avec habillage (2e passe) | 47,8 | 26,24 ms | 11,06 ms |
| **sans** habillage | 45,1 | 25,79 ms | 9,93 ms |

L'habillage sort « plus rapide » que son absence : impossible, donc bruit.
**Consequence retroactive : la « regression 43,8 vs 53,6 » signalee apres
le branchement des maillages de lave n'en etait probablement pas une.**

**Plafond materiel definitif** : Iris Xe, `atomic64 unsupported`, repli
**D3D11/SM5**. Le second adaptateur D3D12 annoncant `atomic64 supported`
est *Microsoft Basic Render Driver*, le rastériseur logiciel. Donc
**Nanite, Nanite foliage, MegaLights, Lumen et les Virtual Shadow Maps ne
s'executent jamais**. PCG, Control Rig, IKRig, RigLogic sont CPU et
fonctionnent.

`r.ReflectionMethod` vaut 2 (SSR) ; le passer a 0 est le seul gain reel
identifie dans les reglages proposes — **non applique, a mesurer**.

---

## 7. ⚠️ DECISION EN ATTENTE — a traiter en premier

**Les quatre solveurs IK s'executent en dernier et ecrasent les quatre
membres.** Si ce Control Rig est branche dans `ABP_BurnPanthera` en l'etat,
les 46 clips verront leurs bras et jambes pilotes par les controles IK, pas
par l'animation.

Deux issues :

- **poids a 0 par defaut** sur les quatre solveurs — les animations passent
  intactes, l'IK ne s'active que sur demande. Sécurité immediate ;
- **variables `Leg_L_IKFK` / `Arm_L_IKFK`** branchees sur le `Weight` de
  chaque solveur, pour doser membre par membre. C'est l'architecture
  souhaitee a terme.

**Rien n'est fait sur ce point.** C'est le premier risque de regression.

---

## 8. Etat par chantier

### Verifie en jeu
- Terrain et marche sur l'eau — `awg.TestSol` **17/17**
- Noyade cinematique — `awg.TestNoyade` **3/3**
- Combat non regresse — 38 coups appliques, 0 rappel hors arene
- Semis — 1194 instances posees
- Materiaux instancies — 0 avertissement au dernier lancement
- BurnPanthera charge le V5 (`mesh=SK_BurnPantheraV5_mains`, hauteur 178 cm)

### Verifie hors jeu (Blender / commandlet)
- 46 clips intacts apres ajout des doigts
- Poings fermes sans dechirure (x4,0)
- Torsions : perte de rayon divisee par 3 a 4
- Control Rig : 8 controles a 0,0 d'ecart, 4 solveurs dans la chaine

### Compile mais jamais juge visuellement
- Collision de camera, emphase d'impact, hitstop asymetrique
- Comportement des postures de l'IA
- Materiau du lagon
- **Le Control Rig entier** — je ne peux pas l'evaluer en headless

### Ouvert
- **Poids IK/FK** (section 7) — a traiter en premier
- Import du V6 (orteils + torsions) dans Unreal, avec le meme protocole de
  verification des 46 clips
- Colonne, cou, facial — vers 120-150 os. **Insertions, donc reecriture des
  pistes obligatoire**
- Renommage vers le standard Mannequin UE5 : souhaitable pour l'IK Rig,
  mais c'est une migration qui casse les 46 clips si elle n'est pas
  accompagnee d'une reecriture des noms de pistes
- Chaines d'os de chevelure — 38 464 sommets sont domines par `Head` et
  c'est bien de la chevelure (verifie par rotation : la moitie basse du
  corps ne bouge pas du tout). Aujourd'hui rigide. Additif, donc sans
  risque, et probablement le meilleur rapport effort/rendu du lot
- `r.ReflectionMethod=0` a mesurer
- Blocs de lave noirs — valeurs changees, jamais testees
- Chaos Cloth sur la jupe
- Chaines de Meyo et de la Panthere encore dupliquees de leurs combos
- Captures moteur pendant le combat : `-Shot` existe (delais 18/24/30 s)
  mais n'a jamais produit d'image — le combat demarre plus tard que prevu

---

## 9. Tests d'acceptation exiges par Chris

Sequence : **pose feline basse → torsion du torse → changement d'appui →
coup de pied avec rotation → reception.** Plus main ouverte / poing /
griffe et opposition du pouce. De face, de profil et de dos, sans VFX puis
avec.

Pour le Control Rig, dans l'editeur :
1. pose neutre — aucune deformation ;
2. `LeftFoot_IK_ctrl` vers le haut — le pied suit, le genou plie **vers
   l'avant** ;
3. `LeftKnee_PV_ctrl` lateralement — seule la direction du genou change ;
4. idem sur les trois autres membres.

**Si un genou plie a l'envers**, c'est que la direction de flexion s'est
trompee de cote malgre l'accord a 0,849 : il suffit d'inverser le pole,
c'est une valeur, pas une reconstruction.

---

## 10. Commandes

    awg.TestSol       carte du praticable (17 controles)
    awg.TestNoyade    sequence de noyade (3 controles)
    awg.TestC         non-regression touche C (4 controles)
    awg.Semis 0/1     habillage de l'arene
    awg.Fondu 0/1     fondu entre clips

    -game -AutoDuel -TestSol -TestNoyade -TestC -Shot
    Pipeline/perf/banc_autonome.sh <etiquette> <secondes>

## 11. Pieges d'outillage (rappel, tous mesures)

- Interchange plante APRES un import reussi en headless →
  `Interchange.FeatureFlags.Import.FBX 0`
- `EditorActorSubsystem.spawn_actor_from_object` → violation d'acces ;
  passer par `EditorLevelLibrary.spawn_actor_from_class`
- `Actor.set_root_component` n'existe pas en Python
- L'export FBX squelettique **exige le RHI**
- `MaterialExpressionDepthFade` : la propriete est `fade_distance_default`
- `TLM_SURFACE_PER_PIXEL_LIGHTING` = « Surface ForwardShading »
- `AnimSequence.notifies` est **protegee** ; utiliser
  `AnimationLibrary.get_animation_notify_events`
- Les noms d'API sont `add_ANIMATION_notify_state_event`, pas `add_anim_...`
- Les pistes d'animation sont en **minuscules** (`lefthand`) alors que les
  os sont en casse mixte — un test d'appartenance Python y est sensible
- `get_bone_pose_for_time` rend le **local** ; composer la hierarchie pour
  obtenir une position reelle
- `get_socket_transform` sur un composant non enregistre rend **l'identite**
- `RigHierarchy.get_initial_global_transform` n'existe pas ; c'est
  `get_global_transform(cle, initial=True)`
- Un `\r` dans un chemin Windows passe en argument est interprete comme un
  retour chariot — utiliser des barres obliques
- Le commandlet `-script=` n'accepte qu'un chemin ; passer les arguments par
  variable d'environnement
- **Memoire** : ~2,2 Go libres sur 16. Un commandlet meurt d'epuisement
  SILENCIEUSEMENT (journal tronque, exit 255) et laisse un zombie qui
  verrouille le DLL → **renommer le DLL**. `duplicate_asset` sur un Control
  Rig suffit a le tuer : sauvegarder par copie de fichier

## 12. Sauvegardes

`Pipeline/rig/sauvegarde/CR_BurnPantheraV2_20260908_2042.uasset` — le
Control Rig n'etait suivi par **aucun** versionnage avant le commit
`64a4e03`.

---

## Prompt de reprise pour Astra

> Tu reprends `C:/Dev/Unreal Projects/Alkebulan_War_Game` apres les commits
> `1c88009`, `64a4e03`, `6a3d5d3`. Lis
> `ProjectDocs/PASSATION_ASTRA_2026-09-09.md`.
>
> **Priorite 1** : le Control Rig `CR_BurnPantheraV2` a quatre solveurs IK
> qui s'executent en dernier et ecrasent les quatre membres. Pose les poids
> a 0 par defaut, ou implemente les variables `Leg_L_IKFK` /
> `Arm_L_IKFK` branchees sur le `Weight`. Sans cela, brancher ce rig dans
> `ABP_BurnPanthera` ecrasera les 46 clips.
>
> **Priorite 2** : fais valider par Chris, dans l'editeur, les tests 1 a 4
> du Control Rig (section 9). Je n'ai pas pu evaluer le rig en headless :
> j'ai verifie sa structure, pas son comportement. Si un genou plie a
> l'envers, inverse le pole vector — c'est une valeur, pas une
> reconstruction.
>
> **Priorite 3** : importe `SK_BurnPantheraV6_corps.fbx` (orteils et
> torsions, 90 os) avec le protocole de la section 2 — releve des poses
> avant, import, releve apres, comparaison des 46 clips. Ne considere
> l'import valide qu'a 0,0000 d'ecart.
>
> **Priorite 4** : les chaines d'os de chevelure. 38 464 sommets sont
> domines par `Head` et c'est bien de la chevelure, verifiee par rotation.
> Additif, donc sans risque pour les clips, et probablement le meilleur
> rapport effort/rendu restant.
>
> Ne reinvestis pas dans le NavMesh (section 1). Ne conclus rien sur les
> performances a partir de lancements non contemporains (section 6). Lis la
> section 5 : trois de mes affirmations precedentes etaient fausses, ne
> t'appuie pas dessus. Preserve Meyo, Panthere Nebuleuse, l'arene, la
> camera, les degats et les reactions. Aucune signature d'outil dans les
> commits.
