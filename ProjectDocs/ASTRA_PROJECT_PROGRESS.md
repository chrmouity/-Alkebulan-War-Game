# ASTRA PROJECT PROGRESS

## CHECKPOINT 01 — Reprise du 7 septembre 2026
Base réellement vérifiée : main, commit 7d489b3. Dépôt propre avant cette reprise. L'ancien checkpoint 169216f est dépassé : ne pas rejouer les anciens correctifs.

## Objectif actuel
Auditer puis compléter les effets magma synchronisés des poings, du balayage et de l'uppercut de BurnPanthera, en poursuivant le système existant. Les trois missions intégrales sont conservées dans ce dossier (MISSION_COMBAT, MISSION_ARENA, MISSION_DOCUMENTATION). REPRISE_OPUS_7d489b3 précise le dernier ordre de priorité.

## État livré par Opus — à distinguer des nouveaux tests
- BurnPanthera V4, 150 000 triangles, propre squelette, 24 os sans doigts. Neuf clips maison intégrés. Les déformations sont annoncées corrigées et mesurées dans Pipeline/burnpanthera/PASSATION_ASTRA6.md.
- Fatal combo : Poing1, Poing2, Balayage, CoupDeGrace. Idle et garde : Repos. Coups de pied : combo_chain et power_combo.
- Corrections touche C, réactions, WASD en repère du duel et course arrière livrées. Validation visuelle de Chris encore attendue pour les derniers mouvements.
- FIRE AND LAVA annoncé propre sauf Fire_StaticMesh inutilisé. EV 12 verrouillé.

## Audit de cette reprise
- Git HEAD et passation locale vérifiés. Aucun éditeur Unreal en cours au moment de l'audit.
- Combat C++ : AAWGFighterCharacter, données UAWGFighterDef/FAWGAttack, lecture AnimationSingleNode. StartAttack lance les effets génériques; UpdateAttack valide les coups puis appelle OnHitLanded.
- UAWGFXComponent : branches par élément, chargeur AWGNiagara::FireLava vers /Game/AWG/VFX/NS_AWG_FL_*. Les lames Lava sont encore lancées devant l'acteur au départ de l'attaque. Audit des notifies binaires en cours.

## Fichiers et dépendances importants
- /Game/Fighters/BP/SK_BurnPantheraV4 ; /Game/Fighters/BP/SK_BurnPantheraV4_Skeleton.
- /Game/Fighters/Defs/DA_Fighter_BurnPanthera.
- /Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_*.
- /Game/AWG/Diagnostics/BurnPanthera_Marche_20260907/BPANIM_Marche_UnitesV4 : référence de translations/échelles.
- Pipeline/burnpanthera/combos_pieds.py et integrer_clips_unreal.py : génération et intégration.
- Source/Alkebulan_War_Game/AWGFighterCharacter.cpp, AWGFXComponent.cpp/.h, AWGFighterDef.h.
- /Game/Maps/Arena_Beach.

## KNOWN ISSUES
- OPEN : effets spécifiques des nouveaux poings/balayage/uppercut à compléter après audit.
- UNTESTED cette reprise : rendu et performance du checkpoint courant, validation joueur WASD.
- OPEN : transitions sans fondu, Cloth, anticipation épaules, moveset aérien/saisie/éveil.
- Les missions caméra/arène/trois personnages sont une roadmap autorisée, pas des systèmes déclarés terminés.

## TEST RESULTS
- Git : 7d489b3, état initial propre — PASS.
- Lecture de la passation et des points d'entrée combat/VFX — effectuée.
- Compilation/PIE/rendu/FPS de cette reprise : pas encore effectués; aucune mesure inventée.

## Décisions et limites
Sauvegarder avant mutation. Réutiliser l'architecture; ne pas relancer l'import/suppression des neuf clips. Conserver les translations ET les échelles validées; bassin en delta seulement. Les fichiers plus anciens PASSATION_OPUS5.md sont historiques. BurnPanthera : exclusivement FIRE AND LAVA et Lava Materials 10, aucun placeholder. Ne pas modifier l'éclairage EV 12, la touche C, ni arbitrairement les personnages fonctionnels. Captures exclusivement HighResShot du moteur. NullRHI pour les audits headless (pas pour une validation visuelle).

## Méthode
AUDIT → PLAN → IMPLEMENT → COMPILE → TEST IN PIE → VISUAL REVIEW → FIX → PERFORMANCE CHECK → DOCUMENT → NEXT TASK.

## CHANGELOG
Added : documents de suivi et copies exactes des quatre consignes.
Changed/Fixed : aucun asset ou code gameplay modifié dans ce checkpoint documentaire.

## Prochaines phases
1. Audit des notifies et du contact; magma poings/balayage/uppercut.
2. Cloth, présentation bras/mains, élargissement des gestes, transitions.
3. Ranger les clips après validation de Chris; ne pas les déplacer prématurément.
4. Développer successivement les vertical slices des missions, puis caméra/combos/éveils.
5. Audit arène et artefacts, sable/shoreline/interactions, stress tests et optimisation sans casser les réglages validés.
Dernière actualisation locale : 2026-09-07 09:55:30 +02:00

