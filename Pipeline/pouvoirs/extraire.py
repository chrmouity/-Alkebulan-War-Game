# -*- coding: utf-8 -*-
"""Extrait les meshes de pouvoir des .blend de Chris vers des FBX jouables.

Le personnage present dans la scene est ECARTE : en jeu, c'est notre Meyo
riggee (ou la Panthere) qui joue l'animation. On ne garde que la CREATURE.

  Dragoneauattack1.blend : Mesh_0 = dragon d'eau statique (2.36 M polys)
  Panther_Wind_Attack.blend : mesh_node = souffle de vent (1.58 M polys,
      geometry nodes + displace : on evalue le mesh a une frame choisie)

Decimation sous budget, echelle Unreal, origine au sol.
"""
import sys, os, bpy

def dire(m):
    print("AWG_EXT " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
CIBLE, DST, BUDGET, FRAME = a[0], a[1], int(a[2]), int(a[3])

obj = bpy.data.objects.get(CIBLE)
if obj is None:
    dire("ECHEC: objet %s absent" % CIBLE); sys.exit(1)

bpy.context.scene.frame_set(FRAME)
bpy.context.view_layer.update()

# fige le resultat des modificateurs (geometry nodes, displace, armature)
dep = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dep)
me = bpy.data.meshes.new_from_object(ev, depsgraph=dep)
neuf = bpy.data.objects.new(CIBLE + "_fige", me)
bpy.context.collection.objects.link(neuf)
neuf.matrix_world = obj.matrix_world

# purge tout le reste (personnage, cameras, lumieres, armature)
for o in list(bpy.context.scene.objects):
    if o is not neuf:
        bpy.data.objects.remove(o, do_unlink=True)

bpy.context.view_layer.objects.active = neuf
neuf.select_set(True)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

tris = sum(len(p.vertices) - 2 for p in neuf.data.polygons)
dire("%s a la frame %d : %d triangles avant" % (CIBLE, FRAME, tris))

if tris > BUDGET:
    m = neuf.modifiers.new("dec", "DECIMATE")
    m.ratio = BUDGET / float(tris)
    bpy.ops.object.modifier_apply(modifier=m.name)
    tris = sum(len(p.vertices) - 2 for p in neuf.data.polygons)
    dire("decime -> %d triangles" % tris)

if not neuf.data.uv_layers:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    dire("UV generees")

# origine au centre-bas, echelle metrique conservee
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
zmin = min((neuf.matrix_world @ v.co).z for v in neuf.data.vertices)
neuf.location.z -= zmin
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

d = neuf.dimensions
dire("dimensions finales: (%.2f, %.2f, %.2f) m" % (d.x, d.y, d.z))

bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=DST, use_selection=True,
    object_types={"MESH"}, add_leaf_bones=False, bake_anim=False,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
    mesh_smooth_type="FACE")
dire("EXPORT %s (%d octets)" % (os.path.basename(DST), os.path.getsize(DST)))
