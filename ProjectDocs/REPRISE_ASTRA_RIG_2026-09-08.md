# PASSATION ASTRA → OPUS 5 — 08 septembre 2026

## Lecture prioritaire et statut
Projet : C:/Dev/Unreal Projects/Alkebulan_War_Game. Base Git inspectée : cc48e4d (fondu des animations en C++). Ce document remplace les anciennes priorités des rapports Astra : mains, pondération, rig et Control Rig passent en premier. Le rapport Opus PASSATION_ASTRA_2026-09-08.md demeure la source du bilan terrain/combat.

Astra a effectué un audit Blender en lecture seule du FBX V4 et du GLB source. Aucune main nouvelle, aucun rig enrichi et aucun Control Rig ne sont encore intégrés. Aucune correction des déformations ne doit donc être annoncée comme terminée. Les changements terrain/IA/arène déjà présents et non commités sont conservés; ils ne font pas partie du commit de cet audit.

## Mesures reproduites par Astra
Script : Pipeline/burnpanthera/auditer_ponderation_v4.py. Exécution Blender 4.0 en arrière-plan terminée avec code 0. Preuve conservée : ProjectDocs/Checks/BurnPanthera_weights_2026-09-08.json; sortie rejouable : Saved/AuditRig20260908/weights_source_vs_v4.json.

| Mesure | FBX V4 | GLB, mesh char1 |
|---|---:|---:|
| Os | 24 | 24 |
| Sommets | 74 689 | 615 025 |
| Faces | 149 998 | 999 853 |
| Sommets avec poids Head > 0,001 | 38 919 | 328 646 |
| Sommets avec Head dominant | 38 464 | 324 859 |
| Sommets sans poids | 0 | 0 |

Le GLB contient aussi une Icosphere de 42 sommets sans poids : elle explique le total 615 067 de la passation. Ne pas la confondre avec le personnage.
Dans le V4, les sommets dominés par Head sont entre Z=1,076 et 1,700 m. La somme des poids est normalisée à environ 2,1e-7 près. Le poids Head élevé est réel, mais son nombre seul ne démontre pas une mauvaise pondération : des cheveux très denses peuvent représenter beaucoup de sommets. Il faut identifier anatomiquement cheveux, visage, cou et épaules avant toute correction; le rattachement du ventre ou des jambes à Head n'est pas établi par cet audit. Des avertissements de chemins de textures sont apparus à l'import FBX; aucune géométrie ni texture n'a été réexportée.

## Priorité 1 — modéliser les mains
La passation Opus conclut à une moufle; son ancien verdict de huit lobes est invalidé. Astra n'a pas encore confirmé cette topologie par inspection visuelle indépendante.
Solution proposée : travailler dans une nouvelle copie Blender, conserver le V4 de référence, reconstruire quatre doigts et un pouce opposable. Ne pas découper cinq secteurs parallèles identiques : le pouce doit partir du côté de la paume et permettre l'opposition.
Prévoir longueurs distinctes, espaces entre doigts, volumes de phalanges et boucles autour des articulations. Raccorder la nouvelle paume au contour du poignet avec une surface continue; pas de doigts simplement superposés. Préserver les sommets hors de la zone réparée autant que possible. Transférer/baker localement UV et textures, contrôler normales et raccords, puis vérifier absence de trous et faces dégénérées. Garder une enveloppe proche des 150 k triangles éprouvés, sans relancer une décimation globale destructrice.
Livrables attendus : fichier Blender éditable, FBX candidat distinct du V4, vues dessus/dessous/profil et poses main ouverte, poing, griffe et opposition du pouce.

## Priorité 2 — réparer les poids sur preuve
Afficher une carte des poids Head sur le personnage et tester une rotation isolée de la tête. Distinguer cheveux et peau avant de retirer des influences. Examiner aussi épaules, ventre, hanches et jambes pendant la torsion, puisque Chris voit les déformations en jeu.
Conserver les poids sains; corriger localement puis normaliser. Pondérer les doigts par phalange avec transitions aux articulations, sans entraînement du doigt voisin. Vérifier les limites d'influences réellement utilisées par le projet avant export. Ne pas lancer une pondération automatique globale du personnage. Zéro sommet sans poids n'est pas une preuve de bonne déformation.

## Priorité 3 — rig de déformation compatible
Conserver d'abord noms, hiérarchie et matrices de repos des 24 os existants. Ajouter les chaînes de doigts sous les mains; prévoir des os de torsion et correctifs uniquement là où les poses montrent un besoin. Distinguer os exportés, contrôleurs et aides de calcul : 120–150 os est un budget proposé, pas un critère de qualité ni un objectif à remplir artificiellement.
Attention : préserver les positions de repos mondiales ne suffit pas à garantir les 11 clips si on insère un parent. Les pistes locales dépendent de la hiérarchie animée; toute insertion impose une comparaison des poses et, si nécessaire, une recuisson des clips. Ajouter des branches préserve plus facilement les anciennes chaînes, mais la nouvelle pondération doit aussi être testée.
Exporter vers un nouveau squelette propre à BurnPanthera et des assets candidats séparés. Ne jamais forcer le squelette Meyo. Comparer les matrices de repos et les poses sur toute la durée des 11 clips, contrôler unités m/cm, translations du bassin, échelle racine, durées et trajectoires avant de remplacer la version jouable. Le piège historique du facteur 100 ne doit pas être corrigé à nouveau sans mesure.