## Passation continue prioritaire — instruction de Chris
Le rapport ET le prompt de solutions doivent être maintenus pendant le développement, sans attendre la limite de tokens. Après chaque diagnostic, modification ou test significatif, actualiser ces deux documents avant de poursuivre une étape complexe. Distinguer solution appliquée et testée, solution appliquée non testée, hypothèse et amélioration restante. Documenter les chemins, sauvegardes, commandes reproductibles, résultats réels, risques et prochaine action exacte. Une interruption doit laisser un relais exploitable; aucun transfert automatique à Opus n'est configuré.

## Dernier constat technique — audit uniquement
AWGFXComponent::OnAttackStarted lance actuellement la lame Lava à une position fixe devant le combattant dès le départ du coup; les attaques lourdes lancent également LargeHit_Ground. UpdateTrail traite Lava dans la branche commune hors Water (motes de type vent). UpdateAttack valide le contact et appelle OnHitLanded : conserver cette distinction entre traînée de mouvement et impact confirmé. Aucun correctif de ces points n'a encore été appliqué.

Solution à étudier : relier une traînée du pack autorisé au membre et à la fenêtre réelle du geste, conserver les impacts adverses sous confirmation du contact, éviter les doubles effets avec les notifies existants. Inspecter d'abord les notifies binaires des neuf clips, les fenêtres de FAWGAttack et les classes moteur AnimNotify_PlayNiagaraEffect/AnimNotifyState_TimedNiagaraEffect. Ne pas réimporter les clips pour modifier leurs notifies. Cette proposition reste NON TESTÉE.
## CHECKPOINT 02 — Magma attaché (en cours de validation)
Audit réel audit.json : AUCUN notify dans les neuf clips, contrairement au rapport précédent. DT_Attacks ne contient aucune ligne BurnPanthera : les fenêtres de sa fiche sont effectives. Poing1 pouvait annuler à 22 % avant la frappe à 43 %. SpawnMote et SpawnCard sont déjà désactivés; ne pas confondre code résiduel et effet réellement rendu.
Appliqué : huit TimedNiagaraEffect nommés AWG_Magma_Trail sur mains/pieds, source NS_AWG_FL_Fire_SwordTrail, fenêtres basées sur les images du script Blender. Huit clips sauvegardés; poses tête/bassin/mains/pieds identiques à trois temps avant/après. Fenêtres de contact recalées; liaison de combo à la fin du clip pour respecter les raccords mesurés. C++ évite la lame fixe en présence du notify. Les dégâts ne changent pas. Compilation puis test PIE en cours : pas encore déclarés validés.
Scripts : Pipeline/burnpanthera/auditer_magma.py, integrer_magma.py, tester_magma_pie.py. Preuves/sauvegardes : Saved/BurnPantheraMagmaAudit/ (audit.json, integration.json, backup/). Les backups des assets conservent Content/...; les trois sources C++ sont à la racine de backup/.
Prochaine action : terminer compilation, lancer tester_magma_pie.py dans un éditeur rendu, contrôler les huit attachements/fin des effets, puis les contacts et images HighResShot. Le résidu au sol, la forme finale de la colonne et la qualité visuelle restent à vérifier/améliorer. Ne pas annoncer ces éléments terminés.
### Test PIE rendu — premier résultat exploitable
Compilation Editor Win64 Development : SUCCEEDED (79 s). Avertissements préexistants GetUsedTextures/SetClothAsset. Audit commandlet : 14 anciens packages invalides PACKAGE_FILE_TAG, séparés du succès du script.
PIE rendu D3D11 : terminé sans crash GPU. 201 échantillons avec une traînée et erreur d'attachement de 0 cm. Combo fatal réel : impacts 9 + 10 + 12 + 26, vie adverse 100 → 43, réactions Medium/Medium/Heavy/Launch dans le journal. Le premier test avait échoué sur current_asset non exposé; lecture remplacée. AnimationData ne donne pas le nom courant fiable : le test suivant journalise le geste demandé et GetPosition.
Limite : captures initiales trop précoces pour valider la forme des effets. Nouvelle passe au milieu du geste en cours. Aucune validation finale de qualité ou de performance. Captures sous Saved/BurnPantheraMagmaAudit/magma_*.png, journal Saved/BurnPantheraMagmaPIE.log.
## CHECKPOINT 03 — Cause du panneau noir et variante dédiée
PIE a révélé une échelle Niagara héritée des bones de 100 : 23,03 pour une main au lieu de 0,2303. Correction des notifies par facteur 0,01. La capture après ce seul changement montre encore le panneau noir : cause supplémentaire confirmée côté ruban, pas de conclusion hâtive sur la seule échelle.
Audit des renderers : le ruban utilise M_SwordTrail_Lava du pack, DefaultLit/Translucent, BaseColor=0 et couleurs emissives 10/20, faibles face à EV12. Variante isolée : /Game/Fighters/BurnPanthera/VFX/M_BP_MagmaLimbTrail (graphe de lave conservé, Unlit/Additive, AWG_EmissionGain=256), /Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail (copie du système, seul renderer de ruban repointé). Pack original inchangé. Huit notifies rebranchés. Contrôle visuel final EN COURS; ne pas déclarer le noir définitivement résolu avant lecture des captures.
Méthode d'inspection UE Python : ObjectIterator peut exposer des objets sans classe ou des méthodes homonymes incompatibles; protéger chaque itération par try/except. get_objects_with_outer absent de cette version. Les essais échoués n'ont pas modifié les matériaux.
Chris demande explicitement des commits de toutes les améliorations : créer un commit logique après validation de ce correctif, puis actualiser le hash dans le rapport et le prompt. Ne pas commiter de résultat visuellement cassé comme terminé.

