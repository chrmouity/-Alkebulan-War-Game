# Passation à astra — BurnPanthera : VFX, mouvements, performance

Rédigé le 7 septembre 2026. Dernier commit : **79f6566**.
Ce qui est écrit ici est mesuré ou observé. Ce qui ne l'est pas est signalé
comme hypothèse.

---

## 1. LA PRIORITÉ ABSOLUE — ce que Chris attend et n'a pas encore

> « quand je regarde BurnPanthera combattre, je dois immédiatement ressentir
> la violence, la chaleur, la masse et la fluidité des techniques
> feu/lave/magma des références de Rôshi »

**Son verdict en jeu, manette en main, le 7 septembre :**

> « Je vois du feu sur G/K/I et elle. Mais graphiquement le feu est comme du
> chakra rouge à peine visible et la lave est noire, ce qui tombe du ciel est
> tout noir. Je ne vois pas de lave liquide orange. Pas vraiment de carré
> noir. »

Ce retour vaut mieux que toutes mes captures : **les effets rendent bel et
bien**. Le problème n'est plus « rien ne s'affiche » mais « ce qui s'affiche
est rouge terne et noir ».

### LE GESTE QUI RESTE, ET C'EST LE PLUS IMPORTANT

**Cause identifiée, correctif écrit, branchement non fait.**

Ma passe anti-noir a appliqué un matériau **ADDITIF** à *tous* les renderers,
y compris aux **MAILLAGES**. Un maillage additif portant une texture sombre
ne s'ajoute presque pas au fond : **il devient noir**. Les blocs de lave qui
tombent du ciel sont des *mesh particles* — c'est exactement ce que Chris
décrit. L'additif ne convient qu'aux sprites et aux rubans, où la matière est
lumineuse par nature.

Le matériau de remplacement existe déjà :
`/Game/Fighters/BurnPanthera/VFX/Auto/M_BPA_Mesh_Lave` — **OPAQUE et UNLIT**,
émissif avec un **plancher de braise** (`Braise` = 0,18) pour que la croûte
la plus sombre garde une incandescence au lieu de tomber au noir. Opaque
parce qu'un maillage doit avoir de la matière ; unlit parce que l'éclairage
du jeu (EV 12 verrouillé) noircit les matériaux du pack ; et un émissif
positif ne peut pas produire de noir.

**Ce qui bloque :** les `NiagaraMeshRendererProperties` n'exposent **pas** de
propriété `material` comme les sprites et les rubans. Ils passent par une
liste (`Meshes` avec surcharges, ou `mesh_renderer_material_overrides`).
Mon script échoue avec `Failed to find property`.

**Prochaine action exacte :** dans
`Pipeline/burnpanthera/corriger_mesh_et_teinte.py`, remplacer
`o.set_editor_property('material', mesh_mat)` par l'écriture de la liste de
surcharges du renderer de maillage. Inspecter d'abord `dir(o)` sur un
`NiagaraMeshRendererProperties` pour trouver le nom exact de la propriété
dans cette version. Puis relancer le script et faire revalider par Chris
en jeu — **pas en capture**, voir la leçon n° 3 plus bas.

---

## 2. CE QUI EST FAIT ET VÉRIFIÉ

### Le pack Niagara existe et se charge

L'API Python d'UE 5.7 **ne peut pas** créer d'émetteur : `EmitterHandles`
est inaccessible, il n'existe aucun sous-système d'édition Niagara, les
utilitaires de presse-papier ne servent qu'aux valeurs de modules. Sondé,
pas supposé. La base que Chris avait créée à la main est d'ailleurs restée
**vide sur le disque** (48 Ko, aucun `NiagaraEmitter` dans le binaire).

Or **la règle verrouillée du projet impose que tout ce qui s'affiche vienne
des packs autorisés** : composer depuis FIRE AND LAVA n'est donc pas un
pis-aller, c'est la méthode correcte. Créer des émetteurs de zéro l'aurait
violée.

| Système | Source | Renderers ré-habillés |
|---|---|---|
| `/Game/FX/NS_BurnPanthera_Magma_Base` | Fire_Slash_Large | 4 |
| `/Game/VFX/BurnPanthera/Fire/NS_BPX_Fire_Burst` | Fire_Slash_Large | 4 |
| `/Game/VFX/BurnPanthera/Lava/NS_BPX_Lava_Jet` | Fire_Slash_Large | 4 |
| `/Game/VFX/BurnPanthera/Magma/NS_BPX_Magma_Impact` | LargeHit_Ground | 12 |

La base de Chris est passée de 48 Ko vides à **2,88 Mo avec de vrais
émetteurs**. Les quatre systèmes se chargent et se compilent en jeu (vérifié
dans le journal). `AWGNiagara::PackBurn` les sert avec repli sur le pack
d'origine si un asset manque.

**`Fire_SwordTrail` est écarté comme source** : mesuré, ce système ne rend
rien une fois posé (1 particule). Ne repartez pas de lui.

