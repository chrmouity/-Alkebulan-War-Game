# -*- coding: utf-8 -*-
"""Separe la robe de Meyo du corps, pour le Chaos Cloth.

Le tissu simule par Chaos doit etre une piece A PART :
  - SK_Meyo_Jupe.fbx : les faces de la robe sous la ligne des hanches,
    squelette et poids conserves (les positions skinnees servent d'ancrage
    cinematique a la simulation) ;
  - Meyo_PersoV7.fbx : le corps SANS ces faces (sinon la jupe simulee
    recouvrirait la jupe rigide en z-fighting).

La coupe se fait par hauteur : une face part dans la jupe si son centre est
sous le seuil ET si elle est majoritairement pesee sur le bassin/jambes
(la robe est skinnee la), jamais sur les bras.
"""
import sys, os, bpy, bmesh
from mathutils import Vector

def dire(m):
    print("AWG_SR " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DST_CORPS, DST_JUPE = a[0], a[1], a[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
mesh = next((o for o in bpy.context.scene.objects if o.type == "MESH"), None)
if not arm or not mesh:
    dire("ECHEC: armature ou mesh absent"); sys.exit(1)

# hauteur des hanches : tete de l'os Hips
hips = arm.data.bones.get("Hips")
z_hanches = (arm.matrix_world @ hips.head_local).z if hips else 0.95
seuil = z_hanches * 0.92          # la jupe commence juste sous les hanches
dire("hanches a %.3f m, coupe a %.3f m" % (z_hanches, seuil))

# groupes de bras : une face pesee dessus n'est JAMAIS de la jupe
bras = {mesh.vertex_groups[g].index for g in
        ("LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm",
         "RightHand", "LeftShoulder", "RightShoulder")
        if g in mesh.vertex_groups}

bm = bmesh.new()
bm.from_mesh(mesh.data)
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()
lay = bm.verts.layers.deform.active

jupe_faces = []
for f in bm.faces:
    c = mesh.matrix_world @ f.calc_center_median()
    if c.z >= seuil:
        continue
    # poids de bras sur un sommet de la face -> c'est une manche, pas la jupe
    du_bras = False
    for v in f.verts:
        dv = v[lay]
        if any(gi in bras and w > 0.30 for gi, w in dv.items()):
            du_bras = True; break
    if not du_bras:
        jupe_faces.append(f.index)
dire("faces de jupe : %d sur %d" % (len(jupe_faces), len(bm.faces)))
bm.free()

if len(jupe_faces) < 200:
    dire("ECHEC: coupe trop petite, seuil a revoir"); sys.exit(1)


def exporter(nom, garder_jupe, chemin):
    cp = mesh.copy(); cp.data = mesh.data.copy(); cp.name = nom
    bpy.context.collection.objects.link(cp)
    b2 = bmesh.new(); b2.from_mesh(cp.data); b2.faces.ensure_lookup_table()
    jf = set(jupe_faces)
    a_virer = [f for f in b2.faces
               if (f.index in jf) != garder_jupe]
    bmesh.ops.delete(b2, geom=a_virer, context="FACES")
    b2.to_mesh(cp.data); b2.free()
    # purge des sommets orphelins
    bpy.context.view_layer.objects.active = cp
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.delete_loose()
    bpy.ops.object.mode_set(mode="OBJECT")
    tris = sum(len(p.vertices) - 2 for p in cp.data.polygons)
    bpy.ops.object.select_all(action="DESELECT")
    cp.select_set(True); arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
        object_types={"ARMATURE", "MESH"}, add_leaf_bones=False,
        bake_anim=False, apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE")
    dire("EXPORT %-18s %6d triangles (%s)"
         % (nom, tris, os.path.basename(chemin)))
    bpy.data.objects.remove(cp, do_unlink=True)


exporter("MeyoCorps", False, DST_CORPS)
exporter("MeyoJupe", True, DST_JUPE)
dire("FIN")
