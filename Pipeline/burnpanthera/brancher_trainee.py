"""Rebranche ses huit trainees sur le notify qui les fait VOYAGER.

Le notify standard (AnimNotifyState_TimedNiagaraEffect) attache l'effet au
socket. Mesure du 07/09 : les trainees du pack crachent a la distance
parcourue, et attachees a un os elles ne parcourent rien.

      attachee au socket : Trail 1, Splashes 0, Debris 0, Fire 0
      deplacee en monde  : Trail 21, Splashes 17, Debris 24, Fire 29

UAWGLimbTrailNotify pose l'effet LIBRE et lui donne la position du socket a
chaque image. L'effet n'heritant plus de l'echelle de l'os (facteur 104,69),
l'echelle se regle enfin en unites franches.

Fenetres inchangees (elles sont calees sur les images du script Blender) et
poses revalidees avant sauvegarde : ce script ne touche ni aux os ni aux
timings.
"""
import unreal, json, traceback
from pathlib import Path

P = Path(unreal.Paths.project_dir()).resolve()
out = P / 'Saved' / 'BurnPantheraMagmaAudit'
AL, EAL = unreal.AnimationLibrary, unreal.EditorAssetLibrary
DOSSIER = '/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_'
SYS = '/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail'
PISTE = 'AWG_Magma'
# Essais du 07/09 : ni 2,2/3,0 ni 9,0/12,0 ne rendent la trainee lisible
# dans mes captures, alors que 18 a 36 particules sont bien mesurees. Ce
# n'est donc ni la taille ni l'intensite. On revient a une echelle sobre,
# coherente avec la taille d'un membre, en attendant le verdict en jeu.
ECH_MAIN, ECH_PIED = 2.5, 3.5

# clip : (os, image de debut, image de fin) — inchange depuis l'integration
PROFILS = {
    'FrappeMagma1': ('RightFoot', 3, 10),
    'FrappeMagma2': ('LeftFoot', 3, 11),
    'FrappeMagma3': ('RightFoot', 4, 12),
    'EruptionFinale': ('RightFoot', 4, 16),
    'Poing1': ('LeftHand', 3, 10),
    'Poing2': ('RightHand', 3, 10),
    'Balayage': ('RightFoot', 4, 12),
    'CoupDeGrace': ('RightHand', 4, 13),
}
r = {'clips': {}}


def poses(a, mesh):
    o = unreal.AnimPoseEvaluationOptions()
    o.optional_skeletal_mesh = mesh
    return [[str(unreal.AnimPoseExtensions.get_bone_pose(
        unreal.AnimPoseExtensions.get_anim_pose_at_time(a, t, o), b,
        unreal.AnimPoseSpaces.WORLD))
        for b in ('Hips', 'Head', 'RightFoot', 'LeftFoot',
                  'RightHand', 'LeftHand')]
        for t in (0, a.get_play_length() * .5, a.get_play_length())]


try:
    mesh = unreal.load_asset('/Game/Fighters/BP/SK_BurnPantheraV4')
    fx = unreal.load_asset(SYS)
    assert fx, 'systeme introuvable'
    cls = unreal.load_class(
        None, '/Script/Alkebulan_War_Game.AWGLimbTrailNotify')
    assert cls, 'classe de notify introuvable — le module est-il compile ?'

    for nom, (os_, debut, fin) in PROFILS.items():
        a = unreal.load_asset(DOSSIER + nom)
        assert a, nom
        avant = poses(a, mesh)

        # on retire les anciennes trainees, quelle que soit leur classe
        retires = 0
        for ev in list(AL.get_animation_notify_events(a)):
            n = ev.notify_state_class
            if n and n.get_name().startswith('AWG_Magma_'):
                retires += 1
        if retires:
            AL.remove_animation_notify_events_by_track(a, PISTE)

        if PISTE not in [str(x) for x in AL.get_animation_notify_track_names(a)]:
            AL.add_animation_notify_track(a, PISTE)

        # Nom UNIQUE : retirer l'evenement ne detruit pas l'objet notify, qui
        # reste porte par le clip. Reutiliser 'AWG_Magma_Trail' avec une autre
        # classe fait tomber l'editeur (fatal UObjectGlobals, mesure du 07/09).
        # Le prefixe reste 'AWG_Magma_' : c'est lui que le C++ reconnait.
        note = unreal.new_object(cls, outer=a, name='AWG_Magma_Trail_' + nom)
        note.set_editor_property('effet', fx)
        note.set_editor_property('socket', unreal.Name(os_))
        note.set_editor_property(
            'echelle', ECH_MAIN if 'Hand' in os_ else ECH_PIED)
        AL.add_animation_notify_state_event_object(
            a, debut / 30.0, (fin - debut) / 30.0, note, PISTE)

        assert poses(a, mesh) == avant, 'poses modifiees sur ' + nom
        assert EAL.save_loaded_asset(a)
        r['clips'][nom] = {'os': os_, 'debut_img': debut, 'fin_img': fin,
                           'anciens_retires': retires,
                           'echelle': ECH_MAIN if 'Hand' in os_ else ECH_PIED}
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

(out / 'trainee.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_TRAINEE ' + str(r.get('saved', r.get('error'))))
