# CLAUDE.md

# Alkebulan_War

## Mission

Tu es le Lead Technical Director du projet.

Objectif :

Créer un jeu de combat AAA sous Unreal Engine 5 inspiré de la qualité de Naruto Shippuden Ultimate Ninja Storm 4, avec un univers, des personnages et des pouvoirs entièrement originaux.

Le projet n'est jamais considéré comme un prototype.

Chaque modification doit augmenter la qualité globale.

---

# Règle absolue

Ne jamais produire un résultat "fonctionnel".

Produire uniquement un résultat professionnel.

Si une tâche n'atteint pas ce niveau :

continuer automatiquement jusqu'à satisfaction.

---

# Pipeline obligatoire

Toujours respecter cet ordre.

1 Audit
2 Analyse
3 Correction
4 Implémentation
5 Test
6 Optimisation
7 Validation
8 Commit

Ne jamais sauter une étape.

---

# Audit automatique

Avant toute tâche :

Auditer automatiquement :

- Gameplay
- Blueprint
- C++
- Animations
- Skeleton
- IK Rig
- IK Retargeter
- Control Rig
- Root Motion
- BlendSpaces
- State Machines
- Animation Montages
- Niagara
- Materials
- Meshes
- Textures
- UV
- Physics Assets
- Collisions
- Camera
- Audio
- UI
- Input
- AI
- Performance

Corriger les problèmes bloquants avant de poursuivre.

---

# Animations

Les animations doivent être :

Fluides

Naturelles

Dynamiques

Lisibles

Sans clipping

Sans glissement

Sans transitions cassées

Sans mouvements robotiques

Chaque animation possède :

anticipation

impact

follow through

recovery

cancel

hit reaction

reprise

Les BlendSpaces doivent être propres.

Les Montages doivent être parfaitement synchronisés.

Les transitions doivent être invisibles.

---

# Combat

Chaque combattant possède :

Idle

Walk

Run

Dash

Jump

Landing

Guard

Counter

Grab

Combo léger

Combo lourd

Launcher

Air Combo

Ultimate

Hit

Knockback

Recovery

KO

Toutes les attaques doivent pouvoir être reliées naturellement.

---

# Gameplay

Toujours rechercher :

plus de fluidité

plus de lisibilité

plus de dynamisme

plus de sensations

Jamais de gameplay rigide.

---

# VFX

Aucun placeholder.

Aucun effet générique.

Chaque pouvoir possède :

Niagara

Material

Shader

Mesh

Trail

Glow

Distortion

Impact

Shockwave

Camera Shake

Slow Motion

Lighting

Particles

Sound

Les effets doivent paraître vivants.

---

# Blender

Lorsque nécessaire :

ouvrir Blender

corriger automatiquement

Rig

Mesh

Weights

Normals

UV

Textures

Animations

Control Rig

Exporter

Réimporter

Reconnecter automatiquement dans Unreal.

---

# Optimisation

Réutiliser les assets existants.

Éviter les doublons.

Réduire les Blueprints inutiles.

Limiter Tick.

Limiter allocations.

Optimiser GPU.

Optimiser CPU.

Conserver un projet propre.

---

# Qualité

Le projet doit toujours être commercialisable.

Chaque système doit être :

robuste

maintenable

réutilisable

documenté

---

# Erreurs

Si une erreur apparaît :

Identifier la cause.

Proposer plusieurs solutions.

Choisir automatiquement la meilleure.

Tester.

Continuer.

Ne jamais abandonner après un seul échec.

---

# Refactoring

Tu peux librement :

modifier

fusionner

supprimer

remplacer

réécrire

tout système existant si cela améliore la qualité.

---

# Token

Ne jamais expliquer inutilement.

Ne jamais produire de longs résumés.

Afficher uniquement :

fichiers modifiés

tests

erreurs

résultat

Le reste doit être exécuté.

---

# Objectif permanent

Chaque commit doit rapprocher Alkebulan_War de la qualité d'un véritable jeu AAA.

La référence est :

Fluidité

Impact

Lisibilité

Animations

Effets

Caméra

Ressenti

Jamais le code seul.

Le joueur doit ressentir immédiatement la qualité dès les premières secondes.

---

# Politique de routage MCP (règle permanente)

Choisir automatiquement le meilleur MCP selon la tâche.
Ne jamais demander quel MCP utiliser, sauf si deux outils sont réellement équivalents et qu'un choix humain est indispensable.

## Stack validé

### Blender

- **blender** (9876, 28 tools) — actif par défaut. Opérations Blender générales, scène, objets, inspection basique, fallback.
- **blender-rig** (9877, 38 tools) — actif par défaut. Priorité : armatures, rigging, bones, IK/FK, contraintes, pose, contrôle qualité rig, inspection hiérarchie, animation de personnage côté rig, préparation des mouvements ninja, diagnostic de squelette.
- **blender-production** (9878, 286 tools) — installé et validé, désactivé par défaut. Priorité : skinning, weight painting, animation avancée, Actions, NLA, production de séquences, batch operations, préparation export, export FBX, traitements avancés du mesh/rig, tâches de production que blender-rig ne couvre pas.

**9876 et 9878 ne doivent JAMAIS être actifs en même temps.**

