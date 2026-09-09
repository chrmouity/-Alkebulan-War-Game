# REPRISE ASTRA — 09/09/2026 — Control Rig neutre vérifié

Base : 2bfa119, après les commits Opus du 09/09. Ce checkpoint prend priorité sur REPRISE_ASTRA_RIG_2026-09-08.md. Travail local dans C:/Dev/Unreal Projects/Alkebulan_War_Game; scripts, asset et preuves versionnés, accessibles au prochain agent dans ce même dépôt.

## Correction effectuée
CR_BurnPantheraV2 imposait non seulement quatre IK, mais aussi vingt transformations FK avant ces IK. Neutraliser les quatre solveurs seuls n'aurait donc pas suffi à préserver une animation entrante. Les 24 broches Weight non connectées passent de 1 à 0 par défaut. Aucun contrôle, os ou lien n'est supprimé. Aucun branchement dans le jeu n'est ajouté. Pour animer avec les contrôles, il faudra désormais activer explicitement les poids pertinents; les déplacements de contrôles seuls sont volontairement sans effet par défaut.

Script : Pipeline/rig/neutraliser_par_defaut.py. Il refuse un nombre inattendu de nœuds ou un poids déjà piloté par un lien. Sauvegarde avant mutation dans Saved/AuditRig20260909/CR_BurnPantheraV2_before_neutral.uasset; le commit précédent fournit aussi le retour arrière. Le script n'est pas un bouton de changement de mode : il rétablit les valeurs neutres et ne doit pas être rejoué aveuglément après création de commandes IK/FK.

## Preuves
- 20 FK + 4 IK mis à zéro, asset sauvegardé.
- Nouveau processus Unreal : 24 poids relus à zéro, zéro modification supplémentaire.
- Pipeline/rig/verifier_neutralite.py crée une instance du rig et exécute réellement Forwards Solve. Trois poses distinctes avec translations et rotations de Hips, Head, mains et pieds; comparaison des transformations des 56 os : erreur maximale 0,0 dans les trois cas.
- Les sources UE confirment les retours précoces à Weight nul dans RigUnit_SetTransform.cpp et RigUnit_TwoBoneIKSimple.cpp.
- Pas d'erreur Python ou RigVM observée dans le journal de la dernière exécution. Les commandlets sortent cependant à 1 à cause des erreurs PACKAGE_FILE_TAG sur des assets anciens du projet; ne pas présenter le lancement entier comme exempt d'erreurs.
- Preuves versionnées : ProjectDocs/Checks/ControlRig_neutral_changed_2026-09-09.json, ControlRig_neutral_reload_2026-09-09.json, ControlRig_neutral_execution_2026-09-09.json.

Pièges reproduits et corrigés : Blueprint.Status est protégé dans cette version Python; ne pas annoncer un statut lu. L'événement se nomme Forwards Solve, pas BeginExecution (confirmé dans RigUnit_BeginExecution.h). La première tentative d'exécution avec ce dernier nom a échoué; elle ne constitue pas une preuve de neutralité.

## Mains : diagnostic révisé sur image
Le rendu existant Pipeline/mains/out/main_LeftHand_dessus.png montre quatre doigts et un pouce distincts. L'ancien verdict de moufle n'est donc pas une base suffisante pour supprimer et reconstruire la main. Astra a inspecté ce rendu et LeftHand_poing_profil.png; aucune nouvelle topologie n'a été créée dans cette reprise. Vérifier désormais les espaces entre doigts, le placement du pouce et les déformations sur le modèle effectivement joué. Le rendu de poing présente des facettes et un pouce restant ouvert : un facteur d'étirement x4 ne constitue pas, seul, une acceptation anatomique.

## V6 : bénéfice des torsions conditionnel
La passation complète précise que le jeu utilise V5; V6 à 90 os n'est pas importé. Pipeline/mains/mesurer_volume.py anime explicitement Twist1 à angle/3 et Twist2 à 2*angle/3. rigger_corps.py ajoute ces os comme enfants du segment et exporte sans animation. Le gain de rayon mesuré concerne donc des torsions pilotées; l'import des seuls os ne garantit pas ce bénéfice en jeu. Inspecter les pistes et implémenter un pilote ou une cuisson des rotations avant toute bascule V6. Distinguer flexion et torsion axiale : ne pas recopier aveuglément toute la rotation du poignet sur les os de torsion.