## CHECKPOINT 04 — Carré noir éliminé à la racine (Opus 5, 7 septembre 2026, commit 2395d5a)

### Ce qui est ACQUIS ET VÉRIFIÉ

**Le carré noir n'existe plus.** Huit captures HighResShot en PIE rendu, sur
les huit gestes, aucun artefact noir. Cause confondue par bissection renderer
par renderer sur huit passes PIE — pas contournée.

**Cause réelle :** les sprites `M_Fire` / `MI_Fire` du pack FIRE AND LAVA.
Ils sont masqués, mais leur flipbook `T_Explosion` a un **fond opaque** que
le masque ne coupe plus en 5.7 : on obtient un quadrilatère noir d'un mètre.
Ce n'était NI le ruban (déjà additif depuis la variante du checkpoint 03),
NI l'exposition, NI les débris. Même famille de panne que `MW_Hit`, écarté
des impacts en août.

Le carré était invisible tant que l'échelle du notify valait 0,23 ; il est
apparu en grand dès l'échelle corrigée. **Le checkpoint 03 ne l'avait donc
pas résolu, il l'avait rendu trop petit pour être vu.**

**Correction, structurelle et non un réglage :** tous ses renderers passent
sur deux matériaux **ADDITIFS et UNLIT** écrits pour elle. En additif le
résultat est fond + source : un pixel noir ajoute zéro, donc le fond opaque
du flipbook devient inoffensif au lieu d'être un carré noir — et les textures
de lave du pack autorisé restent utilisables. Un tel matériau **ne peut pas**
noircir l'image.

| Asset | Rôle |
|---|---|
| `/Game/Fighters/BurnPanthera/VFX/M_BP_MagmaRibbon` | traînée du membre, texture `T_Lava_02_EmBCHeigth` |
| `/Game/Fighters/BurnPanthera/VFX/M_BP_MagmaEmber` | braises et éclats, `T_Explosion` échantillonné en SubUV |
| `/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail` | ses 7 renderers repointés sur ces deux matériaux |

Le pack d'origine est **intact** : le script porte un garde-fou qui refuse
d'écrire hors de `/Game/Fighters/BurnPanthera/VFX/`.

### Deux pièges mesurés, à ne pas repayer

1. **Un matériau neuf n'est autorisé pour AUCUN type de rendu.** Sans
   `bUsedWithNiagaraRibbons` / `bUsedWithNiagaraSprites` il est simplement
   **invisible**. Le journal PIE le dit mot pour mot :
   `Material ... needed to have new flag set bUsedWithNiagaraRibbons !`
   Unreal les pose à la volée en jeu mais **ne les enregistre pas** : la
   panne revient à chaque lancement. Ce défaut a invalidé un test
   « émissif constant » intermédiaire — méfiance avec les tests négatifs.
2. **Un effet attaché à un os hérite de l'échelle de l'os.** Facteur mesuré
   ici : **104,69** (relevé PIE 0,230318 pour un notify à 0,0022). Toute
   échelle de notify doit être divisée par ce facteur.

### C++ (compilé, Editor Win64 Development, Succeeded)

- `StartAttack` n'envoie plus la lame de lave posée devant elle quand
  l'animation porte sa propre traînée (évite le doublon).
- **Garde nulle ajoutée sur `Attack.Anim`** : le test du checkpoint 03
  déréférençait un pointeur potentiellement nul (attaque sans clip).
- Les impacts restent pilotés par `UpdateAttack` / `OnHitLanded` : traînée
  de geste et impact confirmé restent deux choses distinctes.

### TEST RESULTS

| Scénario | Résultat |
|---|---|
| 8 gestes, PIE rendu D3D11, HighResShot | **PASS** — aucun noir |
| Chaîne fatale réelle | **PASS** — vie adverse 100 → 43, 4 impacts |
| Attache aux sockets | **PASS** — erreur 0 cm sur les 4 sockets |
| Échelles de rendu | **PASS** — conformes aux cibles |
| Lisibilité de la traînée | **ÉCHEC** — voir ci-dessous |

