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
    arm.pose.bones["Hips"].keyframe_insert("location", frame=frame)


# --------------------------------------------------------------- visee
# Poser un coup en devinant des angles ne marche pas : mesure faite le 07/09,
# le direct n'avancait que de 18 cm quand la garde en fait deja 9. On dit
# maintenant OU va le membre, et la rotation est calculee pour l'y amener.
def pointer(os_haut, os_bout, direction):
    """Oriente <os_haut> pour que la ligne os_haut -> os_bout vise <direction>."""
    pb = arm.pose.bones.get(os_haut)
    bout = arm.pose.bones.get(os_bout)
    d = Vector(direction)
    if not pb or not bout or d.length < 1e-6:
        return
    bpy.context.view_layer.update()
    o = pb.matrix.translation.copy()
    cur = bout.matrix.translation - o
    if cur.length < 1e-6:
        return
    R = cur.normalized().rotation_difference(d.normalized()).to_matrix().to_4x4()
    pb.matrix = (Matrix.Translation(o) @ R @ Matrix.Translation(-o)) @ pb.matrix
    bpy.context.view_layer.update()


def tendre(cote, direction, poignet=0.0):
    """Bras TENDU dans <direction> : epaule et coude alignes (deux passes,
    car redresser l'epaule desaligne le coude)."""
    for _ in range(3):
        pointer(cote + "ForeArm", cote + "Hand", direction)
        pointer(cote + "Arm", cote + "Hand", direction)
    if abs(poignet) > 1e-6:
        tourner(cote + "Hand", "X", poignet)


def plier(cote, dir_bras, dir_avant, poignet=0.0):
    """Bras PLIE (crochet, uppercut) : le bras vise une direction, l'avant-bras
    une autre — c'est l'angle entre les deux qui fait le coude."""
    pointer(cote + "Arm", cote + "ForeArm", dir_bras)
    pointer(cote + "ForeArm", cote + "Hand", dir_avant)
    if abs(poignet) > 1e-6:
        tourner(cote + "Hand", "X", poignet)


def descendre(dz):
    """Abaisse le bassin de dz metres (negatif = elle s'accroupit)."""
    pb = arm.pose.bones["Hips"]
    bpy.context.view_layer.update()
    m = pb.matrix.copy()
    m.translation = m.translation + Vector((0.0, 0.0, dz))
    pb.matrix = m
    bpy.context.view_layer.update()


def jambe_ik(cote, cible, genou_vers=(0.0, -1.0, 0.0)):
    """Place le pied sur <cible> par IK deux os. Au-dela de sa portee la
    jambe se tend simplement dans cette direction : c'est ce qui donne au
    balayage une allonge reelle au lieu d'une jambe repliee."""
    bpy.context.view_layer.update()
    cu = arm.pose.bones[cote + "UpLeg"]
    ti = arm.pose.bones[cote + "Leg"]
    pi = arm.pose.bones[cote + "Foot"]
    H = cu.matrix.translation.copy()
    a = (ti.matrix.translation - H).length
    b = (pi.matrix.translation - ti.matrix.translation).length
    D = Vector(cible) - H
    d = min(D.length, (a + b) * 0.999)
    if d < 1e-5:
        return
    u = D.normalized()
    x = (d * d + a * a - b * b) / (2.0 * d)
    h = max(a * a - x * x, 0.0) ** 0.5
    n = Vector(genou_vers) - u * Vector(genou_vers).dot(u)
    n = n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))
    K = H + u * x + n * h          # le genou, du bon cote
    pointer(cote + "UpLeg", cote + "Leg", K - H)
    pointer(cote + "Leg", cote + "Foot", (H + u * d) - K)


def tendre_jambe(cote, direction, pied_x=0.0, portee=1.0):
    """Jambe dans <direction>, plus ou moins tendue. <portee> = fraction de
    la longueur de jambe : 0,4 = repliee sous elle, 1 = tendue."""
    bpy.context.view_layer.update()
    H = arm.pose.bones[cote + "UpLeg"].matrix.translation.copy()
    a = (arm.pose.bones[cote + "Leg"].matrix.translation - H).length
    b = (arm.pose.bones[cote + "Foot"].matrix.translation
         - arm.pose.bones[cote + "Leg"].matrix.translation).length
    L = (a + b) * min(max(portee, 0.2), 0.999)
    jambe_ik(cote, H + Vector(direction).normalized() * L, genou_vers=direction)
    if abs(pied_x) > 1e-6:
        tourner(cote + "Foot", "X", pied_x)


