# -*- coding: utf-8 -*-
"""Anime Meyo A LA MAIN dans Blender : clips originaux de kunoichi de l'eau.

Les clips retargetes de Manny/Kwang sont techniquement sains mais generiques.
Ici on compose des chorégraphies sur son rig V6 (54 os), par poses clefs :

  MEY_LameEau  : lancer de lame d'eau — armé du bras arriere, fouette
                 diagonal du bras avant, hanches engagees, paume ouverte.
  MEY_VortexEau: vrille complete sur place, bras qui montent en spirale —
                 l'appel du vortex. La rotation se fait en espace MONDE
                 (axe Z) pour ne pas dependre des axes locaux du bassin.

Interpolation BEZIER avec ease-in/out : la fluidite Suiton vient des courbes,
pas seulement des poses.
"""
import sys, os, math, bpy
from mathutils import Euler

def dire(m):
    print("AWG_CA " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
RIG, OUT = a[0], a[1]

FPS = 30
DOIGTS = ("Thumb", "Index", "Middle", "Ring", "Pinky")


def charger():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=RIG)
    arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
        bpy.data.objects.remove(o, do_unlink=True)   # export armature seule
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm


def poser(arm, frame, poses, doigts=None):
    """poses : {os: (rx, ry, rz) en degres, rotations locales}."""
    for nom, (rx, ry, rz) in poses.items():
        pb = arm.pose.bones.get(nom)
        if not pb:
            continue
        pb.rotation_euler = Euler((math.radians(rx), math.radians(ry),
                                   math.radians(rz)), "XYZ")
        pb.keyframe_insert("rotation_euler", frame=frame)
    if doigts is not None:
        for pb in arm.pose.bones:
            if any(d in pb.name for d in DOIGTS):
                pb.rotation_euler = Euler((math.radians(doigts), 0, 0), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=frame)


def descendre(arm, frame, dz):
    """Le bassin descend (flexion) : translation locale, en metres."""
    pb = arm.pose.bones.get("Hips")
    if pb:
        pb.location.z = dz
        pb.keyframe_insert("location", frame=frame)


def adoucir(arm):
    act = arm.animation_data.action
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "EASE_IN_OUT"


def exporter(arm, nom, d, f):
    act = arm.animation_data.action
    act.name = nom
    act.use_fake_user = True
    adoucir(arm)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = d, f
    bpy.context.scene.render.fps = FPS
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    chemin = "%s/%s.fbx" % (OUT, nom)
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
        object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
        bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
    dire("EXPORT %s (%d octets)" % (nom, os.path.getsize(chemin)))


# ============================ MEY_LameEau ====================================
arm = charger()
# garde : appui arriere, bras droit arme derriere, paume gauche en garde
poser(arm, 1, {
    "Hips": (0, -18, 0), "Spine": (4, -12, 0), "Spine01": (3, -8, 0),
    "Spine02": (2, -6, 0), "neck": (-4, 14, 0), "Head": (-3, 10, 0),
    "RightShoulder": (0, 0, -8), "RightArm": (-18, -10, -58),
    "RightForeArm": (-12, 0, -96), "RightHand": (-14, 0, 0),
    "LeftShoulder": (0, 0, 6), "LeftArm": (-8, 6, 44),
    "LeftForeArm": (-6, 0, 58), "LeftHand": (-8, 0, 0),
    "RightUpLeg": (-8, 0, -6), "RightLeg": (14, 0, 0),
    "LeftUpLeg": (6, 0, 8), "LeftLeg": (10, 0, 0),
}, doigts=-10)
descendre(arm, 1, 0.0)
# armé profond : le buste se visse, le bras droit remonte
poser(arm, 9, {
    "Hips": (0, -34, 0), "Spine": (6, -16, 0), "Spine01": (5, -12, 0),
    "Spine02": (3, -8, 0), "neck": (-5, 22, 0), "Head": (-4, 14, 0),
    "RightArm": (-64, -18, -74), "RightForeArm": (-30, 0, -108),
    "RightHand": (-20, 0, 0),
    "LeftArm": (-6, 8, 52), "LeftForeArm": (-4, 0, 66),
    "RightLeg": (22, 0, 0), "LeftLeg": (16, 0, 0),
}, doigts=-6)
descendre(arm, 9, -0.06)
# FOUET : hanches liberees, le bras droit fauche en diagonale, paume ouverte
poser(arm, 15, {
    "Hips": (0, 26, 0), "Spine": (-4, 18, 0), "Spine01": (-3, 12, 0),
    "Spine02": (-2, 8, 0), "neck": (2, -8, 0), "Head": (2, -6, 0),
    "RightArm": (-38, 22, 64), "RightForeArm": (-6, 0, -18),
    "RightHand": (10, 0, 0),
    "LeftArm": (-14, -6, -38), "LeftForeArm": (-8, 0, 40),
    "RightUpLeg": (10, 0, 6), "RightLeg": (8, 0, 0),
    "LeftUpLeg": (-12, 0, -4), "LeftLeg": (18, 0, 0),
}, doigts=-2)
descendre(arm, 15, -0.03)
# suivi du geste puis retour garde
poser(arm, 22, {
    "Hips": (0, 14, 0), "Spine": (-2, 10, 0), "Spine01": (-2, 6, 0),
    "RightArm": (-22, 12, 34), "RightForeArm": (-10, 0, -34),
    "LeftArm": (-10, 0, 20), "LeftForeArm": (-6, 0, 48),
}, doigts=-14)
descendre(arm, 22, -0.01)
poser(arm, 32, {
    "Hips": (0, -12, 0), "Spine": (3, -8, 0), "Spine01": (2, -6, 0),
    "Spine02": (1, -4, 0), "neck": (-3, 10, 0), "Head": (-2, 8, 0),
    "RightArm": (-16, -8, -48), "RightForeArm": (-10, 0, -84),
    "LeftArm": (-8, 4, 40), "LeftForeArm": (-6, 0, 54),
    "RightLeg": (12, 0, 0), "LeftLeg": (8, 0, 0),
}, doigts=-12)
descendre(arm, 32, 0.0)
exporter(arm, "MEY_LameEau", 1, 32)

