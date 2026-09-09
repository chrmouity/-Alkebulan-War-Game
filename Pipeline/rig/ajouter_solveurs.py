# -*- coding: utf-8 -*-
"""Ajoute les trois solveurs IK manquants, sur le modele de celui qui existe.

LE MODELE RELEVE

    RigUnit_TwoBoneIKSimplePerItem
      ItemA        = Bone LeftUpLeg
      ItemB        = Bone LeftLeg
      EffectorItem = Bone LeftFoot
      Effector     <- GetTransform(Control LeftFoot_IK_ctrl, GlobalSpace).Transform
      PoleVector   <- GetTransform(Control LeftKnee_PV_ctrl, GlobalSpace)
                        .Transform.Translation
      PoleVectorKind = Location
      PrimaryAxis = (1,0,0)   SecondaryAxis = (0,1,0)
      bPropagateToChildren = True   bEnableStretch = False

L'AXE PRIMAIRE NE SE RECOPIE PAS LES YEUX FERMES

(1,0,0) est la convention Epic. Ce squelette vient de Meshy et Chris a
explicitement demande de ne rien supposer. On MESURE donc, pour chaque
chaine, la direction de l'os enfant exprimee dans le repere local du
parent : c'est cela, l'axe primaire. Si la mesure contredit (1,0,0), on
suit la mesure — y compris pour le solveur existant, qu'on corrige.

ORDRE D'EXECUTION : les nouveaux solveurs se chainent APRES l'existant,
donc apres tous les Set Transform. Les controles FK posent la pose, les
solveurs IK ont le dernier mot. C'est l'ordre deja en place, on le prolonge.
"""
import unreal, json, traceback
from pathlib import Path

CR = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'
STRUCT_IK = '/Script/ControlRig.RigUnit_TwoBoneIKSimplePerItem'
STRUCT_GET = '/Script/ControlRig.RigUnit_GetTransform'

# etiquette, ItemA, ItemB, Effecteur, controle effecteur, controle pole
CHAINES = [
    ('jambe_D', 'RightUpLeg', 'RightLeg', 'RightFoot',
     'RightFoot_IK_ctrl', 'RightKnee_PV_ctrl'),
    ('bras_G', 'LeftArm', 'LeftForeArm', 'LeftHand',
     'LeftHand_IK_ctrl', 'LeftElbow_PV_ctrl'),
    ('bras_D', 'RightArm', 'RightForeArm', 'RightHand',
     'RightHand_IK_ctrl', 'RightElbow_PV_ctrl'),
]

r = {'axes': {}, 'crees': {}}


def essayer(nom, f, defaut=None):
    try:
        return f()
    except Exception as ex:
        r.setdefault('echecs', {})[nom] = str(ex)[:220]
        return defaut


