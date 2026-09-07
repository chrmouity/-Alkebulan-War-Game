# -*- coding: utf-8 -*-
"""Ses clips natifs, exportes avec EXACTEMENT la meme recette que son mesh.

Cause mesuree : les anciens ANIM_BP_*.fbx (13/08) ont ete exportes quand le
script appliquait la rotation du glTF, alors que le mesh (SK_BurnPantheraV4)
est exporte SANS l'appliquer. L'ecart de repere enfoncait le personnage sous
le sol et le repliait (Hips Z=-350, pieds AU-DESSUS du bassin en jeu).

Ici : meme sequence que reparer_maillage.py (echelle seule, os deconnectes,
queues raccourcies), puis export de l'animation seule.
"""
import sys, os, bpy

def dire(m):
    print("AWG_CLIP " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
GLB, NOM, OUT = a[0], a[1], a[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for m in meshes:
    bpy.data.objects.remove(m, do_unlink=True)

act = arm.animation_data.action if arm.animation_data else None
if not act:
    dire("PAS D'ACTION dans %s" % os.path.basename(GLB))
    sys.exit(0)
d, f = int(act.frame_range[0]), int(act.frame_range[1])
dire("%s : action %s, frames %d-%d" % (NOM, act.name, d, f))

# --- echelle SEULE (identique au mesh) --------------------------------------
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

# --- os deconnectes + queues raccourcies (identique au mesh) ---------------
bpy.ops.object.mode_set(mode="EDIT")
for b in arm.data.edit_bones:
    b.use_connect = False
for b in arm.data.edit_bones:
    if (b.tail - b.head).length > 0.40:
        dd = (b.tail - b.head).normalized()
        b.tail = b.head + dd * 0.22
bpy.ops.object.mode_set(mode="OBJECT")

h = arm.data.bones.get("Hips"); t = arm.data.bones.get("Head")
fo = arm.data.bones.get("LeftFoot")
if h and t and fo:
    zh = (arm.matrix_world @ h.head_local).z
    zt = (arm.matrix_world @ t.head_local).z
    zf = (arm.matrix_world @ fo.head_local).z
    dire("  repos : tete %.2f bassin %.2f pieds %.2f -> %s"
         % (zt, zh, zf, "DEBOUT" if zt > zh > zf else "MAUVAIS"))

bpy.context.scene.frame_start, bpy.context.scene.frame_end = d, max(f, d + 1)
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
chemin = "%s/BPANIM_%s.fbx" % (OUT, NOM)
bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
    object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
    bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
    axis_forward="-Z", axis_up="Y")
dire("EXPORT %s (%d octets)" % (os.path.basename(chemin), os.path.getsize(chemin)))
dire("FIN")
