# PASSATION OPUS 5 — BurnPanthera — 7 septembre 2026

## Reprise immédiate

Projet : C:\Dev\Unreal Projects\Alkebulan_War_Game. HEAD vérifié : 169216f sur main. Chris autorise la suite : affecter la course corrigée et contrôler les déformations en jeu. Il signale une déformation complète pendant le jeu. Le test en partie est ARRETE apres trois essais sans mesure complete enregistree. Ne pas declarer le gameplay valide.

Ne pas toucher à Meyo ni Panthère Nébuleuse. BurnPanthera = FEU/LAVE/MAGMA, aucun MAGIC WATER. Budget zéro, pas de changement d'éclairage global ou de plugin. Conserver la V4 à 150k triangles et son propre squelette. Ne pas réimporter les anciennes variantes 350k : crash GPU Iris Xe signalé. Une étape principale puis validation de Chris (« J'autorise la suite »).

## Déjà réalisé dans cette tâche

- La correction de course a été réexportée à partir du GLB natif en convertissant les courbes de translation par l'échelle d'armature mesurée 0,01 ; quaternion et racine conservés. Les positions de référence ont été comparées au mesh V4.
- Asset corrigé : /Game/AWG/Diagnostics/BurnPanthera_V4_20260907/BPANIM_Course_UnitesV4.
- Skeleton : /Game/Fighters/BP/SK_BurnPantheraV4_Skeleton.
- Validation Unreal AnimPoseExtensions en espace composant avec le mesh V4 : 24 os, 5 instants, erreur maximale environ 0,00115 cm contre le GLB source. Durée 0,633333 s à 30 fps. Ce contrôle ne constitue pas un test de gameplay ou de rendu.
- À la nouvelle autorisation, affectation enregistrée de ce clip UNIQUEMENT aux champs run_anim et dash_anim de DA_Fighter_BurnPanthera.
- Sauvegarde binaire de la fiche avant cette affectation : C:\Dev\Unreal Projects\Diagnostics\BurnPanthera_2026-09-07_V4\integration_course\DA_Fighter_BurnPanthera.uasset.

## Autres déformations CONFIRMÉES, pas encore corrigées

L'audit de la fiche mesure à t=0 les distances tête-bassin sur la V4 :
- idle_anim / block_anim = /Game/Fighters/BP/Converti/BPC_Marche : 4315,24 cm (environ 43 m).
- ancien run_anim / dash_anim = BPC_Course : 4300,65 cm. Ces deux affectations ont été remplacées par la course corrigée.
- jump_anim = BP_RB_Meyo_Jump : 0,4308 cm.
- hit_react_anim = BP_RB_Meyo_Hitreact_Fwd : 0,4315 cm.
- death_anim = BP_RB_Meyo_Death_Front_01 : 0,4316 cm.
Les autres états peuvent donc toujours déformer BurnPanthera. Ne pas prétendre que le combattant entier est réparé. Ne pas substituer arbitrairement la course à tous ces gestes.

## Fichiers et outils

Dossier de preuves : C:\Dev\Unreal Projects\Diagnostics\BurnPanthera_2026-09-07_V4.
- REPRISE_V4.md : rapport du clip validé.
- export_course_v4.py : recette Blender et contrôles ; refuse d'écraser le FBX déjà exporté.
- fixed_export_validation.json / unreal_v4_validation.json : mesures.
- validate_course_v4.py : import isolé et comparaison Unreal ; refuse une destination déjà présente.
- integration_course\integrate_course.py : sauvegarde, audit des 7 états et affectation course/dash ; refuse si sauvegarde déjà présente. NE PAS relancer aveuglément.
- integration_course\integration.json : chemins avant/après et mesures des autres états.