## Suite technique précise
1. Créer un contrôle explicite d'influence par membre, avec poids initial nul, et une influence FK distincte. Ne pas appliquer simplement FK=1-IK : à IK=0 les FK statiques écraseraient à nouveau le clip. Prévoir un mode de suivi de la pose entrante et une correspondance des contrôles avant activation pour éviter un saut.
2. Tester chaque membre séparément à 0, puis 1 et lors du mélange, avec pose initiale non neutre. La neutralité actuelle est vérifiée; l'activation, le contact et les changements IK/FK ne le sont pas encore.
3. Auditer les transformations de repos et les pistes V5/V6. Préparer V6 comme candidat, puis comparer les 46 clips avant/après toute évolution du squelette partagé. Ajouter le pilote de torsion ou baker les pistes nécessaires avant la bascule du maillage jouable.
4. Corriger la fermeture du pouce et les défauts de peau sur une copie; inspecter main ouverte/poing/griffe/opposition. Pas de remodélisation complète sur la foi du diagnostic de densité ancien.
5. Valider la séquence féline basse, torsion, changement d'appui, coup de pied tournant et réception dans le jeu; tester ensuite les véritables attaques avec les VFX.
6. Conserver le terrain/IA Opus, Meyo et Panthère. Niagara lave noire et traînée : jugement visuel encore nécessaire. A/B performance contemporain uniquement; pas de promesse fondée sur le nombre d'os.

## Prompt pour Opus 5
Reprends le dépôt local et lis ce checkpoint avant les anciens rapports. Astra a neutralisé 20 FK et 4 IK dans CR_BurnPantheraV2; relecture persistante et exécution réelle sur trois poses, 56 os, écart nul. Les contrôles ne déforment plus par défaut, et le rig n'a pas été branché au jeu par Astra. Prochaine étape : influences explicites et correspondance à la pose avant activation, puis pilotes de torsion V6 et validation des clips. Ne confonds pas les 90 os hors jeu avec le V5 actuellement joué. Les rendus disponibles montrent des doigts : vérifie le modèle avant toute reconstruction des mains. Le test de volume V6 anime manuellement les twists; reproduis ce pilotage correctement en jeu ou par cuisson. Tiens ce rapport à jour sur disque, présente les résultats directement à Chris et commite chaque correction vérifiée avec ses limites. Aucun accès distant ou envoi externe n'a été créé; tous les fichiers de reprise sont dans le projet local.
## Jalon suivant — influences et activation IK/FK vérifiées
Ce jalon remplace l'état « contrôles inactifs sans pilotage » ci-dessus. Toujours rig d'édition : le proxy C++ AWGAnimInstance évalue directement ses clips; aucune intégration du rig au combat n'a été ajoutée.

### Réalisé
- Neuf contrôles numériques : Body_FK, Arm_L_FK, Arm_L_IK, Arm_R_FK, Arm_R_IK, Leg_L_FK, Leg_L_IK, Leg_R_FK, Leg_R_IK. Zéro initial et bornage explicite [0,1] dans le graphe. FK et IK indépendants; pas de FK=1-IK.
- Les quatre effecteurs IK sont maintenant des contrôles Euler Transform, pour conserver orientation et position lors du recalage.
- Les wrappers TwoBoneIKSimplePerItem étaient insuffisants : le code du moteur initialise la rotation du second segment à celle du premier. L'axe secondaire imposait aussi un roulis. Remplacement par quatre TwoBoneIKSimpleTransforms alimentés avec les transformations courantes des DEUX os, poids d'axe secondaire à zéro, longueurs mesurées sur le rig de référence.
- Chaque résultat est appliqué par trois Set Transform pondérés. Les deux premiers ne propagent pas vers les enfants; le dernier propage vers les doigts/orteils. Cela évite de mélanger plusieurs fois un enfant déjà déplacé par son parent. Avant correction, une jambe parcourait 3,62 cm à mi-poids pour une cible située à 2,83 cm; après, elle parcourt 1,414 cm.
- caler_controles.py fournit match(rig,bp), qui recale FK, effecteurs et pôles sur la pose courante, puis weight(rig,nom,valeur). Le pôle est calculé à partir du plan réel de flexion. Une chaîne parfaitement droite est refusée explicitement, au lieu d'inventer un axe instable.

### Validation réelle après rechargement
- verifier_neutralite.py : trois poses, 56 os, aucune transformation changée à influences nulles.
- verifier_influences.py : pose translatée ET tournée au bassin; activation séparée des neuf influences après recalage; écart de position et de quaternion mesuré nul.
- Test positif sur chacun des quatre membres : cible déplacée de (0,2,2) cm. Déplacement 0 à poids 0, 1,414 cm à 0,5, 2,828 cm à 1. Erreur à la cible inférieure à 0,001 cm. Le membre opposé ne bouge pas. Poids 2 plafonné à 1 et poids -1 ramené à 0.
- Les assertions contrôlent le mouvement réel, la demi-influence, le plafonnement et l'isolation; une absence de mouvement ne peut donc pas être déclarée réussie.
- Preuves : ProjectDocs/Checks/ControlRig_influences_2026-09-09.json, ControlRig_activation_2026-09-09.json, ControlRig_transforms_2026-09-09.json et ControlRig_neutral_after_influences_2026-09-09.json.

### Usage et limites
Ouvrir CR_BurnPantheraV2 dans l'éditeur. Le rig est neutre à l'ouverture. Pour une activation sans saut, le recalage doit précéder le changement de poids sur l'instance en cours :

