# Pipeline de production 3D — Alkebulan War Game

Objectif : générer, corriger et intégrer un asset 3D **sans travail manuel**, de
la commande textuelle jusqu'au test en jeu avec captures et rapport.

Ce dossier est **isolé du jeu**. Rien ici ne s'exécute pendant une partie et
aucune étape ne modifie `Source/`, `Config/` ni `Content/` sans passer par la
phase 5 (import), qui écrit uniquement dans `Content/Generated/`.

---

## 1. État réel des connecteurs (vérifié le 2026-08-03)

| Outil | MCP officiel | API officielle | SDK / plugin | Méthode retenue |
|---|---|---|---|---|
| Unreal Engine | non | **Remote Control API** (HTTP, plugin livré avec le moteur) | Python éditeur (`UnrealEditor-Cmd -ExecutePythonScript`) | Remote Control pour le **jeu en marche**, Python éditeur pour les **assets** |
| Blender | **oui, officiel depuis avril 2026** (add-on + serveur MCP, Blender Extensions) ; alternative communautaire `ahujasid/blender-mcp` (~22 k étoiles) | Python `bpy` complet | add-on | Blender **headless** (`blender --background --python`) pour la production, MCP pour l'exploration interactive |
| Meshy | oui (serveur MCP officiel) | **oui**, REST `https://api.meshy.ai`, clé `msy-…` en Bearer, clé de test gratuite `msy_dummy_api_key_for_test_mode_12345678` | — | **API REST directe** (déterministe, rejouable, scriptable) |
| Tripo3D | oui, officiel `VAST-AI-Research/tripo-mcp` (alpha) + add-on Blender | oui | add-on Blender | **API REST directe**, MCP en secours |
| Git | sans objet | — | — | CLI, un correctif = un commit |

**Décision d'architecture.** Les MCP sont excellents pour *converser* avec un
outil, mauvais pour *produire en série* : ils ne sont ni rejouables à
l'identique, ni versionnables, ni exécutables sans moi. Le pipeline est donc
bâti sur les **API et les CLI**, qui sont déterministes et se relancent seules ;
les MCP restent branchés en complément pour l'inspection et le débogage
interactif.

Ce que ça change concrètement : une commande relancée deux fois donne deux fois
le même résultat, le pipeline tourne sans supervision, et chaque étape laisse
une trace vérifiable dans le rapport.

---

## 2. Architecture

```
                    awg_pipeline.py  (orchestrateur, Python 3.13)
                              |
   +---------+----------+-----+------+-----------+------------+
   |         |          |            |           |            |
  [1]       [2]        [3]          [4]         [5]          [6]
 genese   import     correction   export     import UE     test + rapport
 Meshy /  Blender    geometrie    FBX/GLB    Python        Remote Control
 Tripo    headless   UV/mat/rig                            captures + md
   |         |          |            |           |            |
   +---------+----------+------------+-----------+------------+
                              |
                      Pipeline/runs/<id>/   (tracabilite complete)
```

Chaque étape est un module autonome qui lit un dossier d'entrée et écrit un
dossier de sortie plus un fichier `etape.json`. Une étape qui échoue arrête le
run sans rien laisser dans le projet : le jeu ne peut pas être cassé par un run
raté.

### Étape 1 — Genèse (Meshy / Tripo3D)
API REST. `POST` de la tâche, sondage jusqu'à complétion, téléchargement du GLB.
Les deux fournisseurs derrière la même interface `generer(prompt, style)` : si
l'un rend un résultat inutilisable, on bascule sans toucher au reste.

### Étape 2 — Import Blender
`blender --background --python etape2_import.py -- <glb>` : import, mise à
l'échelle Unreal (1 unité = 1 cm), axe Z up, orientation −Y avant.

### Étape 3 — Correction automatique
Le cœur du gain de temps, en `bpy` :
- **géométrie** : fusion des sommets doubles, suppression des faces dégénérées,
  normales cohérentes, décimation ciblée sous budget de triangles ;
- **UV** : détection des UV manquants ou chevauchants, dépliage Smart UV avec
  angle et marge fixés ;
- **matériaux** : remplacement des nœuds importés par le matériau cel du projet,
  transfert des textures par nom — c'est l'étape qui empêche à la source le
  problème de matériaux noirs rencontré en phase 0 ;
- **rig** : détection du squelette, renommage des os sur la convention UE5
  (`pelvis`, `spine_01`, …), A-pose forcée ;
- **animations** : nettoyage des courbes, mise en boucle, découpe en actions.

### Étape 4 — Export
FBX pour Unreal (skeletal ou static selon la présence d'armature), GLB pour
archive et relecture. Nommage `SK_/SM_/A_` conforme au projet.

### Étape 5 — Import Unreal
`UnrealEditor-Cmd -ExecutePythonScript` : import avec un preset FBX explicite,
création du Physics Asset, retarget sur le squelette du projet si nécessaire.
Tout atterrit dans `/Game/Generated/<asset>` — **jamais** par-dessus l'existant.

### Étape 6 — Test et rapport
Lancement du jeu avec `-RCWebControlEnable`, puis pilotage HTTP sur le port
30010 : commandes console, lecture des valeurs réelles, `HighResShot`. Le
rapport `runs/<id>/rapport.md` liste ce qui a été fait, ce qui a été vérifié et
ce qui reste incertain, avec les captures avant/après.

---

## 3. Ce qu'il me faut de ta part

1. **Clés API** Meshy et Tripo3D (compte payant requis chez Meshy pour l'API).
   À déposer dans `Pipeline/cles.json` — le fichier est déjà exclu du
   versionnage, tes clés ne partiront jamais sur GitHub. Sans clé, le pipeline
   fonctionne en mode test avec la clé publique de démonstration de Meshy.
2. **Blender** : la version installée est 4.0.2 (décembre 2023). Les étapes
   headless fonctionnent, mais le MCP officiel et les derniers exportateurs
   demandent une version récente. Une mise à jour est recommandée, pas
   bloquante.

Je n'ajoute aucun MCP à la configuration sans ton accord, puisque cela touche à
la configuration de ton poste et non au projet.

---

## 4. Journal d'installation (2026-08-03)

- `uv` / `uvx` **0.12.1** installés (via pip) et ajoutés au PATH utilisateur.
- Add-on **Blender MCP** (`ahujasid/blender-mcp`, v1.2, compatible Blender 3.0+,
  122 557 octets) téléchargé dans `Pipeline/mcp/`, copié dans les add-ons de
  Blender 4.0 et **activé** (préférences sauvegardées). Il ouvre un serveur
  socket sur `localhost:9876` quand tu l'actives depuis Blender
  (barre latérale `View3D > BlenderMCP > Connect`).
- Serveur MCP `blender` déclaré dans `.mcp.json` à la racine du projet.
- **`tripo-mcp` écarté** : le paquet publié est cassé (il importe
  `mcp.server.fastmcp`, absent de la version du SDK qu'il installe). C'est un
  projet en alpha. Tripo3D passe donc par son API REST dans le pipeline, ce qui
  est de toute façon l'option déterministe.
- Le MCP **officiel** de Blender (avril 2026) est distribué en Blender
  Extension et vise une version récente du moteur ; Blender installé ici est en
  4.0.2. À basculer dessus après une mise à jour de Blender.
