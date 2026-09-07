# -*- coding: utf-8 -*-
"""Les quatre enchainements de coups de pied de BurnPanthera.

Identite demandee par Chris : kunoichi moyennement acrobate, redoutable en
ENCHAINEMENTS DE COUPS DE PIED, dont le dernier est charge de magma.

  1 FrappeMagma1  — chasse frontale, jambe droite (rapide, cadrage court)
  2 FrappeMagma2  — fouette circulaire, jambe gauche (le corps pivote)
  3 FrappeMagma3  — coup de pied retourne, droite (dos a la cible puis talon)
  4 EruptionFinale — coup de pied descendant qui fend le sol (le magma sort)

Technique eprouvee sur Meyo (garde_v2.py) : rotations en ESPACE MONDE autour
de la tete de l'os, deterministes quels que soient les rolls du rig. Elle
regarde -Y, sa gauche est +X, le haut est +Z.

Seules des ROTATIONS sont posees : aucune translation inventee, donc aucun
probleme d'unites. Les longueurs d'os restent celles du squelette.
Rendus de controle a l'image d'impact avant tout export.
"""
import sys, os, math, bpy
from mathutils import Vector, Matrix, Euler

def dire(m):
    print("AWG_KICK " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT, MODE = a[0], a[1], (a[2] if len(a) > 2 else "apercu")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
mesh = next((o for o in bpy.context.scene.objects
             if o.type == "MESH" and len(o.data.vertices) > 1000), None)
for o in list(bpy.context.scene.objects):
    if o.type == "MESH" and o is not mesh:
        bpy.data.objects.remove(o, do_unlink=True)
arm.name = "SK_BurnPantheraV2"
if arm.animation_data:
    arm.animation_data_clear()

# --- meme preparation que les clips valides --------------------------------
for o in ([arm, mesh] if mesh else [arm]):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for b in arm.data.edit_bones:
    b.use_connect = False
for b in arm.data.edit_bones:
    if (b.tail - b.head).length > 0.40:
        d = (b.tail - b.head).normalized()
        b.tail = b.head + d * 0.22
bpy.ops.object.mode_set(mode="OBJECT")

bpy.ops.object.mode_set(mode="POSE")
for pb in arm.pose.bones:
    pb.rotation_mode = "QUATERNION"

AXES = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}
OS = [b.name for b in arm.data.bones]


def raz():
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


def tourner(nom, axe, deg):
    """Rotation MONDE autour de la tete de l'os (robuste aux rolls)."""
    pb = arm.pose.bones.get(nom)
    if not pb or abs(deg) < 1e-6:
        return
    bpy.context.view_layer.update()
    R = Matrix.Rotation(math.radians(deg), 4, AXES[axe])
    t = pb.matrix.translation.copy()
    pb.matrix = (Matrix.Translation(t) @ R @ Matrix.Translation(-t)) @ pb.matrix


def cle(frame):
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame)


# --------------------------------------------------------------- postures
def garde(intensite=1.0):
    """Garde kunoichi : appuis courts, buste de trois quarts, poings hauts."""
    i = intensite
    tourner("Hips", "Z", -14 * i)
    tourner("Spine02", "X", 5 * i)
    tourner("Spine01", "X", 4 * i)
    tourner("Spine", "Z", 8 * i)
    tourner("neck", "Z", 8 * i)
    tourner("Head", "X", -5 * i)
    tourner("LeftUpLeg", "X", -12 * i)
    tourner("LeftLeg", "X", 20 * i)
    tourner("LeftFoot", "X", -10 * i)
    tourner("RightUpLeg", "X", 8 * i)
    tourner("RightLeg", "X", 22 * i)
    tourner("RightFoot", "X", -12 * i)
    tourner("LeftArm", "Y", 55 * i)
    tourner("LeftArm", "X", -20 * i)
    tourner("LeftForeArm", "X", -75 * i)
    tourner("RightArm", "Y", -52 * i)
    tourner("RightArm", "X", -12 * i)
    tourner("RightForeArm", "X", -88 * i)


