# -*- coding: utf-8 -*-
"""Le Control Rig s'applique-t-il encore au personnage joue ?

LA QUESTION AVANT TOUTES LES AUTRES

CR_BurnPantheraV2 est bati sur SK_BurnPantheraV2 (26 os). Le jeu, lui, fait
desormais jouer SK_BurnPantheraV5_mains (55 os), qui partage le squelette
SK_BurnPantheraV4_Skeleton avec les 46 clips.

Un Control Rig se rattache a un SQUELETTE, pas a un maillage : s'ils
partagent le meme squelette, le rig reste applicable et il n'y a qu'a
completer. S'ils n'en partagent pas, corriger un pole vector serait du
travail perdu — il faudrait d'abord reconstruire le rig sur le bon
squelette.

On compare donc : squelette de chacun, noms d'os communs, os manquants.

Au passage on releve les noms de methodes REELS de RigHierarchy :
`get_initial_global_transform` n'existe pas en 5.7 et je ne veux pas
continuer a deviner.
"""
import unreal, json, traceback
from pathlib import Path

MAILLAGES = {
    'V2_du_rig': '/Game/Fighters/BurnPanthera/SK_BurnPantheraV2',
    'V4_precedent': '/Game/Fighters/BP/SK_BurnPantheraV4',
    'V5_joue': '/Game/Fighters/BP/Candidat/SK_BurnPantheraV5_mains',
}
CR = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'

r = {'maillages': {}}
EAL = unreal.EditorAssetLibrary


def os_de(mesh):
    comp = unreal.SkeletalMeshComponent()
    comp.set_skeletal_mesh_asset(mesh)
    return [str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]


try:
    for cle, chemin in MAILLAGES.items():
        m = EAL.load_asset(chemin)
        if not m:
            r['maillages'][cle] = 'absent'
            continue
        sk = m.skeleton
        noms = os_de(m)
        r['maillages'][cle] = {
            'chemin': chemin,
            'squelette': sk.get_path_name() if sk else None,
            'nb_os': len(noms),
            'os': noms,
        }

    v2 = r['maillages'].get('V2_du_rig')
    v5 = r['maillages'].get('V5_joue')
    if isinstance(v2, dict) and isinstance(v5, dict):
        r['meme_squelette'] = (v2['squelette'] == v5['squelette'])
        a, b = set(v2['os']), set(v5['os'])
        r['os_du_V2_absents_du_V5'] = sorted(a - b)
        r['os_du_V5_absents_du_V2'] = sorted(b - a)
        r['os_communs'] = len(a & b)

    # --- les vrais noms de methodes de la hierarchie ---
    bp = EAL.load_asset(CR)
    if bp:
        hier = bp.get_editor_property('hierarchy')
        r['methodes_hierarchie'] = sorted(
            m for m in dir(hier)
            if ('transform' in m.lower() or 'initial' in m.lower()
                or 'global' in m.lower()) and not m.startswith('_'))
        r['methodes_blueprint'] = sorted(
            m for m in dir(bp)
            if ('hierarch' in m.lower() or 'controller' in m.lower()
                or 'model' in m.lower()) and not m.startswith('_'))
    unreal.log_warning('AWG_SQ meme squelette : %s' % r.get('meme_squelette'))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'squelettes_rig.json').write_text(json.dumps(r, indent=1),
                                         encoding='utf-8')
