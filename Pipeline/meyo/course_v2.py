# -*- coding: utf-8 -*-
"""Course ninja v2 : le jog complet GARDE son balancement naturel de bras ;
on superpose l'attitude ninja (buste pique, bras portes en arriere, tete
relevee) par-dessus, frame par frame, puis on cuit tout en Euler.

La v1 remplacait les bras par une pose figee : resultat robotique. Ici le
contre-balancement bras/jambes d'origine survit — on ne fait qu'incliner.
"""
import sys, os, math, bpy
from mathutils import Vector, Matrix

def dire(m):
    print("AWG_C2 " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
RIG, CLIP, DST = a[0], a[1], a[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=RIG)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
    bpy.data.objects.remove(o, do_unlink=True)
avant = set(bpy.context.scene.objects)
bpy.ops.import_scene.fbx(filepath=CLIP)
src = next(o for o in bpy.context.scene.objects
           if o.type == "ARMATURE" and o not in avant)
act = src.animation_data.action
if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = act
for o in list(bpy.context.scene.objects):
    if o is not arm:
        bpy.data.objects.remove(o, do_unlink=True)
d, f = int(act.frame_range[0]), int(act.frame_range[1])
dire("cycle %d-%d" % (d, f))

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
AXES = {"X": Vector((1, 0, 0)), "Z": Vector((0, 0, 1))}

def tourner(nom, axe, deg):
    pb = arm.pose.bones.get(nom)
    if not pb: return
    bpy.context.view_layer.update()
    R = Matrix.Rotation(math.radians(deg), 4, AXES[axe])
    t = pb.matrix.translation.copy()
    pb.matrix = (Matrix.Translation(t) @ R @ Matrix.Translation(-t)) @ pb.matrix

# --- passe 1 : superpose l'attitude et memorise la pose de chaque frame ----
souvenirs = []      # frame -> {os: (matrix_basis, loc)}
for fr in range(d, f + 1):
    bpy.context.scene.frame_set(fr)
    # l'attitude ninja, appliquee PAR-DESSUS la pose evaluee du jog
    tourner("Spine", "X", 14)
    tourner("Spine01", "X", 7)
    tourner("neck", "X", -12)
    tourner("Head", "X", -8)
    tourner("LeftArm", "X", 14)      # biais leger vers l'arriere :
    tourner("RightArm", "X", 14)     # le balancement d'origine reste visible
    pose = {}
    for pb in arm.pose.bones:
        pose[pb.name] = (pb.matrix_basis.copy(), pb.location.copy())
    souvenirs.append((fr, pose))

# --- passe 2 : tout recrire en Euler cuit -----------------------------------
for fc in list(act.fcurves):
    act.fcurves.remove(fc)
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"
for fr, pose in souvenirs:
    for pb in arm.pose.bones:
        mb, loc = pose[pb.name]
        pb.rotation_euler = mb.to_euler("XYZ")
        pb.keyframe_insert("rotation_euler", frame=fr)
        if pb.name == "Hips":
            pb.location = loc
            pb.keyframe_insert("location", frame=fr)
act.name = "MEY_CourseNinja"
act.use_fake_user = True
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.scene.frame_start, bpy.context.scene.frame_end = d, f
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(filepath=DST, use_selection=True,
    object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
    bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
dire("EXPORT %s (%d octets)" % (os.path.basename(DST), os.path.getsize(DST)))