raz()
bpy.context.view_layer.update()
# positions au repos : c'est la que l'appui doit rester quand elle s'accroupit
REPOS = {b.name: arm.pose.bones[b.name].matrix.translation.copy()
         for b in arm.data.bones}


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
    bras("Left", 55 * i, -20 * i, -75 * i, -18 * i)
    bras("Right", -52 * i, -12 * i, -88 * i, -22 * i)


def bras(cote, epaule_y, epaule_x=0.0, coude_x=0.0, main_x=0.0, epaule_z=0.0):
    """Bras complet : epaule, coude, POIGNET. Le rig n a pas de doigts,
    l expressivite des mains passe donc par l angle du poignet."""
    tourner(cote + "Arm", "Y", epaule_y)
    if abs(epaule_x) > 1e-6:
        tourner(cote + "Arm", "X", epaule_x)
    if abs(epaule_z) > 1e-6:
        tourner(cote + "Arm", "Z", epaule_z)
    tourner(cote + "ForeArm", "X", coude_x)
    if abs(main_x) > 1e-6:
        tourner(cote + "Hand", "X", main_x)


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


def P1():                       # fin du direct = depart du crochet
    garde(0.8)
    tourner("Hips", "Z", -12)
    bras("Left", 58, -38, -60, -24)
    bras("Right", -54, -4, -94, -24)


def P2():                       # fin du crochet = depart du balayage
    garde(0.7)
    tourner("Hips", "Z", 12)
    tourner("Spine02", "X", 8)
    bras("Right", -58, -30, -70, -26)
    bras("Left", 58, -6, -88, -20)


def P3():                       # fin du balayage = depart du coup de grace
    garde(0.5)
    jambe("Left", -6, 44, -10)
    tourner("Spine02", "X", 14)
    bras("Left", 70, -16, -54, 4)
    bras("Right", -50, 18, -98, -22)


# ------------------------------------------------------------- les combos
# (frame, fonction de pose) ; 30 images par seconde
def frappe1():
    """Chasse frontale droite : le bras gauche fend, le droit contre-balance."""
    return [
        (0,  lambda: (L0(),)),
        (3,  lambda: (garde(0.7), jambe("Right", -55, 95, 5), tourner("Hips", "X", -6),
                      bras("Left", 62, -34, -58, -30),
                      bras("Right", -46, 18, -102, -14))),
        (6,  lambda: (garde(0.35), jambe("Right", -78, 8, -18), tourner("Hips", "X", -10),
                      tourner("Spine02", "X", 12),
                      bras("Left", 70, -62, -22, -44),
                      bras("Right", -40, 46, -118, -8))),
        (10, lambda: (garde(0.7), jambe("Right", -42, 60, 0), tourner("Hips", "X", -5),
                      bras("Left", 60, -30, -60, -26),
                      bras("Right", -50, 6, -96, -18))),
        (14, lambda: (L1(),)),
    ]


def frappe2():
    """Fouette circulaire gauche : le bras droit balaie avec le bassin."""
    return [
        (0,  lambda: (L1(),)),
        (3,  lambda: (garde(0.55), jambe("Left", -52, 92, 5), tourner("Hips", "Z", 26),
                      bras("Right", -60, -40, -64, -26),
                      bras("Left", 66, 30, -70, -20))),
        (7,  lambda: (garde(0.25), jambe("Left", -76, 14, -14),
                      tourner("Hips", "Z", 58), tourner("Spine02", "Z", 14),
                      bras("Right", -78, -66, -26, -40, epaule_z=-24),
                      bras("Left", 58, 52, -96, -12))),
        (11, lambda: (garde(0.6), jambe("Left", -40, 60, 0), tourner("Hips", "Z", 26),
                      bras("Right", -62, -22, -70, -24),
                      bras("Left", 60, 18, -84, -16))),
        (15, lambda: (L2(),)),
    ]


