# -*- coding: utf-8 -*-
"""Author Meyo's combat animations by hand, joint by joint, in Blender.

    blender --background --python blender_author_moves.py

Meyo is an African warrior who fights like a ninja: close-range palm work and
committed, weighted strikes rather than flashy acrobatics. Each move below is
keyed as a pose sequence — wind-up, strike, recovery — which is what gives a
blow its weight. Nothing here is retargeted or reused; these are her own.

Her rig (24 bones, Meshy): Hips, Spine02 -> Spine01 -> Spine (chest),
LeftShoulder/LeftArm/LeftForeArm/LeftHand (and Right), LeftUpLeg/LeftLeg/
LeftFoot/LeftToeBase (and Right), neck, Head.
"""
import math
import os

import bpy

SRC = (r"C:\Users\chris\AppData\Local\Temp\claude"
       r"\C--Users-chris-Downloads-cecado-drive"
       r"\2e88ba6b-92bf-4dc7-aa3b-e009c81d4691\scratchpad\meyo_anims\z6"
       r"\Meshy_AI_biped\Meshy_AI_biped_Character_output.glb")
OUT = r"C:\wamp64\www\3D\Meyo\Mouvements\authored"
FPS = 30


def d(deg):
    return math.radians(deg)


# Each move: name -> (total frames, {frame: {bone: (rx, ry, rz) in degrees}})
# Bones not keyed on a frame hold their previous value, so only the joints that
# actually drive the motion are listed.
MOVES = {
    # Hinata-style gentle-fist: short steps, alternating palm thrusts.
    "Meyo_PaumeDouce": (34, {
        1:  {"Hips": (0, 0, 0), "Spine01": (0, 0, 0), "Spine": (0, 0, 0),
             "RightArm": (0, 0, -12), "RightForeArm": (0, 0, -70),
             "LeftArm": (0, 0, 12), "LeftForeArm": (0, 0, 70),
             "RightUpLeg": (0, 0, 0), "LeftUpLeg": (0, 0, 0)},
        6:  {"Spine01": (0, 0, -18), "Spine": (0, 0, -10),
             "RightForeArm": (0, 0, -95), "RightArm": (0, 0, -20)},
        11: {"Spine01": (0, 0, 14), "Spine": (0, 0, 10),
             "RightArm": (0, 0, 8), "RightForeArm": (0, 0, -6),
             "RightHand": (0, 0, 18), "RightUpLeg": (-22, 0, 0)},
        16: {"Spine01": (0, 0, -6), "RightArm": (0, 0, -10),
             "RightForeArm": (0, 0, -55), "LeftForeArm": (0, 0, 95),
             "LeftArm": (0, 0, 20)},
        21: {"Spine01": (0, 0, -16), "Spine": (0, 0, -10),
             "LeftArm": (0, 0, -8), "LeftForeArm": (0, 0, 6),
             "LeftHand": (0, 0, -18), "LeftUpLeg": (-18, 0, 0)},
        27: {"Spine01": (0, 0, 0), "Spine": (0, 0, 0),
             "LeftArm": (0, 0, 12), "LeftForeArm": (0, 0, 70),
             "RightArm": (0, 0, -12), "RightForeArm": (0, 0, -70),
             "LeftUpLeg": (0, 0, 0), "RightUpLeg": (0, 0, 0)},
        34: {"Hips": (0, 0, 0)},
    }),

    # Sakura-style ground breaker: full wind-up overhead, then a committed slam.
    "Meyo_PoingTerre": (40, {
        1:  {"Hips": (0, 0, 0), "Spine01": (0, 0, 0), "Spine": (0, 0, 0),
             "RightArm": (0, 0, -12), "RightForeArm": (0, 0, -70),
             "RightUpLeg": (0, 0, 0), "LeftUpLeg": (0, 0, 0)},
        9:  {"Spine01": (0, 0, -26), "Spine": (0, 0, -14), "Hips": (0, 0, -8),
             "RightArm": (0, 0, 150), "RightForeArm": (0, 0, -30),
             "RightUpLeg": (12, 0, 0), "LeftUpLeg": (-14, 0, 0)},
        14: {"Spine01": (0, 0, -32), "RightArm": (0, 0, 168)},
        19: {"Hips": (0, 0, 22), "Spine01": (0, 0, 42), "Spine": (0, 0, 26),
             "RightArm": (0, 0, -55), "RightForeArm": (0, 0, -8),
             "RightUpLeg": (-30, 0, 0), "LeftUpLeg": (16, 0, 0)},
        23: {"Hips": (0, 0, 26), "Spine01": (0, 0, 46),
             "RightArm": (0, 0, -62)},
        31: {"Hips": (0, 0, 8), "Spine01": (0, 0, 12), "Spine": (0, 0, 6),
             "RightArm": (0, 0, -20), "RightForeArm": (0, 0, -50),
             "RightUpLeg": (-10, 0, 0), "LeftUpLeg": (4, 0, 0)},
        40: {"Hips": (0, 0, 0), "Spine01": (0, 0, 0), "Spine": (0, 0, 0),
             "RightArm": (0, 0, -12), "RightForeArm": (0, 0, -70),
             "RightUpLeg": (0, 0, 0), "LeftUpLeg": (0, 0, 0)},
    }),

    # Spinning heel kick: hips lead the rotation, the leg follows through.
    "Meyo_CoupPiedTournant": (38, {
        1:  {"Hips": (0, 0, 0), "Spine01": (0, 0, 0),
             "RightUpLeg": (0, 0, 0), "RightLeg": (0, 0, 0),
             "LeftUpLeg": (0, 0, 0), "LeftLeg": (0, 0, 0),
             "RightArm": (0, 0, -12), "LeftArm": (0, 0, 12)},
        8:  {"Hips": (0, -40, 0), "Spine01": (0, -20, -10),
             "RightUpLeg": (18, 0, 0), "RightLeg": (0, 0, -60),
             "LeftArm": (0, 0, 60), "RightArm": (0, 0, -50)},
        15: {"Hips": (0, -150, 0), "Spine01": (0, -30, -6),
             "RightUpLeg": (-58, 0, 26), "RightLeg": (0, 0, -20),
             "LeftUpLeg": (10, 0, 0)},
        20: {"Hips": (0, -215, 0),
             "RightUpLeg": (-72, 0, 34), "RightLeg": (0, 0, -4)},
        27: {"Hips": (0, -300, 0), "Spine01": (0, -10, 8),
             "RightUpLeg": (-18, 0, 10), "RightLeg": (0, 0, -50),
             "LeftUpLeg": (0, 0, 0)},
        38: {"Hips": (0, -360, 0), "Spine01": (0, 0, 0),
             "RightUpLeg": (0, 0, 0), "RightLeg": (0, 0, 0),
             "RightArm": (0, 0, -12), "LeftArm": (0, 0, 12)},
    }),

    # Lunging double strike: drives off the back leg, two straight blows.
    "Meyo_DoubleFrappe": (30, {
        1:  {"Hips": (0, 0, 0), "Spine01": (0, 0, 0),
             "RightArm": (0, 0, -12), "RightForeArm": (0, 0, -70),
             "LeftArm": (0, 0, 12), "LeftForeArm": (0, 0, 70),
             "RightUpLeg": (0, 0, 0), "LeftUpLeg": (0, 0, 0)},
        5:  {"Spine01": (0, 0, -20), "RightForeArm": (0, 0, -100),
             "LeftUpLeg": (-20, 0, 0)},
        10: {"Spine01": (0, 0, 18), "Spine": (0, 0, 12),
             "RightArm": (0, 0, 6), "RightForeArm": (0, 0, -4),
             "RightUpLeg": (-26, 0, 0), "LeftUpLeg": (14, 0, 0)},
        15: {"Spine01": (0, 0, -4), "RightArm": (0, 0, -14),
             "RightForeArm": (0, 0, -60), "LeftForeArm": (0, 0, 100),
             "LeftArm": (0, 0, 22)},
        20: {"Spine01": (0, 0, -22), "Spine": (0, 0, -14),
             "LeftArm": (0, 0, -6), "LeftForeArm": (0, 0, 4),
             "LeftUpLeg": (-24, 0, 0)},
        30: {"Hips": (0, 0, 0), "Spine01": (0, 0, 0), "Spine": (0, 0, 0),
             "RightArm": (0, 0, -12), "RightForeArm": (0, 0, -70),
             "LeftArm": (0, 0, 12), "LeftForeArm": (0, 0, 70),
             "RightUpLeg": (0, 0, 0), "LeftUpLeg": (0, 0, 0)},
    }),

    # Deflect and answer: a small slip off the line, then a rising palm.
    "Meyo_RiposteEsquive": (26, {
        1:  {"Hips": (0, 0, 0), "Spine01": (0, 0, 0),
             "LeftArm": (0, 0, 12), "LeftForeArm": (0, 0, 70),
             "RightArm": (0, 0, -12), "RightForeArm": (0, 0, -70)},
        5:  {"Hips": (0, 0, -14), "Spine01": (14, 0, -16),
             "LeftArm": (0, 0, 46), "LeftForeArm": (0, 0, 96)},
        11: {"Hips": (0, 0, 6), "Spine01": (-6, 0, 20), "Spine": (0, 0, 12),
             "RightArm": (0, 0, 24), "RightForeArm": (0, 0, -18),
             "RightHand": (0, 0, 26)},
        16: {"Spine01": (0, 0, 8), "RightArm": (0, 0, 10),
             "RightForeArm": (0, 0, -40)},
        26: {"Hips": (0, 0, 0), "Spine01": (0, 0, 0), "Spine": (0, 0, 0),
             "LeftArm": (0, 0, 12), "LeftForeArm": (0, 0, 70),
             "RightArm": (0, 0, -12), "RightForeArm": (0, 0, -70),
             "RightHand": (0, 0, 0)},
    }),

    # Standing channel for the healing aura: rooted, hands drawn to the chest.
    "Meyo_AuraChakra": (48, {
        1:  {"Hips": (0, 0, 0), "Spine01": (0, 0, 0),
             "RightArm": (0, 0, -12), "RightForeArm": (0, 0, -70),
             "LeftArm": (0, 0, 12), "LeftForeArm": (0, 0, 70)},
        12: {"Spine01": (0, 0, -8), "Spine": (0, 0, -6),
             "RightArm": (0, 0, -34), "RightForeArm": (0, 0, -104),
             "LeftArm": (0, 0, 34), "LeftForeArm": (0, 0, 104),
             "Head": (-8, 0, 0)},
        26: {"Spine01": (0, 0, -12), "RightForeArm": (0, 0, -112),
             "LeftForeArm": (0, 0, 112)},
        38: {"Spine01": (0, 0, -8), "RightForeArm": (0, 0, -104),
             "LeftForeArm": (0, 0, 104)},
        48: {"Spine01": (0, 0, -8), "Spine": (0, 0, -6),
             "RightArm": (0, 0, -34), "RightForeArm": (0, 0, -104),
             "LeftArm": (0, 0, 34), "LeftForeArm": (0, 0, 104),
             "Head": (-8, 0, 0)},
    }),
}