def jambe(cote, cuisse_x, genou_x, pied_x=0.0, cuisse_z=0.0, cuisse_y=0.0):
    """Pose d'une jambe : angles en degres, espace monde."""
    tourner(cote + "UpLeg", "X", cuisse_x)
    if abs(cuisse_z) > 1e-6:
        tourner(cote + "UpLeg", "Z", cuisse_z)
    if abs(cuisse_y) > 1e-6:
        tourner(cote + "UpLeg", "Y", cuisse_y)
    tourner(cote + "Leg", "X", genou_x)
    tourner(cote + "Foot", "X", pied_x)



# ------------------------------------------------------------- liaisons
# Le moteur bascule d'un clip a l'autre SANS FONDU (lecture en noeud simple) :
# la derniere image d'un coup doit donc etre exactement la premiere du
# suivant, sinon l'enchainement saute. Ces quatre poses sont partagees entre
# les clips consecutifs — c'est ce qui rend la serie fluide.
def L0():                       # depart de la serie
    garde(1.0)


def L1():                       # fin du coup 1 = depart du coup 2
    garde(0.75)
    jambe("Right", -20, 26, -5)   # la jambe qui vient de frapper se repose devant
    tourner("Hips", "X", -5)      # le poids reste en avant
    tourner("Hips", "Z", 10)      # le bassin s'arme deja pour le fouette


def L2():                       # fin du coup 2 = depart du coup 3
    garde(0.6)
    jambe("Left", -24, 32, -5)    # appui gauche repose
    tourner("Hips", "Z", 22)      # le corps reste ouvert, pret a pivoter
    tourner("Spine02", "Z", 8)


def L3():                       # fin du coup 3 = depart du coup 4
    garde(0.55)
    jambe("Right", -16, 30, -6)
    tourner("Hips", "Z", -30)     # sortie de rotation, elle se replace
    tourner("Spine02", "X", 4)


def L4():                       # fin de la serie : retour en garde
    garde(1.0)


# ------------------------------------------------------------- les combos
# (frame, fonction de pose) ; 30 images par seconde
def frappe1():
    """Chasse frontale droite : chambre puis extension seche."""
    return [
        (0,  lambda: (L0(),)),
        (4,  lambda: (garde(0.7), jambe("Right", -55, 95, 5), tourner("Hips", "X", -6))),
        (8,  lambda: (garde(0.4), jambe("Right", -78, 8, -18), tourner("Hips", "X", -10),
                      tourner("Spine02", "X", 12), tourner("LeftArm", "X", 22))),
        (13, lambda: (garde(0.7), jambe("Right", -42, 60, 0), tourner("Hips", "X", -5))),
        (19, lambda: (L1(),)),
    ]


def frappe2():
    """Fouette circulaire gauche : le bassin pivote, la jambe balaie."""
    return [
        (0,  lambda: (L1(),)),
        (4,  lambda: (garde(0.6), jambe("Left", -52, 92, 5),
                      tourner("Hips", "Z", 26))),
        (9,  lambda: (garde(0.3), jambe("Left", -76, 14, -14),
                      tourner("Hips", "Z", 58), tourner("Spine02", "Z", 14),
                      tourner("RightArm", "Y", -70), tourner("LeftArm", "X", 34))),
        (14, lambda: (garde(0.6), jambe("Left", -40, 60, 0),
                      tourner("Hips", "Z", 26))),
        (20, lambda: (L2(),)),
    ]


def frappe3():
    """Coup de pied retourne droit : demi-tour, talon dans l'axe."""
    return [
        (0,  lambda: (L2(),)),
        (5,  lambda: (garde(0.5), tourner("Hips", "Z", -70), tourner("Spine", "Z", 24),
                      tourner("neck", "Z", 40))),
        (10, lambda: (garde(0.2), tourner("Hips", "Z", -128), tourner("Spine02", "Z", -14),
                      jambe("Right", -74, 10, -20, cuisse_z=-26),
                      tourner("neck", "Z", 62), tourner("LeftArm", "X", 40))),
        (15, lambda: (garde(0.5), tourner("Hips", "Z", -70),
                      jambe("Right", -32, 52, 0))),
        (22, lambda: (L3(),)),
    ]