# ============================ MEY_VortexEau ==================================
arm = charger()
# depart : accroupie, bras croises bas
poser(arm, 1, {
    "Spine": (14, 0, 0), "Spine01": (10, 0, 0), "Spine02": (6, 0, 0),
    "neck": (-8, 0, 0), "Head": (-6, 0, 0),
    "RightArm": (-24, 0, -20), "RightForeArm": (-40, 0, -70),
    "LeftArm": (-24, 0, 20), "LeftForeArm": (-40, 0, 70),
    "RightUpLeg": (-26, 0, 0), "RightLeg": (38, 0, 0),
    "LeftUpLeg": (-26, 0, 0), "LeftLeg": (38, 0, 0),
}, doigts=-18)
descendre(arm, 1, -0.16)
# la vrille : rotation MONDE autour de Z posee sur le bassin, 3 quarts de tour
pb = arm.pose.bones["Hips"]
for frame, tour in ((1, 0.0), (10, 0.45), (19, 0.80), (27, 1.0)):
    bpy.context.scene.frame_set(frame)
    # oriente le bassin en monde : on compose la rotation Z avec la pose locale
    pb.rotation_euler.y = math.radians(360.0 * tour)   # axe long du bassin
    pb.keyframe_insert("rotation_euler", frame=frame)
# montee : bras qui s'ouvrent en spirale, jambes qui se deploient
poser(arm, 14, {
    "Spine": (6, 0, 0), "Spine01": (4, 0, 0),
    "RightArm": (-52, 0, -46), "RightForeArm": (-20, 0, -40),
    "LeftArm": (-52, 0, 46), "LeftForeArm": (-20, 0, 40),
    "RightUpLeg": (-10, 0, 0), "RightLeg": (16, 0, 0),
    "LeftUpLeg": (-10, 0, 0), "LeftLeg": (16, 0, 0),
}, doigts=-8)
descendre(arm, 14, -0.04)
poser(arm, 27, {
    "Spine": (-6, 0, 0), "Spine01": (-4, 0, 0), "Spine02": (-3, 0, 0),
    "neck": (4, 0, 0), "Head": (4, 0, 0),
    "RightArm": (-96, 0, -64), "RightForeArm": (-8, 0, -16),
    "LeftArm": (-96, 0, 64), "LeftForeArm": (-8, 0, 16),
    "RightUpLeg": (-2, 0, 0), "RightLeg": (6, 0, 0),
    "LeftUpLeg": (-2, 0, 0), "LeftLeg": (6, 0, 0),
}, doigts=-4)
descendre(arm, 27, 0.05)
# retombee en garde
poser(arm, 40, {
    "Spine": (4, 0, 0), "Spine01": (3, 0, 0),
    "RightArm": (-18, 0, -44), "RightForeArm": (-14, 0, -70),
    "LeftArm": (-18, 0, 44), "LeftForeArm": (-14, 0, 70),
    "RightUpLeg": (-8, 0, 0), "RightLeg": (12, 0, 0),
    "LeftUpLeg": (-8, 0, 0), "LeftLeg": (12, 0, 0),
}, doigts=-12)
descendre(arm, 40, 0.0)
pb = arm.pose.bones["Hips"]
pb.rotation_euler.y = math.radians(360.0)
pb.keyframe_insert("rotation_euler", frame=40)
exporter(arm, "MEY_VortexEau", 1, 40)
dire("FIN")
