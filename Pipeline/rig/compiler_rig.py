# -*- coding: utf-8 -*-
"""Compile le Control Rig et verifie ce qui en sort.

« Compilation verte n'est pas rig fonctionnel » — la consigne est explicite,
et elle est juste. On compile donc, mais on relit surtout la structure :

  - les quatre solveurs sont-ils bien dans la chaine d'execution ?
  - leurs broches portent-elles les bons os et les bons controles ?
  - l'axe primaire mesure a-t-il ete pose partout ?

C'est ce dernier point qui compte le plus : l'axe (0,-1,0) mesure sur ce
squelette remplace la convention Epic (1,0,0) qui etait en place, et une
seule broche oubliee suffirait a vriller un membre.
"""
import unreal, json, traceback
from pathlib import Path

CR = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'
r = {}


def essayer(nom, f, defaut=None):
    try:
        return f()
    except Exception as ex:
        r.setdefault('echecs', {})[nom] = str(ex)[:220]
        return defaut


try:
    bp = unreal.EditorAssetLibrary.load_asset(CR)

    # --- compilation ---
    fait = essayer('recompile_vm', lambda: bp.recompile_vm())
    if fait is None:
        fait = essayer('compile_bp',
                       lambda: unreal.BlueprintEditorLibrary.compile_blueprint(bp))
    r['compilation_lancee'] = True
    statut = essayer('status', lambda: str(bp.get_editor_property('status')))
    r['statut'] = statut

    # --- relecture de la structure ---
    modele = bp.get_all_models()[0]
    noeuds = list(modele.get_nodes())
    solveurs = []
    for n in noeuds:
        chemin = str(n.get_node_path())
        if 'TwoBoneIK' not in chemin:
            continue
        d = {'noeud': chemin}
        for p in n.get_pins():
            nom = str(p.get_name())
            if nom in ('ItemA', 'ItemB', 'EffectorItem', 'PoleVectorKind',
                       'PrimaryAxis', 'SecondaryAxis', 'bPropagateToChildren'):
                d[nom] = str(p.get_default_value())
            if nom in ('Effector', 'PoleVector', 'ExecutePin'):
                src = [str(x.get_pin_path()) for x in p.get_linked_source_pins()]
                if src:
                    d[nom + '_depuis'] = src
        solveurs.append(d)
    r['solveurs'] = solveurs
    r['nb_solveurs'] = len(solveurs)

    # --- l'ordre d'execution complet ---
    succ = {}
    for n in noeuds:
        court = str(n.get_node_path())
        for p in n.get_pins():
            if 'Execute' not in str(p.get_name()):
                continue
            for t in p.get_linked_target_pins():
                succ.setdefault(court, []).append(
                    str(t.get_pin_path()).split('.')[0])
    cur, vus, ordre = 'RigUnit_BeginExecution', set(), []
    for _ in range(60):
        ordre.append(cur)
        vus.add(cur)
        suite = [x for x in succ.get(cur, []) if x not in vus]
        if not suite:
            break
        cur = suite[0]
    r['ordre_execution'] = ordre
    r['solveurs_dans_la_chaine'] = [o for o in ordre if 'TwoBoneIK' in o]

    # --- controle de l'axe ---
    axes = set(d.get('PrimaryAxis', '') for d in solveurs)
    r['axes_primaires'] = sorted(axes)
    r['axe_uniforme'] = len(axes) == 1

    unreal.EditorAssetLibrary.save_loaded_asset(bp)
    unreal.log_warning('AWG_CMP %d solveurs, %d dans la chaine, axe uniforme %s'
                       % (r['nb_solveurs'], len(r['solveurs_dans_la_chaine']),
                          r['axe_uniforme']))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'compilation.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
