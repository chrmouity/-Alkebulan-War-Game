"""Courbe reelle du bassin et du pied qui balaie, image par image."""
import unreal, json
from pathlib import Path

mesh = unreal.load_asset('/Game/Fighters/BP/SK_BurnPantheraV4')
opts = unreal.AnimPoseEvaluationOptions()
opts.set_editor_property('optional_skeletal_mesh', mesh)
APE, W = unreal.AnimPoseExtensions, unreal.AnimPoseSpaces.WORLD
res = {}
for nom in ('Balayage', 'CoupDeGrace', 'Poing1'):
    a = unreal.load_asset(
        '/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_' + nom)
    n = int(round(a.get_play_length() * 30.0)) + 1
    lignes = []
    for f in range(n):
        p = APE.get_anim_pose_at_time(a, f / 30.0, opts)
        def t(o):
            return APE.get_bone_pose(p, o, W).translation
        h, pd, pg = t('Hips'), t('RightFoot'), t('LeftFoot')
        md = t('RightHand')
        lignes.append('f%-3d bassin %6.1f | piedD %6.1f ecart %5.1f | piedG %6.1f'
                      ' | mainD z %6.1f' %
                      (f, h.z, pd.z, ((pd.x - h.x) ** 2 + (pd.y - h.y) ** 2) ** .5,
                       pg.z, md.z))
    res[nom] = lignes
unreal.log_warning('AWG_COURBE ' + json.dumps(res))
Path(r'C:\Users\chris\AppData\Local\Temp\claude'
     r'\C--Users-chris-Downloads-cecado-drive'
     r'\2e88ba6b-92bf-4dc7-aa3b-e009c81d4691\scratchpad\courbe.txt').write_text(
    '\n'.join(k + '\n  ' + '\n  '.join(v) for k, v in res.items()))
