# -*- coding: utf-8 -*-
"""Arene de combat sur une plage, construite a la main (pas de Tripo).

Contraintes de gameplay Storm 4 :
  - un disque de sable PLAT et degage de 34 m : aucun relief sous les pieds,
    sinon les combattants s'accrochent ;
  - la mer d'un cote, des dunes de l'autre : le joueur lit tout de suite
    l'orientation de l'arene ;
  - budget serre pour l'Intel Iris Xe : trois meshes separes, chacun sous
    son plafond, aucun Nanite necessaire.

Sortie : SM_Plage_Sol.fbx (sable jouable), SM_Plage_Mer.fbx (plan d'eau),
         SM_Plage_Bordure.fbx (dunes + rochers, decor non collisionnable).
"""
import sys, os, math, random, bpy, bmesh
from mathutils import Vector

def dire(m):
    print("AWG_PL " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
RAYON_JEU = 17.0        # 34 m de diametre jouable
RAYON_TOTAL = 105.0     # la dalle depasse largement le champ de camera

random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def exporter(o, nom, chemin, budget):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    n0 = tris(o)
    if n0 > budget:
        m = o.modifiers.new("dec", "DECIMATE")
        m.ratio = budget / float(n0)
        bpy.ops.object.modifier_apply(modifier=m.name)
    if not o.data.uv_layers:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
        object_types={"MESH"}, add_leaf_bones=False, bake_anim=False,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        mesh_smooth_type="FACE")
    dire("EXPORT %-16s %6d -> %6d triangles  (%s)"
         % (nom, n0, tris(o), os.path.basename(chemin)))


# --------------------------------------------------- 1. le sable jouable
# grille dense au centre, relief NUL sous le rayon de jeu, puis une pente
# douce qui monte vers les dunes et descend vers la mer.
bpy.ops.mesh.primitive_grid_add(x_subdivisions=150, y_subdivisions=150,
                                size=RAYON_TOTAL * 2)
sol = bpy.context.active_object
sol.name = "Plage_Sol"

for v in sol.data.vertices:
    x, y = v.co.x, v.co.y
    d = math.hypot(x, y)
    if d <= RAYON_JEU:
        v.co.z = 0.0                      # zone de combat : parfaitement plate
        continue
    t = min((d - RAYON_JEU) / (RAYON_TOTAL - RAYON_JEU), 1.0)
    # lissage en S : la pente demarre a plat, aucune arete visible au raccord
    s3 = t * t * (3.0 - 2.0 * t)
    if y < 0:
        # cote mer : le sable descend lentement puis passe sous l'eau
        v.co.z = -5.5 * s3
    else:
        # cote terre : dunes, avec une ondulation douce
        h = 9.0 * s3
        h += 1.4 * s3 * math.sin(x * 0.14) * math.cos(y * 0.11)
        v.co.z = h
    # micro-grain de sable, jamais dans la zone de jeu
    v.co.z += random.uniform(-0.04, 0.04) * t

sol.data.update()
bpy.ops.object.shade_smooth()
plats = [v for v in sol.data.vertices if abs(v.co.z) < 1e-6]
dire("sol : %d triangles, %d sommets a Z=0 exact (disque de %.0f m)"
     % (tris(sol), len(plats), RAYON_JEU * 2))

# --------------------------------------------------- 2. la mer
bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=24, size=620)
mer = bpy.context.active_object
mer.name = "Plage_Mer"
mer.location = (0.0, -230.0, -1.30)     # la mer prend le relais sous la pente
bpy.ops.object.transform_apply(location=True)
bpy.ops.object.shade_smooth()
dire("mer : %d triangles, plan a Z=-0.55" % tris(mer))

# --------------------------------------------------- 3. bordure : rochers
rochers = []
for i in range(14):
    ang = (i / 14.0) * 2.0 * math.pi
    # uniquement du cote terre et sur les flancs : jamais devant la mer
    if -2.35 < ang - math.pi / 2 < 0.0:
        continue
    r = RAYON_JEU + random.uniform(3.5, 11.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,
        radius=random.uniform(1.1, 2.9),
        location=(math.cos(ang) * r, math.sin(ang) * r, 0.0))
    o = bpy.context.active_object
    o.name = "Rocher_%02d" % i
    o.scale = (1.0, random.uniform(0.7, 1.4), random.uniform(0.5, 0.9))
    o.rotation_euler = (0, 0, random.uniform(0, 6.28))
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    for v in o.data.vertices:                 # casse la silhouette de sphere
        v.co += Vector((random.uniform(-0.22, 0.22) for _ in range(3)))
    zmin = min((o.matrix_world @ v.co).z for v in o.data.vertices)
    o.location.z -= zmin + random.uniform(0.15, 0.55)   # a demi enfouis
    bpy.ops.object.transform_apply(location=True)
    bpy.ops.object.shade_flat()
    rochers.append(o)

bpy.ops.object.select_all(action="DESELECT")
for o in rochers:
    o.select_set(True)
bpy.context.view_layer.objects.active = rochers[0]
bpy.ops.object.join()
bordure = bpy.context.active_object
bordure.name = "Plage_Bordure"
dire("bordure : %d rochers fusionnes, %d triangles" % (len(rochers), tris(bordure)))

exporter(sol, "Plage_Sol", "%s/SM_Plage_Sol.fbx" % OUT, 20000)
exporter(mer, "Plage_Mer", "%s/SM_Plage_Mer.fbx" % OUT, 2000)
exporter(bordure, "Plage_Bordure", "%s/SM_Plage_Bordure.fbx" % OUT, 9000)
dire("FIN")
