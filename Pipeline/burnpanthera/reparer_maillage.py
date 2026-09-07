# -*- coding: utf-8 -*-
"""Reparation du maillage de BurnPanthera (diagnostic astra 6, mesure) :
la reduction a 350k ouvrait des FISSURES (133 812 bords ouverts) parce que
le GLB Meshy porte des sommets DEDOUBLES sur les coutures : le decimateur
traite chaque copie separement et dechire la surface (jambes, ventre, visage).

Correctif : FUSIONNER les sommets superposes AVANT de reduire (la source
tombe alors a ~3 200 bords ouverts, valeur normale des vraies bordures UV).

Le reste est la chaine deja validee : echelle SEULE appliquee (recette Meyo),
os deconnectes avec queues raccourcies (bounds sains), controles numeriques
et tests de pose bloquants, export FBX aux reglages eprouves.
"""
import sys, os, math, bpy, bmesh
from mathutils import Euler

def dire(m):
    print("AWG_REP " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = a[0], a[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
mesh = max(meshes, key=lambda m: len(m.data.vertices))
for m in meshes:
    if m is not mesh:
        bpy.data.objects.remove(m, do_unlink=True)
mesh.name = "BurnPanthera"
arm.name = "SK_BurnPantheraV2"
if arm.animation_data:
    arm.animation_data_clear()


def bords_ouverts(o):
    """Nombre d'aretes n'appartenant qu'a UNE face : les vraies fissures."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    n = sum(1 for e in bm.edges if len(e.link_faces) < 2)
    bm.free()
    return n


bpy.context.view_layer.objects.active = mesh
tris0 = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
verts0 = len(mesh.data.vertices)
bo0 = bords_ouverts(mesh)
dire("SOURCE : %d tris, %d sommets, %d bords ouverts" % (tris0, verts0, bo0))

# --- LE CORRECTIF : souder les sommets superposes ---------------------------
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.object.mode_set(mode="OBJECT")
verts1 = len(mesh.data.vertices)
bo1 = bords_ouverts(mesh)
dire("SOUDEE : %d sommets (-%d doublons), %d bords ouverts"
     % (verts1, verts0 - verts1, bo1))

# --- reduction sur une surface desormais continue ---------------------------
if tris0 > 160000:
    mod = mesh.modifiers.new("dec", "DECIMATE")
    mod.ratio = 150000.0 / tris0
    bpy.ops.object.modifier_apply(modifier=mod.name)
tris2 = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
bo2 = bords_ouverts(mesh)
dire("REDUITE : %d tris, %d bords ouverts (avant correctif : 133812)" % (tris2, bo2))

bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()

# aucun sommet sans poids de skinning (sinon des morceaux restent figes)
sans_poids = sum(1 for v in mesh.data.vertices if not v.groups)
dire("sommets sans poids de skinning : %d" % sans_poids)

# --- echelle SEULE (recette Meyo : appliquer la rotation casse le bind) -----
for o in (arm, mesh):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

# --- os deconnectes puis queues raccourcies (bounds sains) -----------------
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for b in arm.data.edit_bones:
    b.use_connect = False
racc = 0
for b in arm.data.edit_bones:
    if (b.tail - b.head).length > 0.40:
        d = (b.tail - b.head).normalized()
        b.tail = b.head + d * 0.22
        racc += 1
bpy.ops.object.mode_set(mode="OBJECT")
dire("os : %d queues raccourcies, tetes intactes" % racc)

# --- controles bloquants ----------------------------------------------------
ok = True
def controle(nom, cond, detail):
    global ok
    dire("  [%s] %-34s %s" % ("OK " if cond else "ECHEC", nom, detail))
    if not cond: ok = False

hauteur = (max((mesh.matrix_world @ v.co).z for v in mesh.data.vertices)
           - min((mesh.matrix_world @ v.co).z for v in mesh.data.vertices))
controle("hauteur 1.50-2.00 m", 1.50 <= hauteur <= 2.00, "%.3f m" % hauteur)
controle("echelle armature = 1", all(abs(s - 1.0) < 1e-4 for s in arm.scale),
         "(%.4f, %.4f, %.4f)" % tuple(arm.scale))
controle("aucun os > 1 m", max(b.length for b in arm.data.bones) < 1.0,
         "max=%.3f m" % max(b.length for b in arm.data.bones))
controle("skinning complet", sans_poids == 0, "%d sommets orphelins" % sans_poids)
controle("fissures resorbees", bo2 < 20000, "%d bords ouverts" % bo2)

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
for nom, os_, rot in (("genou gauche", "LeftLeg", (math.radians(-60), 0, 0)),
                      ("coude droit", "RightForeArm", (0, 0, math.radians(60))),
                      ("bassin", "Hips", (0, 0, math.radians(35)))):
    pb = arm.pose.bones.get(os_)
    if pb is None:
        controle(nom, False, "os absent"); continue
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler(rot, "XYZ")
    bpy.context.view_layer.update()
    ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    md = ev.to_mesh()
    etendue = max((ev.matrix_world @ v.co).length for v in md.vertices)
    ev.to_mesh_clear()
    controle(nom, etendue < 5.0, "etendue %.2f m" % etendue)
    pb.rotation_euler = Euler((0, 0, 0), "XYZ")
    bpy.context.view_layer.update()
bpy.ops.object.mode_set(mode="OBJECT")

if not ok:
    dire("STOP : un controle a echoue, AUCUN export")
    sys.exit(0)

bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
chemin = "%s/SK_BurnPantheraV4.fbx" % OUT
bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
    object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
    axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE")
dire("EXPORT OK : %s (%d octets)" % (chemin, os.path.getsize(chemin)))
dire("FIN")