Blender : C:\Program Files\Blender Foundation\Blender 4.0\blender.exe.
Unreal : C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor-Cmd.exe.
Les commandes headless utilisent le .uproject avec -run=pythonscript -script=CHEMIN -nullrhi -nosound -unattended -nop4 -abslog=CHEMIN.
IMPORTANT : avant un import Interchange sans interface, exécuter unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.SyncToBrowser 0'). Sinon plantage Slate CurrentApplication.IsValid() après import. Réglage temporaire au processus, aucun ini modifié.
Les commandlets ressortent avec code global 1 à cause de 14 anciens packages invalides (PACKAGE_FILE_TAG) au démarrage. Consulter le JSON de la tâche pour distinguer un contrôle réussi de ces erreurs préexistantes ; ne pas modifier les anciens assets de Meyo pour les éliminer.

## Travail en cours / suite

1. Contrôler la course affectée sur un véritable acteur dans un monde PIE, en comparant les positions de sockets tête/bassin/pieds et le nom CurrentAnim, puis retour au repos. L'éditeur était fermé au début de cette étape.
2. Les API vérifiées localement : LevelEditorSubsystem.editor_request_begin_play / editor_request_end_play ; AWGFightingGameMode.move_selection(delta), confirm_selection() ; Character.add_movement_input ; AWGFighterCharacter.do_dash_pressed(). DoMove n'est PAS exposé à Python. Le seuil de course dans UpdateLocomotionAnim est vitesse >80 cm/s.
3. Éviter -AutoDuel pour ce test : il déclenche aussi des combos toutes les 5 s. -Endurance est prévu pour une partie sans fin. La commande awg.Statues 1 bloque les actions, mais UpdateLocomotionAnim continue de choisir le clip selon la vitesse.
4. Préparer ensuite une correction native de la marche/repos/garde, distincte du saut et des réactions retargetées. Obtenir validation de l'étape avant élargissement.

## État du dépôt à préserver

Avant cette étape, DA_Fighter_BurnPanthera.uasset et Scripts/awg_bp_clips_natifs.py étaient déjà modifiés. Converti, les deux BPANIM natifs et plusieurs scripts de la passation étaient non suivis. L'affectation course/dash a modifié à nouveau uniquement la fiche BurnPanthera. Aucun commit effectué par cette tâche.

Ce rapport local est lisible par toute tâche Opus 5 ayant accès au projet. Aucun service externe ni partage réseau nécessaire.

## État final — à lire avant reprise

Course/dash : affectation enregistrée dans DA_Fighter_BurnPanthera, sauvegarde binaire présente. Les autres clips défectueux restent affectés : le combattant entier n'est PAS réparé.

Scénario PIE arrêté à la limite de trois essais :
1. Chemin avec antislashs : Unreal interprétait \t dans test_gameplay.py. Utiliser / dans -ExecutePythonScript.
2. str(SoftObjectPath) ne donne pas le chemin : sélection corrigée via gm.roster_names.
3. BurnPanthera a bien été créée dans /Game/Maps/UEDPIE_0_Arena_Beach, acteur AWGFighterCharacter_0, mesh SK_BurnPantheraV4. Mais current_anim n'est pas exposé sur la classe chargée, malgré sa présence dans le source C++. Arrêt avant enregistrement de la première mesure. Le processus de test s'est fermé.

Correction de lecture PRÉPARÉE, NON RETESTÉE dans integration_course/test_gameplay.py : comp.get_anim_instance().get_editor_property('current_asset'). Le code moteur confirme GetAnimInstance exposé et CurrentAsset UPROPERTY sur AnimSingleNodeInstance.

Le script garde Python actif avec EditorPythonScripting.set_keep_python_script_alive(True), démarre le PIE, sélectionne BurnPanthera via roster_names, puis mesure course/retour repos/dash. Limite 100 s. Il force seulement en mémoire le rafraîchissement des poses sous NullRHI. Aucune carte ou configuration de rendu sauvegardée.

Preuves : integration_course/pie_test.json et Gameplay_final.log. Elles confirment le bon acteur et le blocage de lecture, PAS une validation de mouvement.

Suite proposée : reprendre ce test avec la lecture corrigée, puis réparer séparément repos/garde (BPC_Marche déformé). Le saut et les réactions retargetées demandent également une correction distincte. Ne pas remplacer tous les gestes par la course pour masquer le défaut. Attendre la validation de Chris pour poursuivre après cette étape.
