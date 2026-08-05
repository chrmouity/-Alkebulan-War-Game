# -*- coding: utf-8 -*-
"""Arene Tripo en UN SEUL bloc : pas de decoupe, juste echelle + decimation.
La decoupe par faces produisait une bande au lieu d'un disque."""
import sys, os, bpy
def dire(m):
    print("AWG_A3 " + m); sys.stdout.flush()
a = sys.argv[sys.argv.index("--") + 1:]
SRC, DST, DIAM, BUDGET = a[0], a[1], float(a[2]), int(a[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
d = obj.dimensions
k = DIAM / max(d.x, d.y)
obj.scale = (k, k, k)
bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
obj.location = (0, 0, 0)
bpy.ops.object.transform_apply(location=True)
zs = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
obj.location.z = -min(zs)
bpy.ops.object.transform_apply(location=True)
n0 = sum(len(p.vertices) - 2 for p in obj.data.polygons)
if n0 > BUDGET:
    m = obj.modifiers.new("dec", "DECIMATE")
    m.ratio = BUDGET / float(n0)
    bpy.ops.object.modifier_apply(modifier=m.name)
n = sum(len(p.vertices) - 2 for p in obj.data.polygons)
d = obj.dimensions
dire("arene: dims=(%.1f, %.1f, %.1f) m | %d -> %d triangles" % (d.x, d.y, d.z, n0, n))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=DST, use_selection=True, object_types={"MESH"},
    add_leaf_bones=False, bake_anim=False, apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE")
dire("EXPORT %s (%d octets)" % (os.path.basename(DST), os.path.getsize(DST)))
