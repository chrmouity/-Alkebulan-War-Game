# -*- coding: utf-8 -*-
"""Rebranche CR_BurnPantheraV2 sur le squelette reellement joue.

L'ORDRE COMPTE

J'avais calcule les positions de pole sur la hierarchie du rig, qui vient
du V2. Le personnage joue le V5. Comparer les deux geometries s'est revele
impossible proprement en headless (`get_socket_transform` rend l'identite
sur un composant non enregistre — piege qui avait deja rendu une
verification precedente vide de sens).

On n'a pas besoin de cette comparaison si l'on procede dans le bon ordre :
on importe d'abord la hierarchie du V5 dans le rig, ET ALORS on recalcule
les poles sur la hierarchie mise a jour. Il n'y a plus rien a supposer.

CE QUI DOIT SURVIVRE : les 22 controles et le graphe. L'import de bones ne
touche que les entrees de type BONE ; on le verifie apres coup plutot que
de le croire.

Sauvegarde : Pipeline/rig/sauvegarde/CR_BurnPantheraV2_*.uasset (copie de
fichier ; l'asset n'est pas suivi par git).
"""
import unreal, json, traceback
from pathlib import Path

CR = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'
V5 = '/Game/Fighters/BP/Candidat/SK_BurnPantheraV5_mains'

r = {}
EAL = unreal.EditorAssetLibrary


def essayer(nom, f, defaut=None):
    try:
        return f()
    except Exception as ex:
        r.setdefault('echecs', {})[nom] = str(ex)[:200]
        return defaut


try:
    bp = EAL.load_asset(CR)
    mesh = EAL.load_asset(V5)
    assert bp and mesh, 'asset manquant'
    hier = bp.get_editor_property('hierarchy')

    def inventaire():
        os_, ctrl, autres = [], [], []
        for k in hier.get_all_keys():
            t = str(k.type).upper()
            n = str(k.name)
            (os_ if 'BONE' in t else ctrl if 'CONTROL' in t else autres).append(n)
        return sorted(os_), sorted(ctrl), sorted(autres)

    os_avant, ctrl_avant, autres_avant = inventaire()
    r['avant'] = {'os': len(os_avant), 'controles': len(ctrl_avant),
                  'autres': len(autres_avant), 'noms_controles': ctrl_avant}

    # --- quelles methodes d'import sont disponibles ? ---
    ctrl_h = essayer('get_hierarchy_controller',
                     lambda: bp.get_hierarchy_controller())
    if ctrl_h is None:
        ctrl_h = essayer('hierarchy_controller_prop',
                         lambda: hier.get_controller())
    r['controleur_obtenu'] = ctrl_h is not None
    if ctrl_h is not None:
        r['methodes_import'] = sorted(
            m for m in dir(ctrl_h) if 'import' in m.lower())

    # --- le maillage d'apercu : c'est lui qui definit sur quoi on travaille
    for prop in ('preview_skeletal_mesh',):
        essayer('set_' + prop, lambda p=prop: bp.set_editor_property(p, mesh))
        v = essayer('get_' + prop, lambda p=prop: bp.get_editor_property(p))
        r['apercu_apres'] = v.get_path_name() if v else None

    # --- import des os depuis le squelette du V5 ---
    sk = mesh.skeleton
    r['squelette_source'] = sk.get_path_name() if sk else None
    fait = False
    if ctrl_h is not None:
        # `import_bones` accepte un Skeleton ; on remplace les os existants et
        # on retire les obsoletes, ce qui aligne exactement la hierarchie sur
        # le personnage joue.
        fait = essayer('import_bones',
                       lambda: ctrl_h.import_bones(sk, '', True, True, False,
                                                   True))
        if fait is None:
            fait = essayer('import_bones_court',
                           lambda: ctrl_h.import_bones(sk))
    r['import_effectue'] = bool(fait)

    os_apres, ctrl_apres, autres_apres = inventaire()
    r['apres'] = {'os': len(os_apres), 'controles': len(ctrl_apres),
                  'autres': len(autres_apres)}
    r['controles_perdus'] = sorted(set(ctrl_avant) - set(ctrl_apres))
    r['os_ajoutes'] = sorted(set(os_apres) - set(os_avant))
    r['os_perdus'] = sorted(set(os_avant) - set(os_apres))

    # --- recalcul des poles SUR LA HIERARCHIE MISE A JOUR ---
    pos = {}
    for k in hier.get_all_keys():
        if 'BONE' in str(k.type).upper():
            p = hier.get_global_transform(k, True).translation
            pos[str(k.name)] = unreal.Vector(p.x, p.y, p.z)

    cibles = {}
    for etq, a, b, c, extra in (
            ('jambe_G', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase'),
            ('jambe_D', 'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase'),
            ('bras_G', 'LeftArm', 'LeftForeArm', 'LeftHand', None),
            ('bras_D', 'RightArm', 'RightForeArm', 'RightHand', None)):
        A, B, C = pos.get(a), pos.get(b), pos.get(c)
        if None in (A, B, C):
            cibles[etq] = {'erreur': 'os absent'}
            continue
        AC = C - A
        proj = A + AC * ((B - A).dot(AC) / max(AC.dot(AC), 1e-9))
        d = B - proj
        n = d.length()
        if n < 1e-4:
            cibles[etq] = {'erreur': 'chaine tendue, direction illisible'}
            continue
        d = d / n
        accord = None
        T = pos.get(extra) if extra else None
        if T is not None:
            axe = AC / max(AC.length(), 1e-9)
            av = (T - C)
            av = av - axe * av.dot(axe)
            if av.length() > 1e-6:
                accord = round(d.dot(av / av.length()), 4)
        L = (B - A).length() + (C - B).length()
        pole = B + d * (L * 0.6)
        cibles[etq] = {
            'effecteur': [round(C.x, 4), round(C.y, 4), round(C.z, 4)],
            'pole': [round(pole.x, 4), round(pole.y, 4), round(pole.z, 4)],
            'ecart': round(n, 4), 'longueur': round(L, 3), 'accord': accord,
        }
    r['cibles'] = cibles

    EAL.save_loaded_asset(bp)
    r['sauve'] = True
    unreal.log_warning('AWG_REB os %d -> %d, controles %d -> %d, perdus %d'
                       % (r['avant']['os'], r['apres']['os'],
                          r['avant']['controles'], r['apres']['controles'],
                          len(r['controles_perdus'])))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'rebranchement.json').write_text(json.dumps(r, indent=1),
                                        encoding='utf-8')
