# -*- coding: utf-8 -*-
"""Deux verifications indispensables avant de corriger le Control Rig.

1. LES OS DU V2 ET DU V5 SONT-ILS AU MEME ENDROIT ?

   Le rig est bati sur SK_BurnPantheraV2, le jeu joue SK_BurnPantheraV5.
   Les 25 noms d'os sont communs, mais des noms identiques ne garantissent
   pas des POSITIONS identiques. Or les positions de pole que je viens de
   calculer viennent de la hierarchie du V2 : si le V5 place ses os
   ailleurs, ces valeurs sont fausses pour le personnage joue.

2. LE POLE DU GENOU EST-IL DU BON COTE ?

   La jambe n'est flechie que de 5,4 degres au repos et le genou ne
   s'ecarte que de 1,88 unite sur 79 de long. La direction de flexion tiree
   de cet ecart est donc fragile — un bruit de rig de deux unites suffirait
   a la retourner, et un pole du mauvais cote plie le genou a l'envers.

   On la recoupe avec une direction independante et robuste : celle du
   PIED. L'orteil est devant la cheville, toujours. Si les deux methodes
   s'accordent, la direction est sure ; sinon on s'arrete.
"""
import unreal, json, math, traceback
from pathlib import Path

CR = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'
V5 = '/Game/Fighters/BP/Candidat/SK_BurnPantheraV5_mains'

r = {}
EAL = unreal.EditorAssetLibrary

try:
    # --- positions dans le Control Rig (donc du V2) ---
    bp = EAL.load_asset(CR)
    hier = bp.get_editor_property('hierarchy')
    os_rig = {}
    for k in hier.get_all_keys():
        if 'BONE' in str(k.type).upper():
            p = hier.get_global_transform(k, True).translation
            os_rig[str(k.name)] = unreal.Vector(p.x, p.y, p.z)
    r['os_rig'] = len(os_rig)

    # --- positions dans le maillage joue ---
    mesh = EAL.load_asset(V5)
    comp = unreal.SkeletalMeshComponent()
    comp.set_skeletal_mesh_asset(mesh)
    os_v5 = {}
    for i in range(comp.get_num_bones()):
        nom = str(comp.get_bone_name(i))
        t = comp.get_socket_transform(
            nom, unreal.RelativeTransformSpace.RTS_COMPONENT)
        p = t.translation
        os_v5[nom] = unreal.Vector(p.x, p.y, p.z)
    r['os_v5'] = len(os_v5)

    ecarts = []
    for nom, p2 in os_rig.items():
        p5 = os_v5.get(nom)
        if p5 is None:
            continue
        ecarts.append(((p2 - p5).length(), nom, [round(c, 3) for c in (p2.x, p2.y, p2.z)],
                       [round(c, 3) for c in (p5.x, p5.y, p5.z)]))
    ecarts.sort(reverse=True)
    r['pire_ecart'] = round(ecarts[0][0], 4) if ecarts else None
    r['os_compares'] = len(ecarts)
    r['pires'] = [[round(e[0], 3), e[1], e[2], e[3]] for e in ecarts[:5]]
    r['geometries_identiques'] = bool(ecarts and ecarts[0][0] < 0.5)
    unreal.log_warning('AWG_VER %d os compares, pire ecart %.4f -> %s'
                       % (len(ecarts), ecarts[0][0] if ecarts else -1,
                          'IDENTIQUES' if r['geometries_identiques'] else 'DIFFERENTS'))

    # --- le pole du genou : deux methodes, on les compare ---
    def P(n):
        return os_rig.get(n)

    for cote in ('Left', 'Right'):
        A, B, C = P(cote + 'UpLeg'), P(cote + 'Leg'), P(cote + 'Foot')
        T = P(cote + 'ToeBase')
        if None in (A, B, C):
            continue
        AC = C - A
        proj = A + AC * ((B - A).dot(AC) / max(AC.dot(AC), 1e-9))
        dir_flexion = (B - proj)
        norme = dir_flexion.length()
        dir_flexion = dir_flexion / max(norme, 1e-9)

        # methode independante : la direction du pied, projetee hors de l'axe
        # de la jambe. L'orteil est devant la cheville, par construction.
        info = {'ecart_genou': round(norme, 4),
                'direction_flexion': [round(c, 4) for c in
                                      (dir_flexion.x, dir_flexion.y, dir_flexion.z)]}
        if T is not None:
            avant_pied = T - C
            axe = AC / max(AC.length(), 1e-9)
            avant = avant_pied - axe * avant_pied.dot(axe)
            n2 = avant.length()
            if n2 > 1e-6:
                avant = avant / n2
                accord = dir_flexion.dot(avant)
                info['direction_pied'] = [round(c, 4) for c in
                                          (avant.x, avant.y, avant.z)]
                info['accord'] = round(accord, 4)
                info['verdict'] = ('ACCORD' if accord > 0.3 else
                                   ('DESACCORD' if accord < -0.3 else 'AMBIGU'))
        longueur = (B - A).length() + (C - B).length()
        pole = B + dir_flexion * (longueur * 0.6)
        info['longueur'] = round(longueur, 3)
        info['POLE'] = [round(pole.x, 4), round(pole.y, 4), round(pole.z, 4)]
        info['CIBLE_PIED'] = [round(C.x, 4), round(C.y, 4), round(C.z, 4)]
        r.setdefault('jambes', {})[cote] = info
        unreal.log_warning('AWG_VER %s : flexion vs pied -> %s (%s)'
                           % (cote, info.get('verdict', '?'),
                              info.get('accord', '?')))

    # --- meme chose pour les bras : le coude pointe vers l'arriere ---
    for cote in ('Left', 'Right'):
        A, B, C = P(cote + 'Arm'), P(cote + 'ForeArm'), P(cote + 'Hand')
        if None in (A, B, C):
            continue
        AC = C - A
        proj = A + AC * ((B - A).dot(AC) / max(AC.dot(AC), 1e-9))
        d = (B - proj)
        n = d.length()
        d = d / max(n, 1e-9)
        longueur = (B - A).length() + (C - B).length()
        pole = B + d * (longueur * 0.6)
        r.setdefault('bras', {})[cote] = {
            'ecart_coude': round(n, 4),
            'longueur': round(longueur, 3),
            'POLE': [round(pole.x, 4), round(pole.y, 4), round(pole.z, 4)],
            'CIBLE_MAIN': [round(C.x, 4), round(C.y, 4), round(C.z, 4)],
        }
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'verif_avant_fix.json').write_text(json.dumps(r, indent=1),
                                          encoding='utf-8')