def finale():
    """Coup de pied descendant : la jambe monte haut puis fend le sol."""
    return [
        (0,  lambda: (L3(),)),
        (5,  lambda: (garde(0.5), jambe("Right", -95, 30, 0), tourner("Hips", "X", -12),
                      tourner("Spine02", "X", -10), tourner("LeftArm", "Y", 80))),
        (9,  lambda: (garde(0.3), jambe("Right", -128, 6, 8), tourner("Hips", "X", -18),
                      tourner("Spine02", "X", -16), tourner("neck", "X", 10))),
        (14, lambda: (garde(0.2), jambe("Right", -34, 10, -22), tourner("Hips", "X", 10),
                      tourner("Spine02", "X", 13), tourner("Spine01", "X", 5),
                      tourner("LeftArm", "X", -30))),
        (20, lambda: (garde(0.6), jambe("Right", -16, 30, -6), tourner("Hips", "X", 5),
                      tourner("Spine02", "X", 6))),
        (27, lambda: (L4(),)),
    ]


def repos():
    """Garde au repos qui RESPIRE : le buste se souleve, les appuis vivent.
    Deux secondes en boucle, amplitude volontairement faible."""
    def souffle(k):
        # k dans [-1, 1] : inspiration a +1, expiration a -1
        garde(1.0)
        tourner("Spine02", "X", -2.4 * k)
        tourner("Spine01", "X", -1.8 * k)
        tourner("Spine", "X", -1.2 * k)
        tourner("neck", "X", 1.0 * k)
        tourner("Head", "X", 0.8 * k)
        tourner("LeftArm", "Y", 2.0 * k)
        tourner("RightArm", "Y", -2.0 * k)
        tourner("LeftUpLeg", "X", -1.2 * k)
        tourner("RightUpLeg", "X", 1.2 * k)
    return [(0, lambda: souffle(-1.0)), (15, lambda: souffle(0.4)),
            (30, lambda: souffle(1.0)), (45, lambda: souffle(0.2)),
            (59, lambda: souffle(-1.0))]


COMBOS = [("Repos", repos(), [30]), ("FrappeMagma1", frappe1(), [8]), ("FrappeMagma2", frappe2(), [9]),
          ("FrappeMagma3", frappe3(), [10]), ("EruptionFinale", finale(), [9, 14])]


def rendre(nom):
    cam_d = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("cam_" + nom, cam_d)
    bpy.context.collection.objects.link(cam)
    if not any(o.type == "LIGHT" for o in bpy.context.scene.objects):
        sd = bpy.data.lights.new("s", "SUN"); sd.energy = 4.0
        so = bpy.data.objects.new("sun", sd)
        bpy.context.collection.objects.link(so)
        so.rotation_euler = (math.radians(55), 0, math.radians(35))
    sc = bpy.context.scene; sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE"
    sc.render.resolution_x = 520; sc.render.resolution_y = 640
    cam.location = Vector((2.5, -2.7, 1.15))
    d = Vector((0, 0, 0.9)) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = "%s/kick_%s.png" % (OUT, nom)
    bpy.ops.render.render(write_still=True)
    dire("rendu %s" % nom)


for nom, etapes, images_apercu in COMBOS:
    arm.animation_data_create()
    act = bpy.data.actions.new(nom)
    arm.animation_data.action = act
    for frame, poser in etapes:
        bpy.context.scene.frame_set(frame)
        raz()
        poser()
        bpy.context.view_layer.update()
        cle(frame)
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "EASE_IN_OUT"
    fin = etapes[-1][0]
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, fin
    bpy.context.scene.render.fps = 30
    bpy.context.scene.render.fps_base = 1

    if MODE == "apercu":
        for f_ap in images_apercu:
            bpy.context.scene.frame_set(f_ap)
            bpy.ops.object.mode_set(mode="OBJECT")
            rendre("%s_i%d" % (nom, f_ap))
            bpy.ops.object.mode_set(mode="POSE")
        dire("%s : %d cles, duree %.2f s" % (nom, len(etapes), fin / 30.0))
    else:
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.select_all(action="DESELECT")
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        chemin = "%s/BPKICK_%s.fbx" % (OUT, nom)
        bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
            object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
            bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
            bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
            apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
            axis_forward="-Z", axis_up="Y")
        dire("EXPORT %s (%d octets, %.2f s)"
             % (os.path.basename(chemin), os.path.getsize(chemin), fin / 30.0))
        bpy.ops.object.mode_set(mode="POSE")
dire("FIN")
