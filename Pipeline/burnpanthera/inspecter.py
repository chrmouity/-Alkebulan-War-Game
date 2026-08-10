# -*- coding: utf-8 -*-
"""Inspection de BurnPanthera.glb : armature ?, dimensions, meshes, materiaux,
textures — pour decider la strategie de rig."""
import sys, bpy
from mathutils import Vector

def dire(m):
    print("AWG_BP " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC = a[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

armatures = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
dire("armatures=%d meshes=%d" % (len(armatures), len(meshes)))
for ar in armatures:
    dire("ARMATURE %s : %d os" % (ar.name, len(ar.data.bones)))
    for b in list(ar.data.bones)[:12]:
        dire("  os %s" % b.name)
for me in meshes:
    dims = me.dimensions
    tris = sum(len(p.vertices) - 2 for p in me.data.polygons)
    dire("MESH %s : %d tris, dims=(%.2f, %.2f, %.2f) m, pos=(%.2f, %.2f, %.2f)" % (
        me.name, tris, dims.x, dims.y, dims.z,
        me.location.x, me.location.y, me.location.z))
    dire("  groupes de sommets : %d" % len(me.vertex_groups))
    for sl in me.material_slots:
        mat = sl.material
        if not mat:
            continue
        texs = []
        if mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    texs.append("%s(%dx%d)" % (n.image.name, n.image.size[0], n.image.size[1]))
        dire("  materiau %s : %s" % (mat.name, ", ".join(texs) or "sans texture"))
# bornes monde
tout_min = Vector((1e9, 1e9, 1e9)); tout_max = Vector((-1e9, -1e9, -1e9))
for me in meshes:
    for c in me.bound_box:
        w = me.matrix_world @ Vector(c)
        tout_min = Vector(map(min, tout_min, w)); tout_max = Vector(map(max, tout_max, w))
d = tout_max - tout_min
dire("BORNES monde : %.2f x %.2f x %.2f m (pieds Z=%.2f)" % (d.x, d.y, d.z, tout_min.z))
dire("FIN")
