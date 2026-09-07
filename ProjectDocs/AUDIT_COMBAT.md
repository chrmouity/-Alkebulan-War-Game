# Audit du système de combat — 7 septembre 2026

Réponse à la directive maître, section 33. **Cartographie avant toute
refonte.** Tout ce qui suit est lu dans les assets et le code, pas supposé.

Scripts reproductibles : `Pipeline/audit/comparer_combattants.py`.
Données brutes : `Saved/Audit/combattants.json`.

---

## La question centrale : cadre commun ≠ moveset commun

C'est la contrainte n°1 de la directive. **Elle est déjà largement
respectée**, et c'est la bonne nouvelle de cet audit.

Sur les cinq fiches de combattants, **37 animations sont propres à un seul
personnage** et **une seule était partagée** entre deux.

| Combattant | Élément | Idle | Course | Attaques |
|---|---|---|---|---|
| BurnPanthera | Lave | `BPANIM_Repos` | `BPANIM_Course_UnitesV4` | 9 clips `BPANIM_*` écrits pour elle |
| Meyo | Eau | `MEY_GardeKunoichi` | `RB_Meyo_Jog_Fwd` | 8 clips `RB_Meyo_*` |
| Panthère Nébuleuse | Vent | `R2_Panthere_MF_Rifle_Idle_ADS` | `R2_Panthere_MF_Unarmed_Jog_Fwd` | 4 clips `R2_Panthere_*` |
| GuerrierBleu | Vent | — | — | — |
| LeopardCloak | Vent | — | — | — |

L'architecture est **déjà data-driven** : `UAWGFighterDef` porte l'intégralité
du moveset (11 créneaux d'animation, trois chaînes de combo, les nombres de
combat). Le C++ ne code aucun geste en dur. C'est exactement la séparation
demandée — elle existe, il faut la **remplir**, pas la construire.

---

## KEEP — ce qui fonctionne et ne doit pas être touché

- **`UAWGFighterDef` comme définition de moveset.** 11 créneaux d'animation,
  trois chaînes (`ComboChain`, `PowerCombo`, `FatalCombo`), chaque attaque
  portant déjà : dégâts, fenêtre de contact début/fin, portée, hitstun,
  cadence, fenêtre d'annulation, secousse caméra, coût en chakra, réaction.
  C'est déjà la structure « data-driven » de la section 9.
- **Le système de réactions** `EAWGHitReaction` : Auto / Light / Medium /
  Heavy / Launch / Knockdown, avec échelles distinctes de recul, d'étourdis-
  sement, de cadence et d'élévation.
- **La touche C** : i-frames décomptées dans `Tick`, vérifiée 4/4.
- **Tout le combat est en C++**, sans Blueprint de combat. Seulement ~26
  `Cast<>`, dont 9 `Cast<APlayerController>` (distinguer joueur et IA) et 3
  `Cast<UAWGFighterDef>`. **Le conseil « stop using cast » vise les projets
  Blueprint**, où caster crée des références dures entre assets et alourdit
  le chargement. En C++ c'est un test de type bon marché : **rien à
  refactoriser ici.**
- Les gains de performance : médiane 53,6 FPS avant le branchement des
  maillages, 43,8 après (voir `PERF_JOURNAL.md`).

---

## REFACTOR — les vraies violations mesurées

### 1. Une animation de Meyo chez BurnPanthera — **CORRIGÉ**

`aura_anim = RB_Meyo_Cast` sur BurnPanthera. Seule animation partagée du
projet, et contraire à la règle « aucun asset de Meyo chez elle ».
Remplacée par `BPANIM_Repos`, qui est d'elle. **Un vrai clip d'aura reste à
écrire** : sa garde n'est pas une pose de montée en puissance.

### 2. Les chaînes se recopient à l'intérieur d'un même personnage

C'est le « Punch01 + Punch02 + VFX de couleur différente » que la directive
interdit — non pas entre personnages, mais **entre les chaînes d'un même
combattant** :

| Combattant | Constat |
|---|---|
| **BurnPanthera** | `power_combo` rejoue **exactement** les 4 animations de `combo_chain`. Les touches J et L donnent le même geste, seul le nom et les dégâts changent. |
| **Meyo** | `fatal_combo` rejoue 3 des 4 animations de `combo_chain`. |
| **Panthère** | `fatal_combo` rejoue **les 3 mêmes** que `combo_chain` + la charge. `power_combo` en rejoue 2. |