```python
import sys, unreal
sys.path.insert(0, 'C:/Dev/Unreal Projects/Alkebulan_War_Game/Pipeline/rig')
from caler_controles import match, weight
bp = unreal.EditorAssetLibrary.load_asset('/Game/Fighters/BurnPanthera/CR_BurnPantheraV2')
rig = bp.get_debugged_control_rig()
assert rig, 'Ouvrir le Control Rig et sélectionner son instance de prévisualisation'
match(rig, bp)
weight(rig, 'Leg_L_IK', 1.0)
```
La séquence match/weight est testée sur des instances créées en commandlet; l'accès à l'instance de prévisualisation via get_debugged_control_rig reste à vérifier dans l'éditeur. Ce n'est pas encore un événement Backwards Solve ni une procédure automatique de changement de mode dans le jeu. Il ne faut pas recalculer le pôle à chaque image pendant un contact verrouillé.

Ces tests couvrent le squelette actuel de 56 entrées, pas V6. Les longueurs sont celles de référence : les animations qui changent la longueur des membres nécessitent une adaptation. L'application sans propagation des deux premiers os impose aussi de traiter explicitement leurs éventuels enfants de torsion lors de l'ajout V6. Les poses félines complètes, le pole steering et le jugement visuel du mesh restent à valider. Le recalage actuel réinitialise les contrôles de toutes les chaînes : ne pas l'utiliser pour ne recaler qu'un membre pendant que les autres maintiennent un contact.

### Scripts et ordre de reprise
ajouter_influences.py puis preserver_rotations_ik.py sont des MIGRATIONS du graphe de 845df99, déjà appliquées. Ne pas les rejouer sur le graphe final : le premier refuse explicitement ce cas. neutraliser_par_defaut.py appartient au jalon précédent et refuse désormais les poids pilotés. Utiliser verifier_neutralite.py et verifier_influences.py pour tester le graphe courant sans l'écrire. Les sources des migrations reproduisent le réglage final de propagation.

Prochaine priorité : recalage sélectif par membre / événement de correspondance exploitable dans l'éditeur, puis pilote de torsion et import candidat V6 avec vérification des 46 clips, avant l'intégration au combat. Préserver les gains déjà vérifiés, ne pas annoncer une correction visuelle du jeu à partir de ces seuls tests de rig.
## Jalon suivant — recalage sélectif et stabilité près de l'extension
caler_controles.match accepte désormais selection et modes. Exemple : match(rig, bp, selection='Arm_L', modes='IK') recale seulement l'effecteur et le pôle du bras gauche; les contrôles FK et ceux des autres membres restent inchangés. Les groupes possibles sont Body, Arm_L, Arm_R, Leg_L, Leg_R; modes FK, IK ou les deux. L'appel sans sélection conserve le comportement de recalage complet.

Tous les changements sont préparés avant application. Une chaîne invalide, un nom inconnu ou Body/IK sont rejetés explicitement. Le recalage utilise affect_children=False afin de préserver les contrôles enfants non sélectionnés en espace global. En cas d'exception pendant l'application, les transformations sélectionnées sont restaurées. La procédure ne modifie ni les poids ni les assets.

Le calcul du pôle utilise le plan courant lorsque la flexion est lisible. Si la distance du coude/genou à l'axe est inférieure à max(0,0001 cm, longueur totale*0,0001), il projette le pôle précédent sur le plan perpendiculaire à cet axe. Il n'invente aucun axe mondial. Si la chaîne est effondrée, ou si elle est droite avec un ancien pôle lui aussi aligné, il refuse l'opération plutôt que de choisir un côté arbitraire. Cette stabilisation concerne le recalage; ce n'est pas encore un suivi temporel d'appui en jeu.

Preuves exécutées dans Unreal par Pipeline/rig/verifier_recalage_selectif.py :
- Neuf combinaisons groupe/mode, avec contrôles volontairement décalés avant chaque essai : tous les contrôles attendus corrigés, zéro contrôle hors sélection modifié.
- Fonction de calcul du pôle testée pour extension exacte et écarts +1e-6/-1e-6 cm : recours au pôle précédent, même côté de flexion. Ce test de calcul ne constitue pas une validation visuelle du solveur sur une animation en extension.
- Une chaîne droite invalide dans le dernier groupe, un groupe inconnu et Body/IK : trois rejets, aucune modification partielle des contrôles.
- Les tests antérieurs verifier_neutralite.py et verifier_influences.py sont rejoués dans la même passe et passent : neutralité 3 poses/56 os, neuf activations, dosage positif et bornage sur les quatre membres.

Résultat versionné : ProjectDocs/Checks/ControlRig_selective_matching_2026-09-09.json. Ce jalon corrige la limitation précédente « le recalage réinitialise toutes les chaînes ». Il reste un outil Python d'édition, pas un événement graphique Backwards Solve ni une intégration au combat. V6, pilotes des torsions, appuis félins et validation visuelle restent les priorités suivantes. Ne pas confondre ce recalage d'édition avec un verrouillage physique des appuis.