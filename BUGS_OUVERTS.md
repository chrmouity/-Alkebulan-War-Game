# Bugs ouverts — Alkebulan War Game

Ce fichier liste les problèmes **non résolus** et les contournements assumés.
Rien ici n'est un correctif : ce sont des dettes, à rouvrir.

---

## 1. Plaques noires du pack de vent — MASQUÉ, NON CORRIGÉ

**Date du masquage :** 2026-08-03
**Décision :** Chris — on masque pour récupérer une image jugeable, on rouvrira après la passe visuelle.

### Composants responsables, identifiés nommément

Relevé par la commande console `awg.Inventaire` pendant un duel (232 composants
visibles, dont les systèmes Niagara — l'inventaire a dû être étendu à
`UPrimitiveComponent`, car `UNiagaraComponent` n'est pas un `UMeshComponent` et
échappait donc au relevé initial).

| Système | Instances actives simultanées | Propriétaire | Matériau fautif |
|---|---|---|---|
| `NS_Wind_Slash` | ~12 | `WorldSettings` | `M_Wind_Slash` — `BLEND_TRANSLUCENT` + `MSM_UNLIT` |
| `NS_Dirt_Explosion_Small` | ~4 | `WorldSettings` | `M_SmokeAndFire_Sprites` — `BLEND_ALPHA_COMPOSITE` + `DEFAULT_LIT` |

### Pourquoi ils produisent du noir

`M_Wind_Slash` est unlit translucide : sa couleur finale vaut
`fond × (1 − opacité) + émissif × opacité`. Son émissif est calibré pour
l'exposition par défaut d'Unreal (quelques unités), alors que notre monde est
verrouillé à EV100 15.8, où le gris moyen vaut ~12 300 nits. L'émissif est donc
négligeable, l'opacité ne l'est pas : le matériau peint du noir opaque.

### Pourquoi ça persistait jusqu'à l'écran de sélection

Ces systèmes sont spawnés **à une position du monde**, pas attachés au
combattant. Leur propriétaire est `WorldSettings`. Ils survivent donc à la
destruction des combattants en fin de round. Les tests précédents avec
`awg.SansVent` étaient trompeurs : cette variable empêche seulement les
**nouveaux** systèmes de naître, elle ne détruit pas ceux déjà en vol.

### Contournement en place

Valeurs par défaut dans `AWGFXComponent.cpp` :
`awg.SansVent = 1` et `awg.SansPoussiere = 1`.

Les remettre à `0` en console rejoue les effets et fait réapparaître le bug.

### Pistes pour la réouverture

1. Protocole A/B/C de Chris sur `M_Wind_Slash` : émissif seul, additif, opacité seule.
2. Vérifier si le pack fournit des variantes déjà calibrées.
3. Question de fond notée pour la phase 2 : 93 meshes additifs sur 102, c'est un
   problème de style — Storm 4 a des VFX **opaques** à contours nets, pas des
   voiles lumineux superposés.

---

## 2. Cadrage — un seul combattant souvent visible

Le lock-on qui garde les deux combattants dans le cadre relève de la phase 1.
Non traité.

---

## 3. Ombre de contact des combattants — supprimée

`GetMesh()->SetCastShadow(false)` dans `AWGFighterCharacter.cpp`. L'ombre du
mesh noircissait toute l'arène (matériaux importés translucides → ombre
translucide dégénérée). À refaire proprement avec le cel-shading.
