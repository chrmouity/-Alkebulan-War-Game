# Duplications d'assets de packs

Règle : **aucun fichier d'un dossier de pack n'est jamais modifié.** Quand un
asset de pack doit être corrigé pour notre pipeline, on en fait une copie dans
`/Content/AWG/Duplicated/` et on corrige la copie.

Ce fichier existe pour qu'une mise à jour d'un pack, un jour, soit rejouable :
on saura exactement quoi recopier et quoi re-corriger.

Convention de nommage : `<Type>_AWG_<NomOriginal>_fromPack`.

---

## 1. Matériau de slash de vent

| | |
|---|---|
| **Original** | `/Game/VFX_Wind_Pack/Materials/M_Wind_Slash` |
| **Copie** | `/Game/AWG/Duplicated/M_AWG_Wind_Slash_fromPack` |
| **Raison** | Rendu en plaques noires opaques dans notre scène. Le matériau est `BLEND_TRANSLUCENT` + `MSM_UNLIT` : sa couleur finale vaut `fond × (1 − opacité) + émissif × opacité`. Son émissif est calibré pour l'exposition par défaut d'Unreal, alors que notre monde est verrouillé à EV100 15.8 (gris moyen ≈ 12 300 nits). L'émissif devient négligeable, l'opacité non : le matériau peint du noir. |
| **Propriété modifiée** | `TranslucencyLightingMode` : `Volumetric NonDirectional` (valeur d'origine du pack) → `Surface PerPixelLighting` (nom API de « Surface ForwardShading »). |
| **Rien d'autre n'est touché** | graphe, textures, paramètres : identiques à l'original. |

| | |
|---|---|
| **Original** | `/Game/VFX_Wind_Pack/Materials/MI_Wind_Slash_Refraction_Trail` |
| **Copie** | `/Game/AWG/Duplicated/MI_AWG_Wind_Slash_Refraction_fromPack` |
| **Raison** | Instance utilisée par `NS_Wind_Slash` ; il fallait la re-parenter sur notre copie du matériau de base. |
| **Propriété modifiée** | `Parent` → `M_AWG_Wind_Slash_fromPack`. |

---

## Note importante : pourquoi `TranslucencyLightingMode` impose une duplication

Vérifié dans UE 5.7 : la liste des propriétés qu'un Material Instance peut
surcharger (`MaterialInstanceBasePropertyOverrides`) contient `BlendMode`,
`ShadingModel`, `TwoSided`, `OpacityMaskClipValue`, la tessellation et le
déplacement — **mais pas** `TranslucencyLightingMode`. Cette propriété n'existe
que sur le matériau de base. Tester les modes d'éclairage translucide exige
donc obligatoirement une copie du matériau de base.
