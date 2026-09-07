# PASSATION — BurnPanthera, Alkebulan War Game (UE 5.7)

Point de reprise : commit `169216f` sur `main`.
Meyo et Panthère Nébuleuse sont intactes et fonctionnelles — ne rien y toucher.

---

## RÉSOLU (vérifié par mesure)

### 1. Les trous du maillage — ton diagnostic, reproduit au chiffre près
Le GLB Meshy porte **115 384 sommets dédoublés** sur les coutures ; le
décimateur les traitait comme des surfaces distinctes et déchirait le corps.
Soudure préalable (`remove_doubles`, seuil 0.0001) :

| étape | bords ouverts |
|---|---|
| source brute | 279 247 |
| après soudure | 3 225 |
| après réduction | **3 171** (contre 133 812 avant) |

0 sommet sans poids. Recette rejouable : `Pipeline/burnpanthera/reparer_maillage.py`.

### 2. Densité — contrainte matérielle
350 k triangles provoque un **crash GPU D3D11 reproductible** sur l'Iris Xe
(`ReportGPUCrash`, `D3D11Util.cpp:166`), à l'import comme au rendu.
Cible retenue : **150 k** → `officiel/SK_BurnPantheraV4.fbx` (6,2 Mo).

### 3. Le squelette — ne jamais lui imposer celui de Meyo
Forcer son mesh sur `Meyo_PersoV6_Skeleton` la pose dans une pose de
référence qui n'est pas la sienne → **corps retourné et flottant** (mesuré).
Elle doit avoir `SK_BurnPantheraV4_Skeleton`, créé par son propre import.
**Purger `/Game/Fighters/BP` avant chaque import**, sinon Unreal réutilise le
squelette de l'asset existant (piège qui m'a coûté deux passes).

### 4. Les clips retargetés de Meyo l'écrasent
Mesure en jeu : tête à **1,2 uu** du bassin. Ces clips portent les
translations converties de Meyo (facteur 0,01 de sa chaîne historique, cf.
`Scripts/construire_anims_v4.py`), incompatibles avec ses longueurs d'os.
Avec ses clips natifs, l'écart redevient sain : **113,8 uu**.

### 5. Le FBX exporté est correct — vérifié
`Pipeline/burnpanthera/verifier_fbx.py` mesure les os dans le FBX lui-même :

| | tête | bassin | pieds | verdict |
|---|---|---|---|---|
| BurnPanthera V4 | 1.44 | 1.01 | 0.13 | DEBOUT |
| Meyo (référence) | 1.45 | 0.94 | 0.15 | DEBOUT |

L'export n'est donc pas en cause.

### 6. Cause de la posture cassée — identifiée
Les anciens `ANIM_BP_*.fbx` (13/08) ont été exportés quand le script
**appliquait la rotation du glTF**, alors que le mesh est exporté **sans**
l'appliquer. Écart de repère → personnage sous le sol et replié
(`Hips Z=-350,9`, `LeftFoot Z=-91,7` : pieds 259 uu AU-DESSUS du bassin).
Correctif : `Pipeline/burnpanthera/exporter_clips.py` ré-exporte ses clips
avec la recette identique au mesh (échelle seule, os déconnectés, queues
raccourcies). Vérifié : pose de repos identique au mesh (1.44 / 1.01 / 0.13).

---

### 7. LE VRAI BLOCAGE — unités des translations dans ses clips (mesuré)

`Scripts/awg_bp_diag_clip.py` lit ce que le clip pilote réellement :

```
Hips      translation = (148.676, -300.167, -786.982)
Spine     translation = (0.000,  -0.101,  -0.000)
Head      translation = (0.000,  -0.068,  -0.000)
LeftFoot  translation = (0.000,  -0.396,  -0.000)
```