## Priorité 4 — Control Rig
Proposition : contrôles bassin/torse, IK/FK bras et jambes, orientations mains/pieds, flexion et écartement des doigts, opposition du pouce, torsion progressive des membres. Prévoir correspondance IK/FK sans saut et résolution inverse pour reprendre/baker des poses si ce flux est retenu.
Pour la locomotion féline : courbes de contact, verrouillage de pied seulement en appui, contact de main pendant les phases concernées, relâchement avant le bond, correction limitée du bassin. Ne pas coller les extrémités au sol pendant toute une animation.
L'intégration doit respecter le nouveau AWGAnimInstance et son proxy C++ de mélange des clips (commit cc48e4d). Inspecter le chemin réellement activé par awg.Fondu avant de brancher un Control Rig. Option initiale recommandée : créer et baker les mouvements dans le rig, puis ajouter uniquement les corrections de contact nécessaires à l'exécution. Un Control Rig dans le graphe ou en post-traitement reste une option à vérifier dans les sources UE 5.7 et dans cette architecture; aucun branchement de ce type n'est déjà réalisé.

## Acceptation obligatoire
Séquence : pose féline basse → torsion du torse → changement d'appui → coup de pied avec rotation. Ajouter main ouverte/poing/griffe, opposition du pouce, réception et retour au repos. Inspecter face, profil et dos sans VFX, puis les attaques réelles avec VFX. Contrôler effondrement du corps, étirement, retournement, glissement des appuis et pénétration du sol. Comparer les 11 clips, pas seulement leur première image. Vérifier aussi bounds et collisions après export.
Performance : essais A/B contemporains de même scène, durée, résolution et réglages, avec échauffement comparable. La variation ±4–5 FPS rapportée par Opus invalide une conclusion fondée sur deux lancements éloignés. Préserver D3D11/SM5, EV12 et résolution interne 100 %. Aucun gain de performance nouveau n'est établi ici.

## Autres fronts — état transmis, sans nouvelle validation Astra
Opus rapporte terrain 17/17, noyade 3/3, combat 38 coups sans rappel hors arène, semis 1194 instances. Caméra, IA, lagon et foulée restent à juger visuellement. Conserver AWGTerrain comme autorité et ne pas réintroduire du NavMesh sans changement d'architecture motivé.
Niagara : Astra avait branché le matériau opaque/unlit des volumes solides dans 16 systèmes; relecture persistante de 38 renderers sans nouvelle écriture. Commit a8fca8d. Cela ne prouve pas que les blocs noirs sont visuellement résolus. Certaines compilations émettent encore Query Mesh Distance Field GPU : diagnostic distinct, ne pas réactiver globalement un réglage coûteux au hasard. Traînée de membre encore à vérifier.
BurnPanthera : feu, lave et magma uniquement, depuis FIRE AND LAVA et Lava Materials 10. Références utilisateur : gestuelle féline Yugito et rendu feu/lave de Rôshi. Ne pas reprendre les meshes d'eau de Meyo. Les vidéos n'ont pas été réanalysées dans cet audit.
SSR r.ReflectionMethod=0 : proposition Opus à mesurer, pas un gain appliqué ou démontré. Chaos Cloth et différenciation restante des chaînes sont secondaires au corps et aux mains. Préserver Meyo et Panthère fonctionnelles.

## Prompt de reprise prêt à transmettre
Tu reprends le projet C:/Dev/Unreal Projects/Alkebulan_War_Game. Lis d'abord ProjectDocs/REPRISE_ASTRA_RIG_2026-09-08.md et la passation Opus du 08/09. Vérifie git status et le HEAD actuel : des travaux terrain/IA/arène étaient non commités à l'audit et doivent être conservés. Priorité : inspection visuelle des mains, modélisation de quatre doigts et d'un pouce opposable sur une copie, audit anatomique des poids Head, rig préservant les chaînes existantes, puis Control Rig adapté à AWGAnimInstance. Aucune main nouvelle ni Control Rig n'est encore livré. Le V4 mesuré a 74 689 sommets, 149 998 faces, 24 os, aucun sommet sans poids; 38 464 sommets sont dominés par Head, ce qui ne suffit pas à condamner les poids des cheveux. Valide les 11 clips et une séquence féline basse avec torsion, changement d'appui et coup de pied tournant. Ne force jamais le squelette Meyo, ne multiplie pas les translations sans mesure. Tiens les preuves, solutions et limites à jour dans ce rapport, affiche le rapport directement à Chris à chaque jalon et commite les changements que tu as effectivement vérifiés. Termine les mains et les déformations avant de considérer le budget d'os ou le pack Niagara comme une réussite visuelle.