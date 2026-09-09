# -*- coding: utf-8 -*-
"""Les 25 os d'origine ont-ils la meme pose de reference sur le V5 ?

CE QUI RESTE A PROUVER

Les 46 clips sont identiques au bit pres — mais c'est la DONNEE des clips.
La pose finalement affichee est le produit de cette donnee par la pose de
reference du maillage. Si l'import avait deplace ne serait-ce qu'un os de
repos, les clips joueraient les memes chiffres sur un squelette different,
et le personnage bougerait autrement.

On compare donc, pour les 25 os d'origine, le parent et la transformation
de repos entre le maillage joue et le candidat. Identiques + clips
identiques = pose jouee identique, sans avoir besoin de simuler.
"""
import unreal, json, traceback
from pathlib import Path

ANCIEN = '/Game/Fighters/BP/SK_BurnPantheraV4'
NOUVEAU = '/Game/Fighters/BP/Candidat/SK_BurnPantheraV5_mains'

r = {}
EAL = unreal.EditorAssetLibrary


def lire(mesh):
    """Nom, parent et transformation de repos LOCALE de chaque os."""
    comp = unreal.SkeletalMeshComponent()
    comp.set_skeletal_mesh_asset(mesh)
    n = comp.get_num_bones()
    noms = [str(comp.get_bone_name(i)) for i in range(n)]
    out = {}
    for i, nom in enumerate(noms):
        try:
            parent = str(comp.get_parent_bone(nom))
        except Exception:
            parent = '?'
        t = None
        for espace in (unreal.RelativeTransformSpace.RTS_PARENT_BONE_SPACE,
                       unreal.RelativeTransformSpace.RTS_COMPONENT):
            try:
                t = comp.get_socket_transform(nom, espace)
                break
            except Exception:
                continue
        if t is None:
            out[nom] = {'parent': parent, 'transform': None}
            continue
        loc, rot = t.translation, t.rotation.rotator()
        out[nom] = {'parent': parent,
                    'transform': [round(loc.x, 4), round(loc.y, 4),
                                  round(loc.z, 4), round(rot.pitch, 3),
                                  round(rot.yaw, 3), round(rot.roll, 3)]}
    return noms, out


try:
    a_mesh = EAL.load_asset(ANCIEN)
    b_mesh = EAL.load_asset(NOUVEAU)
    assert a_mesh and b_mesh, 'maillage manquant'
    noms_a, A = lire(a_mesh)
    noms_b, B = lire(b_mesh)
    r['os_ancien'], r['os_nouveau'] = len(noms_a), len(noms_b)

    ecarts, parents = [], []
    manquants = []
    for nom in noms_a:
        if nom not in B:
            manquants.append(nom)
            continue
        if A[nom]['parent'] != B[nom]['parent']:
            parents.append([nom, A[nom]['parent'], B[nom]['parent']])
        ta, tb = A[nom]['transform'], B[nom]['transform']
        if ta is None or tb is None:
            continue
        d = max(abs(ta[i] - tb[i]) for i in range(6))
        if d > 0.01:
            ecarts.append([nom, round(d, 4), ta, tb])
    r['os_manquants'] = manquants
    r['parents_changes'] = parents
    r['ecarts_de_repos'] = sorted(ecarts, key=lambda x: -x[1])[:8]
    r['nb_ecarts'] = len(ecarts)
    r['verdict'] = ('IDENTIQUE' if not (manquants or parents or ecarts)
                    else 'DIVERGENT')
    unreal.log_warning(
        'AWG_REF %d os d origine : %d manquants, %d parents changes, '
        '%d transformations differentes -> %s'
        % (len(noms_a), len(manquants), len(parents), len(ecarts), r['verdict']))
    for e in r['ecarts_de_repos']:
        unreal.log_warning('AWG_REF   %s ecart %.4f' % (e[0], e[1]))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'ref_v5.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
