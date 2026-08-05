# -*- coding: utf-8 -*-
"""Transforme l'arene Tripo en niveau de combat exploitable.

Principes de gameplay imposes :
  - le sol doit etre PLAT et degage sur un large disque central ;
  - le decor (bordures, rochers) reste separe pour rester modifiable ;
  - echelle reelle : une arene de combat fait ~30 m de diametre ;
  - collision : le sol devient une piece a part, le decor une autre.

Sortie : deux FBX (sol / decor) + un rapport de mesures.
"""
import sys, os, math, bpy
from mathutils import Vector

def dire(m):
    print("AWG_AR " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT, DIAM = a[0], a[1], float(a[2])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
dire("import: %d mesh" % len(meshes))

# fusion en un objet unique pour mesurer et traiter
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.name = "Arene"

bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
d = obj.dimensions
tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
dire("brut: dims=(%.2f, %.2f, %.2f) | %d triangles | %d UV"
     % (d.x, d.y, d.z, tris, len(obj.data.uv_layers)))

# mise a l'echelle : le plus grand diametre horizontal -> DIAM metres
grand = max(d.x, d.y)
if grand > 0:
    k = DIAM / grand
    obj.scale = (k, k, k)
    bpy.ops.object.transform_apply(scale=True)
    dire("mise a l'echelle x%.4f -> arene de %.1f m" % (k, DIAM))

# origine au centre, sol pose a Z=0
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
obj.location = (0, 0, 0)
bpy.ops.object.transform_apply(location=True)
zs = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
obj.location.z = -min(zs)
bpy.ops.object.transform_apply(location=True)
d = obj.dimensions
dire("recentre: dims=(%.2f, %.2f, %.2f), base a Z=0" % (d.x, d.y, d.z))

# --- separation sol / decor -------------------------------------------------
# le sol de combat = tout ce qui est sous une hauteur de genou au centre
zs = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
z_haut = max(zs)
seuil = min(1.2, z_haut * 0.35)
rayon_jeu = DIAM * 0.42

import bmesh
bm = bmesh.new()
bm.from_mesh(obj.data)
bm.faces.ensure_lookup_table()
sol, decor = [], []
for f in bm.faces:
    c = obj.matrix_world @ f.calc_center_median()
    plat = f.normal.z > 0.55
    if c.z <= seuil and math.hypot(c.x, c.y) <= rayon_jeu and plat:
        sol.append(f)
    else:
        decor.append(f)
dire("partition: %d faces de sol jouable, %d faces de decor (seuil z=%.2f m, rayon=%.1f m)"
     % (len(sol), len(decor), seuil, rayon_jeu))
bm.free()

def exporter(faces_gardees, nom, chemin):
    bpy.ops.object.select_all(action="DESELECT")
    cp = obj.copy(); cp.data = obj.data.copy(); cp.name = nom
    bpy.context.collection.objects.link(cp)
    bm2 = bmesh.new(); bm2.from_mesh(cp.data); bm2.faces.ensure_lookup_table()
    a_virer = [f for i, f in enumerate(bm2.faces) if i not in faces_gardees]
    bmesh.ops.delete(bm2, geom=a_virer, context="FACES")
    bm2.to_mesh(cp.data); bm2.free()
    bpy.context.view_layer.objects.active = cp
    cp.select_set(True)
    n0 = sum(len(p.vertices) - 2 for p in cp.data.polygons)
    budget = 12000 if nom.endswith("SolCombat") else 90000
    if n0 > budget:
        md = cp.modifiers.new("dec", "DECIMATE")
        md.ratio = budget / float(n0)
        bpy.ops.object.modifier_apply(modifier=md.name)
        dire("  %s decime %d -> budget %d" % (nom, n0, budget))
    n = sum(len(p.vertices) - 2 for p in cp.data.polygons)
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
        object_types={"MESH"}, add_leaf_bones=False, bake_anim=False,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        mesh_smooth_type="FACE")
    dire("EXPORT %-16s %7d triangles -> %s" % (nom, n, os.path.basename(chemin)))
    bpy.data.objects.remove(cp, do_unlink=True)

idx_sol = set(f.index for f in [])  # recalcule proprement ci-dessous
bm = bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
idx_sol, idx_dec = set(), set()
for f in bm.faces:
    c = obj.matrix_world @ f.calc_center_median()
    plat = f.normal.z > 0.55
    if c.z <= seuil and math.hypot(c.x, c.y) <= rayon_jeu and plat:
        idx_sol.add(f.index)
    else:
        idx_dec.add(f.index)
bm.free()

exporter(idx_sol, "AR_SolCombat", "%s/SM_AR_SolCombat.fbx" % OUT)
exporter(idx_dec, "AR_Decor", "%s/SM_AR_Decor.fbx" % OUT)
dire("FIN")