Correspondance avec l'observé en jeu : `-786.98 × 100 ≈ -78 700`, et la
mesure donnait `Hips Z = -74 373`. **Le bind porte donc l'échelle 100 sur la
racine** (conversion m→cm de l'importateur FBX), exactement comme la chaîne
Meyo le documente (`Pipeline/meyo/construire_anims_v4.py`).

Conversion tentée (`Scripts/awg_bp_convertir_clips.py`, méthode Meyo,
25 os, 5 clips) : **membres ×100, bassin ÷100 + échelle 100 sur sa piste**.

Résultat mesuré : `Hips Z=1.9` (**bassin corrigé**), mais
`Head Z=4520.8` / `LeftFoot Z=-8656.1` → **les membres ont été multipliés à
tort** : leurs valeurs n'étaient donc pas en mètres.

**Prochaine étape déjà outillée** : `Scripts/awg_bp_ratio.py` compare os par
os ses translations à celles des clips de Meyo **qui fonctionnent en jeu** et
imprime le `ratioZ` — le facteur exact à appliquer par bone, sans supposition.
Lancer :
`UnrealEditor-Cmd.exe <uproject> "-ExecutePythonScript=<...>/awg_bp_ratio.py" -nullrhi -nosound -unattended`

**Piste alternative, sans doute plus robuste** : ne pas convertir les
translations des membres du tout — les longueurs d'os sont constantes.
Reconstruire les clips en gardant **uniquement les rotations** et en
imposant, pour chaque membre, la translation de la pose de référence du
squelette. Seul le bassin garde sa translation (÷100). C'est l'équivalent
manuel du mode « Skeleton » de translation-retargeting, non exposé au Python.

---

## ÉTAT AU MOMENT DE LA PASSATION

- Mesh réparé, texturé (basecolor/normal/roughness 2048), squelette propre : **OK**
- Clips natifs ré-exportés à la recette du mesh : **OK, importés**
- Bassin : **corrigé** (÷100)
- Membres : **facteur encore faux** — voir §7, l'outil de mesure est prêt

---

## OUTILLAGE (gains de temps réels)

**Piloter l'éditeur ouvert** — `Config/DefaultRemoteControl.ini` active
l'exécution Python à distance. Avec l'éditeur laissé **ouvert**, un script
s'exécute en secondes :

```
PUT http://localhost:30010/remote/object/call
{"objectPath":"/Script/Engine.Default__KismetSystemLibrary",
 "functionName":"ExecuteConsoleCommand",
 "parameters":{"Command":"py \"C:/chemin/script.py\"",
               "WorldContextObject":"/Game/Maps/Arena_Beach.Arena_Beach"}}
```

**Piège** : `duplicate_and_retarget` **fige l'éditeur interactif** (boîte de
dialogue interne). Cette étape doit passer en headless :
`-nullrhi -nosound -unattended` (le `-nullrhi` évite aussi le crash GPU).

**Mesurer sans capture** — `GetSocketLocation` sur
`AWGFighterCharacter_0.CharacterMesh0` (Hips / Head / LeftFoot) donne l'état
du squelette en chiffres, bien plus fiable qu'une capture d'écran.

**Commandes de jeu** : `awg.Statues 1` fige les combattants, `-Endurance`
rend le combat infini, `awg.GrilleFX <n>` isole un système Niagara.

**Scripts** : `awg_burnpanthera_v5.py` (chaîne complète), `awg_bp_clips_natifs.py`,
`awg_bp_purge.py`, `Pipeline/burnpanthera/{reparer_maillage,exporter_clips,verifier_fbx}.py`.

---

## NON COMMENCÉ — ses pouvoirs magma

L'élément `Lava` est câblé côté C++ sur les copies `NS_AWG_FL_*` (impacts,
tornade, projectile, garde, prison). **Mesure faite** : les 25 systèmes
FIRE AND LAVA sortent à **~14 % de pixels noirs** à l'exposition EV 12 du
jeu — ils demanderont la même passe anti-noir que les packs eau et vent
(neutralisation des sprites/meshes de réfraction hérités d'UE 4.x) avant
d'être déclarés propres.

**Règle de Chris** : BurnPanthera = FEU + LAVE + MAGMA uniquement, depuis
`FIRE AND LAVA : ELEMENTAL VFX PACK` et `Lava Materials 10`. Jamais MAGIC
WATER pour elle. Aucun placeholder géométrique en remplacement d'un VFX.