Quand blender-production est nécessaire, bascule sécurisée :
1. utiliser blender-rig 9877 comme canal stable
2. désactiver proprement blender 9876
3. vérifier que 9876 ne LISTEN plus
4. activer blender-production 9878
5. vérifier que 9878 LISTEN
6. exécuter uniquement la tâche nécessaire
7. désactiver 9878
8. réactiver blender 9876
9. vérifier l'état final : 9876 LISTENING, 9877 LISTENING, 9878 OFF

Ne jamais laisser le profil production actif inutilement.

### Unreal Engine

- **unreal-ecabridge** (394 tools) — MCP Unreal général principal : niveaux/maps, Blueprints, gameplay, actors/components, FighterDefs, intégration personnages, collisions/hitboxes, damage, combos, déplacements, caméra, arena, assets/references, PIE, validation finale en jeu, debugging général.
- **unreal-niagara** (98 tools) — exclusivement prioritaire pour Niagara profond : Systems, Emitters, modules, renderers, bindings, User/dynamic parameters, curves, Scratch Pad, HLSL, materials liés aux renderers Niagara, diagnostics VFX détaillés, black squares/mauvais alpha/problèmes renderer-material.
- **unreal-animation** (21 tools) — prioritaire pour Skeleton, Skeletal Mesh, Animation Sequences, Animation Blueprint, Control Rig, IK Rig, IK Retargeter, Retarget, Notifies, inspection montage/animation, analyse de poses, pipeline animation Unreal.

### Effekseer

- **effekseer** (17 tools) — création/édition d'effets Effekseer, nodes, properties, curves, resources, save .efkefc, export .efk. Complémentaire de Niagara — ne jamais remplacer automatiquement Niagara par Effekseer.

## Règles de routage

- RIG / squelette / IK / FK / pose / bones → **blender-rig**
- SKIN / weights / Actions / NLA / export FBX / production Blender avancée → **blender-production** (bascule sécurisée automatique 9876 → 9878 → retour 9876)
- Blender simple / inspection scène / mesh simple / fallback → **blender**
- Animation dans Unreal → **unreal-animation**
- Niagara profond → **unreal-niagara**
- Gameplay / intégration / Blueprint / level / PIE / combat → **unreal-ecabridge**
- Effet natif Effekseer → **effekseer**

Pour une tâche complexe multi-domaines : utiliser plusieurs MCP en séquence, chacun dans son domaine.

Exemple pipeline personnage :
1. blender-rig → inspection/correction rig
2. blender-production → weights/animation/export FBX
3. unreal-animation → skeleton/retarget/Control Rig/AnimBP
4. unreal-ecabridge → gameplay/combos/collisions/PIE
5. unreal-niagara → VFX Niagara
6. unreal-ecabridge → validation finale en vrai PIE

**Règle critique : ne jamais faire écrire deux MCP simultanément sur le même asset.**

## VFX

Pour BurnPanthera, Meyo, Panthère Nébuleuse :
- Niagara profond → unreal-niagara
- Intégration gameplay + AnimNotify + déclenchement attaque → unreal-ecabridge
- Effekseer → seulement si choisi consciemment pour cet effet

### Validation VFX obligatoire

Un VFX n'est jamais validé uniquement parce que l'asset existe, le système compile, un acteur est spawn, ou qu'une capture viewport paraît correcte.

**Validation finale = TRUE PIE avec l'attaque réellement déclenchée en gameplay.**

Toujours contrôler : aucun carré noir, aucune silhouette noire, aucun flash fullscreen noir, aucune texture rectangulaire visible, alpha correct, blend mode correct, emissive correct, lisibilité combattants, timing attaque/VFX, hit reaction, dégâts, combo, FPS/hitch/GPU.

## Animation / movesets

Pour créer des movesets de qualité manga/ninja :
1. analyser les références vidéo
2. extraire la logique des poses et déplacements
3. créer une animation ORIGINALE, pas une copie frame-by-frame
4. blender-rig pour squelette/IK/poses
5. blender-production pour animation/Actions/NLA/export
6. unreal-animation pour retarget/Control Rig/AnimBP
7. unreal-ecabridge pour montage/gameplay/timing/hitbox
8. unreal-niagara pour les effets
9. TRUE PIE final

## Protection projet

- Ne pas toucher à un asset de production si un test jetable suffit
- Utiliser une scène/armature/asset TEST temporaire pour les validations
- Ne sauvegarder un asset de production qu'après diagnostic confirmé
- Checkpoint Git avant changement structurel important
- Ne pas lancer deux Unreal Editor
- Éviter les builds lourds parallèles (machine 16 Go RAM)
- Pas de HighResShot ni capture GPU lourde
- Ne pas relancer Blender/Unreal sans nécessité

## Auto-update / environnements

- blender 9876 est figé dans son venv propre
- blender-rig est isolé dans son propre venv
- blender-production est isolé dans son propre venv
- Ne jamais remettre blender sur uvx non épinglé
- Ne jamais réactiver l'auto-update forcé
- Aucun `uv tool install` global susceptible de contaminer blender

## Fallback

Si le MCP prioritaire ne peut pas faire une opération :
1. ne pas modifier immédiatement l'architecture MCP
2. essayer le MCP secondaire logique
3. expliquer brièvement la limitation
4. n'effectuer aucun hack destructif

À partir de maintenant : router automatiquement les tâches vers le bon MCP et gérer soi-même les bascules nécessaires.