### KNOWN ISSUES — ce qui reste OUVERT

- **OPEN / PRIORITÉ 1 — la traînée magma est trop discrète pour se lire en
  combat.** Elle existe (lueur chaude autour du membre et sur le sable,
  visible sur `magma_FrappeMagma1.png`), mais on est très loin de Storm 4.
  Monter `Chaleur` de 14 à 60 n'a presque rien changé : le facteur limitant
  n'est pas l'émissif, ce sont les **émetteurs du pack eux-mêmes**, dont les
  particules sont petites et clairsemées, et dont le ruban est autoré pour
  le balayage d'une grande arme, pas pour un poignet.
  **Hypothèse retenue (NON TESTÉE) :** il faut lui écrire son PROPRE système
  Niagara — un émetteur ruban dédié, large, suivant le socket — au lieu de
  rapiécer une copie du pack. C'est d'ailleurs la demande explicite de Chris
  (« nos propres packs personnalisés par personnage »). Cela demande de
  l'édition Niagara interactive, que Python ne couvre pas bien.
- **OPEN** — aucun effet d'impact magma propre à ces coups (le contact
  utilise encore les impacts génériques Lava).
- **OPEN** — pas de résidu au sol, pas de decal de brûlure.
- **UNTESTED** — performance, FPS : aucune mesure prise sur ce checkpoint.
- **UNTESTED** — validation manette en main par Chris.

### Méthode d'inspection — leçons

- `ObjectIterator` est **non déterministe** : il a rendu 5 puis 7 renderers
  pour le même système. Ne jamais faire d'assertion sur un nombre exact.
- `emitter_handles` n'est pas exposé sur `NiagaraSystem` dans cette version ;
  passer par `ObjectIterator` filtré sur `RendererProperties`.
- `Notifies` est protégé sur `AnimSequence` : utiliser
  `AnimationLibrary.get_animation_notify_events`.
- Un processus `UnrealEditor` zombie (0 Mo, sans fenêtre, `taskkill` refusé)
  verrouille le DLL et bloque l'édition de liens. **Renommer le DLL
  verrouillé** débloque la compilation.
- Bash mange `\t` et `\r` dans les chemins Windows passés à Unreal
  (`\tester_...` devient une tabulation) : **toujours des slashes**.

### Scripts (tous versionnés sous `Pipeline/burnpanthera/`)

| Script | Rôle |
|---|---|
| `creer_materiau_magma.py` | fabrique les deux matériaux additifs et les câble |
| `regler_echelle_magma.py` | échelle des notifies, facteur d'os mesuré |
| `corriger_noir_magma.py` | repointage ciblé des renderers éclairés |
| `tester_magma_pie.py` | PIE rendu : attaches, échelles, visibilité, captures |
| `banc_magma.py` | banc isolé : le système seul, échelle 1, face caméra |
| `auditer_magma.py`, `integrer_magma.py` | audit et pose des notifies (Astra) |

### Prochaine action exacte

Écrire son propre système Niagara de traînée de membre (émetteur ruban
dédié, largeur et durée de vie réglées pour un poignet et une cheville),
en repartant de `M_BP_MagmaRibbon` qui est sain, puis rebrancher les huit
notifies dessus et refaire la passe de captures. Ne pas retoucher les clips,
ne pas réimporter, ne pas modifier le pack.

### Mesure décisive ajoutée après coup — `fx.Niagara.DumpComponents`

Le dump en PIE donne le nombre de particules par émetteur. Verdict pendant
un geste, effet actif et attaché :

```
Emitter 'Trail'      ExecutionState(Active) NumParticles(1)
Emitter 'Splashes02' ExecutionState(Active) NumParticles(0)
Emitter 'Debris'     ExecutionState(Active) NumParticles(0)
Emitter 'Fire001'    ExecutionState(Active) NumParticles(0)
```

**Le problème n'est donc ni le matériau, ni l'émissif, ni l'échelle : les
émetteurs du pack ne crachent presque rien dans ce contexte.** Un ruban avec
une seule particule ne peut pas dessiner de bande. Cela explique pourquoi
monter `Chaleur` de 14 à 60 n'a rien changé, et cela ferme définitivement la
piste « matériau trop sombre ».

Leçon d'outillage : `was_recently_rendered()` renvoyait `True` alors qu'il
n'y avait rien à voir — il est trompeur seul. `fx.Niagara.DumpComponents`
est l'outil de vérité.

Le harnais accepte maintenant la cadence de lecture par variable
d'environnement `AWG_VITESSE` (0,3 par défaut pour photographier le bon
instant ; 1,0 pour mesurer à cadence réelle). À 1,0 la fenêtre passe si vite
que le dump arrive après la fin de l'effet : **le déclencheur de capture
devra être recalé si l'on mesure à pleine vitesse.**

