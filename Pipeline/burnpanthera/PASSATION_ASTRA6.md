# Passation à astra 6 — BurnPanthera, 7 septembre 2026

Rédigé par Opus 5 (Claude Code) à la demande de Chris, en réponse à la
passation qu'astra 6 m'avait laissée. Même esprit : ce qui est vrai, ce qui
est mesuré, et les pièges qui m'ont coûté du temps.

---

## 1. Où en est le personnage

BurnPanthera est **intégrée, texturée, riggée sur son propre squelette et
animée**. Plus de T-pose, plus de déformation, plus de flottement.

| Élément | Valeur |
|---|---|
| Maillage | `/Game/Fighters/BP/SK_BurnPantheraV4` — 150 000 triangles |
| Squelette | le sien (`SK_BurnPantheraV4_Skeleton`), 24 os, **pas de doigts** |
| Fiche | `/Game/Fighters/Defs/DA_Fighter_BurnPanthera` |
| Élément | `Lava` (`EAWGElement::Lava`) |
| Téléportation | `DodgeSpeedMult = 2.2` (moitié de Panthère Nébuleuse, 4.4) |
| Clips | `/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_*` |

### Les neuf clips écrits pour elle

| Clip | Rôle | Durée | Mesure d'amplitude |
|---|---|---|---|
| `Repos` | idle + garde | 1,97 s | respiration, boucle 60 images |
| `FrappeMagma1` | chasse frontale droite | 0,47 s | pied à 64 cm |
| `FrappeMagma2` | fouetté circulaire gauche | 0,50 s | pied à 56 cm |
| `FrappeMagma3` | coup de pied retourné | 0,57 s | pied à 61 cm |
| `EruptionFinale` | coup descendant | 0,73 s | pied à 141 cm |
| `Poing1` | direct du gauche | 0,47 s | poing 28 cm devant, bras tendu 34/35 |
| `Poing2` | crochet du droit | 0,47 s | coude ouvert, avant-bras croisé |
| `Balayage` | balayage bas | 0,57 s | bassin −32 cm, portée 61 cm, pied 11 cm |
| `CoupDeGrace` | uppercut + genou | 0,63 s | poing de 105 cm à 161 cm |