def frappe3():
    """Coup de pied retourne : bras serres pour lancer la rotation, puis ouverture."""
    return [
        (0,  lambda: (L2(),)),
        (4,  lambda: (garde(0.45), tourner("Hips", "Z", -70), tourner("Spine", "Z", 24),
                      tourner("neck", "Z", 40),
                      bras("Left", 40, 10, -128, -34),
                      bras("Right", -38, 8, -132, -30))),
        (8,  lambda: (garde(0.18), tourner("Hips", "Z", -128), tourner("Spine02", "Z", -14),
                      jambe("Right", -74, 10, -20, cuisse_z=-26),
                      tourner("neck", "Z", 62),
                      bras("Left", 74, -48, -34, -38),
                      bras("Right", -30, 30, -140, -26))),
        (12, lambda: (garde(0.5), tourner("Hips", "Z", -70), jambe("Right", -32, 52, 0),
                      bras("Left", 58, -18, -72, -24),
                      bras("Right", -48, 10, -100, -20))),
        (17, lambda: (L3(),)),
    ]


def finale():
    """Coup descendant : les deux bras montent haut puis fouettent vers le sol."""
    return [
        (0,  lambda: (L3(),)),
        (4,  lambda: (garde(0.45), jambe("Right", -95, 30, 0), tourner("Hips", "X", -12),
                      tourner("Spine02", "X", -10),
                      bras("Left", 96, -30, -40, -40),
                      bras("Right", -92, -26, -44, -36))),
        (7,  lambda: (garde(0.25), jambe("Right", -128, 6, 8), tourner("Hips", "X", -18),
                      tourner("Spine02", "X", -16), tourner("neck", "X", 10),
                      bras("Left", 118, -44, -20, -50),
                      bras("Right", -112, -40, -24, -46))),
        (11, lambda: (garde(0.18), jambe("Right", -34, 10, -22), tourner("Hips", "X", 10),
                      tourner("Spine02", "X", 13), tourner("Spine01", "X", 5),
                      bras("Left", 34, 62, -54, 26),
                      bras("Right", -30, 58, -58, 22))),
        (16, lambda: (garde(0.6), jambe("Right", -16, 30, -6), tourner("Hips", "X", 5),
                      tourner("Spine02", "X", 6),
                      bras("Left", 52, 10, -70, -14),
                      bras("Right", -50, 8, -80, -18))),
        (22, lambda: (L4(),)),
    ]


def repos():
    """Garde au repos qui RESPIRE : buste, nuque, bras et appuis vivent.
    Deux secondes en boucle, amplitude volontairement faible."""
    def souffle(k):
        garde(1.0)
        tourner("Spine02", "X", -2.4 * k)
        tourner("Spine01", "X", -1.8 * k)
        tourner("Spine", "X", -1.2 * k)
        tourner("neck", "X", 1.0 * k)
        tourner("Head", "X", 0.8 * k)
        # les bras suivent la respiration au lieu de rester figes
        bras("Left", 2.6 * k, -1.6 * k, 3.0 * k, 2.2 * k)
        bras("Right", -2.6 * k, -1.4 * k, 3.2 * k, 2.0 * k)
        tourner("LeftUpLeg", "X", -1.2 * k)
        tourner("RightUpLeg", "X", 1.2 * k)
    return [(0, lambda: souffle(-1.0)), (15, lambda: souffle(0.4)),
            (30, lambda: souffle(1.0)), (45, lambda: souffle(0.2)),
            (59, lambda: souffle(-1.0))]


def poing1():
    """Direct du gauche. Le poing part VERS -Y (son regard) et croise
    legerement vers l'axe du corps : c'est tendre() qui garantit l'allonge."""
    return [
        (0,  lambda: (L4(),)),
        (3,  lambda: (garde(0.8), tourner("Hips", "Z", -8),          # elle s'arme
                      plier("Left", (0.55, 0.10, -0.25), (-0.15, -0.55, 0.82), -22),
                      bras("Right", -54, -6, -96, -26))),
        (6,  lambda: (garde(0.35), tourner("Hips", "Z", 14), tourner("Spine02", "Z", -10),
                      tendre("Left", (-0.16, -0.98, 0.06), -14),     # LE DIRECT
                      plier("Right", (-0.60, 0.15, -0.30), (0.20, -0.45, 0.87), -26))),
        (10, lambda: (garde(0.75), tourner("Hips", "Z", -2),
                      plier("Left", (0.50, -0.25, -0.20), (-0.10, -0.62, 0.78), -20),
                      bras("Right", -52, 2, -92, -22))),
        (14, lambda: (P1(),)),
    ]


