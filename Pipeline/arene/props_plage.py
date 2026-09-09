# -*- coding: utf-8 -*-
"""Les accessoires de la plage : touffe d'oyat, rocher, bois flotte, coquillage.

POURQUOI DE LA GEOMETRIE ET PAS DES CARTES ALPHA

L'herbe se fait d'habitude avec des quads croises portant une texture a
decoupe (masked). Sur ce projet c'est un risque connu : sous l'exposition
verrouillee a EV 12, tout materiau masque ou opaque est un carre noir en
puissance, et la regle du projet impose de s'en tenir a l'additif ou au
purement geometrique. Une touffe faite de VRAIES lames — six brins effiles
de deux triangles chacun — coute douze triangles, ne demande aucune texture,
ne peut pas noircir, et se lit correctement sous tous les angles.

BUDGET

Chaque piece reste minuscule parce qu'elle sera instanciee par centaines.
L'instanciation (HISM) partage le maillage : c'est le nombre de TRIANGLES
VUS qui compte, pas le nombre d'objets.

Sortie : SM_Prop_Oyat.fbx, SM_Prop_Rocher.fbx, SM_Prop_BoisFlotte.fbx,
         SM_Prop_Coquillage.fbx
"""
import sys, os, math, random, bpy, bmesh
from mathutils import Vector

def dire(m):
    print("AWG_PR " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
random.seed(23)
bpy.ops.wm.read_factory_settings(use_empty=True)


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def exporter(o, chemin):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    if not o.data.uv_layers:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
        object_types={"MESH"}, add_leaf_bones=False, bake_anim=False,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        mesh_smooth_type="FACE")
    dire("EXPORT %-22s %4d triangles" % (os.path.basename(chemin), tris(o)))


def vider():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


# ------------------------------------------------------ 1. touffe d'oyat
# Six brins partant du meme point, penches dans des directions differentes,
# chacun effile vers la pointe. L'oyat des dunes pousse en touffes serrees.
vider()
maille = bmesh.new()
for i in range(6):
    ang = (i / 6.0) * 2.0 * math.pi + random.uniform(-0.3, 0.3)
    pente = random.uniform(0.30, 0.62)          # inclinaison du brin
    haut = random.uniform(0.34, 0.58)
    largeur = 0.022
    dx, dy = math.cos(ang), math.sin(ang)
    # base : deux sommets ecartes perpendiculairement au brin
    px, py = -dy * largeur, dx * largeur
    b1 = maille.verts.new((px, py, 0.0))
    b2 = maille.verts.new((-px, -py, 0.0))
    # milieu, deja penche et retreci
    mx, my = dx * pente * haut * 0.5, dy * pente * haut * 0.5
    m1 = maille.verts.new((mx + px * 0.6, my + py * 0.6, haut * 0.55))
    m2 = maille.verts.new((mx - px * 0.6, my - py * 0.6, haut * 0.55))
    # pointe : un seul sommet, le brin se termine en aiguille
    p = maille.verts.new((dx * pente * haut, dy * pente * haut, haut))
    maille.faces.new((b1, b2, m2, m1))
    maille.faces.new((m1, m2, p))
oyat = bpy.data.meshes.new("Oyat")
maille.to_mesh(oyat)
maille.free()
obj = bpy.data.objects.new("Prop_Oyat", oyat)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
bpy.ops.object.shade_flat()
exporter(obj, "%s/SM_Prop_Oyat.fbx" % OUT)

# --------------------------------------------------------- 2. rocher
vider()
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.55)
roc = bpy.context.active_object
roc.name = "Prop_Rocher"
for v in roc.data.vertices:
    v.co += Vector([random.uniform(-0.16, 0.16) for _ in range(3)])
    v.co.z *= 0.72                                   # ecrase : un galet, pas une bille
bpy.ops.object.shade_flat()
exporter(roc, "%s/SM_Prop_Rocher.fbx" % OUT)

# ---------------------------------------------------- 3. bois flotte
vider()
bpy.ops.mesh.primitive_cylinder_add(vertices=7, radius=0.13, depth=1.5,
                                    rotation=(0, math.pi / 2, 0))
bois = bpy.context.active_object
bois.name = "Prop_BoisFlotte"
for v in bois.data.vertices:
    # le tronc s'affine et se tord : un rondin parfait se voit tout de suite
    t = (v.co.x + 0.75) / 1.5
    v.co.y *= 0.75 + 0.45 * math.sin(t * 3.1)
    v.co.z *= 0.75 + 0.45 * math.cos(t * 2.4)
    v.co += Vector([random.uniform(-0.03, 0.03) for _ in range(3)])
bpy.ops.object.shade_flat()
exporter(bois, "%s/SM_Prop_BoisFlotte.fbx" % OUT)

# ---------------------------------------------------- 4. coquillage
vider()
bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.09, radius2=0.0,
                                depth=0.16)
coq = bpy.context.active_object
coq.name = "Prop_Coquillage"
for v in coq.data.vertices:
    # spirale : chaque etage tourne un peu plus que le precedent
    h = (v.co.z + 0.08) / 0.16
    ang = h * 1.9
    x, y = v.co.x, v.co.y
    v.co.x = x * math.cos(ang) - y * math.sin(ang)
    v.co.y = x * math.sin(ang) + y * math.cos(ang)
coq.rotation_euler = (math.pi / 2.3, 0, 0)
bpy.ops.object.transform_apply(rotation=True)
bpy.ops.object.shade_flat()
exporter(coq, "%s/SM_Prop_Coquillage.fbx" % OUT)

dire("FIN")
