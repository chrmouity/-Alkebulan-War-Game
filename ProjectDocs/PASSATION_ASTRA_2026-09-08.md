# Passation — Alkebulan War Game — 08/09/2026

Document de reprise. Tout ce qui suit est soit **mesure**, soit explicitement
signale comme non verifie. Les numeros de verdict renvoient a des tests
rejouables, pas a des impressions.

---

## 1. Systeme de duel — le terrain comme regle

### Ce qui a change

L'arene etait une plage dont la mer se trouvait a 41 m du centre, soit 26 m
au-dela du rayon jouable : un fond d'ecran. Elle est maintenant coupee par un
**lagon qui occupe 34 % de l'aire de jeu**.

Nouveau module **`AWGTerrain`** (`Source/Alkebulan_War_Game/AWGTerrain.h/.cpp`).
C'est l'autorite unique sur « qui peut poser le pied ou ». Trois consommateurs
l'interrogent, aucun ne recopie sa regle :

| Consommateur | Usage |
|---|---|
| `AAWGFighterCharacter::DoMove` | ampute la commande de sa composante impossible |
| `AAWGFighterCharacter::ConfinerAuTerrain` | filet pour les vitesses posees directement (dash, recul) |
| `AAWGEnemyAIController::Lire` | `EspaceDerriere` et le cote d'esquive |
| `AAWGSemisArene` | ne seme rien de bloquant sur l'aire de combat |
| `AAWGFightingGameMode` | refuse un point de depart pose sur l'eau |

Constantes partagees (dupliquees **volontairement** dans
`Pipeline/arene/lagon.py`, avec assertions croisees) :

    Rayon jouable   1700 cm
    RivageY(X)      -450 + 250 * sin(X / 380)     [centimetres]
    Surface d'eau   Z = 0

### La regle d'element

Seul `EAWGElement::Water` tient sur le lagon. Ce n'est pas un mur : la
commande de deplacement est filtree **avant** `AddMovementInput`, donc un
combattant qui longe la rive continue d'avancer au lieu de se figer. Les
dashes se soldent au bord (`DashRemaining` ecrete a 0,04 s).

### Verification — `awg.TestSol` : **17/17**

Lancement : `-game -AutoDuel -TestSol`. Tourne dans la carte reelle, avec les
combattants reellement places. Couvre : carte du praticable, regle d'element
pour les trois elements, idempotence du confinement, espace disponible
asymetrique entre Meyo et les autres, et position effective des deux
combattants au moment du test.

---

## 2. La noyade cinematique

`AAWGFighterCharacter::DeclencherNoyade` + `UpdateNoyade` + `TerminerNoyade`.
Quatre temps : Saisie (0,35 s) → Traction (0,95 s) → Immersion (1,10 s) →
Rejet (0,45 s). Camera dediee depuis la rive pendant toute la sequence.

Conditions, toutes geometriques, aucune aleatoire :
- l'agresseur maitrise l'eau, la victime non ;
- distance de saisie ≤ 210 cm ;
- un point du lagon atteignable a moins de 11 m, **trouve par sondage du
  terrain**, pas suppose ;
- le point de rejet est calcule et verifie praticable **des la saisie**,
  jamais a la fin.

Declenchee par `DoPower2` quand la geometrie s'y prete — donc aucune entree
nouvelle a apprendre, et l'IA de Meyo la decouvre seule puisqu'elle utilise
deja ce pouvoir.

### Verification — `awg.TestNoyade` : **3/3**

Declenchement OK, sequence terminee OK, victime rendue sur du sable OK
(a 0/-130, sol = Sable, vie 82,5 → 56,5).

---

## 3. IA reconstruite en systeme de duel

`AWGEnemyAIController` etait cinq minuteurs independants et des `if` disperses
entre `Tick` et `Decide`. C'est maintenant **lecture → posture → execution**.

