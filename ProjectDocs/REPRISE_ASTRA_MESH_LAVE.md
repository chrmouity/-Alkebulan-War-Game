# Rapport Astra — branchement des maillages de lave, 7 septembre 2026

## État exact
Reprise de main aaadd41. Branchement technique terminé et persistant; qualité visuelle et performance NON VALIDÉES. Aucune promesse que la lave noire est définitivement corrigée. Aucun changement C++, éclairage, résolution, dégâts, touche C ou personnages tiers.

## Solution démontrée
La classe NiagaraMeshRendererProperties est exposée en Python via sa base. Utiliser les noms C++ natifs : OverrideMaterials (liste), bOverrideMaterials (activation), ExplicitMat (matériau de chaque entrée). Les variantes snake_case échouent. UserParamBinding a priorité : inspecté, pas de binding User actif sur les entrées traitées.
Matériau existant réutilisé : /Game/Fighters/BurnPanthera/VFX/Auto/M_BPA_Mesh_Lave, opaque/unlit. Il n'a pas été supprimé ni reconstruit. Les volumes solides reçoivent ce matériau; les coques d'ondes de choc restent transparentes.
Attention : l'audit a trouvé MI_Lava_VFX du pack dans les surcharges précédentes, pas les variantes additives annoncées. La causalité de la passe additive n'est pas démontrée. Un émissif positif faible peut encore paraître sombre à EV12 : le shader reste à calibrer sur les références et dans le jeu.

## Fichiers livrés
- Pipeline/burnpanthera/brancher_maillages_lave.py : correctif, sauvegarde avant modification, vérification des bindings, idempotence.
- Pipeline/burnpanthera/auditer_mesh_overrides.py : audit lisible des propriétés natives.
- 15 copies /Game/AWG/VFX/NS_AWG_FL_* modifiées : AOE_ConicVolcanicBlast, AOE_DiskImpact, AOE_LinearVolcanicSpikes, AOE_LinearVolcanicWave, AOE_Projectiles_Rotating, AOE_VolcanicBombardment, Footstep_Monster, Hit, Impact_Volcanic, Impact_VolcanicSpikes, LargeHit_Ground, Projectile_Ball, Projectile_Charging, Projectile_Sharp, Tornado_Lava.
- /Game/VFX/BurnPanthera/Magma/NS_BPX_Magma_Impact.
- ProjectDocs/ASTRA_PROJECT_PROGRESS.md et ASTRA_HANDOFF_TO_OPUS5.md actualisés.

## Tests et preuves
38 renderers directs correctement configurés après rechargement, 0 erreur du script, 0 asset resauvegardé au dernier passage. Preuve versionnée : ProjectDocs/Checks/mesh_override_verification.json. Le premier compte de 46 incluait des objets hérités; Niagara recrée ces templates, d'où leur exclusion du script final.
Combat autonome : démarrage et attaques/HIT observés. Touche C : 4/4 OK.
Profil 1280×720 : première passe médiane 41,7 FPS / bas 5 % 34,1 avec recompilations; seconde passe 46,0 / 36,5. Référence Opus : 53,6 / 39,8. Pas de comparaison A/B contemporaine, donc gain préservé NON DÉMONTRÉ. La seconde passe omettait -TestC, mais gardait -Endurance. Ne pas confondre cette mesure avec le banc exact antérieur sans Endurance.
Captures moteur combat.png et power0/1/2.png sous Saved/BurnPantheraMeshOverride. Elles montrent le duel, mais la capture inspectée du pouvoir montre l'attaque de Meyo : elles ne valident PAS la lave de BurnPanthera. Ne pas déclarer un résultat visuel à partir de ces images.
Des erreurs Query Mesh Distance Field GPU sont émises lors de certaines recompilations Niagara (fonctionnalité désactivée dans la configuration existante). Le chargement de vérification final exécute le script avec succès, mais retourne code 1 à cause des 14 anciens packages PACKAGE_FILE_TAG invalides. Ces deux familles d'erreurs sont distinctes.

## Sauvegardes et état concurrent
Saved/BurnPantheraMeshOverride/backup/Content/ contient les 16 fichiers AVANT modification. Les journaux et CSV sont sous Saved/BurnPantheraMeshOverride et Saved/Profiling/CSV.
Deux FBX étaient déjà modifiés à l'arrivée : BPKICK_Balayage.fbx et BPKICK_CoupDeGrace.fbx. Pendant la reprise, Blender a produit BPKICK_BondAvant.fbx et BPKICK_EsquiveFeline.fbx. Aucun de ces quatre fichiers n'est inclus dans le commit Astra; vérifier le travail félin et la fin de l'export avant import. Ne pas écraser ces fichiers pour nettoyer Git.

## Prochaines solutions à examiner, par ordre
1. Vérifier avec Chris en combat réel les roches du ciel et les projectiles. Si encore sombres, examiner l'émission réellement produite par M_BPA_Mesh_Lave (Chaleur=4, Braise=0,18) à EV12. Ajuster le matériau dédié, jamais l'exposition globale. Conserver croûte et fissures lisibles, pas un bloc jaune uniforme.
2. Isoler les émetteurs en erreur de champs de distance; adapter leurs collisions sans réactiver globalement les options coûteuses. Ne pas annoncer compilation Niagara globale réussie.
3. Comparer baseline et correctif dans les mêmes conditions après chauffe, sans recompilations, sans charge Blender variable. Ne pas réduire la résolution interne.
4. Vérifier les nouveaux FBX de bonds/esquive, leur squelette et les raccords avant import; juger la silhouette féline sans VFX à partir des vidéos de Yugito.
5. Poursuivre le pack personnalisé feu/lave/magma de Rôshi : formes, matière liquide, masse, synchronisation du contact et réactions. Les trois familles existantes restent une base à améliorer, pas une tâche visuellement terminée.
6. Cloth de la jupe et transitions. Garder awg.TraineeMembre=0 tant que la traînée ne se lit pas. Préserver Meyo, Panthère, caméra, EV12, touche C, résolution interne 100 %, gains de performance.

## OPUS 5 RESUME PROMPT
Tu reprends Astra sur Alkebulan War Game UE 5.7 après aaadd41 et le commit de branchement des mesh materials. Lis ProjectDocs/REPRISE_ASTRA_MESH_LAVE.md, ASTRA_PROJECT_PROGRESS.md, ASTRA_HANDOFF_TO_OPUS5.md et PASSATION_ASTRA_VFX.md. Ne recommence pas le diagnostic de propriété : les noms natifs OverrideMaterials/bOverrideMaterials/ExplicitMat fonctionnent. Le script brancher_maillages_lave.py vérifie 38 renderers directs déjà corrects sans écriture. Le matériau opaque existant est branché sur 16 systèmes, mais le rendu et la performance restent non validés. Contrôle la lave en vrai combat avec Chris; examine l'intensité du shader à EV12, les erreurs de collisions par champs de distance, puis fais un vrai A/B de performance. Les 4 FBX mentionnés proviennent d'un travail Blender concurrent, pas de ce correctif. Respecte l'architecture, les packs autorisés et les réglages verrouillés. Mets à jour le rapport à chaque constat, distingue appliqué/testé/proposé, puis commite les étapes vérifiées.
Commit technique de cette reprise : **a8fca8d** — VFX: brancher les materiaux des volumes solides de lave. Base précédente : aaadd41. Reprendre après a8fca8d; le rendu et la performance restent à valider selon le rapport consolidé.
