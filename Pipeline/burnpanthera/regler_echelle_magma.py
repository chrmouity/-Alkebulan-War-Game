"""Echelle des rubans magma : la mesure, pas l'estimation.

Releve PIE du 07/09 (Saved/BurnPantheraMagmaAudit/pie.json) : les rubans
rendaient a 0,2303 en monde pour les mains et 0,3141 pour les pieds, alors
que les notifies portaient 0,0022 et 0,003. Le facteur d'heritage reel des
os est donc 104,69 — et non 100. A cette taille le ruban se reduisait a
quelques etincelles (captures magma_*.png du 07/09 10:17).

On vise une taille de rendu utile. Premiere passe a 0,80 / 1,20 : mesure
correcte mais trainee illisible en jeu — la lame du pack est autoree pour le
balayage d'une grande arme, pas pour un poignet. Passe suivante 2,60 pour un
poing et 3,60 pour un pied, les jambes portant ses coups signature. Monter
l'echelle ne risque plus le carre noir depuis que tous ses renderers sont
additifs (voir creer_materiau_magma.py).

N'importe rien, ne touche ni aux os ni aux fenetres : seule l'echelle du
notify change. Les poses sont revalidees avant sauvegarde.
"""
import unreal, json, traceback
from pathlib import Path

P = Path(unreal.Paths.project_dir()).resolve()
out = P / 'Saved' / 'BurnPantheraMagmaAudit'
AL, EAL = unreal.AnimationLibrary, unreal.EditorAssetLibrary

FACTEUR = 104.69            # mesure PIE : 0.230318 / 0.0022
CIBLE_MAIN, CIBLE_PIED = 2.60, 3.60
CLIPS = ['FrappeMagma1', 'FrappeMagma2', 'FrappeMagma3', 'EruptionFinale',
         'Poing1', 'Poing2', 'Balayage', 'CoupDeGrace']
r = {'facteur_mesure': FACTEUR, 'clips': {}}


def poses(a, mesh):
    o = unreal.AnimPoseEvaluationOptions()
    o.optional_skeletal_mesh = mesh
    return [[str(unreal.AnimPoseExtensions.get_bone_pose(
        unreal.AnimPoseExtensions.get_anim_pose_at_time(a, t, o), b,
        unreal.AnimPoseSpaces.WORLD))
        for b in ['Hips', 'Head', 'RightFoot', 'LeftFoot',
                  'RightHand', 'LeftHand']]
        for t in [0, a.get_play_length() * .5, a.get_play_length()]]


try:
    mesh = unreal.load_asset('/Game/Fighters/BP/SK_BurnPantheraV4')
    for nom in CLIPS:
        a = unreal.load_asset(
            '/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_' + nom)
        assert a, nom
        avant = poses(a, mesh)
        touche = None
        for ev in AL.get_animation_notify_events(a):
            n = ev.notify_state_class
            if not n or not n.get_name().startswith('AWG_Magma_'):
                continue
            socket = str(n.get_editor_property('socket_name'))
            cible = CIBLE_MAIN if 'Hand' in socket else CIBLE_PIED
            v = cible / FACTEUR
            n.set_editor_property('scale', unreal.Vector(v, v, v))
            touche = {'socket': socket, 'echelle_notify': round(v, 6),
                      'rendu_attendu': cible}
        assert touche, 'notify magma introuvable sur ' + nom
        assert poses(a, mesh) == avant, 'poses modifiees sur ' + nom
        assert EAL.save_loaded_asset(a)
        r['clips'][nom] = touche
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])
(out / 'echelle.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_ECHELLE ' + json.dumps(r))
