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