### Non-régression de la touche C — VÉRIFIÉE 4/4

Le C++ de `StartAttack` ayant été modifié, la règle verrouillée a été
revérifiée. Verdict final, IA neutralisée, round démarré :

```
TESTC 1/4 avant-C : 62.0 -> 57.0 : OK
TESTC 2/4 touche C : esquive prise (etat avant l'esquive = 0)
TESTC 3/4 pendant C : 57.0 -> 57.0 : OK (i-frames actives)
TESTC 4/4 apres C : 57.0 -> 52.0 : OK — BUG C CORRIGE
```

Les deux échecs rencontrés en chemin étaient des **artefacts du harnais**,
pas des régressions du jeu, et le script les documente pour ne pas les
repayer :

1. `awg.TestC` envoyé juste après la validation du combattant : l'intro de
   round désactive les actions, donc l'esquive était refusée alors que
   l'état était bien Neutral. Il faut laisser le round démarrer (10 s).
2. L'IA adverse frappait pendant le scénario — sa vie était déjà tombée à
   23,5 — et un coup non prévu tombait dans la fenêtre d'i-frames. Le test
   s'inflige lui-même ses coups : l'adversaire doit être neutralisé.

Le message du test dit désormais l'état du combattant au moment du refus,
ce qui a permis d'écarter immédiatement la piste « encore en hit stun ».
Script : `Pipeline/burnpanthera/verifier_touche_c.py`.


## CHECKPOINT 05 — Passe anti-noir générale + trainée de membre (Opus 5, commit 9bc4393)

### Le tournant : juger sur le VRAI chemin de jeu

Pendant huit passes j'ai jugé les effets sur des **clips joués isolément**
(`play_animation`). Or ce chemin ne déclenche jamais `StartAttack`, donc
**aucun** des effets que Chris voit réellement. La capture qui a tout
débloqué est celle de la **chaîne fatale en combat** (`do_fatal_combo`) :
elle montrait une masse sombre couvrant les deux combattants et des dizaines
de carrés noirs en vol. Le carré noir n'avait donc été éliminé que sur la
trainée de membre ; il était intact partout ailleurs.

**Règle à retenir : ne jamais valider un VFX sur un clip isolé.**

### La passe anti-noir — APPLIQUÉE ET VÉRIFIÉE EN CAPTURE

| Mesure | Valeur |
|---|---|
| Systèmes de feu et de lave inspectés | 25 |
| Renderers **convertis** | **159** |
| Renderers déjà sains | 20 |
| Matériaux fautifs distincts | 13 |

Tout matériau **MASKED / OPAQUE ou DEFAULT_LIT** est un carré noir en
puissance sous EV 12. Chacun est remplacé par une variante **ADDITIVE +
UNLIT construite avec SA PROPRE TEXTURE** (la matière est donc conservée),
écrite sous `/Game/Fighters/BurnPanthera/VFX/Auto/`. En additif le résultat
est fond + source : un pixel noir ajoute zéro. Un tel matériau **ne peut
pas** noircir l'image — ce n'est pas un réglage à surveiller.

Portée limitée aux systèmes `FL_`. **Meyo (`MW_`) et Panthère Nébuleuse
(`W_`) ne sont pas touchés** : leurs copies sont vierges et validées par
Chris. Les matériaux du pack d'origine ne sont jamais modifiés.

Script rejouable : `Pipeline/burnpanthera/passe_anti_noir.py` (changer le
préfixe pour traiter un autre personnage, si Chris le demande).

**Preuve** : `Saved/BurnPantheraMagmaAudit/combat_reel.png`. Avant, une masse
sombre et des carrés noirs ; après, les deux combattants parfaitement
lisibles et seulement la lueur orangée du contact.

### La trainée de membre — MÉCANISME RÉPARÉ, LISIBILITÉ NON ACQUISE

`UAWGLimbTrailNotify` (`Source/Alkebulan_War_Game/AWGLimbTrailNotify.h/.cpp`)
pose l'effet **libre dans le monde** et lui donne la position de l'os à
chaque image, au lieu de l'attacher au socket.

Mesure qui le justifie — les trainées du pack crachent à la **distance
parcourue**, et attachée à un os une trainée ne parcourt rien :

```
attachée au socket : Trail  1   Splashes  0   Debris  0   Fire  0
suivant l'os libre : Trail 18   Splashes 19   Debris 27   Fire 36
```

Effet de bord bienvenu : un effet non attaché n'hérite plus de l'échelle de
l'os (facteur 104,69), donc l'échelle se règle en unités franches.

**Mais elle ne se LIT toujours pas à l'écran**, et ce n'est ni la taille
(essais à 2,2 et à 9,0), ni l'intensité (émissif constant très lumineux),
ni le matériau, ni le nombre de particules. Hypothèse restante **NON
TESTÉE** : les émetteurs de lame émettent **le long d'une lame**, donc à
distance de leur origine — multiplié par l'échelle, cela envoie les
particules hors cadre. Vérifiable en observant le système isolé, bien cadré.

