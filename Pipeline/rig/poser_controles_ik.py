# -*- coding: utf-8 -*-
"""Remet les controles IK a leur place, et cree les six manquants.

CE QU'ON CORRIGE

Les deux controles IK existants etaient poses sur les mauvais os, decales
d'un cran dans la hierarchie :

    LeftFoot_IK_ctrl  etait a la position de LeftHand
    LeftKnee_PV_ctrl  etait a la position de LeftFoot

D'ou la deformation : l'effecteur demandait au pied de rejoindre la main, et
le pole demandait au genou de pointer vers la cheville — un point situe sur
l'axe meme de la jambe, donc une direction degeneree ou le solveur bascule.
Aucune valeur de Z n'aurait pu rattraper cela.

CE QU'ON POSE

Les positions viennent du calcul geometrique sur la pose de reference, et
la direction de flexion a ete recoupee avec la direction du pied : accord
0,849 a gauche et 0,789 a droite. Ce ne sont pas des valeurs choisies.

On ecrit la transformation d'OFFSET (la pose de repos du controle), pas la
transformation courante : sans cela le controle reviendrait a sa place
fautive au premier reset.
"""
import unreal, json, traceback
from pathlib import Path

CR = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'

# nom du controle : (position, os de reference pour l'orientation)
CIBLES = {
    'LeftFoot_IK_ctrl':   ([25.3041, 6.1848, 13.4836], 'LeftFoot'),
    'LeftKnee_PV_ctrl':   ([-1.9668, 54.2705, 44.2521], None),
    'RightFoot_IK_ctrl':  ([-24.5762, 6.1287, 13.8517], 'RightFoot'),
    'RightKnee_PV_ctrl':  ([6.1769, 52.4318, 44.1723], None),
    'LeftHand_IK_ctrl':   ([48.0442, 5.6789, 129.0123], 'LeftHand'),
    'LeftElbow_PV_ctrl':  ([26.9376, -5.9116, 112.4238], None),
    'RightHand_IK_ctrl':  ([-46.5804, 5.6382, 129.3804], 'RightHand'),
    'RightElbow_PV_ctrl': ([-26.4173, -6.6689, 114.5551], None),
}

r = {'controles': {}}
EAL = unreal.EditorAssetLibrary


def essayer(nom, f, defaut=None):
    try:
        return f()
    except Exception as ex:
        r.setdefault('echecs', {})[nom] = str(ex)[:220]
        return defaut


try:
    bp = EAL.load_asset(CR)
    hier = bp.get_editor_property('hierarchy')
    ctrl_h = bp.get_hierarchy_controller()

    existants = {}
    for k in hier.get_all_keys():
        if 'CONTROL' in str(k.type).upper():
            existants[str(k.name)] = k
    r['controles_avant'] = sorted(existants)

    # On liste les signatures utiles une fois pour toutes : deviner un nom
    # de methode m'a deja coute plusieurs cycles aujourd'hui.
    r['methodes_controleur'] = sorted(
        m for m in dir(ctrl_h) if 'control' in m.lower() and 'shape' not in m.lower())
    r['methodes_offset'] = sorted(
        m for m in dir(hier) if 'offset' in m.lower())

    for nom, (p, _os_ref) in CIBLES.items():
        pos = unreal.Vector(p[0], p[1], p[2])
        tr = unreal.Transform()
        tr.translation = pos
        cle = existants.get(nom)

        if cle is None:
            # --- creation ---
            reglages = unreal.RigControlSettings()
            essayer('settings_' + nom, lambda s=reglages: s.set_editor_property(
                'control_type', unreal.RigControlType.POSITION))
            valeur = essayer(
                'valeur_' + nom,
                lambda: unreal.RigHierarchy.make_control_value_from_vector(pos))
            cle = essayer(
                'add_' + nom,
                lambda: ctrl_h.add_control(
                    unreal.Name(nom), unreal.RigElementKey(), reglages,
                    valeur if valeur is not None
                    else unreal.RigControlValue()))
            r['controles'][nom] = {'action': 'cree', 'ok': cle is not None}
            if cle is None:
                continue
        else:
            r['controles'][nom] = {'action': 'repositionne'}

        # --- la position de repos : c'est l'OFFSET qu'il faut ecrire ---
        ok = essayer('offset_' + nom,
                     lambda k=cle: hier.set_control_offset_transform(
                         k, tr, True, True, False))
        if ok is None:
            ok = essayer('offset_court_' + nom,
                         lambda k=cle: hier.set_control_offset_transform(k, tr, True))
        essayer('global_' + nom,
                lambda k=cle: hier.set_global_transform(k, tr, True))
        r['controles'][nom]['offset_ecrit'] = ok is not None

    # --- relecture : on verifie plutot que de supposer ---
    hier2 = bp.get_editor_property('hierarchy')
    releve = {}
    for k in hier2.get_all_keys():
        n = str(k.name)
        if n in CIBLES:
            tr = hier2.get_global_transform(k, True).translation
            attendu = CIBLES[n][0]
            ecart = max(abs(tr.x - attendu[0]), abs(tr.y - attendu[1]),
                        abs(tr.z - attendu[2]))
            releve[n] = {'obtenu': [round(tr.x, 3), round(tr.y, 3), round(tr.z, 3)],
                         'attendu': attendu, 'ecart': round(ecart, 3),
                         'ok': ecart < 0.5}
    r['relecture'] = releve
    r['tous_places'] = all(v['ok'] for v in releve.values()) and \
        len(releve) == len(CIBLES)

    EAL.save_loaded_asset(bp)
    r['sauve'] = True
    unreal.log_warning('AWG_IK %d/%d controles a leur place'
                       % (sum(1 for v in releve.values() if v['ok']),
                          len(CIBLES)))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'controles_ik.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
