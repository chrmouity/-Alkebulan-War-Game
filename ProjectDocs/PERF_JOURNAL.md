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