def poing2():
    """Crochet du droit : le coude s'ouvre sur le cote, l'avant-bras croise
    devant. La hanche lance, le buste accompagne."""
    return [
        (0,  lambda: (P1(),)),
        (3,  lambda: (garde(0.7), tourner("Hips", "Z", -26),
                      plier("Right", (-0.72, 0.20, -0.24), (0.05, -0.35, 0.93), -28),
                      bras("Left", 60, -34, -62, -20))),
        (6,  lambda: (garde(0.35), tourner("Hips", "Z", 28), tourner("Spine02", "Z", -18),
                      plier("Right", (-0.62, -0.62, 0.28),      # le coude sort
                            (0.62, -0.78, 0.05), -30),          # l'avant-bras croise
                      plier("Left", (0.55, 0.05, -0.30), (-0.10, -0.40, 0.91), -22))),
        (10, lambda: (garde(0.7), tourner("Hips", "Z", 4),
                      plier("Right", (-0.60, -0.20, -0.20), (0.25, -0.60, 0.76), -26),
                      bras("Left", 58, -12, -84, -20))),
        (14, lambda: (P2(),)),
    ]


def balayage():
    """Balayage bas. Elle DESCEND vraiment (bassin -32 cm, appui tenu au sol
    par IK) et la jambe part TENDUE : sans cela le pied sortait moins loin
    que la garde (mesure du 07/09)."""
    def accroupie(dz, lacet, buste, dir_main):
        """Le lacet et le buste AVANT l'IK : sinon la rotation du bassin fait
        glisser l'appui qu'on vient de planter."""
        garde(0.3)
        tourner("Hips", "Z", lacet)
        tourner("Spine02", "X", buste)
        descendre(dz)
        jambe_ik("Left", REPOS["LeftFoot"])        # l'appui reste plante
        tendre("Left", dir_main, 30)               # la main cherche le sol
        plier("Right", (-0.55, -0.30, 0.10), (0.30, -0.70, 0.65), -18)
    def arc(f):
        """L'arc du balayage, image par image. Deux cles suffisaient pour un
        coup de pied, pas ici : entre deux poses l'interpolation faisait
        passer la jambe par la verticale et le pied traversait le sol
        (-8,6 cm mesures). On decrit donc chaque image."""
        u = (f - 4) / 7.0                       # 0 a l'armement, 1 a la fin
        ang = math.radians(-80.0 + 165.0 * u)   # de sa droite vers sa gauche
        creux = math.sin(math.pi * min(max(u, 0.0), 1.0))
        accroupie(-0.24 - 0.11 * creux, -26 + 70 * u, 24 + 12 * creux,
                  (0.32, -0.42 + 0.12 * u, -0.84))
        # Le pied doit RESTER PRES DU SOL pendant qu'elle s'arme : une jambe
        # repliee sous un bassin a 76 cm laisse le pied a 64 cm en l'air,
        # ce qui se lit comme un genou leve, pas comme un balayage (mesure).
        # Elle part donc jambe tendue vers le bas, et l'ouvre en fouettant.
        v = min(u / 0.30, 1.0)
        zc = -0.93 + 0.41 * v
        ch = (1.0 - zc * zc) ** 0.5
        tendre_jambe("Right", (math.sin(ang) * ch, -math.cos(ang) * ch, zc),
                     pied_x=-12, portee=0.80 + 0.20 * v)
    etapes = [(0, lambda: (P2(),))]
    etapes += [(f, (lambda g: (lambda: arc(g)))(f)) for f in range(4, 12)]
    etapes += [(13, lambda: (accroupie(-0.16, 12, 16, (0.26, -0.60, -0.75)),
                             jambe_ik("Right", REPOS["RightFoot"]
                                      + Vector((0.10, -0.06, 0.05))))),
               (17, lambda: (P3(),))]
    return etapes


