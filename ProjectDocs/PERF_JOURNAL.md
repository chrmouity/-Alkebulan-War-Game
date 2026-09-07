# Journal d'optimisation — objectif 50 FPS (≤ 20 ms) sur Intel Iris Xe

Banc : `Pipeline/perf/bench.py`. Toujours la **même scène** — chaîne fatale de
BurnPanthera contre Meyo dans Arena_Beach, adversaire figé, 4 s de chauffe
puis 12 s de mesure. Profil CSV par image + `ProfileGPU` au milieu + une
capture pour juger la différence visuelle.

Lancement :

```bash
AWG_BENCH_NOM=<etiquette> UnrealEditor.exe <uproject> \
  -ExecutePythonScript=Pipeline/perf/bench.py -csv -nosplash -unattended -nop4
```

## Diagnostic initial — où passe le temps

| Fil | Moyen | Médian | Pire 5 % |
|---|---|---|---|
| FrameTime | 58,6 ms | 45,8 | 80,9 |
| **GPUTime** | **65,2 ms** | 45,2 | 79,7 |
| GameThreadTime | 53,4 ms | 41,1 | 77,0 |
| RenderThread / RHI | ~0 | | |

**GPU-bound d'abord, fil de jeu juste derrière.** Draw calls : **2 323 par
image**. Triangles dessinés : **1,94 million par image**.

### Ventilation GPU (ProfileGPU, image à 43,3 ms)

