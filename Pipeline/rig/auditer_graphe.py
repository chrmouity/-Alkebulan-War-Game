# -*- coding: utf-8 -*-
"""Le graphe Forward Solve : que contient-il, et dans quel ordre ?

DEUX QUESTIONS PRECISES

  1. LE BASIC IK EST-IL DANS LA CHAINE D'EXECUTION ? Chris a raison de s'en
     mefier : brancher les donnees d'un solveur ne suffit pas, il faut que
     le noeud soit reellement traverse par la ligne d'execution blanche.

  2. Y A-T-IL DOUBLE ECRITURE ? Le graphe contient des Set Transform - Bone
     sur LeftUpLeg, LeftLeg, LeftFoot. Si l'un d'eux s'execute APRES le
     Basic IK, il ecrase le resultat du solveur et l'IK ne sert a rien.

On releve donc chaque noeud, son type, et surtout ses LIENS d'execution,
pour reconstituer l'ordre reel plutot que de le supposer.
"""
import unreal, json, traceback
from pathlib import Path

CR = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'
r = {}


def essayer(nom, f, defaut=None):
    try:
        return f()
    except Exception as ex:
        r.setdefault('echecs', {})[nom] = str(ex)[:200]
        return defaut


try:
    bp = unreal.EditorAssetLibrary.load_asset(CR)
    modeles = list(bp.get_all_models())
    r['nb_graphes'] = len(modeles)
    graphes = []
    for g in modeles:
        chemin = essayer('path', lambda gg=g: str(gg.get_node_path()), '?')
        noeuds = list(g.get_nodes())
        infos = []
        for n in noeuds:
            titre = essayer('titre', lambda nn=n: str(nn.get_node_title()), '?')
            nom = essayer('nom', lambda nn=n: str(nn.get_node_path()), '?')
            cls = n.get_class().get_name()
            # les broches d'execution, pour reconstituer l'ordre
            liens_sortants = []
            for p in essayer('pins', lambda nn=n: list(nn.get_pins()), []) or []:
                pnom = essayer('pnom', lambda pp=p: str(pp.get_name()), '?')
                ptype = essayer('ptype', lambda pp=p: str(pp.get_cpp_type()), '')
                if 'ExecuteContext' not in ptype and pnom not in (
                        'ExecuteContext', 'Execute'):
                    continue
                for lien in essayer('liens', lambda pp=p: list(pp.get_linked_source_pins())
                                    + list(pp.get_linked_target_pins()), []) or []:
                    liens_sortants.append(
                        essayer('lnom', lambda ll=lien: str(ll.get_pin_path()), '?'))
            infos.append({'nom': nom, 'titre': titre, 'classe': cls,
                          'exec': liens_sortants})
        # comptage par titre : c'est lui qui dit ce que fait le noeud
        par_titre = {}
        for i in infos:
            par_titre[i['titre']] = par_titre.get(i['titre'], 0) + 1
        graphes.append({'chemin': chemin, 'nb_noeuds': len(noeuds),
                        'par_titre': par_titre, 'noeuds': infos})
    r['graphes'] = graphes

    # --- reperage cible : Basic IK et Set Transform sur la jambe gauche ---
    interessants = []
    for g in graphes:
        for i in g['noeuds']:
            t = i['titre'].lower()
            if 'basic ik' in t or 'set transform' in t or 'ik' in t:
                interessants.append({'graphe': g['chemin'], **i})
    r['noeuds_ik_et_set'] = interessants
    unreal.log_warning('AWG_GR %d graphes, %d noeuds interessants'
                       % (len(graphes), len(interessants)))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'graphe.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