def coup_de_grace():
    """Uppercut du droit puis genou : le bras pointe vers le BAS, l'avant-bras
    remonte a la verticale — c'est l'angle du coude qui fait l'uppercut."""
    return [
        (0,  lambda: (P3(),)),
        (4,  lambda: (garde(0.5), tourner("Spine02", "X", 16), tourner("Hips", "Z", -22),
                      plier("Right", (-0.30, 0.25, -0.92),        # le poing part d'en bas
                            (-0.05, -0.35, -0.94), 16),
                      bras("Left", 62, -22, -70, -22))),
        (8,  lambda: (garde(0.25), tourner("Spine02", "X", -20), tourner("Hips", "Z", 18),
                      jambe("Right", -92, 88, 10),                # le genou monte avec
                      # bras TENDU vers le haut : replie, le poing ne montait
                      # que de 11 cm (mesure) — c'est ce qui envoie l'adversaire
                      tendre("Right", (0.04, -0.42, 0.91), -30),
                      plier("Left", (0.52, -0.10, -0.25), (-0.12, -0.50, 0.86), -20))),
        (13, lambda: (garde(0.45), tourner("Spine02", "X", -6), jambe("Right", -46, 62, 0),
                      plier("Right", (-0.45, -0.45, 0.10), (0.10, -0.60, 0.79), -28),
                      bras("Left", 60, 6, -86, -18))),
        (19, lambda: (L4(),)),
    ]


COMBOS = [("Repos", repos(), [30]),
          ("FrappeMagma1", frappe1(), [6]), ("FrappeMagma2", frappe2(), [7]),
          ("FrappeMagma3", frappe3(), [8]), ("EruptionFinale", finale(), [7, 11]),
          ("Poing1", poing1(), [6]), ("Poing2", poing2(), [6]),
          ("Balayage", balayage(), [8]), ("CoupDeGrace", coup_de_grace(), [8, 4])]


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
        if frame in images_apercu:      # on MESURE le coup, on ne le devine pas
            h = arm.pose.bones["Hips"].matrix.translation
            def av(o, h=h):
                return -(arm.pose.bones[o].matrix.translation - h).y * 100.0
            pied = max(("LeftFoot", "RightFoot"),
                       key=lambda o: (arm.pose.bones[o].matrix.translation
                                      - h).to_2d().length)
            pv = arm.pose.bones[pied].matrix.translation
            def tension(c):
                e = arm.pose.bones[c + "Arm"].matrix.translation
                co = arm.pose.bones[c + "ForeArm"].matrix.translation
                m = arm.pose.bones[c + "Hand"].matrix.translation
                lg = (co - e).length + (m - co).length
                return (m - e).length * 100.0, lg * 100.0, m.z * 100.0
            tg, lg, zg = tension("Left")
            td, ld, zd = tension("Right")
            dire("MESURE %s i%d : poing G av %.0f cm tendu %.0f/%.0f h %.0f | "
                 "D av %.0f cm tendu %.0f/%.0f h %.0f | %s ecart %.0f haut %.0f | "
                 "bassin %.0f"
                 % (nom, frame, av("LeftHand"), tg, lg, zg,
                    av("RightHand"), td, ld, zd, pied,
                    (pv - h).to_2d().length * 100.0, pv.z * 100.0, h.z * 100.0))
    # ACCELERATION : lent a l arme, explosif a l impact, decompression apres.
    # (avant : tout en BEZIER doux, d ou des coups mous)
    f_impact = images_apercu[0] if images_apercu else None
    cles = sorted(f for f, _ in etapes)
    f_arme = None
    if f_impact in cles:
        k = cles.index(f_impact)
        f_arme = cles[k - 1] if k > 0 else None
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            f = round(kp.co.x)
            if f_arme is not None and f == f_arme:
                kp.interpolation = "QUAD"; kp.easing = "EASE_IN"     # ca accelere
            elif f_impact is not None and f == f_impact:
                kp.interpolation = "QUAD"; kp.easing = "EASE_OUT"    # ca claque
            else:
                kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"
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
