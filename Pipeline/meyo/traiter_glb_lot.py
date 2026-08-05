# -*- coding: utf-8 -*-
"""Traite en lot les GLB rigges de Meyo (nouveaux fichiers de Chris).

Pour chaque GLB : import, inspection, normalisation d'echelle si necessaire
(armature -> scale 1 AVEC correction des fcurves de position, le piege connu),
export FBX propre pour Unreal.

  personnage : mesh + armature, sans animation
  clips      : armature + animation bake, sans mesh (leger)
"""
import sys, os, bpy

def dire(m):
    print("AWG_LOT " + m); sys.stdout.flush()

args = sys.argv[sys.argv.index("--") + 1:]
SRC, DST, MODE = args[0], args[1], args[2]   # MODE: perso | anim

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not arms:
    dire("ECHEC: aucune armature"); sys.exit(1)
arm = arms[0]

h = 0.0
if meshes:
    zs = [(meshes[0].matrix_world @ v.co).z for v in meshes[0].data.vertices]
    h = max(zs) - min(zs)
dire("import: %s | armature scale=(%.4f,%.4f,%.4f) | %d os | hauteur=%.3f m | %d mesh"
     % (os.path.basename(SRC), arm.scale.x, arm.scale.y, arm.scale.z,
        len(arm.data.bones), h, len(meshes)))

# normalisation d'echelle si l'armature n'est pas a 1
fac = arm.scale.x
if abs(fac - 1.0) > 1e-4:
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    n_fc = 0
    for act in bpy.data.actions:
        for fc in act.fcurves:
            if fc.data_path.endswith(".location"):
                for kp in fc.keyframe_points:
                    kp.co.y *= fac
                    kp.handle_left.y *= fac
                    kp.handle_right.y *= fac
                n_fc += 1
    dire("echelle appliquee (facteur %.4f) + %d fcurves de position corrigees" % (fac, n_fc))

n_actions = len(bpy.data.actions)
dire("actions presentes: %d" % n_actions)

if MODE == "perso":
    types = {"ARMATURE", "MESH"}
    bake = False
else:
    types = {"ARMATURE"}
    bake = True
    for o in meshes:
        bpy.data.objects.remove(o, do_unlink=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(
    filepath=DST, use_selection=True, object_types=types,
    add_leaf_bones=False, bake_anim=bake, bake_anim_use_all_actions=bake,
    bake_anim_simplify_factor=0.0,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
    mesh_smooth_type="FACE")
dire("EXPORT %s (%d octets)" % (os.path.basename(DST), os.path.getsize(DST)))