### La palette vient de la référence, pas d'un goût

Prélevée sur 90 images de `ROSHI FIRE AND MAGMA LAVE VFX.mp4`, 119 810
pixels chauds :

| | R | G | B |
|---|---|---|---|
| Cœur | 0,99 | 0,97 | 0,63 |
| Flamme | 0,91 | 0,70 | 0,27 |
| Bord | 0,86 | 0,49 | 0,16 |

L'ancienne teinte (1,00 / 0,32 / 0,05) était **beaucoup trop rouge** — c'est
le « chakra rouge » que Chris décrit. Les **19 matériaux** portent désormais
la teinte flamme.

Trois matériaux fondateurs sous `/Game/VFX/BurnPanthera/Materials/` :
`M_BPX_Fire` (flipbook, cœur clair, intensité 22), `M_BPX_Lava` (texture qui
s'écoule par panner, intensité 10), `M_BPX_Magma` (même texture contrastée
à 2,4 pour la croûte, intensité 14). Tous additifs et unlit.

### Deux défauts trouvés dans sa fiche

- Sa couleur d'élément était restée rouge → posée à la palette mesurée.
- Ses champs FX référençaient encore des **meshes d'eau** (`VortexEau`,
  `SplashEau`), reliquat d'une copie de la config de Meyo, **interdits pour
  elle** par la règle. Retirés.

### Performance — objectif atteint sur la médiane

**Médiane 46,4 → 53,6 FPS. 5 % bas 33,9 → 39,8.** Environ 8 ms de GPU
supprimées, chaque passe vérifiée comme **disparue du profil** :

| Passe | Avant | Après |
|---|---|---|
| FXAA | 2,45 | 0,70 (qualité 1) |
| RenderVelocities | 1,75 | 0 |
| SSAO + setup | 1,96 | 0 |
| TAA | 0,53 | 0 |
| ScreenSpaceReflections | 0,18 | 0 |
| RenderAnisotropyPass | 1,02 | 0 |
| ShadowDepths | 1,28 | 0,38 |

Plus tôt : **textures virtuelles désactivées, −15 ms** (le système tournait
alors que le projet ne contient aucun Runtime Virtual Texture).

**La résolution interne est INTERDITE** : testée à 75 % puis 60 %, refusée
par Chris. Remise à 100 %, ne plus la proposer.

Le matériel ne peut pas faire mieux facilement : **Intel Iris Xe sans
atomiques 64 bits**, donc SM6 indisponible → ni Lumen, ni Nanite, ni Virtual
Shadow Maps, quoi qu'en dise la configuration. Une mise à jour du pilote
Intel pourrait débloquer SM6 ; à mesurer avant d'y croire.

---

## 3. LES MOUVEMENTS — état réel

**Un agent travaillait dans Blender au moment de cette passation ; son
résultat n'était pas encore rendu. Ne pas supposer qu'il a abouti : vérifier
l'état de `Pipeline/burnpanthera/combos_pieds.py` et relancer un aperçu.**

### Ce qui existe

Neuf clips écrits à la main, câblés dans `DA_Fighter_BurnPanthera` :
`Repos` (idle + garde), quatre coups de pied (`FrappeMagma1-3`,
`EruptionFinale`), deux poings, `Balayage`, `CoupDeGrace`.

