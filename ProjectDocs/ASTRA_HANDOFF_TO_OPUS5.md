# ASTRA HANDOFF TO OPUS5

## PROJECT STATUS / CURRENT OBJECTIVE
Reprise active le 7 septembre 2026, base main 7d489b3 vérifiée. Audit et intégration ciblée des effets magma des nouveaux coups de BurnPanthera. Le développement continue; ce document sert de secours.

## COMPLETED WORK / CURRENTLY WORKING ON
Les travaux antérieurs d'Opus sont détaillés dans Pipeline/burnpanthera/PASSATION_ASTRA6.md. Cette reprise a vérifié HEAD, lu le code combat/VFX et conservé les missions intégrales dans ProjectDocs. Audit des notifies des neuf animations en cours. Aucun nouveau système n'est encore déclaré terminé.

## NEXT ACTION
Lire les notifies réels et les données d'attaque dans Unreal en headless -nullrhi; mesurer les fenêtres et les bones actifs. Comparer avec OnAttackStarted/UpdateAttack/OnHitLanded avant d'ajouter les effets. Ne pas réimporter les animations.

## IMPORTANT ASSETS / IMPORTANT FILE PATHS / TECHNICAL ARCHITECTURE
Lire les chemins et dépendances dans ASTRA_PROJECT_PROGRESS.md. Projet : C:/Dev/Unreal Projects/Alkebulan_War_Game/Alkebulan_War_Game.uproject. Combat AAWGFighterCharacter + UAWGFighterDef; effets UAWGFXComponent; animations SingleNode; effets Lava via AWGNiagara::FireLava.

## CHARACTER STATUS / ARENA STATUS / COMBAT STATUS / CAMERA STATUS
BurnPanthera : neuf gestes livrés par Opus, propres squelette/unités; polish et FX à poursuivre. Meyo/Panthère : conserver le fonctionnement existant. Arène Arena_Beach et caméra existantes : pas modifiées; audit de rendu courant à effectuer. Ne pas confondre demandes ambitieuses des missions avec fonctionnalités déjà livrées.

## KNOWN BUGS / PERFORMANCE
Voir journal KNOWN ISSUES et TEST RESULTS. Iris Xe : crash D3D11 avec anciens meshes 350k; garder V4 150k. Headless -nullrhi obligatoire. Aucun nouveau FPS mesuré.

## DO NOT BREAK
Meyo, Panthère Nébuleuse, arène, caméra, dégâts/réactions, touche C (i-frames), EV 12, packs originaux. Aucun import sur le squelette de Meyo. Ne pas supprimer un asset référencé. Pas de capture Windows, seulement HighResShot. Ne pas ranger les animations avant validation de Chris. Aucune eau/placeholder pour BurnPanthera.

## NEXT PRIORITIES
Magma des nouveaux coups → Cloth → anticipation bras/mains → nouveaux gestes → transitions. Puis missions combat/arène par phases validées, pas tout simultanément. Mettre à jour ces deux fichiers à chaque checkpoint.

## OPUS 5 RESUME PROMPT
Tu prends le relais d'un agent Astra qui travaillait directement sur mon projet Unreal Engine 5.7 Alkebulan War Game. Ne recommence rien depuis zéro. Avant toute modification, lis intégralement C:/Dev/Unreal Projects/Alkebulan_War_Game/ProjectDocs/ASTRA_PROJECT_PROGRESS.md et ASTRA_HANDOFF_TO_OPUS5.md, puis Pipeline/burnpanthera/PASSATION_ASTRA6.md et les assets/systèmes référencés. Vérifie le git actuel : dernier checkpoint vérifié 7d489b3, pas 169216f. Les déformations et neuf clips ont déjà été traités par Opus. Reprends l'audit des effets magma des poings, du balayage et de l'uppercut; ne relance pas les anciens imports. Lis les missions intégrales dans ProjectDocs. Continue l'architecture existante, respecte DO NOT BREAK, sauvegarde avant mutation, compile puis teste dans PIE et contrôle les captures HighResShot et les performances. Documente les preuves et les limites; ne déclare rien terminé sans test. Le rapport est une sauvegarde, Chris autorise la poursuite autonome.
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
---

# MISE À JOUR — 7 septembre 2026, commit 2395d5a (Opus 5)

## PROJECT STATUS
Base vérifiée : `main`, commit **2395d5a** (et non 7d489b3, dépassé).
Dépôt propre. Compilation Editor Win64 Development : Succeeded.

## COMPLETED WORK (vérifié, pas déclaré)
Le **carré noir de BurnPanthera est éliminé à la racine** : cause confondue
par bissection (sprites `M_Fire`/`MI_Fire` du pack, flipbook à fond opaque),
corrigée structurellement par deux matériaux additifs/unlit qui lui
appartiennent. Huit captures HighResShot en PIE rendu, aucun noir. Chaîne
fatale réelle 100 → 43 de vie. Attaches à 0 cm. Détail complet et pièges
mesurés : `ASTRA_PROJECT_PROGRESS.md`, CHECKPOINT 04.

