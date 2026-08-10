# -*- coding: utf-8 -*-
"""Rig de BurnPanthera : l'armature de Meyo (memes noms d'os, memes rolls —
tout le moveset existant reste compatible) est AJUSTEE aux proportions du
mesh par reperes mesures (tranches de sommets), puis peaux automatiques.

Etapes :
 1. import du GLB (copie de travail, l'original n'est jamais modifie) ;
 2. decimation 1.13M -> ~150k tris (jeu + poids automatiques stables) ;
 3. mesure des reperes : ligne des bras, epaules, hanches, genoux, chevilles ;
 4. import de l'armature de Meyo, ajustement des articulations en Edit Mode ;
 5. parentage avec poids automatiques ;
 6. export FBX SK_BurnPanthera + rendus de controle (T-pose et bras baisses).
"""
import sys, os, math, bpy
from mathutils import Vector, Matrix

def dire(m):
    print("AWG_RIG " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, RIG_MEYO, OUT = a[0], a[1], a[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
mesh = next(o for o in bpy.context.scene.objects if o.type == "MESH")
mesh.name = "BurnPanthera"

# --- 2. decimation ----------------------------------------------------------
bpy.context.view_layer.objects.active = mesh
tris0 = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
mod = mesh.modifiers.new("dec", "DECIMATE")
mod.ratio = 150000.0 / max(tris0, 150000)
bpy.ops.object.modifier_apply(modifier=mod.name)
tris1 = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
dire("decimation : %d -> %d tris" % (tris0, tris1))

# --- 3. reperes -------------------------------------------------------------
vs = [mesh.matrix_world @ v.co for v in mesh.data.vertices]
zmin = min(v.z for v in vs); zmax = max(v.z for v in vs)
H = zmax - zmin
dire("hauteur totale %.2f m (pieds z=%.2f)" % (H, zmin))

# ligne des bras : tranche de plus grande largeur |x|
NB = 80
meilleures = (0.0, zmin)
for i in range(NB):
    z0 = zmin + H * i / NB; z1 = z0 + H / NB
    xs = [abs(v.x) for v in vs if z0 <= v.z < z1]
    if xs:
        larg = max(xs)
        if larg > meilleures[0]:
            meilleures = (larg, (z0 + z1) * 0.5)
BRAS_Z = meilleures[1]; MAIN_X = meilleures[0]
dire("ligne des bras z=%.2f, bout des doigts x=%.2f" % (BRAS_Z, MAIN_X))

# largeur du torse sur la ligne des bras : premiere densite pres du centre
xs_ligne = sorted(abs(v.x) for v in vs if abs(v.z - BRAS_Z) < H * 0.02)
# l'epaule ~ ou la densite de sommets s'effondre apres le torse
EPAULE_X = None
if xs_ligne:
    import bisect
    for seuil in [x * 0.01 for x in range(8, 40)]:
        n_avant = bisect.bisect_left(xs_ligne, seuil)
        n_apres = bisect.bisect_left(xs_ligne, seuil + 0.03) - n_avant
        if n_avant > len(xs_ligne) * 0.35 and n_apres < len(xs_ligne) * 0.02:
            EPAULE_X = seuil
            break
if EPAULE_X is None:
    EPAULE_X = MAIN_X * 0.22
dire("epaule x=%.2f" % EPAULE_X)

# jambes : centre de la cheville = centroide des sommets sous 8%% de H
bas = [v for v in vs if v.z < zmin + H * 0.08 and v.x > 0.02]
CHEV = Vector((sum(v.x for v in bas) / len(bas),
               sum(v.y for v in bas) / len(bas), zmin + H * 0.045))
dire("cheville droite ~ (%.2f, %.2f, %.2f)" % (CHEV.x, CHEV.y, CHEV.z))

HANCHE_Z = zmin + H * 0.52
GENOU_Z = zmin + H * 0.28
TETE_Z = zmin + H * 0.86      # base du crane (la coiffe depasse au-dessus)
COU_Z = zmin + H * 0.80
COUDE_X = EPAULE_X + (MAIN_X - EPAULE_X) * 0.45
POIGNET_X = EPAULE_X + (MAIN_X - EPAULE_X) * 0.82
HANCHE_X = max(0.06, EPAULE_X * 0.55)

# --- 4. armature de Meyo ajustee -------------------------------------------
avant = set(bpy.context.scene.objects)
bpy.ops.import_scene.fbx(filepath=RIG_MEYO)
arm = next(o for o in bpy.context.scene.objects
           if o.type == "ARMATURE" and o not in avant)
for o in [x for x in bpy.context.scene.objects
          if x not in (arm, mesh) and x not in avant]:
    bpy.data.objects.remove(o, do_unlink=True)
arm.name = "SK_BurnPanthera"
if arm.animation_data:
    arm.animation_data_clear()

bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones

def placer(nom, tete, queue=None):
    b = eb.get(nom)
    if not b:
        dire("  os absent : " + nom)
        return
    delta = Vector(tete) - b.head
    b.head = Vector(tete)
    if queue is not None:
        b.tail = Vector(queue)
    else:
        b.tail = b.tail + delta

Y = 0.0
placer("Hips", (0, Y, HANCHE_Z), (0, Y, HANCHE_Z + 0.10))
placer("Spine", (0, Y, HANCHE_Z + 0.10), (0, Y, HANCHE_Z + 0.22))
placer("Spine01", (0, Y, HANCHE_Z + 0.22), (0, Y, HANCHE_Z + 0.34))
placer("Spine02", (0, Y, HANCHE_Z + 0.34), (0, Y, COU_Z))
placer("neck", (0, Y, COU_Z), (0, Y, TETE_Z))
placer("Head", (0, Y, TETE_Z), (0, Y, TETE_Z + 0.14))
for cote, s in (("Left", 1.0), ("Right", -1.0)):
    placer(cote + "Shoulder", (s * 0.03, Y, COU_Z - 0.02), (s * EPAULE_X, Y, BRAS_Z))
    placer(cote + "Arm", (s * EPAULE_X, Y, BRAS_Z), (s * COUDE_X, Y, BRAS_Z))
    placer(cote + "ForeArm", (s * COUDE_X, Y, BRAS_Z), (s * POIGNET_X, Y, BRAS_Z))
    placer(cote + "Hand", (s * POIGNET_X, Y, BRAS_Z), (s * MAIN_X * 0.97, Y, BRAS_Z))
    placer(cote + "UpLeg", (s * HANCHE_X, Y, HANCHE_Z), (s * HANCHE_X, CHEV.y, GENOU_Z))
    placer(cote + "Leg", (s * HANCHE_X, CHEV.y, GENOU_Z), (s * CHEV.x, CHEV.y, CHEV.z))
    placer(cote + "Foot", (s * CHEV.x, CHEV.y, CHEV.z), (s * CHEV.x, CHEV.y - 0.14, zmin + 0.02))
# doigts et autres os : entraines par les deltas des mains (approximation T-pose)
bpy.ops.object.mode_set(mode="OBJECT")
dire("armature ajustee (%d os)" % len(arm.data.bones))

# --- 5. poids automatiques --------------------------------------------------
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
dire("poids automatiques : %d groupes sur le mesh" % len(mesh.vertex_groups))

# --- 6. rendu de controle : T-pose et bras baisses --------------------------
def rendre(nom):
    cam_d = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("cam" + nom, cam_d)
    bpy.context.collection.objects.link(cam)
    if not any(o.type == "LIGHT" for o in bpy.context.scene.objects):
        sd = bpy.data.lights.new("s", "SUN"); sd.energy = 4.0
        so = bpy.data.objects.new("sun", sd)
        bpy.context.collection.objects.link(so)
        so.rotation_euler = (math.radians(50), 0, math.radians(30))
    sc = bpy.context.scene; sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE"
    sc.render.resolution_x = 520; sc.render.resolution_y = 700
    cam.location = Vector((2.6, -2.6, 0.4))
    d = Vector((0, 0, 0.0)) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = "%s/rig_%s.png" % (OUT, nom)
    bpy.ops.render.render(write_still=True)
    dire("rendu " + nom)

rendre("tpose")
# test de deformation : bras baisses de 60 deg en espace monde
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"
AXES = {"Y": Vector((0, 1, 0))}
def tourner(nom, deg):
    pb = arm.pose.bones.get(nom)
    if not pb: return
    bpy.context.view_layer.update()
    R = Matrix.Rotation(math.radians(deg), 4, AXES["Y"])
    t = pb.matrix.translation.copy()
    pb.matrix = (Matrix.Translation(t) @ R @ Matrix.Translation(-t)) @ pb.matrix
tourner("LeftArm", 60)
tourner("RightArm", -60)
bpy.ops.object.mode_set(mode="OBJECT")
rendre("bras_baisses")
# retour T-pose pour l'export
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
for pb in arm.pose.bones:
    pb.rotation_euler = (0, 0, 0)
bpy.ops.object.mode_set(mode="OBJECT")

# --- 7. export --------------------------------------------------------------
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
chemin = "%s/SK_BurnPanthera.fbx" % OUT
bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
    object_types={"ARMATURE", "MESH"}, add_leaf_bones=False,
    bake_anim=False, apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
    path_mode="COPY", embed_textures=True)
dire("EXPORT %s (%d octets)" % (chemin, os.path.getsize(chemin)))
dire("FIN")
