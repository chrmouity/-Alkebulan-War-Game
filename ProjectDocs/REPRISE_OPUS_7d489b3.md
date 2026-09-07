Bien noté — j'ajoute au rapport un **prompt prêt à coller** listant les améliorations à faire. Je vérifie d'abord l'export du balayage.

Plus de pied sous le sol (minimum 5,7 cm) et l'appui reste planté à 12,3 cm pendant tout l'arc. Reste un défaut : la jambe se déplie d'un coup en une image (20 → 77 cm). Je fais croître l'extension pendant le fouetté.

L'export Blender tournait encore quand j'ai importé — d'où la courbe inchangée. J'attends sa fin avant de réimporter.

La jambe se relevait à 64 cm pendant l'armement — un genou levé, pas un balayage bas. Je fais que la jambe reste **tendue vers le sol** au départ et ne s'ouvre qu'en fouettant.

Pendant l'export (~9 min), je relis les modifications C++ pour préparer le commit.

Le balayage est correct : bassin 99,8 → 65,1 cm, pied entre 5,8 et 25 cm (jamais sous le sol), portée 71,5 cm, appui planté à 12,3 cm pendant tout l'arc. Je commite.

Tout est vérifié, commité (`7d489b3`) et le fichier est enregistré dans le dépôt : [PASSATION_ASTRA6.md](Pipeline/burnpanthera/PASSATION_ASTRA6.md). Voici le rapport à transmettre.

---

# Passation à astra 6 — BurnPanthera, 7 septembre 2026

## 1. Où en est le personnage

Elle est **intégrée, texturée, riggée sur son propre squelette et animée**. Plus de T-pose, plus de déformation, plus de flottement.

| Élément | Valeur |
|---|---|
| Maillage | `/Game/Fighters/BP/SK_BurnPantheraV4` — 150 000 triangles |
| Squelette | le sien, 24 os, **pas de doigts** |
| Fiche | `/Game/Fighters/Defs/DA_Fighter_BurnPanthera` |
| Élément | `Lava` |
| Téléportation | `DodgeSpeedMult = 2.2` (moitié de Panthère Nébuleuse) |
| Clips | `/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_*` |

Neuf clips écrits à la main : `Repos` (1,97 s), `FrappeMagma1/2/3`, `EruptionFinale`, `Poing1`, `Poing2`, `Balayage`, `CoupDeGrace`. Câblage : `combo_chain` = les 4 coups de pied, `power_combo` = les mêmes chargés magma, `fatal_combo` = **Poing1 / Poing2 / Balayage / CoupDeGrace** (elle tournait encore sur les animations retargetées de Meyo jusqu'à aujourd'hui), `idle_anim` et `block_anim` = `Repos`.

## 2. Écriture des clips (`Pipeline/burnpanthera/combos_pieds.py`)

Blender headless, rotations en espace monde autour de la tête de l'os. Elle regarde `-Y`, sa gauche est `+X`.

**Ce qui a changé, et pourquoi ça compte.** Je posais les coups en devinant des angles. Mesuré dans Unreal : le direct n'avançait que de 18 cm quand la garde en fait déjà 9, et le balayage sortait *moins loin* que la garde. Six outils remplacent la devinette — on dit **où va le membre**, la rotation est calculée : `pointer`, `tendre` (bras tendu), `plier` (bras plié, l'angle entre deux directions fait le coude), `jambe_ik` (IK deux os), `tendre_jambe`, `descendre` (abaisse le bassin, en mètres).

Le script imprime ses mesures à chaque image d'impact (`tendu 34/35` = allonge épaule→poignet sur longueur de bras). **Ne juge jamais un coup sur un rendu** : la caméra 3/4 écrase tout ce qui part vers l'avant — c'est comme ça que j'ai cru mes poings corrects pendant deux itérations.

Trois choses non évidentes sur ce rig :
1. **Son bras ne fait que 35 cm** épaule→poignet. Un direct parfait ne dépassera jamais ~28 cm devant le bassin : c'est la limite physique du modèle, ne cherche pas plus.
2. **Pas de doigts.** Toute l'expressivité des mains passe par l'angle du poignet.
3. **Deux clés ne suffisent pas quand un membre doit raser le sol.** Interpoler des rotations os par os ne conserve pas la hauteur du pied : la jambe passait par la verticale et le pied traversait le plancher (−8,6 cm mesurés). Le balayage est décrit **image par image** sur un arc paramétrique.

## 3. Blender → Unreal (`Pipeline/burnpanthera/integrer_clips_unreal.py`)

1. `Interchange.FeatureFlags.Import.SyncToBrowser 0` **avant** tout import headless, sinon Slate plante.
2. Import FBX brut sur **son** squelette, jamais celui de Meyo.
3. Reconstruction : **rotations** du clip importé, **translations et échelles de la pose de référence** (`BPANIM_Marche_UnitesV4`). C'était ta trouvaille, elle tient toujours.
4. **Exception nouvelle : le bassin.** On reprend uniquement son *déplacement* (delta par rapport à sa première image), jamais sa position absolue. Sans ça elle ne peut pas s'accroupir.
5. Contrôles bloquants : écart tête-bassin dans 30–60 cm (mesuré 42,4 à 43,1 sur les neuf clips), bassin dans 20–200 cm.

**Le piège qui m'a coûté deux passes :** les noms de pistes du squelette sont **en minuscules** (`hips`), pas comme les noms d'os (`Hips`). Mon test `os_ == 'Hips'` n'a jamais déclenché, le bassin restait figé. Toujours `next(n for n in noms_os if n.lower() == 'hips')`.

