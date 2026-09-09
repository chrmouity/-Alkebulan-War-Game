"""Donner a l'IA une carte de ce qui est praticable.

CONSTAT AVANT DE POSER QUOI QUE CE SOIT

  - Aucun appel de navigation dans le C++ : l'IA se deplace par entrees
    directes (`DoMove`), exactement comme le joueur. C'est le bon choix
    pour un jeu de combat — le pathfinding ajoute une latence entre
    l'intention et le mouvement — mais elle ne sait donc PAS ou est le sol.
  - Aucun NavMeshBoundsVolume, aucun RecastNavMesh dans Arena_Beach.
  - L'arene est BATIE A L'EXECUTION : la carte enregistree ne contient
    aucune geometrie de sol. Un maillage de navigation statique ne
    trouverait rien a projeter. Il faut donc une generation DYNAMIQUE.

CE QUE FAIT CE SCRIPT

Pose un volume de navigation centre sur l'arene, dimensionne sur son rayon
reel (1500 unites, lu dans le mode de jeu qui refuse tout point de
depart au-dela). Le volume par defaut mesure 200 unites de cote : une
echelle de 20 en largeur et 5 en hauteur donne 4000 x 4000 x 1000, ce qui
couvre l'arene et laisse de la marge au-dessus et en dessous.

CE QUE CELA NE FAIT PAS ENCORE : l'IA n'utilise pas ce maillage. Le poser ne
change donc rien tant que le code ne l'interroge pas. C'est la marche
suivante, et elle doit rester prudente : garder le pilotage direct au corps
a corps, n'utiliser la navigation que pour l'approche.
"""
import unreal, json, traceback
from pathlib import Path

CARTE = '/Game/Maps/Arena_Beach'
RAYON = 1500.0          # lu dans AWGFightingGameMode : au-dela, hors zone
r = {}

try:
    unreal.EditorLoadingAndSavingUtils.load_map(CARTE)
    ELL = unreal.EditorLevelLibrary

    # un seul volume : on retire ceux d'une passe precedente
    anciens = [a for a in ELL.get_all_level_actors()
               if isinstance(a, unreal.NavMeshBoundsVolume)]
    for a in anciens:
        ELL.destroy_actor(a)
    r['anciens_retires'] = len(anciens)

    vol = ELL.spawn_actor_from_class(
        unreal.NavMeshBoundsVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    assert vol, 'creation du volume refusee'
    # Le pinceau par defaut fait 200 de cote. On l'etire sur l'arene.
    cote = (RAYON * 2.0 + 1000.0) / 200.0     # 4000 / 200 = 20
    hauteur = 1000.0 / 200.0                  # 1000 / 200 = 5
    vol.set_actor_scale3d(unreal.Vector(cote, cote, hauteur))
    try:
        vol.set_actor_label('NavMesh_Arene')
    except Exception:
        pass

    # Le volume seul ne suffit pas : sans acteur de DONNEES de navigation,
    # le jeu se plaint « Unable to find RecastNavMesh instance » (mesure du
    # 07/09). En editeur l'acteur est cree automatiquement a l'ajout du
    # volume, mais pas dans une session headless qui sauve aussitot.
    donnees = [a for a in ELL.get_all_level_actors()
               if a.get_class().get_name().startswith('RecastNavMesh')]
    if not donnees:
        cls = unreal.load_class(None, '/Script/NavigationSystem.RecastNavMesh')
        if cls:
            nav = ELL.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0))
            if nav:
                try:
                    nav.set_actor_label('RecastNavMesh_Arene')
                except Exception:
                    pass
                donnees = [nav]
    r['acteur_donnees'] = len(donnees)

    r['volume'] = {'echelle': [cote, cote, hauteur],
                   'couverture_cm': [cote * 200, cote * 200, hauteur * 200],
                   'centre': '0,0,0'}

    ok = unreal.EditorLoadingAndSavingUtils.save_map(
        unreal.EditorLevelLibrary.get_editor_world(), CARTE)
    r['carte_sauvee'] = bool(ok)
    r['volumes_apres'] = len([a for a in ELL.get_all_level_actors()
                              if isinstance(a, unreal.NavMeshBoundsVolume)])
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'navmesh.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_NAV ' + json.dumps(r.get('volume', r.get('error', ''))))