**La lame posée devant elle RESTE en place** : sinon on retire ce qui se
voit sans rien donner en échange. Le remplacement s'arme à la main :

```
awg.TraineeMembre 1    la trainée remplace la lame
awg.TraineeMembre 0    la lame reste (défaut)
```

### Ce que l'API Niagara permet — et ne permet pas

`NiagaraSystem` n'expose que `acquire_editor_element_handle` : **on ne peut
ni ajouter ni régler un émetteur depuis Python**. Une trainée « écrite de
zéro » n'est donc pas scriptable. On ne peut que dupliquer un système
existant, repointer ses matériaux et régler l'échelle et les fenêtres. Toute
autorisation d'émetteur passe par l'éditeur Niagara à la main.

### TEST RESULTS

| Scénario | Résultat |
|---|---|
| Carrés noirs en combat réel | **PASS** — disparus, capture à l'appui |
| Lisibilité des personnages en combat | **PASS** — les deux visibles |
| Trainée : particules émises | **PASS** — 1 → 18/36 |
| Trainée : lisible à l'écran | **ÉCHEC** — hypothèse d'offset non testée |
| Touche C | **PASS 4/4** (checkpoint 04) |
| Dégâts | 1 impact, 9 dégâts, réaction Medium, stun 0,35 — **correct mais non concluant** : l'adversaire est projeté hors de portée et son tick est désactivé dans le harnais, donc le nombre d'impacts varie d'une passe à l'autre (4 puis 1). À revérifier avec un adversaire actif. |
| FPS / performance | **UNTESTED** |

### KNOWN ISSUES

- **OPEN** — trainée de membre invisible (voir hypothèse ci-dessus).
- **OPEN** — le harnais de test ne mesure pas les dégâts de façon stable.
- **OPEN** — Meyo et Panthère Nébuleuse n'ont pas reçu la passe anti-noir.
  C'est une **décision pour Chris** : leurs copies sont vierges et il les a
  validées manette en main ; la passe changerait leur rendu.