- **`FAWGLectureDuel`** : releve une fois par image — distance, mon angle ET
  le sien (donc « suis-je dans son dos »), hauteur, adversaire en l'air,
  vitesse d'approche signee, espace praticable derriere, portee lue sur
  `Def->ComboChain[0].Range` (donnee, pas constante), projectile entrant avec
  temps avant impact et cote d'esquive.
- **`EAWGPosture`** : Attente, Approche, Engagement, Pression, Souffle, Garde,
  Esquive, AntiAir, Contournement, Distance. Une seule a la fois, tenue un
  minimum de temps. Les interruptions (projectile, garde) passent avant.
- **L'anti-boucle n'est plus une variable perdue** : c'est la posture
  `Souffle`, dosee sur la longueur de la serie qui vient de s'achever.

### NavMesh — abandonne, et pourquoi

Le volume et l'acteur Recast sont poses mais **toutes les projections
renvoyaient `None`**. Diagnostic : ce jeu n'appelle aucun pathfinding — l'IA
pilote aux entrees directes, comme le joueur, et c'est volontaire (un `MoveTo`
insere une latence entre l'intention et le geste). Le besoin reel — « que l'IA
comprenne ou elle peut se deplacer » — est couvert par `AWGTerrain`.
**Ne pas reinvestir dans le NavMesh sans changer ce choix d'architecture.**

---

## 4. Camera

- **Collision ajoutee** : balayage de sphere (26 cm, canal `ECC_Camera`) du
  pivot vers la position voulue, marge de 12 cm. Rapprochement rapide
  (reactivite 18), eloignement lent (6,5) — sinon la camera saute des qu'on
  quitte l'ombre d'un rocher.
- **Emphase d'impact** : champ de vision resserre de 15 % instantanement au
  coup, rouvert en 0,33 s. Le resserrement doit rester instantane, sinon il
  arrive apres le gel et ne se rattache plus au choc.
