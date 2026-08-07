# -*- coding: utf-8 -*-
"""Garde de kunoichi pour Meyo : sa nouvelle posture de base.

Reproche mesure : l'idle retargete (Manny) est une station debout detendue,
bras morts. Une maitresse de l'eau en duel se tient PRETE :

  - profil de trois quarts, genoux flechis, bassin bas ;
  - paume gauche tendue vers l'adversaire (le geste de l'eau) ;
  - main droite chambree pres de la hanche, prete a fouetter ;
  - la boucle VIT : respiration du buste, transfert d'appui gauche/droite,
    la paume avant qui ondule, les doigts qui se resserrent et s'ouvrent.

Boucle parfaite : la frame 1 et la derniere partagent la meme pose.
"""
import sys, os, math, bpy
from mathutils import Euler

def dire(m):
    print("AWG_GK " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
RIG, OUT = a[0], a[1]
FPS = 30
DOIGTS = ("Thumb", "Index", "Middle", "Ring", "Pinky")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=RIG)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"

# ---- pose de garde (la base sur laquelle tout oscille) ---------------------
GARDE = {
    "Hips": (0, -24, 0),               # profil trois quarts
    "Spine": (6, -10, 0), "Spine01": (4, -7, 0), "Spine02": (3, -5, 0),
    "neck": (-5, 16, 0), "Head": (-4, 12, 0),      # le regard revient sur l'ennemi
    # paume gauche tendue vers l'adversaire
    "LeftShoulder": (0, 0, 8),
    "LeftArm": (-44, 14, 40), "LeftForeArm": (-18, 0, 52), "LeftHand": (-24, 0, 8),
    # main droite chambree a la hanche
    "RightShoulder": (0, 0, -6),
    "RightArm": (-10, -8, -52), "RightForeArm": (-64, 0, -96), "RightHand": (-10, 0, -6),
    # genoux flechis, appuis ecartes
    "RightUpLeg": (-14, 0, -8), "RightLeg": (24, 0, 0), "RightFoot": (-8, 0, 0),
    "LeftUpLeg": (-10, 0, 10), "LeftLeg": (20, 0, 0), "LeftFoot": (-6, 0, 0),
}
BASSIN_Z = -0.09      # bassin bas : elle est assise dans ses appuis
DOIGT_BASE = -16.0


def cle(frame, mod=None, doigts=DOIGT_BASE, dz=BASSIN_Z):
    """Pose la garde +/- modulations, et keyframe tout."""
    m = dict(GARDE)
    if mod:
        for k, (dx, dy, dzz) in mod.items():
            bx, by, bz = m.get(k, (0, 0, 0))
            m[k] = (bx + dx, by + dy, bz + dzz)
    for nom, (rx, ry, rz) in m.items():
        pb = arm.pose.bones.get(nom)
        if not pb: continue
        pb.rotation_euler = Euler((math.radians(rx), math.radians(ry),
                                   math.radians(rz)), "XYZ")
        pb.keyframe_insert("rotation_euler", frame=frame)
    for pb in arm.pose.bones:
        if any(d in pb.name for d in DOIGTS):
            pb.rotation_euler = Euler((math.radians(doigts), 0, 0), "XYZ")
            pb.keyframe_insert("rotation_euler", frame=frame)
    h = arm.pose.bones.get("Hips")
    if h:
        h.location.z = dz
        h.keyframe_insert("location", frame=frame)


# ---- la boucle : 96 frames = 3.2 s ----------------------------------------
# temps 1 : garde neutre
cle(1)
# temps 24 : inspiration + appui vers l'avant, la paume monte et s'ouvre
cle(24, {
    "Spine": (2, 0, 0), "Spine01": (1.5, 0, 0),
    "LeftArm": (-6, 2, 3), "LeftForeArm": (4, 0, -6), "LeftHand": (-6, 0, 4),
    "RightForeArm": (-5, 0, 4),
    "LeftUpLeg": (-3, 0, 0), "RightLeg": (-4, 0, 0),
}, doigts=-7, dz=BASSIN_Z + 0.015)
# temps 48 : transfert d'appui arriere, la main chambree se resserre
cle(48, {
    "Hips": (0, -4, 0), "Spine": (-1, -2, 0),
    "LeftArm": (4, -2, -4), "LeftForeArm": (-3, 0, 5), "LeftHand": (5, 0, -3),
    "RightArm": (-3, 0, -4), "RightForeArm": (-6, 0, -5),
    "RightUpLeg": (-4, 0, 0), "LeftLeg": (-3, 0, 0),
}, doigts=-24, dz=BASSIN_Z - 0.012)
# temps 72 : expiration, la paume avant ondule (le geste de l'eau)
cle(72, {
    "Spine": (1, 2, 0), "neck": (-1, -3, 0),
    "LeftArm": (-3, 4, 6), "LeftForeArm": (6, 0, -8), "LeftHand": (-10, 6, 6),
    "RightForeArm": (-2, 0, 3),
}, doigts=-11, dz=BASSIN_Z + 0.006)
# temps 96 : retour exact a la garde -> boucle parfaite
cle(96)

act = arm.animation_data.action
act.name = "MEY_GardeKunoichi"
act.use_fake_user = True
for fc in act.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "BEZIER"
        kp.easing = "EASE_IN_OUT"
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 96
bpy.context.scene.render.fps = FPS
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
chemin = "%s/MEY_GardeKunoichi.fbx" % OUT
bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
    object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
    bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
dire("EXPORT MEY_GardeKunoichi (%d octets)" % os.path.getsize(chemin))