Amplitudes mesurées : direct 28 cm devant le bassin (bras tendu 34/35 —
**son bras ne fait que 35 cm**, c'est la limite du modèle) ; uppercut de
105 à 161 cm ; balayage bassin 99,8 → 65,1 cm, portée 71,5 cm, pied entre
5,8 et 25 cm.

### La méthode, qui vaut d'être reprise

Poser des angles au jugé ne marche pas. Le script dispose de :
`pointer` (visée exacte), `tendre` (bras tendu vers une direction), `plier`
(bras plié, l'angle entre deux directions fait le coude), `jambe_ik` (IK
deux os), `tendre_jambe`, `descendre` (abaisse le bassin). **On dit où va le
membre, la rotation est calculée.** Le script imprime ses mesures à chaque
image d'impact : s'en servir.

### Ce que Chris demande et qui n'est pas fait

Reconstruire son langage corporel en **félin** d'après les vidéos de Yugito
Nii, que j'ai analysées image par image : jamais droite, centre de gravité
bas, postures parfois presque à quatre pattes, **bonds horizontaux corps
allongé**, et la rotation d'une frappe qui alimente la suivante au lieu de
revenir à la garde.

Sa validation : **couper les VFX et juger la silhouette seule**. Si elle
ressemble à une panthère humanoïde, c'est réussi.

Point non évident tiré des références : la silhouette de Yugito doit
beaucoup à son **manteau qui traîne**. Chez BurnPanthera, c'est sa jupe — et
le **Chaos Cloth n'est toujours pas posé**. La recette scriptée complète est
en mémoire projet (`alkebulan-chaos-cloth-dataflow`), validée sur la robe de
Meyo.

---

## 4. LES LEÇONS QUI COÛTENT CHER SI ON LES REPAYE

1. **La première mesure après un changement de configuration est fausse**
   (recompilation des shaders) : 34,0 puis 40,9 FPS sur la même
   configuration. Toujours la deuxième. Et la machine chauffe : entre deux
   passes identiques toutes les passes GPU montent de 10 à 20 %.

2. **Ne jamais mesurer dans l'éditeur.** En PIE l'interface ajoute ~5 ms de
   GPU et gonfle les compteurs de 107 à 2 312 draw calls, de 38 847 à
   1 940 927 triangles. Banc de référence :
   `Pipeline/perf/banc_autonome.sh`. Piège : le drapeau `-csv` passé en
   ligne de commande fait planter le RHI ; lancer la capture après le
   chargement via `-ExecCmds="CsvProfile Frames=1200"`.

3. **Ne jamais juger un VFX sur un clip joué isolément** : ce chemin ne
   déclenche pas `StartAttack`, donc aucun des effets réellement vus en jeu.
   J'ai perdu huit passes là-dessus. Et même la capture du vrai combat m'a
   trompé : **c'est le retour de Chris manette en main qui a débloqué le
   diagnostic.** Le faire regarder est plus rapide que toute instrumentation.

4. **Un matériau neuf est invisible** sans `bUsedWithNiagaraSprites` /
   `Ribbons`. Unreal pose ces drapeaux à la volée en jeu mais ne les
   enregistre pas : la panne revient à chaque lancement.

5. **Un effet attaché à un os hérite de l'échelle de l'os** : facteur
   **104,69** mesuré sur son squelette.

6. **`fx.Niagara.DumpComponents` est l'outil de vérité** : il donne
   `NumParticles` par émetteur. `was_recently_rendered()` renvoie vrai même
   quand il n'y a rien à voir.

7. `ObjectIterator` ne voit que les objets **chargés** : précharger les
   systèmes avant d'itérer, sinon on trouve zéro renderer. Il est aussi
   **non déterministe** (5 puis 7 renderers pour le même système) : ne
   jamais affirmer sur un nombre exact.

8. Un asset supprimé reste en mémoire et fait échouer la duplication
   suivante vers le même chemin : `collect_garbage()` entre les deux, ou
   changer de nom.

9. Des processus `UnrealEditor` zombies (0 Mo, sans fenêtre, `taskkill`
   refusé) verrouillent le DLL. Renommer le DLL débloque la compilation.
   Et **Live Coding empêche toute compilation tant que l'éditeur de Chris
   est ouvert** : le lui demander.

10. Bash mange `\t` et `\r` dans les chemins Windows, et convertit
    `/Game/...` en `C:/Program Files/Git/Game/...` : slashes partout et
    `MSYS_NO_PATHCONV=1` pour lancer le jeu.

---

## 5. LA TRAÎNÉE DE MEMBRE — onze pistes fermées

`UAWGLimbTrailNotify` pose l'effet **libre dans le monde** et lui donne la
position de l'os à chaque image, parce que les traînées du pack crachent à
la **distance parcourue** et qu'attachée à un os une traînée ne parcourt
rien :

```
attachée au socket : Trail  1   Splashes  0   Debris  0   Fire  0
suivant l'os libre : Trail 18   Splashes 19   Debris 27   Fire 36
```

Elle vit donc, mais **elle ne se voit pas**. Éliminés par test : le matériau
(émissif constant très lumineux), les drapeaux d'usage, l'échelle (2,2 puis
9,0), l'orientation prise sur l'os, l'occlusion par le corps (écart de
30 cm), la source du pack, une source centrée sur son origine, le niveau de
qualité Niagara, l'intensité (Chaleur 60), l'élément de la fiche, le masque
de diagnostic.

**L'interrupteur `awg.TraineeMembre` reste à 0** : la lame posée devant elle
— celle que Chris voit — reste en place. Ne pas l'armer avant que la
traînée se lise, sinon on retire ce qui se voit sans rien donner.

---

## 6. À NE PAS CASSER

Meyo, Panthère Nébuleuse, l'arène, la caméra, les dégâts, les réactions, la
**touche C** (i-frames dans `Tick`, vérifiée 4/4 après mes changements),
**EV 12**, et les gains de performance ci-dessus. Pouvoirs de BurnPanthera :
**uniquement** FIRE AND LAVA et Lava Materials 10, jamais MAGIC WATER,
aucun placeholder géométrique. Ne pas réactiver les textures virtuelles ni
le stack SM6. **Ne pas toucher à la résolution interne.**

Meyo et Panthère **n'ont pas reçu** la passe anti-noir : leurs copies sont
vierges et validées manette en main. C'est une décision pour Chris, pas une
initiative à prendre.