### 3. Des créneaux qui se recyclent faute de clip

| Combattant | Créneau | Ce qu'il joue réellement |
|---|---|---|
| BurnPanthera | `dash_anim` | sa **course** (même clip) |
| BurnPanthera | `block_anim` | son **idle** |
| Panthère | `aura_anim`, `block_anim`, `idle_anim` | **un seul et même clip** |
| Panthère | `hit_react_anim` | `MM_Land`, une **réception de saut** |
| Panthère | `dash_anim` | **absent** |

### 4. Deux combattants vides

`GuerrierBleu` et `LeopardCloak` n'ont **aucune animation**. Ils existent au
roster mais retombent sur les comportements par défaut.

---

## CREATE — ce qui manque au cadre

- **`DodgeAnim`** — *fait aujourd'hui*. `DashAnim` servait à la fois à
  l'esquive (touche C) et au dash Shift : impossible de donner à l'une un
  geste propre sans casser l'autre. Le créneau est séparé, avec repli sur
  `DashAnim` puis la course. Le **comportement** de l'esquive n'est pas
  touché — il est verrouillé. `BPANIM_EsquiveFeline` y est câblée pour
  BurnPanthera.
- Créneaux encore absents du cadre, cités par la directive : garde parfaite,
  contre, projection au sol, relevé, récupération aérienne, poursuite.
- Aucun système de **verrouillage de cible** ni de **tampon d'entrée**
  identifié dans le C++.

---

## RISKS — ce qu'il ne faut pas casser en refactorisant

- La touche C et ses i-frames : bug historique d'invulnérabilité permanente.
- L'exposition **EV 12** : toute remontée fait réapparaître les carrés noirs.
- Les copies de packs de Meyo (`MW_`) et de la Panthère (`W_`) sont
  **vierges et validées manette en main**. La passe anti-noir ne leur a pas
  été appliquée : c'est une décision de Chris, pas une initiative.
- `Tick` actif sur le combattant, l'IA, le mode de jeu et les projectiles.
  Le combattant en a besoin (décompte des i-frames, du dash, des fenêtres).
  Ne pas le désactiver sans déplacer ces décomptes.
- La reconstruction d'animation utilise la hauteur **absolue** du bassin
  depuis aujourd'hui, avec un garde-fou d'unités. Toute modification de ce
  chemin doit revérifier que la garde féline (bassin 84,5 cm) survit.

---

## Prochaine action exacte

Dans l'ordre de la directive (P2 avant P6), le geste le plus sûr et le plus
utile est de **différencier les chaînes de BurnPanthera** : sa chaîne de
pouvoir rejoue ses quatre coups de pied à l'identique. Elle a désormais
onze clips ; `BondAvant` peut ouvrir la chaîne de pouvoir par une entrée
bondissante au lieu de répéter `FrappeMagma1`.

Ensuite seulement : un vrai clip d'aura, un dash propre, une garde propre.

---

# SUITE — 7 septembre 2026 : ce qui a été fait après l'audit

## 1. Les chaînes de BurnPanthera sont différenciées

Son `power_combo` rejouait **exactement** les quatre animations de son
`combo_chain`. Il a désormais une **forme** différente :

| Touche | Chaîne | Gestes |
|---|---|---|
| **J** | `combo_chain` | chasse → fouetté → retourné → descendant *(ses quatre coups de pied)* |
| **L** | `power_combo` | **bond** → balayage → fouetté → descendant *(elle entre en bondissant, rase le sol, puis fend)* |
| **Y** | `fatal_combo` | direct → crochet → balayage → uppercut *(ses poings)* |

Le nouveau clip félin `BondAvant` ouvre la chaîne chargée : c'est ce qui la
distingue immédiatement à l'œil.

**Limite honnête** : neuf clips de combat pour douze créneaux, donc **trois
gestes restent partagés entre chaînes** (`FrappeMagma2` et `EruptionFinale`
entre J et L, `Balayage` entre L et Y). La forme d'ensemble diffère, mais
une différenciation complète demande quatre clips écrits pour la chaîne
chargée. Ce n'est pas fait.

Sauvegarde de la fiche avant modification :
`Saved/Audit/DA_Fighter_BurnPanthera.avant_chaines.uasset`.

## 2. Animation Blueprint — pourquoi, et où ça bloque

### Le problème que ça résout

Le jeu joue ses animations en **nœud simple** (`PlayAnimation`), donc **sans
aucun fondu**. Trois conséquences que nous subissons depuis le début :