| Passe | ms | % | draws | triangles |
|---|---|---|---|---|
| Scene | 22,9 | 52,9 % | 90 | 1 920 313 |
| RenderDeferredLighting | 4,86 | 11,2 % | 27 | 2 608 |
| **Slate (interface de l'éditeur)** | **4,81** | **11,1 %** | 187 | — |
| BasePass | 4,00 | 9,2 % | 6 | 695 168 |
| GPUSkinCache | 3,76 | 8,7 % | — | — |
| ⤷ dont Meyo_PersoV7 LOD 0 | 2,43 | 5,6 % | — | — |
| ⤷ dont SK_BurnPantheraV4 | 1,15 | 2,7 % | — | — |
| Lights / DirectLighting | 2,88 | 6,6 % | 20 | 2 607 |
| PostProcessing | 2,46 | 5,7 % | 29 | — |
| ComputeLightGrid | 2,33 | 5,4 % | — | — |
| **ShadowDepths** | **1,29** | 3,0 % | 7 | 7 008 |
| **Translucency (VFX)** | **0,04** | 0,1 % | — | — |

**Deux hypothèses tuées par la mesure** : les ombres ne coûtent presque rien
(1,29 ms), et la translucence des VFX non plus (0,04 ms). Inutile de les
attaquer en premier, contrairement à l'intuition.

### Ventilation CPU (profil CSV, coûts exclusifs moyens)

| Poste | ms |
|---|---|
| **GameThread/UI** (interface de l'éditeur) | **28,1** |
| RenderThread/EventWait | 16,6 |
| RenderThread/RenderThreadOther | 15,8 |
| **RenderThread/VirtualTextureSystem_Update** | **14,1** |
| GameThread/TickActors | 12,4 |
| GameThread/WorldPreActorTick | 6,2 |
| GameThread/UpdateStreamingState | 4,9 |

### Correction du budget

Le mode autonome (`-game`) plante à l'initialisation du RHI sur cette
machine (`Assertion failed: GRHIGlobals.IsRHIInitialized`) : impossible de
mesurer hors éditeur pour l'instant. On soustrait donc explicitement le coût
de l'éditeur, qui n'existera pas en jeu :

- GPU : 43,3 ms mesurés − 4,8 ms de Slate = **~38,5 ms de GPU pour le jeu**
- Cible : **20 ms** → **il faut récupérer ~18,5 ms de GPU**

## Tableau des essais

| # | Modification | FPS moyen | 5 % bas | ms moyen | GPU ms | Différence visuelle | Retenu |
|---|---|---|---|---|---|---|---|
| 00 | Référence | 20,3 | 12,3 | 49,2 | 65,2 | — | — |
| 01 | **Textures virtuelles désactivées** (`r.VirtualTextures=False`) | **29,6** | **23,0** | **33,8** | **32,8** | aucune | **oui** |

### Essai 01 — les textures virtuelles

`RenderThread/VirtualTextureSystem_Update` coûtait **14,1 ms** alors que le
projet ne contient **aucun Runtime Virtual Texture** et qu'aucun volume RVT
n'existe dans la carte : le système tournait à vide.

| | Avant | Après | Gain |
|---|---|---|---|
| FPS moyen | 20,3 | **29,6** | +46 % |
| 5 % bas | 12,3 | **23,0** | +87 % |
| ms moyen | 49,2 | **33,8** | −15,4 ms |
| pire 5 % | 81,6 | **43,5** | −38,1 ms |
| GPU moyen | 65,2 | **32,8** | −32,4 ms |

Capture comparée : aucune différence visible (sable, mer, personnages
identiques). **Retenu.** Le gain sur les pires images (−38 ms) est le plus
précieux : c'est lui qui donne la stabilité que Chris demande.

**Protocole confirmé** : après tout changement de configuration, la première
passe est polluée par la recompilation des shaders (17,6 FPS mesurés, puis
29,6 à chaud sur la même configuration). **Toujours mesurer la deuxième.**


## Mesure de référence corrigée — le jeu autonome

Le mode `-game` plantait à cause du drapeau `-csv` passé en ligne de commande
(`Assertion failed: GRHIGlobals.IsRHIInitialized`). En lançant la capture
**après** le chargement (`-ExecCmds="CsvProfile Frames=1200"`) il tourne
parfaitement. Banc : `Pipeline/perf/banc_autonome.sh`.

L'écart avec l'éditeur est énorme et invalide toutes mes mesures précédentes :

| | En éditeur (PIE) | En jeu autonome |
|---|---|---|
| Draw calls | 2 312 | **107** |
| Triangles / image | 1 940 927 | **38 847** |
| GPU | 32,8 ms | **26,9 ms** |
| Fil de jeu | 26,9 ms | **11,6 ms** |

Les 2 312 draw calls et le 1,94 million de triangles étaient **les fenêtres
de l'éditeur**, pas le jeu.

## Résultats (jeu autonome, régime de combat)

| # | Configuration | FPS moyen | médian | 5 % bas | ms médian | GPU |
|---|---|---|---|---|---|---|
| 10 | Référence autonome | 36,9 | 46,4 | 33,9 | 21,5 | 28,0 |
| 21 | **Passe d'optimisation** | **40,9** | **53,6** | **39,8** | **18,66** | **25,2** |

**La médiane passe 50 FPS (53,6) et les 5 % bas gagnent 6 FPS.** La moyenne
reste à 40,9 : elle est tirée vers le bas par des pics ponctuels.

### Ce qui a été retiré, vérifié passe par passe

| Passe GPU | Avant | Après | Note |
|---|---|---|---|
| FXAA | 2,45 | **0,70** | qualité 1 ; l'anti-aliasing reste actif |
| RenderVelocities | 1,75 | **0** | ne servait qu'aux réflexions écran |
| SSAO + SSAOSetup | 1,96 | **0** | |
| TAA | 0,53 | **0** | tournait alors qu'on est en FXAA |
| ScreenSpaceReflections | 0,18 | **0** | |
| RenderAnisotropyPass | 1,02 | **0** | aucun matériau n'en avait besoin |
| ShadowDepths | 1,28 | **0,38** | 2 cascades, distance 0,6 |

**Total réellement supprimé : ~8 ms de GPU.**

### Deux pièges de méthode, confirmés par la mesure

1. **La première passe après un changement de configuration est fausse**
   (recompilation des shaders). Toujours mesurer la deuxième : 34,0 puis
   40,9 FPS sur la même configuration.
2. **La machine chauffe** : entre deux passes identiques, toutes les passes
   GPU montent de 10 à 20 %. Un gain n'est fiable que s'il se lit dans la
   **disparition d'une passe du profil**, pas seulement au chronomètre.

### Résolution interne — écartée par Chris

Testée à 75 % puis 60 % : **refusée**, la perte visuelle ne lui convient pas.
Le réglage est remis à 100 % et ne doit plus être proposé.

## Mesure après le branchement des maillages de lave (a8fca8d)

Refaite dans **mes conditions exactes** — `Pipeline/perf/banc_autonome.sh`,
deuxième passe à chaud — parce que la mesure d'Astra utilisait `-Endurance`
et n'était donc pas comparable à la référence.

| | Référence (21_optim) | Après a8fca8d |
|---|---|---|
| FPS moyen | 40,9 | 42,8 |
| **FPS médian** | **53,6** | **43,8** |
| **5 % bas** | **39,8** | **30,9** |
| ms médian | 18,66 | 22,85 |
| GPU | 25,17 | **23,43** |
| Fil de rendu | 15,48 | **17,41** |

**Lecture** : le GPU s'est amélioré de 1,7 ms mais la médiane perd 10 FPS et
les pires images 9 FPS. Le goulot s'est déplacé sur le **fil de rendu**
(+1,9 ms). C'est cohérent avec la nature du changement : des **maillages
opaques** coûtent plus cher à préparer et à soumettre que des sprites
additifs — ils écrivent la profondeur et sont soumis un par un.

**Statut : régression probable, pas encore démontrée.** Une seule passe à
chaud de chaque configuration, sur une machine dont j'ai documenté la dérive
thermique (10 à 20 % entre deux passes identiques). Pour conclure il faut un
A/B contemporain : revenir à la sauvegarde
`Saved/BurnPantheraMeshOverride/backup/Content/`, mesurer, réappliquer,
mesurer — dans la même session et après chauffe.

**Ce n'est pas forcément un mal** : si la lave devient enfin visible, 43,8
FPS médians peuvent valoir mieux que 53,6 avec des blocs noirs. C'est un
arbitrage pour Chris, pas une décision technique.
