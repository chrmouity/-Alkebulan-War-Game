# -*- coding: utf-8 -*-
"""Le squelette a-t-il survecu, et les clips avec lui ?

DEUX CONTROLES, ET ILS NE SE REMPLACENT PAS

  1. L'ORDRE DES OS. Les pistes d'animation sont indexees sur la table du
     squelette. Ajouter des os a la fin est sans effet ; en inserer un au
     milieu decalerait tout et chaque clip jouerait la mauvaise piste sur le
     mauvais os. On verifie donc que les 25 os d'origine occupent toujours
     les 25 premieres places, dans le meme ordre.

  2. LA POSE JOUEE. Meme avec une table intacte, un changement de pose de
     reference deplacerait tout. On rejouera le releve des 46 clips et on
     comparera aux valeurs d'avant.

`bone_tree` renvoie des structs BoneNode, pas des noms : la comparaison
d'ensembles dessus n'a aucun sens (elle m'a fait croire a 25 os disparus).
On passe par un composant squelettique, seule voie qui donne les noms.
"""
import unreal, json, traceback
from pathlib import Path

ANCIEN = '/Game/Fighters/BP/SK_BurnPantheraV4'
NOUVEAU = '/Game/Fighters/BP/Candidat/SK_BurnPantheraV5_mains'
DEF_PATH = '/Game/Fighters/Defs/DA_Fighter_BurnPanthera'

r = {}
EAL = unreal.EditorAssetLibrary


def noms_os(mesh):
    comp = unreal.SkeletalMeshComponent()
    comp.set_skeletal_mesh_asset(mesh)
    return [str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]


try:
    da = unreal.load_asset(DEF_PATH)
    joue = da.get_editor_property('mesh')
    r['maillage_joue'] = joue.get_path_name()

    ancien = EAL.load_asset(ANCIEN) or joue
    nouveau = EAL.load_asset(NOUVEAU)
    assert nouveau, 'maillage candidat introuvable'

    a = noms_os(ancien)
    b = noms_os(nouveau)
    r['os_ancien'] = len(a)
    r['os_nouveau'] = len(b)
    r['ordre_origine_intact'] = (b[:len(a)] == a)
    r['premiers_divergents'] = [
        [i, a[i], b[i]] for i in range(min(len(a), len(b))) if a[i] != b[i]][:5]
    r['os_ajoutes'] = b[len(a):]
    r['squelette_partage'] = (ancien.skeleton == nouveau.skeleton)

    unreal.log_warning('AWG_V5 os %d -> %d, ordre intact %s, squelette partage %s'
                       % (len(a), len(b), r['ordre_origine_intact'],
                          r['squelette_partage']))
    unreal.log_warning('AWG_V5 ajoutes : %s' % ', '.join(r['os_ajoutes'][:8]))
    if r['premiers_divergents']:
        for i, na, nb in r['premiers_divergents']:
            unreal.log_error('AWG_V5 DIVERGENCE index %d : %s -> %s' % (i, na, nb))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'verif_v5.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
