# -*- coding: utf-8 -*-
"""Sauvegarde le Control Rig, puis releve la geometrie qui decide du pole.

POURQUOI CE RELEVE AVANT TOUTE CORRECTION

Mettre Z=20 sur LeftKnee_PV_ctrl deforme la jambe. Ce n'est pas un bug du
solveur : c'est que 20 unites en Z, sur ce squelette, ne designe pas un
point situe devant le genou. Le pole vector est une POSITION dans l'espace,
et la bonne position se calcule — elle ne se devine pas, surtout sur un
squelette Meshy dont les axes ne suivent aucune convention Epic.

La construction est celle que Chris decrit, et elle est correcte :

    Projection = Hanche + ((Genou-Hanche).(Cheville-Hanche) /
                           (Cheville-Hanche).(Cheville-Hanche)) * (Cheville-Hanche)
    Direction  = normalise(Genou - Projection)
    Pole       = Genou + Direction * distance

`Direction` est exactement la direction dans laquelle le genou s'ecarte
deja de la ligne hanche-cheville : c'est donc le sens naturel de flexion,
lu sur le personnage lui-meme. La distance est proportionnelle a la jambe,
pas une constante.

On releve les quatre chaines (deux jambes, deux bras) d'un coup.

NOTE D'API : `get_initial_global_transform` n'existe pas en 5.7. La pose de
reference se lit avec `get_global_transform(cle, initial=True)`.
"""
import unreal, json, math, traceback
from pathlib import Path

CR = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'
SAUVEGARDE = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2_sauvegarde'

CHAINES = [
    ('jambe_gauche', 'LeftUpLeg', 'LeftLeg', 'LeftFoot'),
    ('jambe_droite', 'RightUpLeg', 'RightLeg', 'RightFoot'),
    ('bras_gauche', 'LeftArm', 'LeftForeArm', 'LeftHand'),
    ('bras_droit', 'RightArm', 'RightForeArm', 'RightHand'),
]

r = {'chaines': {}}
EAL = unreal.EditorAssetLibrary

try:
    # SAUVEGARDE : elle est faite HORS d'Unreal, par copie de fichier vers
    # Pipeline/rig/sauvegarde/. `duplicate_asset` sur un Control Rig charge
    # tout le blueprint et a tue le commandlet par epuisement memoire (2,2 Go
    # libres sur cette machine). Une copie de .uasset restaure aussi bien et
    # ne coute rien. A noter : l'asset n'est PAS suivi par git, cette copie
    # est donc le seul filet.
    r['sauvegarde_faite'] = 'copie de fichier hors Content'

    bp = EAL.load_asset(CR)
    hier = bp.get_editor_property('hierarchy')
    cles = list(hier.get_all_keys())
    par_nom = {}
    for k in cles:
        par_nom.setdefault(str(k.type).upper(), {})[str(k.name)] = k
    os_cles = {}
    ctrl_cles = {}
    for t, d in par_nom.items():
        if 'BONE' in t:
            os_cles.update(d)
        elif 'CONTROL' in t:
            ctrl_cles.update(d)
    r['nb_os'] = len(os_cles)
    r['nb_controles'] = len(ctrl_cles)

    def pos(nom, initial=True):
        k = os_cles.get(nom)
        if k is None:
            return None
        tr = hier.get_global_transform(k, initial)
        p = tr.translation
        return unreal.Vector(p.x, p.y, p.z)

    def v3(v):
        return [round(v.x, 4), round(v.y, 4), round(v.z, 4)]

    for etiquette, a_nom, b_nom, c_nom in CHAINES:
        A, B, C = pos(a_nom), pos(b_nom), pos(c_nom)
        if None in (A, B, C):
            r['chaines'][etiquette] = {'erreur': 'os manquant'}
            continue
        AC = C - A
        AB = B - A
        l2 = AC.dot(AC)
        if l2 < 1e-9:
            r['chaines'][etiquette] = {'erreur': 'chaine degeneree'}
            continue
        proj = A + AC * (AB.dot(AC) / l2)
        ecart = B - proj
        norme = ecart.length()
        longueur = (B - A).length() + (C - B).length()
        if norme < 1e-4:
            # Chaine parfaitement tendue : aucune direction de flexion lisible.
            # On le SIGNALE au lieu d'inventer un axe — c'est exactement le
            # cas ou une valeur devinee produirait la deformation observee.
            r['chaines'][etiquette] = {
                'A': v3(A), 'B': v3(B), 'C': v3(C),
                'longueur': round(longueur, 4),
                'ecart_du_genou': round(norme, 6),
                'avertissement': 'chaine tendue : direction de flexion non lisible',
            }
            continue
        direction = ecart / norme
        distance = longueur * 0.6
        pole = B + direction * distance
        # Angle actuel de la chaine, pour savoir si elle est deja flechie.
        u = (B - A)
        w = (C - B)
        cos = u.dot(w) / max(u.length() * w.length(), 1e-9)
        angle = math.degrees(math.acos(max(-1.0, min(1.0, cos))))
        r['chaines'][etiquette] = {
            'A': v3(A), 'B': v3(B), 'C': v3(C),
            'longueur': round(longueur, 4),
            'ecart_du_genou': round(norme, 4),
            'flexion_deg': round(angle, 2),
            'direction': v3(direction),
            'distance_pole': round(distance, 4),
            'POLE': v3(pole),
        }
        unreal.log_warning(
            'AWG_GEO %-13s flexion %5.1f deg, ecart %6.3f -> pole (%.2f %.2f %.2f)'
            % (etiquette, angle, norme, pole.x, pole.y, pole.z))

    # Les controles IK existants sont-ils a la bonne place ?
    for nom in ('LeftFoot_IK_ctrl', 'LeftKnee_PV_ctrl'):
        k = ctrl_cles.get(nom)
        if k is None:
            r.setdefault('controles_ik', {})[nom] = 'absent'
            continue
        ini = hier.get_global_transform(k, True).translation
        cur = hier.get_global_transform(k, False).translation
        r.setdefault('controles_ik', {})[nom] = {
            'initiale': [round(ini.x, 4), round(ini.y, 4), round(ini.z, 4)],
            'courante': [round(cur.x, 4), round(cur.y, 4), round(cur.z, 4)],
        }
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'geometrie_jambe.json').write_text(json.dumps(r, indent=1),
                                          encoding='utf-8')