- la dernière image d'un coup doit être **exactement** la première du
  suivant — tout le système de poses de liaison `L0..L4` / `P1..P3` n'existe
  que pour ça, et il a coûté des heures ;
- aucun mélange entre repos et course : ça claque ;
- la vitesse de course est simulée en trichant sur la cadence de lecture.

La directive demande explicitement d'éliminer le snapping, le popping et le
retour brutal au repos. Un graphe d'animation le fait **structurellement**.

### Ce que Python peut, et ne peut pas

Vérifié, pas supposé :

| | |
|---|---|
| `AnimBlueprintFactory` | **présent** → l'asset est créé |
| `add_member_variable` | **présent** → les variables sont posées |
| `compile_blueprint` | **présent** → il compile |
| `EdGraphPin` | **ABSENT** |
| fonction d'ajout de nœud | **AUCUNE** |

**Le graphe ne peut donc pas être câblé par script.** Même mur que pour les
émetteurs Niagara.

### Ce qui est prêt — un graphe PAR COMBATTANT

Un graphe commun ramènerait tout le monde à la même locomotion, exactement
ce que la section 14 interdit. Chacun a donc **le sien, lié à son propre
squelette**, qu'il remplira avec **ses** clips et **ses** durées de fondu :

| Combattant | Graphe | Squelette |
|---|---|---|
| BurnPanthera | `/Game/Fighters/BP/Anim/ABP_BurnPanthera` | `SK_BurnPantheraV4_Skeleton` |
| Meyo | `/Game/Fighters/MeyoV6/Anim/ABP_Meyo` | `Meyo_PersoV6_Skeleton` |
| Panthère Nébuleuse | `/Game/Fighters/Panthere/.../Anim/ABP_Panthere` | `nebuleusepanthere_Skeleton` |

`GuerrierBleu` et `LeopardCloak` sont écartés : leur fiche ne porte aucun
maillage, donc aucun squelette auquel lier un graphe.

Les trois compilent, avec les cinq variables que le graphe consommera :

| Variable | Type | Rôle |
|---|---|---|
| `Vitesse` | float | vitesse au sol, pilote la course |
| `VersAvant` | float | négatif = elle recule |
| `EnLAir` | bool | saut et chute |
| `EnGarde` | bool | garde tenue |
| `Etat` | int32 | `EAWGFighterState`, pour la machine à états |

Le C++ écrira ces variables ; le graphe ne fera que les lire. **Toute la
logique de combat reste en C++**, aucune ne part dans le Blueprint.

**Rien n'est branché sur le jeu.** Tant que le graphe est vide, le combattant
joue ses animations comme avant : aucune régression possible.

### Ce que Chris doit faire à la main, précisément

1. Ouvrir `/Game/Fighters/BurnPanthera/Anim/ABP_BurnPanthera` (double-clic).
2. Dans l'**AnimGraph**, clic droit → **State Machine** → la nommer
   `Locomotion`, puis la relier à **Output Pose**.
3. Double-clic sur `Locomotion`. Créer quatre états en les reliant à
   **Entry** : `Repos`, `Course`, `Saut`, `Combat`.
4. Dans chaque état, glisser l'animation correspondante depuis le navigateur
   (`BPANIM_Repos`, `BPANIM_Course_UnitesV4`, `BPANIM_Saut_UnitesV4`) et la
   relier à la sortie de l'état.
5. Sur chaque flèche de transition, mettre la condition :
   `Repos → Course` quand `Vitesse > 10` ; `Course → Repos` quand
   `Vitesse <= 10` ; vers `Saut` quand `EnLAir` ; `Combat` quand
   `Etat` vaut l'état d'attaque.
6. Régler la **durée de fondu** de chaque transition à **0,15 s** — c'est
   ce réglage qui supprime le snapping.
7. Dans l'état `Combat`, poser un nœud **Slot** nommé `DefaultSlot` : c'est
   par lui que les attaques seront jouées en montage.
8. Compiler et enregistrer.

**Comment je vérifierai que ça a marché** : je relis l'asset en headless et
je contrôle que le graphe contient une machine à états avec ses quatre
états et un nœud Slot, puis je bascule le C++ sur le mode Blueprint derrière
un interrupteur et on compare en jeu, avant/après, sur le même banc.

**Tant que cette étape n'est pas faite, je ne bascule rien** : basculer sur
un graphe vide donnerait un personnage en T-pose.