Câblage dans la fiche :
- `combo_chain` = les 4 coups de pied
- `power_combo` = les mêmes, chargés magma
- `fatal_combo` = **Poing1 / Poing2 / Balayage / CoupDeGrace** (elle tournait
  encore sur les animations retargetées de Meyo avant aujourd'hui)
- `idle_anim` et `block_anim` = `Repos`

---

## 2. La méthode d'écriture des clips (`Pipeline/burnpanthera/combos_pieds.py`)

Blender headless, **rotations en espace monde** autour de la tête de l'os :
robuste quels que soient les rolls du rig. Elle regarde `-Y`, sa gauche est
`+X`, le haut est `+Z`.

### Ce qui a changé aujourd'hui, et pourquoi ça compte

Je posais les coups **en devinant des angles**. Mesure faite dans Unreal :
le direct n'avançait que de 18 cm quand la garde en fait déjà 9, et le
balayage sortait **moins loin** que la garde. Devinier des angles ne marche
pas sur un rig dont on ne connaît pas les axes de repos.

Cinq outils remplacent la devinette. Ils disent **où va le membre**, la
rotation est calculée :

| Fonction | Ce qu'elle fait |
|---|---|
| `pointer(os_haut, os_bout, direction)` | oriente la chaîne pour que `os_haut → os_bout` vise `direction` |
| `tendre(côté, direction, poignet)` | bras **tendu** dans une direction (3 passes épaule/coude) |
| `plier(côté, dir_bras, dir_avant, poignet)` | bras **plié** — l'angle entre les deux directions fait le coude |
| `jambe_ik(côté, cible, genou_vers)` | IK deux os : le pied va exactement sur la cible |
| `tendre_jambe(côté, direction)` | jambe tendue (on vise hors de portée) |
| `descendre(dz)` | abaisse le bassin de `dz` **mètres** (négatif = accroupi) |

Le script **imprime ses mesures** à chaque image d'impact :

```
AWG_KICK MESURE Poing1 i6 : poing G av 28 cm tendu 34/35 h 137 | ...
```

`tendu 34/35` = allonge épaule→poignet sur longueur totale du bras.
**Ne juge jamais un coup sur un rendu** : la caméra 3/4 écrase tout ce qui
part vers l'avant. C'est comme ça que j'ai cru mes poings corrects pendant
deux itérations.

### Trois choses non évidentes sur ce rig

1. **Son bras ne fait que 35 cm** épaule→poignet (33 à droite). Proportions
   Meshy. Un direct « parfait » ne dépassera jamais ~28 cm devant le bassin.
   Ne cherche pas plus, c'est la limite physique du modèle.
2. **Pas de doigts** (24 os). Toute l'expressivité des mains passe par
   l'angle du poignet (`main_x` dans `bras()`, `poignet` dans `tendre`/`plier`).
3. **Deux clés ne suffisent pas quand un membre doit raser le sol.**
   Interpoler des rotations os par os ne conserve pas la hauteur du pied :
   entre l'armement et l'impact la jambe passait par la verticale et le pied
   traversait le plancher (−8,6 cm mesurés). Le balayage est donc décrit
   **image par image** sur un arc paramétrique (`arc(f)` dans `balayage()`).

---

## 3. Le passage Blender → Unreal (`Diagnostics/BurnPanthera_2026-09-07_Kicks/integrer_kicks.py`)

Recette qui marche, à ne pas improviser :

1. `Interchange.FeatureFlags.Import.SyncToBrowser 0` **avant** tout import
   headless, sinon Slate plante.
2. Import FBX brut sur **son** squelette (jamais celui de Meyo).
3. Reconstruction du clip final : **rotations** du clip importé,
   **translations et échelles de la pose de référence**
   (`BPANIM_Marche_UnitesV4`). C'est ce qui immunise contre les problèmes
   d'unités — c'était ta trouvaille, elle tient toujours.
4. **Exception nouvelle : le bassin.** Sans lui elle ne peut pas s'accroupir,
   et un balayage jambes repliées en l'air ne balaie rien. On reprend
   uniquement son **déplacement** (delta par rapport à sa première image),
   jamais sa position absolue.
5. Contrôles bloquants : écart tête-bassin dans 30–60 cm (mesuré : 42,4 à
   43,1 sur les neuf clips), bassin dans 20–200 cm.

### Le piège qui m'a coûté deux passes

**Les noms de pistes du squelette sont en minuscules** (`hips`), pas comme
les noms d'os (`Hips`). Mon test `os_ == 'Hips'` n'a jamais déclenché : le
bassin restait figé et le pied du balayage se retrouvait à 44 cm du sol au
lieu de 11. Toujours :

```python
nom_bassin = next(n for n in noms_os if n.lower() == 'hips')
```

### Unités

- Scène Blender : **mètres**. `descendre(-0.32)` = 32 cm.
- L'import rend ce delta correctement en centimètres côté Unreal — vérifié :
  bassin 99,8 → 67,8 cm.
- Le root `sk_burnpantheraV2` porte une échelle 100 dans Unreal. Les
  **pistes d'échelle** viennent toujours de la référence, jamais du clip
  importé (c'est ça qui écrasait le squelette, pas les translations).

---

## 4. Le combat (C++)

Fichiers : `Source/Alkebulan_War_Game/AWGFighterCharacter.cpp`,
`AWGFXComponent.cpp`, `AWGFighterDef.h`.

### Corrections livrées cette session

- **Touche C — invulnérabilité définitive.** `IFramesRemaining` et
  `ClashCooldown` étaient armés par l'esquive et **jamais décrémentés**. Ils
  le sont dans `Tick` et remis à zéro dans `ResetForRound`. Test
  `awg.TestC` : 4/4. **Règle verrouillée : ne touche pas à ce bloc.**
- **Réactions par catégorie** (`EAWGHitReaction`) : `KnockScale`, `StunScale`,
  `ReactRate`, `PopZ` distincts par type de coup, journal `[HIT]`.
- **Directions WASD.** Le repère était celui de la caméra ; la caméra de duel
  est décalée latéralement et traîne, donc W partait en diagonale. Passage au
  **repère du duel** (convention du genre) : W avance vers l'adversaire, S
  recule, A/D tournent autour de lui. Repli sur la caméra si pas d'adversaire.
- **Locomotion cohérente avec la direction.** `UpdateLocomotionAnim` calcule
  `Dot(vitesse, avant)` : en marche arrière la course est jouée à
  **cadence négative** (la foulée s'inverse), en pas chassé elle est atténuée
  à 0,8.
- **`PlayAnim`** : le retour anticipé (même animation en boucle) applique
  quand même un changement de cadence — sans ça l'inversion n'aurait jamais
  pris effet.

### Ce qu'il ne faut pas casser

Meyo, Panthère Nébuleuse, l'arène, les packs Niagara, les dégâts, les
réactions, la touche C, la caméra, l'éclairage (soleil 8200 lux, skylight
0,95, FillLight 3600 cd, **EV 12 — ne pas y toucher**, c'est le réglage qui
évite les sprites Niagara noirs).

---

## 5. VFX magma — sources autorisées

**Uniquement** `FIRE AND LAVA : ELEMENTAL VFX PACK – Niagara` et
`Lava Materials 10`. **Jamais MAGIC WATER** pour BurnPanthera. Jamais de
carré, sphère, cône ou placeholder géométrique en remplacement.

Chargeur : `AWGNiagara::FireLava(Nom)` → `/Game/AWG/VFX/NS_AWG_FL_%s`.
Branches Lava câblées : impacts (`FL_Hit` + `FL_Impact_Volcanic`), onde de
choc (`FL_AOE_Shockwave`, qui remplace le `SD_Shockwave` gris), départ
d'attaque (`Fire_SwordTrail`, `Fire_Slash_Large`, `LargeHit_Ground`), pas
(`Footstep_Monster`), aura pleine puissance, ouverture de combo
(`Tornado_Lava`).

Audit fait : le pack FIRE AND LAVA est propre. Seul `Fire_StaticMesh`
(inutilisé) ajoute du noir — ne le réintroduis pas.

Diagnostic à disposition : `awg.CoupeFX <masque>` isole une famille d'effets,
`awg.GrilleFX <index>` affiche un seul effet face caméra.

---

## 6. Outils et commandes

```
# Écrire / exporter les clips (mode "apercu" pour des rendus, "export" pour les FBX)
blender -b --python Pipeline/burnpanthera/combos_pieds.py -- <GLB> <dossier_sortie> export

# Importer et câbler dans Unreal (headless obligatoire, l'éditeur gèle sinon)
UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=<script.py> \
    -nullrhi -nosound -unattended -nop4 -abslog=<log>
```

- `verifier_raccords.py` — continuité des liaisons entre coups (0,000° aux
  trois jonctions ; le moteur enchaîne **sans fondu**, un écart se voit).
- `courbe_balayage.py` (scratchpad) — courbe bassin/pied image par image.
- Remote Control HTTP port 30010 pour piloter une session en cours.

### Pièges de l'outillage

- **`-nullrhi` obligatoire** en headless, sinon crash GPU D3D11 sur un
  maillage dense.
- **Ne jamais supprimer un asset encore référencé par la fiche** :
  `AnimSequence: Internal Error - ObjectInstance is null!`. Détacher d'abord
  vers les sources d'origine (`integrer_kicks.py` le fait).
- **Une session PIE figée sur le port 30010** fait croire à des combattants
  immobiles. Vérifie qu'aucune instance ne traîne avant de conclure à un bug.
- **Ne prends jamais de capture d'écran Windows** : ça photographie le bureau
  de Chris. Uniquement `HighResShot` du moteur.

---

## 7. Ce qui reste à faire

1. **Vérification en jeu par Chris** des nouveaux poings, du balayage, et des
   directions WASD. C'est lui qui valide, pas moi.
2. **Chaos Cloth** sur ses éléments de tissu (recette scriptée déjà en
   mémoire projet : `alkebulan-chaos-cloth-dataflow`).
3. **Élargir le moveset** : elle n'a pas encore de coups aériens, ni de
   saisie, ni d'Éveil.
4. **Effets magma synchronisés** sur les nouveaux coups (les notifies sont
   posés sur les coups de pied, pas encore sur les poings).
5. Les clips vivent sous `/Game/AWG/Diagnostics/` — à ranger sous
   `/Game/Fighters/BurnPanthera/Anims/` quand Chris aura validé.

---

## 8. Règle de travail (de Chris, non négociable)

> GLB ORIGINAL → inspection → récupération textures/materials → import propre
> → Skeleton/Rig → Skinning → Reference Pose/Bounds → test animations →
> Retarget → collisions → validation visuelle → Chaos Cloth → **validation par
> moi** — puis seulement gameplay et VFX.

Et : mesurer avant d'affirmer. Chaque nombre de ce document vient d'une
mesure dans Unreal ou dans Blender, pas d'une impression.

---

## 9. Prompt à donner à astra 6 (à copier tel quel)

> **BURNPANTHERA — REPRISE APRÈS OPUS 5. AMÉLIORATIONS À FAIRE.**
>
> Le personnage est intégré, texturé, riggé sur son propre squelette et
> animé : neuf clips écrits à la main (`Repos`, 4 coups de pied, 2 poings,
> balayage, uppercut), câblés dans `DA_Fighter_BurnPanthera`
> (`combo_chain`, `power_combo`, `fatal_combo`, `idle_anim`, `block_anim`).
> Lis d'abord `Pipeline/burnpanthera/PASSATION_ASTRA6.md` : méthode,
> mesures et pièges y sont écrits. **Mesure avant d'affirmer**, ne juge
> jamais un coup sur un rendu 3/4.
>
> **Contraintes non négociables.** Ne casse ni Meyo, ni Panthère Nébuleuse,
> ni l'arène, ni les packs Niagara, ni les dégâts, ni les réactions, ni la
> touche C (bloc i-frames dans `Tick`), ni la caméra, ni l'éclairage
> (EV 12 — ne pas y toucher). Pouvoirs de BurnPanthera : **uniquement**
> `FIRE AND LAVA : ELEMENTAL VFX PACK` et `Lava Materials 10`, jamais
> MAGIC WATER, jamais de placeholder géométrique. Aucune animation sur un
> squelette incompatible. Rien de destructif sans me l'annoncer avant.
>
> **À améliorer, par ordre de priorité :**
>
> 1. **Effets magma sur les nouveaux coups.** Les notifies sont posés sur
>    les coups de pied seulement. Poings, balayage et uppercut n'ont ni
>    traînée, ni impact, ni décalque au sol. Le balayage devrait laisser
>    une traînée de lave rasante, l'uppercut une colonne montante.
> 2. **Chaos Cloth** sur ses éléments de tissu (recette scriptée déjà en
>    mémoire projet).
> 3. **Bras et mains.** Son rig n'a pas de doigts et son bras ne fait que
>    35 cm : l'expressivité passe par le poignet et par le timing. Les
>    poings sont corrects géométriquement mais gagneraient une vraie
>    anticipation d'épaule et un contre-mouvement du buste.
> 4. **Élargir le moveset** : coups aériens, saisie, contre, et l'Éveil.
>    Elle n'a rien de tout ça.
> 5. **Transitions de locomotion.** Le moteur enchaîne les clips **sans
>    fondu** (lecture en nœud simple) : soit tu poses des liaisons exactes
>    comme pour les coups (`verifier_raccords.py` mesure l'écart), soit tu
>    introduis un vrai graphe d'animation — c'est le choix structurant qui
>    reste à faire.
> 6. **Ranger les assets.** Les clips vivent encore sous
>    `/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/` ; ils doivent
>    aller sous `/Game/Fighters/BurnPanthera/Anims/` une fois que j'ai
>    validé visuellement.
> 7. **Vérifier avec moi en jeu** les directions WASD (repère du duel :
>    W avance vers l'adversaire) et la course arrière jouée à cadence
>    inversée. C'est moi qui valide.