- **UNTESTED** — performance après conversion de 159 renderers en additif
  (l'additif coûte en surdessin ; à profiler).

### Prochaine action exacte

Faire valider la passe anti-noir par Chris en jeu. Puis, selon sa réponse :
soit l'étendre à Meyo et Panthère, soit reprendre la lisibilité de la
trainée de membre en observant le système isolé et bien cadré pour confirmer
l'offset des particules.


## CHECKPOINT 06 — Rendu : la configuration ne correspondait pas au matériel (commit e91387d)

### Le fait qui change tout

```
Found D3D12 adapter 0: Intel(R) Iris(R) Xe Graphics ... atomic64 unsupported
Adapter only supports up to Feature Level 'SM5', requested Feature Level 'SM6'
RHI D3D12 with Feature Level SM6 is not supported, falling back to D3D11 / SM5
```

Le projet demandait **tout le stack SM6** — Lumen, Virtual Shadow Maps,
Nanite, ray tracing, path tracing — et retombait silencieusement en
**D3D11 / SM5**. Ces fonctionnalités n'ont donc **jamais été rendues**.
Elles ne coûtaient que des permutations de shaders, de la mémoire et du
temps de build.

**La cause est matérielle, pas un réglage** : SM6 exige les atomiques 64
bits, que ce pilote Iris Xe ne déclare pas.

### L'anti-aliasing était purement absent

`r.AntiAliasingMethod=0` — aucun. C'est ce qui donnait les bords crénelés de
toutes les captures depuis le début. Passé en **FXAA (1)** :

- **TSR** est hors budget à 29 FPS mesurés ;
- **TAA** laisse des traînées fantômes sur des combattants très rapides, ce
  que la mission interdit explicitement (§24, §25).

### Mesure avant / après (chaîne fatale réelle, shaders chauds)

| | Moyen | Médian | 5 % bas |
|---|---|---|---|
| Avant | 29,1 | 31,8 | 20,7 |
| Après | 29,7 | 32,3 | 20,9 |

Performance identique, image anti-aliasée, stack mort retiré. **Le vrai gain
est la lisibilité** : Meyo était une silhouette noire, elle est maintenant
clairement bleue ; BurnPanthera est plus nette.

L'exposition **EV 12 n'est pas touchée** (vérifié : aucune ligne d'exposition
dans le diff).

### Réglages modifiés

| Réglage | Avant | Après | Pourquoi |
|---|---|---|---|
| `r.AntiAliasingMethod` | 0 | 1 (FXAA) | il n'y avait aucun anti-aliasing |
| `r.DynamicGlobalIlluminationMethod` | 1 (Lumen) | 0 | Lumen ne peut pas tourner en SM5 |
| `r.ReflectionMethod` | 1 (Lumen) | 2 (SSR) | idem, et SSR rend Meyo lisible |
| `r.Shadow.Virtual.Enable` | 1 | 0 | les VSM exigent SM6 |
| `r.Nanite.ProjectEnabled` | True | False | Nanite exige SM6 |
| `r.RayTracing` / `r.PathTracing` | True | False | indisponibles ici |
| `r.Lumen.HardwareRayTracing` | True | False | idem |
| `r.GenerateMeshDistanceFields` | True | False | plus aucun consommateur |

### Ce qui reste ouvert, et qui n'est pas de mon ressort

Intel a ajouté le support des **atomiques 64 bits** dans des pilotes Iris Xe
plus récents. **Une mise à jour du pilote graphique de Chris rendrait SM6
disponible**, et donc Lumen, Nanite et les Virtual Shadow Maps réellement
utilisables. À condition de vérifier qu'ils tiennent le budget image sur ce
GPU — ce qui reste à mesurer, et n'a rien d'acquis sur un circuit intégré.

Si le pilote est mis à jour, la marche à suivre est de rétablir les huit
réglages ci-dessus un par un **en mesurant à chaque fois**, jamais tous
ensemble.

### UNTESTED

- 29 FPS reste très en dessous des 60 attendus pour un jeu de combat. Aucune
  passe d'optimisation n'a encore été faite ; la mesure inclut le surcoût de
  l'éditeur, donc le chiffre en jeu autonome est probablement meilleur —
  **à mesurer, pas à supposer**.

## REPRISE APRÈS OPUS — 7 septembre 2026, checkpoint aaadd41
Cette section remplace les anciennes prochaines actions de la session du matin. HEAD aaadd41 vérifié. Lire ProjectDocs/PASSATION_ASTRA_VFX.md avant toute reprise. Deux FBX étaient déjà modifiés à notre arrivée : Pipeline/burnpanthera/officiel/BPKICK_Balayage.fbx et BPKICK_CoupDeGrace.fbx. Un Blender tourne encore (PID observé 119952) : ne pas écraser ses sorties et ne pas les inclure aveuglément dans notre commit.

### Priorité et solution précise en cours d'audit
Brancher /Game/Fighters/BurnPanthera/VFX/Auto/M_BPA_Mesh_Lave sur les mesh particles des copies BurnPanthera. L'en-tête local UE 5.7 NiagaraMeshRendererProperties.h expose TArray<FNiagaraMeshMaterialOverride> OverrideMaterials et le booléen bOverrideMaterials. Chaque entrée porte ExplicitMat et UserParamBinding (ce dernier a priorité). Il faut confirmer le nom Python du booléen, remplir les slots nécessaires et contrôler les éventuels bindings utilisateur. Ne pas utiliser la propriété material des sprites sur les mesh renderers.

Script de lecture seule créé : Pipeline/burnpanthera/auditer_mesh_overrides.py. Résultat attendu : Saved/BurnPantheraMeshOverride/audit.json. Audit en cours, aucun branchement matériau encore appliqué par Astra dans cette reprise. Vérifier le résultat avant de modifier corriger_mesh_et_teinte.py. Ne pas relancer sa suppression/recréation du matériau déjà existant sans nécessité.

### Garde-fous de reprise
Conserver awg.TraineeMembre=0, EV12, résolution interne 100 %, gains de performance mesurés par Opus (médiane 53,6 FPS, 5 % bas 39,8 : pas encore remesurés par Astra). Ne pas revenir à Fire_SwordTrail pour résoudre la visibilité. Évaluer en combat réel avec G/K/I et confirmer visuellement avec Chris. Ne pas déclarer que tout matériau additif noir est forcément la cause : vérifier les surcharges réelles, le shader et son intensité dans le rendu.

### OPUS 5 RESUME PROMPT — état prioritaire actuel
Tu reprends Astra après ton checkpoint aaadd41 sur C:/Dev/Unreal Projects/Alkebulan_War_Game. Lis ASTRA_PROJECT_PROGRESS.md, ASTRA_HANDOFF_TO_OPUS5.md et PASSATION_ASTRA_VFX.md dans ProjectDocs. Ne rejoue pas les essais du matin. Prochaine action : lire Saved/BurnPantheraMeshOverride/audit.json, puis brancher le matériau M_BPA_Mesh_Lave déjà créé via NiagaraMeshRendererProperties.OverrideMaterials et FNiagaraMeshMaterialOverride.ExplicitMat, en vérifiant le booléen d'activation et les bindings prioritaires. Sauvegarder les seuls systèmes concernés avant modification, recharger pour valider la persistance, tester les attaques réelles et la performance. Préserver les deux FBX déjà modifiés par le travail Blender antérieur. Maintenir le rapport à chaque résultat; commiter les correctifs validés avec leurs preuves, sans présenter une hypothèse ou un rendu non testé comme terminé.
## CHECKPOINT — Branchement des volumes solides effectué, test en cours
API confirmée : o.get_editor_property('OverrideMaterials'), o.set_editor_property('bOverrideMaterials', True), entrée.set_editor_property('ExplicitMat', matériau). Utiliser les noms C++ natifs : la classe NiagaraMeshRendererProperties ne dispose pas du wrapper Python dérivé attendu. UserParamBinding inspecté : aucun binding User prioritaire sur les entrées traitées.
Script : Pipeline/burnpanthera/brancher_maillages_lave.py. Matériau existant réutilisé, aucune suppression/recréation. 16 systèmes sauvegardés, zéro erreur du script; volumes solides ciblés (roches, débris, projectiles), ondes de choc/coques translucides exclues. Sauvegardes binaires avant mutation sous Saved/BurnPantheraMeshOverride/backup/Content/.
CORRECTION DU DIAGNOSTIC ANTÉRIEUR : les ExplicitMat inspectés pointaient vers MI_Lava_VFX du pack et non vers les variantes additives annoncées. Un matériau additif sombre ne peut pas, à lui seul, soustraire la lumière du fond. Ne pas reprendre cette explication comme une cause démontrée. Le nouveau branchement opaque/unlit est appliqué mais sa qualité doit être mesurée en combat réel.
Pendant la sauvegarde, Niagara a émis des erreurs de Query Mesh Distance Field GPU (champs de distance désactivés dans la configuration existante). Ne pas réactiver globalement ce coût pour masquer le diagnostic. Vérifier le rendu/cook et distinguer ces problèmes du branchement réussi.
Test autonome lancé en 1280×720 à résolution interne existante, -AutoDuel -Endurance -TestC, CsvProfile Frames=1200. Journal Saved/BurnPantheraMeshOverride/combat.log. Résultats visuels/performance non encore validés. Prochaine action : lire les HIT/TestC, attendre le CSV, contrôler les captures moteur, recharger les assets pour vérifier la persistance, puis commiter le correctif validé. Ne pas inclure les deux FBX déjà modifiés à l'arrivée.

## Dernier checkpoint — lecture prioritaire
Rapport consolidé et prompt à jour : ProjectDocs/REPRISE_ASTRA_MESH_LAVE.md. Vérification persistante : 38 renderers directs, zéro écriture, zéro erreur du script. Branchement technique validé; rendu et performance encore non validés. Seconde mesure 46,0 FPS / bas 5 % 36,5, inférieure à la référence Opus; comparaison A/B à faire. Nouveaux FBX BondAvant et EsquiveFeline issus du Blender concurrent, hors commit Astra. Voir ce rapport pour toutes les limites et les prochaines actions exactes.

Commit technique de cette reprise : **a8fca8d** — VFX: brancher les materiaux des volumes solides de lave. Base précédente : aaadd41. Reprendre après a8fca8d; le rendu et la performance restent à valider selon le rapport consolidé.

## CHECKPOINT PRIORITAIRE — 08/09/2026 — mains, pondération, rig et Control Rig
Lire désormais ProjectDocs/REPRISE_ASTRA_RIG_2026-09-08.md en premier : état détaillé, solutions proposées, acceptation et prompt pour Opus 5. Base inspectée cc48e4d. Audit Blender en lecture seule terminé : V4 74 689 sommets, 149 998 faces, 24 os, zéro sommet sans poids; 38 464 sommets dominés par Head entre Z=1,076 et 1,700 m. Le nombre seul ne démontre pas une mauvaise pondération anatomique. Preuve versionnée dans ProjectDocs/Checks/BurnPanthera_weights_2026-09-08.json. Mains et rig enrichi non encore réalisés. Préserver les travaux terrain/IA/arène préexistants non commités. Les anciennes comparaisons FPS ne démontrent pas une régression : Opus rapporte ±4–5 FPS entre lancements identiques; exiger un A/B contemporain.

## Checkpoint prioritaire 09/09 — Astra
Lire ProjectDocs/REPRISE_ASTRA_2026-09-09.md : 20 FK et 4 IK neutralisés; persistance vérifiée, exécution réelle sur trois poses / 56 os / écart 0. V6 non importé, pilotes de torsion encore requis. Les rendus inspectés montrent des doigts, contrairement à l'ancien verdict de moufle. Rapport et prompt de reprise complets dans ce nouveau fichier.

Jalon IK/FK : neuf influences indépendantes, recalage des contrôles et quatre solveurs conservant les rotations. Tests réels positifs sur quatre membres, dosage 0/0,5/1 et bornage vérifiés; neuf activations après recalage sans écart. Lire la dernière section de REPRISE_ASTRA_2026-09-09.md pour les scripts et limites; aucune intégration au combat encore effectuée.

Recalage sélectif livré : match(rig,bp,selection='Arm_L',modes='IK'). Neuf sélections testées, zéro contrôle hors sélection déplacé; pôle précédent conservé près de l'extension; trois rejets sans modification partielle. Tests FK/IK antérieurs rejoués avec succès. Dernière section de REPRISE_ASTRA_2026-09-09.md pour les preuves et limites.
