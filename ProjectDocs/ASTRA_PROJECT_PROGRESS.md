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
