# -*- coding: utf-8 -*-
"""Construit un squelette pour la tete de vent de la Panthere.

Panther_Wind_Attack.blend ne contient AUCUNE armature : juste un mesh de
1.58 M polys anime par transformations d'objet. Pour que la creature avance
gueule ouverte comme un personnage, on lui fabrique :

    Root -> Spine1 -> Spine2 -> Head -> JawUpper
                                     -> JawLower

  - les poids sont distribues par position le long de l'axe du mesh ;
  - la machoire inferieure = tiers avant, moitie basse ;
  - une action 'CreatureAttack' est posee : ondulation du corps +
    machoire qui claque (cycle de 40 frames).
"""
import sys, os, math, bpy
from mathutils import Vector

def dire(m):
    print("AWG_RV " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
CIBLE, DST, BUDGET, FRAME = a[0], a[1], int(a[2]), int(a[3])

obj = bpy.data.objects.get(CIBLE)
if obj is None:
    dire("ECHEC: objet %s absent" % CIBLE); sys.exit(1)

bpy.context.scene.frame_set(FRAME)
dep = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dep)
me = bpy.data.meshes.new_from_object(ev, depsgraph=dep)
neuf = bpy.data.objects.new("VentTete", me)
bpy.context.collection.objects.link(neuf)
neuf.matrix_world = obj.matrix_world
for o in list(bpy.context.scene.objects):
    if o is not neuf:
        bpy.data.objects.remove(o, do_unlink=True)

bpy.context.view_layer.objects.active = neuf
neuf.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

tris = sum(len(p.vertices) - 2 for p in neuf.data.polygons)
if tris > BUDGET:
    m = neuf.modifiers.new("dec", "DECIMATE")
    m.ratio = BUDGET / float(tris)
    bpy.ops.object.modifier_apply(modifier=m.name)
    tris = sum(len(p.vertices) - 2 for p in neuf.data.polygons)
dire("mesh fige : %d triangles" % tris)

if not neuf.data.uv_layers:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")

# --- axes du mesh -----------------------------------------------------------
cos = [v.co for v in neuf.data.vertices]
mn = Vector((min(c[i] for c in cos) for i in range(3)))
mx = Vector((max(c[i] for c in cos) for i in range(3)))
dims = mx - mn
# l'axe le plus long est l'axe du corps
axe_i = max(range(3), key=lambda i: dims[i])
zc = (mn.z + mx.z) * 0.5
dire("dimensions (%.2f, %.2f, %.2f), axe principal = %s"
     % (dims.x, dims.y, dims.z, "XYZ"[axe_i]))

def le_long(v):   # position 0..1 le long du corps (1 = museau)
    return (v[axe_i] - mn[axe_i]) / max(dims[axe_i], 1e-6)

# --- armature ---------------------------------------------------------------
bpy.ops.object.armature_add(enter_editmode=True)
arm = bpy.context.active_object
arm.name = "VentArmature"
eb = arm.data.edit_bones
eb.remove(eb[0])

def point(t, dz=0.0):
    p = Vector((0.0, 0.0, zc + dz))
    p[axe_i] = mn[axe_i] + dims[axe_i] * t
    return p

def os_(nom, t0, t1, parent=None, dz0=0.0, dz1=0.0):
    b = eb.new(nom)
    b.head = point(t0, dz0); b.tail = point(t1, dz1)
    if parent: b.parent = eb[parent]
    return b

os_("Root", 0.00, 0.22)
os_("Spine1", 0.22, 0.45, "Root")
os_("Spine2", 0.45, 0.65, "Spine1")
os_("Head", 0.65, 0.82, "Spine2")
os_("JawUpper", 0.82, 1.00, "Head", dz1=dims.z * 0.10)
os_("JawLower", 0.82, 1.00, "Head", dz1=-dims.z * 0.14)
bpy.ops.object.mode_set(mode="OBJECT")

# --- poids ------------------------------------------------------------------
for nom in ("Root", "Spine1", "Spine2", "Head", "JawUpper", "JawLower"):
    neuf.vertex_groups.new(name=nom)
vg = {g.name: g for g in neuf.vertex_groups}
for v in neuf.data.vertices:
    t = le_long(v.co)
    if t < 0.22:   vg["Root"].add([v.index], 1.0, "REPLACE")
    elif t < 0.45: vg["Spine1"].add([v.index], 1.0, "REPLACE")
    elif t < 0.65: vg["Spine2"].add([v.index], 1.0, "REPLACE")
    elif t < 0.80: vg["Head"].add([v.index], 1.0, "REPLACE")
    else:
        # museau : machoire haute ou basse selon la hauteur
        (vg["JawUpper"] if v.co.z >= zc else vg["JawLower"]).add(
            [v.index], 1.0, "REPLACE")
md = neuf.modifiers.new("arm", "ARMATURE")
md.object = arm
neuf.parent = arm
dire("squelette de 6 os pose, poids distribues")

# --- action : avance ondulante + machoire qui claque ------------------------
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
act = bpy.data.actions.new("CreatureAttack")
if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = act
D, F = 1, 40
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"
for fr in range(D, F + 1):
    t = (fr - D) / float(F - D)
    for i, nom in enumerate(("Root", "Spine1", "Spine2", "Head")):
        pb = arm.pose.bones[nom]
        # serpentine : chaque segment dephase du precedent
        pb.rotation_euler = (0.0, 0.0,
            math.radians(10.0) * math.sin(t * 4.0 * math.pi - i * 0.9))
        pb.keyframe_insert("rotation_euler", frame=fr)
    # la gueule claque deux fois par cycle
    claque = max(0.0, math.sin(t * 4.0 * math.pi))
    ju, jl = arm.pose.bones["JawUpper"], arm.pose.bones["JawLower"]
    ju.rotation_euler = (math.radians(14.0) * claque, 0.0, 0.0)
    jl.rotation_euler = (math.radians(-26.0) * claque, 0.0, 0.0)
    ju.keyframe_insert("rotation_euler", frame=fr)
    jl.keyframe_insert("rotation_euler", frame=fr)
bpy.ops.object.mode_set(mode="OBJECT")
act.use_fake_user = True
bpy.context.scene.frame_start, bpy.context.scene.frame_end = D, F
dire("action CreatureAttack : %d frames, serpentine + machoire" % (F - D + 1))

bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=DST, use_selection=True,
    object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=True,
    bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
    mesh_smooth_type="FACE")
dire("EXPORT %s (%d octets)" % (os.path.basename(DST), os.path.getsize(DST)))