- **Rayon unifie** : `AWGTerrain::Rayon` remplace les trois `1500.f` en dur
  (camera de duel, camera d'ultime, validation des spawns). Le commentaire de
  `AWGUltimateBeast` disait deja 1700 alors que le nombre disait 1500.

## 5. Hitstop asymetrique

`ApplyHitstop` figeait les deux a 0,05. Desormais : **agresseur 0,02, victime
0,001**. On continue de lire le geste de celui qui frappe pendant que l'autre
encaisse.

---

## 6. Habillage de l'arene

`AAWGSemisArene` (C++). **1194 instances**, 21 076 triangles, 4 appels de
dessin. Oyat 900, galets 70, bois flotte 34, coquillages 190.

Fait en C++ et non en PCG pour deux raisons mesurees :
1. **PCG n'expose aucune classe a Python** (zero classe `PCG*` en commandlet) ;
   un graphe s'assemble a la souris, et l'editeur doit rester ferme pour
   compiler.
2. Surtout, un graphe PCG **recopierait** la regle de terrain dans ses noeuds.
   Ici le semis appelle `AWGTerrain` — les deux ne peuvent pas diverger.

Greffons **PCG et ControlRig actives** dans le `.uproject` pour la suite.
Interrupteur `awg.Semis 0/1` (lisible avant chargement via
`-ini:Engine:[ConsoleVariables]:awg.Semis=0`).

Materiau du lagon `M_AWG_Lagon` bati d'apres le graphe fourni par Chris
(TextureCoordinate → Panner 0.03/0.01 → VectorNoise Voronoi → Lerp
Bleu_Naruto/Blanc_Ecume, + DepthFade 30). Deux decisions prises faute
d'indication : Lerp → Couleur de base, DepthFade → Opacite (donc translucide).
Ajouts : rugosite 0,06, speculaire 1,0.

---

## 7. Performance — LE POINT LE PLUS IMPORTANT DE CE DOCUMENT

**La variance de cette machine est de ±4 a 5 FPS de mediane entre deux
lancements strictement identiques.**

Mesures contemporaines, jeu autonome, memes 800 images de combat :

| Configuration | mediane | GPU | fil jeu |
|---|---|---|---|
| avec habillage (1re passe) | 52,2 | — | — |
| avec habillage (2e passe) | 47,8 | 26,24 ms | 11,06 ms |
| **sans** habillage | 45,1 | 25,79 ms | 9,93 ms |

L'habillage sort « plus rapide » que son absence : c'est impossible, donc
c'est du bruit.

**Consequence retroactive : la « regression de perfs 43,8 vs 53,6 » signalee
apres le travail de branchement des maillages de lave n'en etait
probablement pas une.** Elle tient dans la meme bande. Aucune conclusion de
performance ne doit etre tiree d'echantillons non contemporains sur cette
machine.

### Materiel — plafond definitif

Journal RHI : `Intel(R) Iris(R) Xe Graphics`, **atomic64 unsupported**, repli
en **D3D11/SM5**. Le second adaptateur D3D12 annonce `atomic64 supported` mais
c'est **Microsoft Basic Render Driver**, le rastériseur logiciel WARP — pas un
GPU discret.

Donc, definitivement, sur cette machine : **Nanite (et le Nanite foliage),
MegaLights, Lumen et les Virtual Shadow Maps ne s'executent jamais.**
128 Mo de VRAM dediee, memoire partagee, pool de textures 1523 Mo / 2176 Mo.

**PCG, Control Rig, IKRig, RigLogic, DNACalib sont cote CPU et fonctionnent.**

### Audit des reglages proposes (guide transmis par Chris)

| Reglage | Verdict |
|---|---|
| `r.ShadowMapMethod=1` | **n'existe pas** en UE 5.7 (verifie dans les sources) |
| `r.PostProcessing.DisableBlurRadius=1` | **n'existe pas** |
| `r.DynamicGlobalIlluminationMethod=0` | **deja pose** |
| `r.Lumen.*`, `r.Shadow.Virtual.MaxPhysicalPages` | sans effet (jamais executes) |
| `r.ReflectionMethod=0` | **seul gain reel** — actuellement a 2 (SSR). **NON APPLIQUE, a mesurer** |

Autres points du guide deja presents dans le projet, en C++ : Data Asset par
attaque (`DT_Attacks` / `FAWGAttackRow`), input buffer 0,2 s
(`FAWGBufferedInput`), cancel windows, camera midpoint avec recul (et en plus
predictive et collisionnee).

---

## 8. Squelettes — l'etat reel, et le chantier

### Releve mesure

| | os | doigts | colonne | torsion |
|---|---|---|---|---|
| BurnPanthera | **24** | 0 | 3 (Spine02→Spine01→Spine) | **aucune** |
| Meyo | 54 | 30 | — | — |
| Panthere | 41 | 0 | — | — |

Hierarchie BurnPanthera (nommage inverse : `Spine02` est la plus BASSE) :

    Hips
      LeftUpLeg → LeftLeg → LeftFoot → LeftToeBase
      RightUpLeg → RightLeg → RightFoot → RightToeBase
      Spine02 → Spine01 → Spine
        LeftShoulder → LeftArm → LeftForeArm → LeftHand
        RightShoulder → RightArm → RightForeArm → RightHand
        neck → Head → head_end, headfront

**Defaut de pondération grave** : `Head` influence **328 646 sommets sur
615 067** — plus de la moitie du maillage suit la tete. Pondération
automatique ratee, a corriger pendant le re-rig.

Maillage tres lourd : **615 067 sommets** pour une Iris Xe.

### LA MAIN EST UNE MOUFLE — mesure, contre une conclusion precedente erronee

Un premier script (`mesurer_main.py`) avait conclu « main a doigts, 8 lobes ».
**C'etait faux** : le regroupement par distance comptait du bruit sur une
surface lisse.

Le diagnostic honnete est `Pipeline/mains/diagnostic_main.py`, qui imprime la
densite des sommets en travers de la main, tranche par tranche :

    tranche 4/5 |  :oooooo#oooooooooooooo#ooooooo.  |  1 bosse
    tranche 5/5 |    .::::::oooooo#o########oooooo  |  1 bosse

**Une seule bosse continue, y compris dans les deux tranches distales.**
Aucun creux entre doigts. Les doigts ne sont pas modelises.

Consequence : **il faut les MODELISER avant de pouvoir les rigger.** Chris a
explicitement autorise ce travail.

### Objectif fixe par Chris

Rig de combat de **120 a 150 os reellement exploitables** pour les trois
personnages, avec chaine de colonne complete
`pelvis → spine_01..04 → chest → neck → head`, clavicules, os de torsion,
mains et doigts complets, jambes, pieds, orteils. **Correctement positionnes,
orientes ET pondérés** — pas d'os decoratifs.

Contrainte absolue : **preserver les 11 clips existants** de BurnPanthera.

### Pourquoi c'est faisable sans casser les clips

Inserer un os dans une chaine ne detruit pas un clip **a une condition** : que
l'os insere soit au repos a l'identite, donc que les os deja animes gardent
exactement leur position de repos dans le monde. Un clip qui fait tourner
`Spine02` produit alors la meme pose qu'avant, que `Spine02` pende du bassin
ou d'un nouveau `spine_01` glisse entre les deux.

Un os insere **sans poids de peau deforme quand meme correctement**, puisque
ce sont ses enfants qui portent les poids.

### Plan de budget (~120 os, BurnPanthera)

| Bloc | Os | Nature |
|---|---|---|
| Root + pelvis | 2 | ajout au-dessus de Hips (identite → sans risque) |
| Colonne spine_01..04 + chest | +3 | **insertion** dans la chaine existante |
| Cou (2) + tete + machoire | +2 | insertion + ajout |
| Torsions bras (2 par segment, 2 cotes) | +8 | ajout, enfants des segments |
| Mains completes (5 × 3 × 2) | +30 | ajout — **exige la modelisation prealable** |
| Torsions jambes | +8 | ajout |
| Orteils (fin) | +2 | ajout |
| **Queue feline (8)** | +8 | ajout — la piece la plus rentable pour le langage corporel |
| Cheveux / accessoires | +6 | ajout |
| Facial (machoire, yeux, sourcils, bouche) | +8 | ajout |
| **Total** | **~101–120** | |

### Test d'acceptation exige par Chris

**Ne pas valider sur une marche ou un coup de poing.** Il faut une animation
volontairement extreme : pose feline basse + torsion du torse + changement
d'appui + coup de pied avec rotation. C'est le seul test qui montre si le rig
apporte reellement la mobilite.

---

## 9. Pieges d'outillage confondus le 08/09 (a ne pas re-decouvrir)

- **Interchange plante APRES un import reussi** en headless : il poste une
  notification d'interface, Slate est absent avec `-nullrhi` →
  `Assertion failed: CurrentApplication.IsValid()`, exit 3, alors que le
  `.uasset` est deja ecrit. Parade :
  `execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')`.
- **`EditorActorSubsystem.spawn_actor_from_object` est interdit en headless**
  (violation d'acces dans `EditorFramework.dll`). Utiliser
  `EditorLevelLibrary.spawn_actor_from_class` puis `set_static_mesh`.
- **`Actor.set_root_component` n'existe pas en Python.** Un acteur portant des
  composants HISM doit etre une classe C++.
- **L'export FBX squelettique exige le RHI** : `Assertion failed: MeshObject`
  avec `-nullrhi`. Les sources Meshy/Tripo sont sur le disque
  (`Pipeline/burnpanthera/meshy16/...glb`) — les utiliser plutot que reexporter.
- **`MaterialExpressionDepthFade` : la propriete est `fade_distance_default`**,
  pas `fade_distance` (`fade_distance` est le nom de l'ENTREE).
- **`TranslucencyLightingMode` : le mode « Surface ForwardShading » s'appelle
  `TLM_SURFACE_PER_PIXEL_LIGHTING`** cote Python.
- **`unreal.CollisionResponse` n'expose ni `ECR_IGNORE` ni `IGNORE`.** Preferer
  `set_collision_profile_name`.
- **L'export FBX Blender inverse l'axe Y** : `(x,y,z)_blender → (x,-y,z)_unreal`.
  Ecrire la formule en repere Unreal dans le C++ (l'autorite) et absorber
  l'inversion cote Blender, avec assertion croisee a plusieurs abscisses.
- **Memoire** : ~2,7 Go libres sur 16, 14 Go de fichier d'echange. Un
  commandlet meurt d'epuisement memoire SILENCIEUSEMENT — journal tronque en
  pleine ligne, exit 255, et un `UnrealEditor` de 5 Mo sans fenetre reste
  derriere, insensible a `taskkill /F`. Ces zombies verrouillent le DLL :
  **renommer le DLL** debloque la compilation.
- **Le code source du moteur est sur le disque** (`UE_5.7/Engine/Source`) et
  tranche instantanement les questions de nom de propriete. L'assistant IA
  d'Unreal vit dans l'editeur et n'est pas pilotable en headless.

---

## 10. Etat de chaque chantier

### Verifie en jeu
- Terrain / marche sur l'eau — `awg.TestSol` **17/17**
- Noyade cinematique — `awg.TestNoyade` **3/3**
- Combat non regresse — 38 coups appliques, 0 rappel hors arene
- Semis — 1194 instances posees en jeu

### Compile, jamais verifie visuellement
- Collision de camera
- Emphase d'impact (champ de vision)
- Hitstop asymetrique
- Postures de l'IA (le systeme tourne, mais le COMPORTEMENT n'a pas ete juge)
- Materiau du lagon
- Accord vitesse/foulee au-dela de la course pleine

### Ouvert
- **Rig 120–150 os** — modelisation des doigts requise d'abord
- **Ponderation `Head`** (328 646 sommets) a corriger
- Mouvements de BurnPanthera juges « pitoyables » par Chris — diagnostic :
  squelette trop pauvre, mais les clips manquent aussi d'anticipation et de
  report de poids
- Blocs de lave noirs (valeurs changees, jamais testees)
- Trainee de membre invisible (11 hypotheses eliminees)
- `r.ReflectionMethod=0` a mesurer
- Chaos Cloth sur la jupe
- Chaines de Meyo et de la Panthere encore dupliquees de leurs combos
- `ensure` du Dataflow Chaos Cloth au demarrage (prexistant, non fatal)

---

## 11. Fichiers touches

**C++ nouveaux** : `AWGTerrain.h/.cpp`, `AWGSemisArene.h/.cpp`
**C++ modifies** : `AWGEnemyAIController.h/.cpp` (reecrits),
`AWGFighterCharacter.h/.cpp`, `AWGFightingGameMode.cpp`,
`AWGUltimateBeast.cpp`, `AWGProjectile.h`
**Pipeline** : `arene/lagon.py`, `arene/poser_lagon.py`, `arene/props_plage.py`,
`arene/habiller_arene.py`, `arene/materiau_lagon.py`,
`mains/relever_squelette.py`, `mains/trouver_doigts.py`,
`mains/diagnostic_main.py`, `mains/mesurer_main.py`
**Config** : `.uproject` (PCG + ControlRig actives)
**Assets** : `SM_Lagon_Sol/Eau/Bordure`, `SM_Prop_Oyat/Rocher/BoisFlotte/Coquillage`,
`M_AWG_Oyat`, `M_AWG_BoisFlotte`, `M_AWG_Lagon`, carte `Arena_Beach`

## 12. Commandes de verification

    awg.TestSol       carte du praticable (17 controles)
    awg.TestNoyade    sequence de noyade (3 controles)
    awg.TestC         non-regression touche C (4 controles)
    awg.Semis 0/1     habillage de l'arene
    awg.Fondu 0/1     fondu entre clips

    -game -AutoDuel -TestSol -TestNoyade -TestC
    Pipeline/perf/banc_autonome.sh <etiquette> <secondes>
