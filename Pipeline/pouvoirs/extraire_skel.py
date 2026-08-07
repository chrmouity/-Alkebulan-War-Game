# -*- coding: utf-8 -*-
"""Exporte une creature RIGGEE depuis un .blend de Chris.

Dragoneauattack1.blend contient une armature Mixamo (33 os) avec l'action
d'attaque du dragon d'eau (56 frames) et un mesh skinne (425 k polys).
L'ancienne extraction figeait tout en statique : on recupere ici le
squelette ET l'animation, pour que la creature nage et ouvre la gueule.

  - seule la paire (armature, mesh skinne) est conservee ;
  - decimation prudente SOUS les poids de skin (Decimate preserve les
    vertex groups) jusqu'au budget donne ;
  - l'action est cuite os par os puis exportee avec le mesh.
"""
import sys, os, bpy

def dire(m):
    print("AWG_XS " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
DST, BUDGET = a[0], int(a[1])

arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
if arm is None:
    dire("ECHEC: pas d'armature"); sys.exit(1)
mesh = next((o for o in bpy.data.objects if o.type == "MESH"
             and any(m.type == "ARMATURE" and m.object is arm
                     for m in o.modifiers)), None)
if mesh is None:
    dire("ECHEC: pas de mesh skinne sur %s" % arm.name); sys.exit(1)

act = arm.animation_data.action if arm.animation_data else None
dire("armature %s : %d os, action %s" % (arm.name, len(arm.data.bones),
     act.name if act else "AUCUNE"))

# purge de tout le reste (cameras, lumieres, le mesh statique de 2.3 M polys)
for o in list(bpy.data.objects):
    if o not in (arm, mesh):
        bpy.data.objects.remove(o, do_unlink=True)

# decimation sous budget, en preservant les groupes de sommets du skin
bpy.context.view_layer.objects.active = mesh
tris = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
dire("mesh %s : %d triangles avant" % (mesh.name, tris))
if tris > BUDGET:
    md = mesh.modifiers.new("dec", "DECIMATE")
    md.ratio = BUDGET / float(tris)
    # l'armature doit rester APRES la decimation dans la pile
    while mesh.modifiers.find(md.name) > 0:
        bpy.ops.object.modifier_move_up(modifier=md.name)
    bpy.ops.object.modifier_apply(modifier=md.name)
    tris = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
    dire("decime -> %d triangles (groupes de skin conserves : %d)"
         % (tris, len(mesh.vertex_groups)))

if not mesh.data.uv_layers:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    dire("UV generees")

# cuisson de l'action pour ne dependre d'aucune contrainte
if act:
    d, f = int(act.frame_range[0]), int(act.frame_range[1])
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = d, f
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.nla.bake(frame_start=d, frame_end=f, only_selected=True,
                     visual_keying=True, clear_constraints=True,
                     clear_parents=False, use_current_action=True,
                     bake_types={"POSE"})
    bpy.ops.object.mode_set(mode="OBJECT")
    nact = arm.animation_data.action
    if nact:
        nact.name = "CreatureAttack"
        nact.use_fake_user = True
    dire("action cuite sur %d frames" % (f - d + 1))

bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True); mesh.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(filepath=DST, use_selection=True,
    object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=True,
    bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
    mesh_smooth_type="FACE")
dire("EXPORT %s (%d octets)" % (os.path.basename(DST), os.path.getsize(DST)))
