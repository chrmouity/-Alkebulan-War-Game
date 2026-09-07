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