**Unités :** scène Blender en mètres, `descendre(-0.32)` = 32 cm, l'import rend ça correctement (bassin vérifié 99,8 → 65,1 cm). Les **pistes d'échelle** viennent toujours de la référence — c'est ça qui écrasait le squelette, pas les translations.

## 4. Résultats mesurés

| Coup | Mesure |
|---|---|
| Direct du gauche | 28 cm devant le bassin, bras tendu 34/35 |
| Uppercut | le poing passe de 105 cm à 161 cm |
| Balayage | bassin 99,8 → 65,1 cm, portée 71,5 cm, pied entre 5,8 et 25 cm, appui planté à 12,3 cm pendant tout l'arc |
| Coups de pied | pied à 56, 61, 64 et 141 cm |

## 5. Combat (C++)

Livré cette session : correction de la **touche C** (les i-frames étaient armées et jamais décrémentées → décrément dans `Tick`, remise à zéro dans `ResetForRound`, test `awg.TestC` 4/4 — **ne touche pas à ce bloc**) ; réactions par catégorie ; **repère du duel** pour le WASD (W avance vers l'adversaire — le repère caméra donnait des directions flottantes, la caméra de duel étant décalée et en retard) ; **foulée qui suit la direction** (course lue à cadence négative en marche arrière, atténuée à 0,8 en pas chassé) ; `PlayAnim` applique désormais un changement de cadence même quand le clip tourne déjà.

À ne pas casser : Meyo, Panthère Nébuleuse, l'arène, les packs Niagara, les dégâts, les réactions, la touche C, la caméra, l'éclairage (**EV 12, ne pas y toucher** — c'est le réglage qui évite les sprites Niagara noirs).

## 6. VFX magma

**Uniquement** `FIRE AND LAVA : ELEMENTAL VFX PACK` et `Lava Materials 10`. Jamais MAGIC WATER, jamais de placeholder géométrique. Chargeur `AWGNiagara::FireLava(Nom)` → `/Game/AWG/VFX/NS_AWG_FL_%s`. Le pack est propre : seul `Fire_StaticMesh` (inutilisé) ajoute du noir, ne le réintroduis pas. Diagnostic : `awg.CoupeFX <masque>`, `awg.GrilleFX <index>`.

## 7. Pièges d'outillage

`-nullrhi` obligatoire en headless (sinon crash GPU D3D11) · ne jamais supprimer un asset encore référencé par la fiche (`ObjectInstance is null!` — détacher d'abord) · une session PIE figée sur le port 30010 fait croire à des combattants immobiles · **jamais de capture d'écran Windows** (ça photographie le bureau de Chris), uniquement `HighResShot` · l'export FBX prend ~100 s par clip, attends la ligne `AWG_KICK FIN` avant d'importer.

---

## 8. Le prompt à donner à astra 6

> **BURNPANTHERA — REPRISE APRÈS OPUS 5. AMÉLIORATIONS À FAIRE.**
>
> Le personnage est intégré, texturé, riggé sur son propre squelette et animé : neuf clips écrits à la main, câblés dans `DA_Fighter_BurnPanthera`. Lis d'abord `Pipeline/burnpanthera/PASSATION_ASTRA6.md` : méthode, mesures et pièges y sont écrits. **Mesure avant d'affirmer**, ne juge jamais un coup sur un rendu 3/4.
>
> **Contraintes non négociables.** Ne casse ni Meyo, ni Panthère Nébuleuse, ni l'arène, ni les packs Niagara, ni les dégâts, ni les réactions, ni la touche C, ni la caméra, ni l'éclairage (EV 12). Pouvoirs de BurnPanthera : **uniquement** FIRE AND LAVA et Lava Materials 10, jamais MAGIC WATER, jamais de placeholder géométrique. Aucune animation sur un squelette incompatible. Rien de destructif sans me l'annoncer avant.
>
> **À améliorer, par ordre de priorité :**
> 1. **Effets magma sur les nouveaux coups** — les notifies ne sont posés que sur les coups de pied. Poings, balayage et uppercut n'ont ni traînée, ni impact, ni décalque au sol. Le balayage devrait laisser une traînée de lave rasante, l'uppercut une colonne montante.
> 2. **Chaos Cloth** sur ses éléments de tissu (recette scriptée déjà en mémoire projet).
> 3. **Bras et mains** — pas de doigts, bras de 35 cm : l'expressivité passe par le poignet et le timing. Les poings sont géométriquement corrects mais gagneraient une anticipation d'épaule et un contre-mouvement du buste.
> 4. **Élargir le moveset** : coups aériens, saisie, contre, Éveil. Elle n'a rien de tout ça.
> 5. **Transitions de locomotion** — le moteur enchaîne **sans fondu** (lecture en nœud simple) : soit des liaisons exactes comme pour les coups (`verifier_raccords.py` mesure l'écart), soit un vrai graphe d'animation. C'est le choix structurant qui reste.
> 6. **Ranger les assets** — les clips vivent encore sous `/Game/AWG/Diagnostics/`, ils doivent aller sous `/Game/Fighters/BurnPanthera/Anims/` une fois que j'ai validé.
> 7. **Vérifier avec moi en jeu** les directions WASD et la course arrière inversée. C'est moi qui valide.

---

Une réserve honnête : les nouveaux poings, le balayage et les corrections WASD sont vérifiés **par la mesure**, pas encore par toi en jeu. Lance une partie et dis-moi ce que tu vois — surtout le balayage, qui est le mouvement le plus retravaillé.