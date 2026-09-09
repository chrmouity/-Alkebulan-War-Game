# -*- coding: utf-8 -*-
"""Releve exact du solveur IK existant, broche par broche.

POURQUOI CE RELEVE

Je dois creer trois solveurs de plus. Le plus sur est de reproduire celui
qui existe deja et qui compile — pas d'en imaginer un a partir de la
documentation. On releve donc :

  - le nom exact de la structure du noeud ;
  - toutes ses broches, leur type, leur valeur par defaut ;
  - ce qui est branche dessus, et depuis quel noeud.

On releve aussi les Get Transform qui l'alimentent : ce sont eux qui lisent
LeftFoot_IK_ctrl et LeftKnee_PV_ctrl, et il faudra leurs equivalents pour
les trois autres membres.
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


def decrire_pin(p, profondeur=0):
    d = {
        'nom': essayer('pn', lambda: str(p.get_name()), '?'),
        'chemin': essayer('pp', lambda: str(p.get_pin_path()), '?'),
        'type': essayer('pt', lambda: str(p.get_cpp_type()), '?'),
        'direction': essayer('pd', lambda: str(p.get_direction()), '?'),
        'valeur': essayer('pv', lambda: str(p.get_default_value()), None),
    }
    src = essayer('psrc', lambda: [str(x.get_pin_path())
                                   for x in p.get_linked_source_pins()], []) or []
    tgt = essayer('ptgt', lambda: [str(x.get_pin_path())
                                   for x in p.get_linked_target_pins()], []) or []
    if src:
        d['depuis'] = src
    if tgt:
        d['vers'] = tgt
    if profondeur < 2:
        sous = essayer('psub', lambda: list(p.get_sub_pins()), []) or []
        if sous:
            d['sous_broches'] = [decrire_pin(s, profondeur + 1) for s in sous]
    return d


try:
    bp = unreal.EditorAssetLibrary.load_asset(CR)
    modele = bp.get_all_models()[0]
    r['graphe'] = essayer('gp', lambda: str(modele.get_node_path()), '?')

    noeuds = list(modele.get_nodes())
    cible = None
    for n in noeuds:
        if 'TwoBoneIK' in str(essayer('np', lambda nn=n: nn.get_node_path(), '')):
            cible = n
            break
    if cible is None:
        for n in noeuds:
            if 'Basic IK' in str(essayer('nt', lambda nn=n: nn.get_node_title(), '')):
                cible = n
                break
    assert cible is not None, 'solveur introuvable'

    r['solveur'] = {
        'chemin': str(cible.get_node_path()),
        'titre': essayer('t', lambda: str(cible.get_node_title()), '?'),
        'classe': cible.get_class().get_name(),
        'struct': essayer('ss', lambda: str(cible.get_script_struct().get_name()),
                          None),
        'struct_path': essayer('sp',
                               lambda: str(cible.get_script_struct().get_path_name()),
                               None),
        'methode': essayer('mn', lambda: str(cible.get_method_name()), None),
        'position': essayer('pos', lambda: [cible.get_position().x,
                                            cible.get_position().y], None),
    }
    r['solveur']['broches'] = [decrire_pin(p) for p in cible.get_pins()]

    # --- les Get Transform qui l'alimentent ---
    alimentateurs = {}
    for p in cible.get_pins():
        for s in essayer('src', lambda pp=p: list(pp.get_linked_source_pins()),
                         []) or []:
            noeud_src = essayer('sn', lambda ss=s: ss.get_node(), None)
            if noeud_src is None:
                continue
            chemin = str(noeud_src.get_node_path())
            if chemin in alimentateurs:
                continue
            alimentateurs[chemin] = {
                'titre': essayer('st', lambda nn=noeud_src: str(nn.get_node_title()), '?'),
                'struct': essayer('sss',
                                  lambda nn=noeud_src: str(nn.get_script_struct().get_name()),
                                  None),
                'broches': [decrire_pin(pp) for pp in noeud_src.get_pins()],
            }
    r['alimentateurs'] = alimentateurs

    # --- les methodes de creation dont j'aurai besoin ---
    c = bp.get_controller_by_name('RigVMModel') or bp.get_controller()
    r['controleur'] = c is not None
    if c is not None:
        r['methodes_creation'] = sorted(
            m for m in dir(c)
            if any(k in m.lower() for k in ('add_', 'link', 'set_pin')))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'solveur.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
unreal.log_warning('AWG_SOLV releve ecrit')
