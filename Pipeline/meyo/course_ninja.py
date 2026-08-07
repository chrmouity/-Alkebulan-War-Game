# -*- coding: utf-8 -*-
"""Course ninja pour Meyo : buste penche, bras fouettes vers l'arriere.

On garde le CYCLE DE JAMBES du jog retargete (les appuis sont bons) et on
remplace tout le haut du corps par la posture de course ninja :
  - buste penche en avant (l'urgence), tete relevee vers l'ennemi ;
  - bras balayes vers l'arriere, coudes presque tendus, mains ouvertes ;
  - un leger roulis d'epaules oppose au bassin pour garder la vie.

Meme technique que la garde : rotations en espace monde, verifiees au rendu.
"""
import sys, os, math, bpy
from mathutils import Vector, Matrix, Euler

def dire(m):
    print("AWG_CN " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
RIG, CLIP, OUT, MODE = a[0], a[1], a[2], (a[3] if len(a) > 3 else "apercu")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=RIG)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.context.scene.objects if o.type == "MESH")

avant = set(bpy.context.scene.objects)
bpy.ops.import_scene.fbx(filepath=CLIP)
src = next(o for o in bpy.context.scene.objects
           if o.type == "ARMATURE" and o not in avant)
act = src.animation_data.action
if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = act
for o in [x for x in bpy.context.scene.objects if x not in (arm, mesh)]:
    bpy.data.objects.remove(o, do_unlink=True)

# --- on retire les courbes du HAUT du corps : le bas garde son cycle --------
HAUT = ("Spine", "Spine01", "Spine02", "neck", "Head",
        "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand",
        "RightShoulder", "RightArm", "RightForeArm", "RightHand",
        "Thumb", "Index", "Middle", "Ring", "Pinky")
vires = 0
for fc in list(act.fcurves):
    if '["' in fc.data_path:
        os_ = fc.data_path.split('["')[1].split('"]')[0]
        if any(h in os_ for h in HAUT):
            act.fcurves.remove(fc); vires += 1
d, f = int(act.frame_range[0]), int(act.frame_range[1])
dire("cycle %d-%d, %d courbes du haut retirees" % (d, f, vires))

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
# SEUL le haut du corps passe en Euler : forcer XYZ sur les jambes debranche
# leurs courbes quaternion importees du jog (mesure : jambes a 0.0000).
for pb in arm.pose.bones:
    if any(h in pb.name for h in HAUT):
        pb.rotation_mode = "XYZ"

AXES = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}

def tourner(nom, axe, deg):
    pb = arm.pose.bones.get(nom)
    if not pb: return
    bpy.context.view_layer.update()
    R = Matrix.Rotation(math.radians(deg), 4, AXES[axe])
    t = pb.matrix.translation.copy()
    pb.matrix = (Matrix.Translation(t) @ R @ Matrix.Translation(-t)) @ pb.matrix

def raz_haut():
    for pb in arm.pose.bones:
        if any(h in pb.name for h in HAUT):
            pb.rotation_euler = Euler((0, 0, 0), "XYZ")
    bpy.context.view_layer.update()

def pose_ninja(roulis):
    """roulis -1..1 : leger contre-balancement des epaules."""
    raz_haut()
    tourner("Spine", "X", 26)                    # le buste pique vers l avant
    tourner("Spine01", "X", 12)
    tourner("Spine02", "X", 4)
    tourner("Spine", "Z", 4.0 * roulis)          # roulis d'epaules
    tourner("neck", "X", -14)                    # la tete se releve vers la cible
    tourner("Head", "X", -10)
    # bras fouettes derriere, mains ouvertes
    tourner("LeftArm", "Y", 62)                  # abaisse
    tourner("LeftArm", "X", 34 + 3.0 * roulis)   # balaye vers l'arriere
    tourner("LeftForeArm", "X", 18)
    tourner("LeftHand", "X", -8)
    tourner("RightArm", "Y", -62)
    tourner("RightArm", "X", 34 - 3.0 * roulis)
    tourner("RightForeArm", "X", 18)
    tourner("RightHand", "X", -8)
    for pb in arm.pose.bones:
        if any(dd in pb.name for dd in ("Thumb", "Index", "Middle", "Ring", "Pinky")):
            pb.rotation_euler = Euler((math.radians(-9), 0, 0), "XYZ")

def cle_haut(frame):
    for pb in arm.pose.bones:
        if any(h in pb.name for h in HAUT):
            pb.keyframe_insert("rotation_euler", frame=frame)

if MODE == "apercu":
    bpy.context.scene.frame_set(d + (f - d) // 3)
    pose_ninja(0.6)
    cam_d = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("cam", cam_d)
    bpy.context.collection.objects.link(cam)
    sun_d = bpy.data.lights.new("s", "SUN"); sun_d.energy = 4.0
    sun = bpy.data.objects.new("sun", sun_d)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    sc = bpy.context.scene; sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "SINGLE"
    sc.render.resolution_x = 520; sc.render.resolution_y = 640
    for nom, pos in (("34", Vector((2.4, -2.6, 1.25))),
                     ("profil", Vector((3.4, 0.0, 1.1)))):
        cam.location = pos
        dd = Vector((0, 0, 0.9)) - cam.location
        cam.rotation_euler = dd.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = "%s/course_%s.png" % (OUT, nom)
        bpy.ops.render.render(write_still=True)
        dire("rendu " + nom)
else:
    # 4 cles de roulis sur le cycle
    n = f - d
    for frame, r in ((d, 0.8), (d + n // 4, -0.8), (d + n // 2, 0.8),
                     (d + 3 * n // 4, -0.8), (f, 0.8)):
        bpy.context.scene.frame_set(frame)
        pose_ninja(r)
        cle_haut(frame)
    act.name = "MEY_CourseNinja"
    act.use_fake_user = True
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.data.objects.remove(mesh, do_unlink=True)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = d, f
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    chemin = "%s/MEY_CourseNinja.fbx" % OUT
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
        object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
        bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
    dire("EXPORT MEY_CourseNinja (%d octets)" % os.path.getsize(chemin))
dire("FIN")