try:
    bp = unreal.EditorAssetLibrary.load_asset(CR)
    hier = bp.get_editor_property('hierarchy')
    modele = bp.get_all_models()[0]
    ctrl = bp.get_controller(modele)
    assert ctrl is not None, 'controleur du graphe introuvable'

    cles = {}
    for k in hier.get_all_keys():
        cles[(str(k.type).upper(), str(k.name))] = k

    def os_cle(nom):
        for (t, n), k in cles.items():
            if 'BONE' in t and n == nom:
                return k
        return None

    # --- MESURE DE L'AXE PRIMAIRE ---
    # La translation locale de l'os enfant, dans le repere de son parent,
    # pointe le long du parent. C'est la definition de l'axe primaire.
    def axe_primaire(parent, enfant):
        ke = os_cle(enfant)
        if ke is None:
            return None
        loc = hier.get_local_transform(ke, True).translation
        v = unreal.Vector(loc.x, loc.y, loc.z)
        n = v.length()
        if n < 1e-6:
            return None
        v = v / n
        # on arrondit vers l'axe dominant : un axe primaire est un axe
        return [round(v.x, 3), round(v.y, 3), round(v.z, 3)]

    toutes = [('jambe_G', 'LeftUpLeg', 'LeftLeg')] + \
             [(e, a, b) for e, a, b, _, _, _ in CHAINES]
    for etq, a, b in toutes:
        r['axes'][etq] = axe_primaire(a, b)
    # L'axe dominant partage par toutes les chaines : c'est lui qu'on pose.
    dominants = []
    for v in r['axes'].values():
        if not v:
            continue
        i = max(range(3), key=lambda j: abs(v[j]))
        dominants.append((i, 1.0 if v[i] > 0 else -1.0))
    if dominants:
        i0, s0 = dominants[0]
        coherent = all(d == dominants[0] for d in dominants)
        axe = [0.0, 0.0, 0.0]
        axe[i0] = s0
        r['axe_primaire_mesure'] = axe
        r['axe_coherent_entre_membres'] = coherent
    else:
        r['axe_primaire_mesure'] = [1.0, 0.0, 0.0]
        r['axe_coherent_entre_membres'] = False
    ax = r['axe_primaire_mesure']
    # axe secondaire : un perpendiculaire franc, different du primaire
    sec = [0.0, 0.0, 0.0]
    sec[(max(range(3), key=lambda j: abs(ax[j])) + 1) % 3] = 1.0
    r['axe_secondaire'] = sec
    unreal.log_warning('AWG_AXE mesure %s (coherent=%s), secondaire %s'
                       % (ax, r['axe_coherent_entre_membres'], sec))

    def vec(v):
        return '(X=%.6f,Y=%.6f,Z=%.6f)' % (v[0], v[1], v[2])

    # --- dernier noeud de la chaine d'execution ---
    dernier = None
    for n in modele.get_nodes():
        if 'TwoBoneIK' in str(n.get_node_path()):
            dernier = n
    assert dernier is not None, 'solveur existant introuvable'
    r['chaine_depart'] = str(dernier.get_node_path())

    # --- on corrige aussi l'axe du solveur existant si la mesure differe ---
    essayer('axe_existant', lambda: ctrl.set_pin_default_value(
        '%s.PrimaryAxis' % dernier.get_node_path(), vec(ax), True))
    essayer('axe2_existant', lambda: ctrl.set_pin_default_value(
        '%s.SecondaryAxis' % dernier.get_node_path(), vec(sec), True))

    y = 3494.0
    for etq, a, b, eff, ctrl_eff, ctrl_pv in CHAINES:
        y += 420.0
        infos = {}

        get_eff = essayer('get_eff_' + etq, lambda: ctrl.add_unit_node_from_struct_path(
            STRUCT_GET, 'Execute', unreal.Vector2D(-1100.0, y), ''))
        get_pv = essayer('get_pv_' + etq, lambda: ctrl.add_unit_node_from_struct_path(
            STRUCT_GET, 'Execute', unreal.Vector2D(-1100.0, y + 190.0), ''))
        ik = essayer('ik_' + etq, lambda: ctrl.add_unit_node_from_struct_path(
            STRUCT_IK, 'Execute', unreal.Vector2D(-465.0, y), ''))
        if None in (get_eff, get_pv, ik):
            infos['erreur'] = 'creation refusee'
            r['crees'][etq] = infos
            continue

        pe, pp, pi = (str(get_eff.get_node_path()), str(get_pv.get_node_path()),
                      str(ik.get_node_path()))
        infos['noeuds'] = [pe, pp, pi]

        # lectures des controles, en espace GLOBAL comme le modele
        for noeud, nom_ctrl in ((pe, ctrl_eff), (pp, ctrl_pv)):
            essayer('item_' + nom_ctrl, lambda n=noeud, c=nom_ctrl:
                    ctrl.set_pin_default_value(
                        '%s.Item' % n, '(Type=Control,Name="%s")' % c, True))
            essayer('space_' + nom_ctrl, lambda n=noeud:
                    ctrl.set_pin_default_value('%s.Space' % n, 'GlobalSpace', True))
            essayer('init_' + nom_ctrl, lambda n=noeud:
                    ctrl.set_pin_default_value('%s.bInitial' % n, 'False', True))

        # le solveur
        for broche, valeur in (
                ('ItemA', '(Type=Bone,Name="%s")' % a),
                ('ItemB', '(Type=Bone,Name="%s")' % b),
                ('EffectorItem', '(Type=Bone,Name="%s")' % eff),
                ('PoleVectorKind', 'Location'),
                ('PrimaryAxis', vec(ax)),
                ('SecondaryAxis', vec(sec)),
                ('SecondaryAxisWeight', '1.000000'),
                ('bEnableStretch', 'False'),
                ('bPropagateToChildren', 'True'),
                ('Weight', '1.000000')):
            essayer('pin_%s_%s' % (etq, broche), lambda br=broche, v=valeur:
                    ctrl.set_pin_default_value('%s.%s' % (pi, br), v, True))

        # liens de donnees
        infos['lien_effecteur'] = essayer(
            'lien_eff_' + etq,
            lambda: ctrl.add_link('%s.Transform' % pe, '%s.Effector' % pi)) is not None
        infos['lien_pole'] = essayer(
            'lien_pv_' + etq,
            lambda: ctrl.add_link('%s.Transform.Translation' % pp,
                                  '%s.PoleVector' % pi)) is not None
        # lien d'execution : on prolonge la chaine
        infos['lien_exec'] = essayer(
            'lien_exec_' + etq,
            lambda d=dernier: ctrl.add_link(
                '%s.ExecutePin' % d.get_node_path(),
                '%s.ExecutePin' % pi)) is not None
        dernier = ik
        r['crees'][etq] = infos
        unreal.log_warning('AWG_IK3 %s : eff=%s pole=%s exec=%s'
                           % (etq, infos['lien_effecteur'], infos['lien_pole'],
                              infos['lien_exec']))

    unreal.EditorAssetLibrary.save_loaded_asset(bp)
    r['sauve'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'solveurs_ajoutes.json').write_text(json.dumps(r, indent=1),
                                           encoding='utf-8')