## CURRENTLY WORKING ON — rien en cours, état stable
Aucun Blueprint non compilé, aucun asset orphelin, la map se lance.

## NEXT ACTION (précise)
Écrire à BurnPanthera son **propre système Niagara de traînée de membre** :
un émetteur ruban dédié, large et court, réglé pour un poignet et une
cheville, à partir du matériau sain `M_BP_MagmaRibbon`. Puis rebrancher les
huit notifies `AWG_Magma_Trail` dessus et refaire la passe de captures avec
`Pipeline/burnpanthera/tester_magma_pie.py`.
Raison : la traînée actuelle EXISTE mais reste illisible en combat, et
monter l'émissif de 14 à 60 n'y change presque rien — la limite vient des
émetteurs du pack (particules petites et clairsemées, ruban autoré pour une
grande arme). C'est aussi la demande explicite de Chris : des packs propres
à chaque personnage plutôt que des copies de packs rapiécées.

## IMPORTANT ASSETS (ajouts de ce checkpoint)
- `/Game/Fighters/BurnPanthera/VFX/M_BP_MagmaRibbon` — additif/unlit, sain
- `/Game/Fighters/BurnPanthera/VFX/M_BP_MagmaEmber` — additif/unlit, SubUV
- `/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail` — 7 renderers câblés
- `Pipeline/burnpanthera/` — 6 scripts reproductibles (voir CHECKPOINT 04)
- Preuves : `Saved/BurnPantheraMagmaAudit/` (captures, JSON, sauvegardes)

## DO NOT BREAK — ajouts
- **Ne jamais créer un matériau Niagara sans ses drapeaux d'usage**
  (`bUsedWithNiagaraRibbons` / `Sprites`) : sans eux il est invisible, et
  Unreal les pose en jeu sans les enregistrer.
- **Tout effet attaché à un os hérite de l'échelle de l'os** : facteur
  mesuré **104,69** sur son squelette. Diviser toute échelle de notify.
- Ne pas écrire hors de `/Game/Fighters/BurnPanthera/VFX/` : le pack
  FIRE AND LAVA doit rester intact (garde-fou dans les scripts).
- Plus les règles déjà listées : Meyo, Panthère, arène, caméra, dégâts,
  réactions, touche C, EV 12.

## KNOWN BUGS
- **OPEN, priorité 1** : traînée magma illisible en combat (voir ci-dessus).
- **OPEN** : pas d'effet d'impact propre à ces coups, pas de résidu au sol.
- **UNTESTED** : FPS et performance sur ce checkpoint ; validation de Chris.

## OPUS 5 RESUME PROMPT (remplace le précédent)

> Tu prends le relais sur mon projet Unreal Engine 5.7 Alkebulan War Game.
> Ne recommence rien depuis zéro. Avant toute modification, lis
> `ProjectDocs/ASTRA_PROJECT_PROGRESS.md` (surtout le CHECKPOINT 04) et
> `ProjectDocs/ASTRA_HANDOFF_TO_OPUS5.md`, puis
> `Pipeline/burnpanthera/PASSATION_ASTRA6.md`. Le dernier checkpoint vérifié
> est **2395d5a**, pas 7d489b3 ni 169216f.
>
> État réel : BurnPanthera est intégrée, texturée, riggée sur son propre
> squelette, avec neuf clips écrits à la main et câblés. Le carré noir de ses
> effets est éliminé à la racine et vérifié sur huit captures. Sa traînée
> magma existe mais **reste illisible en combat** : c'est la tâche en cours.
>
> Ta prochaine action : lui écrire son PROPRE système Niagara de traînée de
> membre (émetteur ruban dédié, réglé pour un poignet et une cheville), à
> partir du matériau sain `M_BP_MagmaRibbon`, puis rebrancher les huit
> notifies `AWG_Magma_Trail` et refaire la passe de captures avec
> `Pipeline/burnpanthera/tester_magma_pie.py`. Ne réimporte pas les clips,
> ne modifie pas le pack FIRE AND LAVA.
>
> Contraintes : respecte DO NOT BREAK (touche C, EV 12, Meyo, Panthère,
> arène, caméra, dégâts, réactions). Pouvoirs de BurnPanthera : uniquement
> FIRE AND LAVA et Lava Materials 10, jamais MAGIC WATER, aucun placeholder
> géométrique. Sauvegarde avant mutation. Méthode :
> AUDIT → PLAN → IMPLEMENT → COMPILE → TEST IN PIE → VISUAL REVIEW → FIX →
> PERFORMANCE CHECK → DOCUMENT → NEXT TASK.
>
> **Mesure avant d'affirmer.** Ne déclare rien terminé sans capture à
> l'appui, et distingue toujours : appliqué et testé / appliqué non testé /
> hypothèse / reste à faire. Mets à jour ces deux documents à chaque
> diagnostic ou modification significative, et commite chaque amélioration
> avec un message qui explique la cause trouvée, pas seulement le geste.