def log(m):
    print("[AUTHOR] " + m, flush=True)


def load_character():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=SRC)
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    return arms[0] if arms else None


def author(arm, name, total, keys):
    # start from a clean action so moves never bleed into each other
    if arm.animation_data:
        arm.animation_data_clear()
    action = bpy.data.actions.new(name=name)
    arm.animation_data_create()
    arm.animation_data.action = action

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = total
    scene.render.fps = FPS

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)

    missing = set()
    for frame in sorted(keys):
        for bone_name, rot in keys[frame].items():
            pb = arm.pose.bones.get(bone_name)
            if not pb:
                missing.add(bone_name)
                continue
            pb.rotation_euler = (d(rot[0]), d(rot[1]), d(rot[2]))
            pb.keyframe_insert("rotation_euler", frame=frame)
    bpy.ops.object.mode_set(mode="OBJECT")

    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
    if missing:
        log("   !! bones not found: %s" % sorted(missing))
    return action, missing


def export(arm, name):
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    dest = os.path.join(OUT, name + ".fbx")
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    for ch in arm.children:
        ch.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(
        filepath=dest,
        use_selection=True,
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,
        apply_scale_options="FBX_SCALE_ALL",
    )
    return dest


arm = load_character()
if not arm:
    log("no armature in the source character")
else:
    log("rig: %s (%d bones)" % (arm.name, len(arm.data.bones)))
    ok = 0
    for name, (total, keys) in MOVES.items():
        try:
            action, missing = author(arm, name, total, keys)
            dest = export(arm, name)
            log("%-26s %2d frames (%.2fs) -> %s%s"
                % (name, total, total / float(FPS), os.path.basename(dest),
                   "  [%d bones missing]" % len(missing) if missing else ""))
            ok += 1
        except Exception as e:
            log("FAILED %s: %r" % (name, e))
    log("authored %d/%d moves" % (ok, len(MOVES)))
