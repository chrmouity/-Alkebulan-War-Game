# -*- coding: utf-8 -*-
"""Les quatre enchainements de coups de pied de BurnPanthera.

Identite demandee par Chris : kunoichi moyennement acrobate, redoutable en
ENCHAINEMENTS DE COUPS DE PIED, dont le dernier est charge de magma.

  1 FrappeMagma1  — chasse frontale, jambe droite (rapide, cadrage court)
  2 FrappeMagma2  — fouette circulaire, jambe gauche (le corps pivote)
  3 FrappeMagma3  — coup de pied retourne, droite (dos a la cible puis talon)
  4 EruptionFinale — coup de pied descendant qui fend le sol (le magma sort)
  + BondAvant, EsquiveFeline — le repertoire felin (bond, esquive au sol)

Technique eprouvee sur Meyo (garde_v2.py) : rotations en ESPACE MONDE autour
de la tete de l'os, deterministes quels que soient les rolls du rig. Elle
regarde -Y, sa gauche est +X, le haut est +Z.

PASSE FELINE (07/09). Elle combattait droite comme un mannequin : bassin a sa
hauteur de repos (101 cm), buste a 6 deg de la verticale, pied droit qui
FLOTTAIT a 24 cm du sol. Trois changements de fond :

  - la garde descend de 17 cm et jette le buste a 27 deg ;
  - les appuis ne sont plus des angles mais des POINTS AU SOL (planter/appuis,
    IK deux os + semelle remise a plat) : elle peut s'accroupir sans que les
    pieds traversent le plancher ;
  - les membres qui frappent sont VISES (tendre_jambe / tendre / griffe), pas
    poses en angles relatifs — un genou flechi de 70 deg par la garde rendait
    tout ajout relatif ininterpretable.

Le bassin peut donc translater (descendre / avancer), ce qui donne au bond sa
distance. Rendus de controle a l'image d'impact avant tout export.
"""
import sys, os, math, bpy
from mathutils import Vector, Matrix, Euler

def dire(m):
    print("AWG_KICK " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT, MODE = a[0], a[1], (a[2] if len(a) > 2 else "apercu")
# Arguments suivants (facultatifs) : les clips a traiter. Sans eux, tous.
# Un rendu coute ~40 s : pendant le reglage on ne rend que le clip en cours.
FILTRE = [n for n in a[3:] if n]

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
if MODE not in ("apercu", "export") and mesh is not None:
    # Ni rendu ni FBX a produire : on jette le maillage. Chaque pose declenche
    # une cinquantaine de view_layer.update(), et chacune redeforme les 50 Mo
    # de peau — le controle passe de dix minutes a une poignee de secondes.
    bpy.data.objects.remove(mesh, do_unlink=True)
    mesh = None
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


def deplacer(v):
    """Deplace le bassin de v (metres, monde). Seul os translate du rig."""
    pb = arm.pose.bones["Hips"]
    bpy.context.view_layer.update()
    m = pb.matrix.copy()
    m.translation = m.translation + Vector(v)
    pb.matrix = m
    bpy.context.view_layer.update()


def descendre(dz):
    """Abaisse le bassin de dz metres (negatif = elle s'accroupit)."""
    deplacer((0.0, 0.0, dz))


def avancer(dy):
    """Porte le bassin vers l'avant (dy negatif = vers -Y, son regard).
    Sans cela un bond se lit comme un saut SUR PLACE : le corps s'allonge
    mais ne franchit aucune distance."""
    deplacer((0.0, dy, 0.0))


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
SOL = REPOS["LeftFoot"].z          # hauteur de cheville quand la semelle porte

# Directions des membres AU REPOS. pointer()/plier() posent en ABSOLU : sans
# reference de repos, une garde dosee a 0,2 serait identique a une garde pleine
# et tous les clips partiraient d'une pose fausse. On interpole donc entre le
# repos et la pose visee.
D_REPOS = {}
for _c in ("Left", "Right"):
    D_REPOS[_c + "bras"] = (REPOS[_c + "ForeArm"] - REPOS[_c + "Arm"]).normalized()
    D_REPOS[_c + "avant"] = (REPOS[_c + "Hand"] - REPOS[_c + "ForeArm"]).normalized()
    D_REPOS[_c + "orteils"] = (REPOS[_c + "ToeBase"] - REPOS[_c + "Foot"]).normalized()


def virer(d, deg):
    """Fait pivoter une direction autour de la verticale : sert a tourner les
    orteils de l'appui quand le bassin pivote (pied qui tourne sur la plante)."""
    return Matrix.Rotation(math.radians(deg), 3, "Z") @ Vector(d)


def melange(repos, vise, t):
    """Direction dosee : t=0 rend la direction au repos, t=1 la pose visee."""
    v = Vector(repos).normalized().lerp(Vector(vise).normalized(),
                                        min(max(t, 0.0), 1.0))
    return v if v.length > 1e-6 else Vector(vise)


def planter(cote, cible, genou_vers, orteils=None):
    """Pied POSE a l'endroit voulu : IK deux os, puis semelle remise a plat.
    Indispensable des que le bassin descend — en rotations seules, 16 cm de
    descente enfoncent les pieds de 16 cm dans le sol, et la semelle suit le
    tibia (orteils sous le plancher) des que le genou plie beaucoup."""
    jambe_ik(cote, cible, genou_vers=genou_vers)
    pointer(cote + "Foot", cote + "ToeBase",
            orteils if orteils is not None else D_REPOS[cote + "orteils"])


def griffe(cote, dir_bras, dir_avant, poignet, i=1.0):
    """Main en griffe : epaule basse, coude ouvert vers l'exterieur, avant-bras
    ramene devant, poignet casse vers l'avant. Le rig n'a pas de doigts : la
    griffe se lit par l'angle du poignet et l'ouverture du coude."""
    plier(cote, melange(D_REPOS[cote + "bras"], dir_bras, i),
          melange(D_REPOS[cote + "avant"], dir_avant, i), poignet * i)


# --------------------------------------------------------------- postures
def garde(intensite=1.0):
    """Garde FELINE. L'ancienne garde etait un mannequin debout : bassin a
    101 cm (sa hauteur de repos), buste a 6 deg de la verticale, et le pied
    droit FLOTTAIT a 24 cm du sol (mesure du 07/09, rendu Repos_i30).

    Ici : bassin 16,5 cm plus bas, buste jete en avant, genoux tres flechis,
    appuis ecartes et PLANTES (IK), tete haute sur l'adversaire, mains en
    griffes. i dose l'ensemble (les clips l'abaissent pendant la frappe)."""
    i = intensite
    tourner("Hips", "Z", -18 * i)        # de trois quarts, epaule gauche devant
    tourner("Hips", "X", 10 * i)         # bascule anterieure du bassin
    tourner("Spine02", "X", 26 * i)      # le buste part en avant...
    tourner("Spine01", "X", 14 * i)
    tourner("Spine", "X", 6 * i)
    tourner("Spine", "Z", 10 * i)
    tourner("neck", "X", -34 * i)        # ... mais la tete reste HAUTE
    tourner("neck", "Z", 10 * i)
    tourner("Head", "X", -18 * i)
    tourner("LeftShoulder", "Y", 14 * i)      # epaules basses et enroulees
    tourner("LeftShoulder", "Z", -10 * i)
    tourner("RightShoulder", "Y", -14 * i)
    tourner("RightShoulder", "Z", 10 * i)
    descendre(-0.165 * i)                # le centre de gravite tombe
    appuis(i)
    griffe("Left", (0.58, -0.30, -0.76), (-0.24, -0.90, -0.36), 34, i)
    griffe("Right", (-0.66, 0.10, -0.75), (0.40, -0.84, -0.36), 30, i)


def appuis(i=1.0, dg=(0.0, 0.0), dd=(0.0, 0.0)):
    """Replante les deux pieds au sol, ecartes et en quinconce. A rappeler
    apres CHAQUE mouvement de bassin, sinon l'appui glisse ou decolle.
    dg/dd decalent l'appui gauche/droit en metres (monde)."""
    planter("Left", REPOS["LeftFoot"] + Vector((0.07, -0.16, 0.0)) * i
            + Vector((dg[0], dg[1], 0.0)), (0.40, -1.0, 0.10),
            melange(D_REPOS["Leftorteils"], (0.50, -0.62, -0.60), i))
    planter("Right", REPOS["RightFoot"] + Vector((-0.09, 0.14, 0.0)) * i
            + Vector((dd[0], dd[1], 0.0)), (-0.50, -1.0, 0.10),
            melange(D_REPOS["Rightorteils"], (-0.60, -0.50, -0.62), i))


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
    garde(0.9)
    tourner("Hips", "X", -5)      # le poids reste en avant
    tourner("Hips", "Z", 10)      # le bassin s'arme deja pour le fouette
    # La jambe qui vient de frapper se REPOSE devant, semelle a plat. Le pas
    # reste court (20 cm) : plus loin, le clip suivant devait ramener l'appui
    # de 35 cm en trois images, et le pied GLISSAIT au sol.
    appuis(0.9, dg=(0.02, 0.06), dd=(0.04, -0.20))


def L2():                       # fin du coup 2 = depart du coup 3
    garde(0.8)
    tourner("Hips", "Z", 22)      # le corps reste ouvert, pret a pivoter
    tourner("Spine02", "Z", 8)
    # l'appui droit reste ou le coup 1 l'avait pose, le gauche se pose devant
    appuis(0.8, dg=(-0.01, -0.11), dd=(0.03, -0.19))


def L3():                       # fin du coup 3 = depart du coup 4
    garde(0.85)
    tourner("Hips", "Z", -30)     # sortie de rotation, elle se replace
    tourner("Spine02", "X", 4)
    appuis(0.85, dg=(-0.01, -0.10), dd=(0.02, -0.22))


def L4():                       # fin de la serie : retour en garde
    garde(1.0)


def P1():                       # fin du direct = depart du crochet
    garde(0.9)
    tourner("Hips", "Z", -12)
    appuis(0.9, dg=(0.03, -0.05))
    griffe("Left", (0.52, -0.44, -0.73), (-0.30, -0.86, -0.40), 34)
    griffe("Right", (-0.68, 0.06, -0.73), (0.44, -0.82, -0.36), 30)


def P2():                       # fin du crochet = depart du balayage
    garde(0.85)
    tourner("Hips", "Z", 12)
    tourner("Spine02", "X", 8)
    appuis(0.85, dd=(-0.04, -0.06))
    griffe("Right", (-0.62, -0.40, -0.68), (0.36, -0.88, -0.32), 32)
    griffe("Left", (0.60, -0.16, -0.78), (-0.20, -0.90, -0.38), 30)


def P3():                       # fin du balayage = depart du coup de grace
    garde(0.75)
    tourner("Spine02", "X", 14)
    descendre(-0.06)              # elle sort du balayage encore basse
    appuis(0.75, dg=(0.04, 0.10), dd=(-0.06, -0.06))
    griffe("Left", (0.64, -0.22, -0.72), (-0.16, -0.88, -0.44), 36)
    griffe("Right", (-0.58, 0.20, -0.78), (0.42, -0.80, -0.42), 28)


# ------------------------------------------------------------- les combos
# (frame, fonction de pose) ; 30 images par seconde
def frappe1():
    """Chasse frontale droite : le bras gauche fend, le droit contre-balance.
    La jambe est desormais VISEE (tendre_jambe) et non posee en angles : depuis
    que la garde flechit deja le genou de 70 deg, un +95 relatif repliait le
    mollet contre la cuisse."""
    return [
        (0,  lambda: (L0(),)),
        (3,  lambda: (garde(0.85), tourner("Hips", "X", -6),
                      appuis(0.85, dg=(0.0, -0.04)),
                      tendre_jambe("Right", (0.10, -0.58, -0.81), 12, 0.52),
                      griffe("Left", (0.52, -0.40, -0.75), (-0.28, -0.88, -0.38), 34),
                      griffe("Right", (-0.60, 0.34, -0.72), (0.30, -0.86, -0.40), 30))),
        (6,  lambda: (garde(0.6), tourner("Hips", "X", -10),
                      tourner("Spine02", "X", 12),
                      planter("Left", REPOS["LeftFoot"] + Vector((0.06, -0.14, 0.0)),
                              (0.40, -1.0, 0.10), (0.50, -0.62, -0.60)),
                      tendre_jambe("Right", (0.06, -0.975, -0.21), -16, 0.99),
                      tendre("Left", (0.22, -0.94, 0.26), 20),   # la griffe accompagne
                      griffe("Right", (-0.66, 0.48, -0.58), (0.20, -0.60, -0.77), 26))),
        (10, lambda: (garde(0.8), tourner("Hips", "X", -5),
                      appuis(0.8, dg=(0.02, -0.06)),
                      tendre_jambe("Right", (0.08, -0.74, -0.67), -6, 0.72),
                      griffe("Left", (0.56, -0.32, -0.76), (-0.24, -0.88, -0.40), 32),
                      griffe("Right", (-0.64, 0.12, -0.76), (0.40, -0.84, -0.36), 30))),
        (14, lambda: (L1(),)),
    ]


def frappe2():
    """Fouette circulaire gauche : le bras droit balaie avec le bassin."""
    return [
        (0,  lambda: (L1(),)),
        (3,  lambda: (garde(0.85), tourner("Hips", "Z", 26),
                      planter("Right", REPOS["RightFoot"] + Vector((-0.04, -0.07, 0.0)),
                              (-0.55, -0.85, 0.10), virer((-0.60, -0.50, -0.62), 20)),
                      tendre_jambe("Left", (-0.18, -0.55, -0.82), 12, 0.50),
                      griffe("Right", (-0.56, -0.46, -0.69), (0.34, -0.86, -0.38), 32),
                      griffe("Left", (0.62, 0.26, -0.74), (-0.18, -0.86, -0.48), 30))),
        (7,  lambda: (garde(0.6), tourner("Hips", "Z", 58), tourner("Spine02", "Z", 14),
                      planter("Right", REPOS["RightFoot"] + Vector((-0.04, -0.07, 0.0)),
                              (-0.70, -0.60, 0.10), virer((-0.60, -0.50, -0.62), 46)),
                      tendre_jambe("Left", (-0.72, -0.64, -0.27), -10, 0.98),
                      tendre("Right", (-0.86, 0.42, 0.28), 20),   # contrepoids
                      griffe("Left", (0.40, -0.52, -0.76), (-0.44, -0.78, -0.44), 30))),
        (11, lambda: (garde(0.8), tourner("Hips", "Z", 26),
                      planter("Right", REPOS["RightFoot"] + Vector((-0.04, -0.07, 0.0)),
                              (-0.55, -0.85, 0.10), virer((-0.60, -0.50, -0.62), 20)),
                      tendre_jambe("Left", (-0.34, -0.70, -0.63), -6, 0.72),
                      griffe("Right", (-0.62, -0.20, -0.75), (0.36, -0.86, -0.36), 30),
                      griffe("Left", (0.60, -0.10, -0.79), (-0.22, -0.90, -0.36), 30))),
        (15, lambda: (L2(),)),
    ]


def frappe3():
    """Coup de pied retourne : bras serres pour lancer la rotation, puis ouverture."""
    return [
        (0,  lambda: (L2(),)),
        (4,  lambda: (garde(0.85), tourner("Hips", "Z", -70), tourner("Spine", "Z", 24),
                      tourner("neck", "Z", 40),
                      planter("Left", REPOS["LeftFoot"] + Vector((0.05, -0.24, 0.0)),
                              (0.10, -1.0, 0.10), virer((0.50, -0.62, -0.60), -50)),
                      planter("Right", REPOS["RightFoot"] + Vector((-0.02, 0.18, 0.0)),
                              (-0.80, -0.55, 0.10), virer((-0.60, -0.50, -0.62), -60)),
                      griffe("Left", (0.44, -0.30, -0.85), (-0.62, -0.70, -0.36), 30),
                      griffe("Right", (-0.46, -0.26, -0.85), (0.62, -0.70, -0.34), 28))),
        (8,  lambda: (garde(0.6), tourner("Hips", "Z", -128), tourner("Spine02", "Z", -14),
                      tourner("neck", "Z", 62),
                      planter("Left", REPOS["LeftFoot"] + Vector((0.05, -0.24, 0.0)),
                              (-0.55, -0.75, 0.10), virer((0.50, -0.62, -0.60), -110)),
                      tendre_jambe("Right", (0.16, -0.95, -0.27), -14, 0.98),
                      tendre("Left", (0.66, 0.62, 0.42), 18),     # elle s'ouvre
                      griffe("Right", (-0.52, -0.44, -0.72), (0.30, -0.84, -0.44), 28))),
        (12, lambda: (garde(0.8), tourner("Hips", "Z", -70),
                      planter("Left", REPOS["LeftFoot"] + Vector((0.05, -0.24, 0.0)),
                              (0.10, -1.0, 0.10), virer((0.50, -0.62, -0.60), -50)),
                      tendre_jambe("Right", (0.06, -0.72, -0.69), -6, 0.70),
                      griffe("Left", (0.58, -0.26, -0.77), (-0.24, -0.88, -0.38), 30),
                      griffe("Right", (-0.62, 0.10, -0.78), (0.38, -0.84, -0.38), 28))),
        (17, lambda: (L3(),)),
    ]


def finale():
    """Coup descendant : les deux bras montent haut puis fouettent vers le sol."""
    return [
        (0,  lambda: (L3(),)),
        (4,  lambda: (garde(0.8), tourner("Hips", "X", -12),
                      tourner("Spine02", "X", -10),
                      appuis(0.8, dg=(0.02, 0.06)),
                      tendre_jambe("Right", (0.10, -0.60, 0.79), 0, 0.62),
                      tendre("Left", (0.34, -0.38, 0.86), 10),    # les bras montent
                      tendre("Right", (-0.32, -0.40, 0.86), 8))),
        (7,  lambda: (garde(0.65), tourner("Hips", "X", -18),
                      tourner("Spine02", "X", -16), tourner("neck", "X", 10),
                      planter("Left", REPOS["LeftFoot"] + Vector((0.05, -0.24, 0.0)),
                              (0.40, -1.0, 0.10), (0.50, -0.62, -0.60)),
                      tendre_jambe("Right", (0.14, -0.68, 0.72), 4, 0.99),
                      tendre("Left", (0.28, -0.24, 0.93), 6),     # ... jusqu'en haut
                      tendre("Right", (-0.26, -0.26, 0.93), 6))),
        (11, lambda: (garde(0.7), tourner("Hips", "X", 10),
                      tourner("Spine02", "X", 13), tourner("Spine01", "X", 5),
                      descendre(-0.10),           # elle s'ecrase avec le talon
                      planter("Left", REPOS["LeftFoot"] + Vector((0.05, -0.24, 0.0)),
                              (0.40, -1.0, 0.10), (0.50, -0.62, -0.60)),
                      tendre_jambe("Right", (0.14, -0.63, -0.76), -18, 0.92),
                      tendre("Left", (0.34, -0.46, -0.82), 34),   # les griffes fouettent
                      tendre("Right", (-0.32, -0.48, -0.82), 32))),
        (16, lambda: (garde(0.85), tourner("Hips", "X", 5),
                      tourner("Spine02", "X", 6),
                      appuis(0.85, dg=(-0.01, -0.10), dd=(0.00, -0.08)),
                      griffe("Left", (0.58, -0.26, -0.76), (-0.22, -0.88, -0.40), 32),
                      griffe("Right", (-0.62, 0.08, -0.78), (0.40, -0.84, -0.36), 30))),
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
        (3,  lambda: (garde(0.9), tourner("Hips", "Z", -8),          # elle s'arme
                      appuis(0.9, dg=(0.02, -0.04)),
                      plier("Left", (0.55, 0.10, -0.25), (-0.15, -0.55, 0.82), -22),
                      griffe("Right", (-0.66, 0.14, -0.73), (0.42, -0.82, -0.34), 30))),
        (6,  lambda: (garde(0.7), tourner("Hips", "Z", 14), tourner("Spine02", "Z", -10),
                      appuis(0.7, dg=(0.04, -0.10)),
                      tendre("Left", (-0.16, -0.98, 0.06), -14),     # LE DIRECT
                      plier("Right", (-0.60, 0.15, -0.30), (0.20, -0.45, 0.87), -26))),
        (10, lambda: (garde(0.85), tourner("Hips", "Z", -2),
                      appuis(0.85, dg=(0.02, -0.06)),
                      plier("Left", (0.50, -0.25, -0.20), (-0.10, -0.62, 0.78), -20),
                      griffe("Right", (-0.64, 0.10, -0.75), (0.40, -0.84, -0.36), 30))),
        (14, lambda: (P1(),)),
    ]


def poing2():
    """Crochet du droit : le coude s'ouvre sur le cote, l'avant-bras croise
    devant. La hanche lance, le buste accompagne."""
    return [
        (0,  lambda: (P1(),)),
        (3,  lambda: (garde(0.9), tourner("Hips", "Z", -26),
                      appuis(0.9, dd=(-0.03, 0.04)),
                      plier("Right", (-0.72, 0.20, -0.24), (0.05, -0.35, 0.93), -28),
                      griffe("Left", (0.56, -0.36, -0.75), (-0.26, -0.88, -0.38), 32))),
        (6,  lambda: (garde(0.7), tourner("Hips", "Z", 28), tourner("Spine02", "Z", -18),
                      appuis(0.7, dd=(-0.05, -0.08)),
                      plier("Right", (-0.62, -0.62, 0.28),      # le coude sort
                            (0.62, -0.78, 0.05), -30),          # l'avant-bras croise
                      plier("Left", (0.55, 0.05, -0.30), (-0.10, -0.40, 0.91), -22))),
        (10, lambda: (garde(0.85), tourner("Hips", "Z", 4),
                      appuis(0.85, dd=(-0.03, -0.04)),
                      plier("Right", (-0.60, -0.20, -0.20), (0.25, -0.60, 0.76), -26),
                      griffe("Left", (0.58, -0.24, -0.78), (-0.22, -0.90, -0.36), 30))),
        (14, lambda: (P2(),)),
    ]


def balayage():
    """Balayage bas. Elle DESCEND vraiment (bassin -32 cm, appui tenu au sol
    par IK) et la jambe part TENDUE : sans cela le pied sortait moins loin
    que la garde (mesure du 07/09)."""
    def accroupie(dz, lacet, buste, dir_main):
        """Le lacet et le buste AVANT l'IK : sinon la rotation du bassin fait
        glisser l'appui qu'on vient de planter."""
        garde(0.5)                                 # la garde descend deja de 8 cm
        tourner("Hips", "Z", lacet)
        tourner("Spine02", "X", buste)
        descendre(dz)
        planter("Left", REPOS["LeftFoot"], (0.30, -1.0, 0.10),
                virer((0.50, -0.62, -0.60), lacet * 0.5))   # l'appui pivote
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
        accroupie(-0.17 - 0.11 * creux, -26 + 70 * u, 24 + 12 * creux,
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
    etapes += [(13, lambda: (accroupie(-0.09, 12, 16, (0.26, -0.60, -0.75)),
                             planter("Right", REPOS["RightFoot"]
                                     + Vector((0.06, -0.10, 0.0)),
                                     (-0.40, -1.0, 0.10),
                                     virer((-0.60, -0.50, -0.62), 10)))),
               (17, lambda: (P3(),))]
    return etapes


def coup_de_grace():
    """Uppercut du droit puis genou : le bras pointe vers le BAS, l'avant-bras
    remonte a la verticale — c'est l'angle du coude qui fait l'uppercut."""
    return [
        (0,  lambda: (P3(),)),
        (4,  lambda: (garde(0.8), tourner("Spine02", "X", 16), tourner("Hips", "Z", -22),
                      appuis(0.8, dd=(-0.02, 0.04)),
                      plier("Right", (-0.30, 0.25, -0.92),        # le poing part d'en bas
                            (-0.05, -0.35, -0.94), 16),
                      griffe("Left", (0.60, -0.26, -0.75), (-0.20, -0.90, -0.36), 32))),
        (8,  lambda: (garde(0.7), tourner("Spine02", "X", -20), tourner("Hips", "Z", 18),
                      planter("Left", REPOS["LeftFoot"] + Vector((0.05, -0.10, 0.0)),
                              (0.40, -1.0, 0.10), (0.50, -0.62, -0.60)),
                      tendre_jambe("Right", (0.06, -0.42, -0.90), 20, 0.42),  # genou haut
                      # bras TENDU vers le haut : replie, le poing ne montait
                      # que de 11 cm (mesure) — c'est ce qui envoie l'adversaire
                      tendre("Right", (0.04, -0.42, 0.91), -30),
                      plier("Left", (0.52, -0.10, -0.25), (-0.12, -0.50, 0.86), -20))),
        (13, lambda: (garde(0.85), tourner("Spine02", "X", -6),
                      appuis(0.85, dd=(0.02, -0.16)),
                      plier("Right", (-0.45, -0.45, 0.10), (0.10, -0.60, 0.79), -28),
                      griffe("Left", (0.58, -0.20, -0.78), (-0.22, -0.90, -0.34), 30))),
        (19, lambda: (L4(),)),
    ]


# ------------------------------------------------------------- le felin
def bond_avant():
    """BOND FELIN vers l'avant : compression basse, detente violente, corps
    ALLONGE quasi horizontal, reception accroupie prete a repartir.

    En vol le bassin PIQUE (rotation X du bassin : tout le corps suit) et
    monte : c'est ce qui donne le corps tendu a l'horizontale. Les jambes
    sont visees en absolu, sinon la garde deja tres flechie les repliait."""
    def compression(k):
        """k = 0 garde basse, k = 1 tassee au ras du sol, prete a partir."""
        garde(1.0)
        tourner("Hips", "X", 12 * k)
        tourner("Spine02", "X", 13 * k)
        tourner("Spine01", "X", 6 * k)
        tourner("neck", "X", -18 * k)
        tourner("Head", "X", -6 * k)
        descendre(-0.17 * k)
        appuis(1.0, dg=(0.03 * k, -0.06 * k), dd=(-0.03 * k, 0.05 * k))
        # les bras se ramenent en arriere, comme un sprinteur qui charge
        griffe("Left", (0.44, 0.34 * k - 0.30 * (1 - k), -0.83),
               (-0.14, -0.92, -0.36), 34)
        griffe("Right", (-0.52, 0.38 * k + 0.10 * (1 - k), -0.76),
               (0.24, -0.90, -0.36), 30)

    def vol(pitch, dz, dy, dg, dd, portee, tete):
        """Corps en l'air. Aucune garde ici : la pose est entierement decrite,
        sinon l'IK d'appui de la garde replanterait les pieds au sol."""
        tourner("Hips", "X", pitch)
        tourner("Spine02", "X", -7)          # legere cambrure : elle s'allonge
        tourner("Spine01", "X", -6)
        tourner("Spine", "X", -4)
        tourner("neck", "X", tete)           # la tete reste sur la cible
        tourner("Head", "X", tete * 0.45)
        tourner("LeftShoulder", "Y", 10)
        tourner("RightShoulder", "Y", -10)
        deplacer((0.0, dy, dz))              # elle monte ET elle avance
        tendre_jambe("Left", dg, -16, portee)
        tendre_jambe("Right", dd, -14, portee)

    def reception():
        """Elle retombe ECRASEE, presque a quatre pattes, main gauche au sol,
        et repart de la : elle ne se releve pas pour reprendre sa garde."""
        garde(1.0)
        tourner("Hips", "X", 16)
        tourner("Spine02", "X", 22)
        tourner("Spine01", "X", 10)
        tourner("neck", "X", -34)
        tourner("Head", "X", -14)
        tourner("LeftShoulder", "Y", 20)
        deplacer((0.0, -0.09, -0.30))        # tassee, le poids encore en avant
        appuis(1.0, dg=(0.12, -0.20), dd=(-0.12, 0.14))
        tendre("Left", (0.22, -0.34, -0.91), 40)     # la main cherche le sol
        griffe("Right", (-0.60, -0.22, -0.77), (0.34, -0.86, -0.38), 32)
    return [
        (0,  lambda: (L0(),)),
        (4,  lambda: (compression(0.45),)),
        (7,  lambda: (compression(1.0),)),
        (10, lambda: (vol(50, 0.09, -0.20, (0.14, 0.60, -0.79), (-0.12, 0.54, -0.83),
                          0.93, -30),
                      tendre("Left", (0.24, -0.93, 0.28), 24),
                      tendre("Right", (-0.22, -0.93, 0.29), 20))),
        (13, lambda: (vol(80, 0.17, -0.40, (0.13, 0.93, -0.34), (-0.11, 0.94, -0.31),
                          0.97, -48),
                      tendre("Left", (0.20, -0.97, 0.12), 26),
                      tendre("Right", (-0.18, -0.97, 0.14), 22))),
        (16, lambda: (vol(56, 0.05, -0.28, (0.18, 0.26, -0.95), (-0.16, -0.12, -0.98),
                          0.72, -34),
                      tendre("Left", (0.28, -0.88, -0.38), 30),
                      plier("Right", (-0.58, -0.30, -0.76), (0.30, -0.86, -0.40), 28))),
        (20, lambda: (reception(),)),
        (27, lambda: (L0(),)),
    ]


def esquive_feline():
    """ESQUIVE FELINE : elle passe SOUS le coup en s'ecartant vers sa gauche,
    tres bas, une main effleure le sol, puis se relance.

    Le bassin descend jusqu'a mi-cuisse et les deux appuis s'ecartent en fente
    large : sans cet ecartement, la jambe n'atteint plus le sol (portee de
    jambe 79 cm) et le pied traverserait le plancher."""
    def bas(k, lacet, main):
        """k = profondeur de l'esquive (0 = garde, 1 = au ras du sol)."""
        garde(1.0)
        # La bascule est LATERALE, pas frontale : a 26 deg de plongee avant le
        # rendu la montrait a plat ventre, illisible. Le buste roule sur le
        # cote, la tete se redresse et garde l'adversaire.
        tourner("Hips", "Y", 25 * k)          # le bassin bascule vers sa gauche
        tourner("Hips", "X", 8 * k)
        tourner("Hips", "Z", lacet)
        tourner("Spine02", "Y", 30 * k)
        tourner("Spine02", "X", 14 * k)
        tourner("Spine01", "Y", 14 * k)
        tourner("Spine01", "X", 8 * k)
        tourner("neck", "Y", -32 * k)         # la tete se redresse et reste sur
        tourner("neck", "X", -26 * k)         # l'adversaire malgre le plongeon
        tourner("Head", "X", -12 * k)
        tourner("LeftShoulder", "Y", 30 * k)  # l'epaule d'appui tombe
        deplacer((0.16 * k, 0.0, -0.30 * k))  # elle se jette SUR LE COTE, bas
        planter("Left", Vector((0.32 + 0.46 * k, -0.22 - 0.04 * k, SOL)),
                (0.90, -0.45, 0.10), virer((0.50, -0.62, -0.60), 30 * k))
        planter("Right", Vector((-0.34 - 0.20 * k, 0.08 + 0.16 * k, SOL)),
                (-0.75, -0.60, 0.10), virer((-0.60, -0.50, -0.62), -20 * k))
        tendre("Left", main, 38)              # la main va chercher le sol
        griffe("Right", (-0.58, -0.26, -0.76), (0.36, -0.84, -0.40), 30)
    return [
        (0,  lambda: (L0(),)),
        (3,  lambda: (bas(0.40, -6, (0.46, -0.44, -0.77)),)),
        (7,  lambda: (bas(1.00, 4, (0.44, -0.14, -0.89)),)),
        (10, lambda: (bas(0.88, 16, (0.50, -0.12, -0.86)),)),
        (14, lambda: (bas(0.35, 12, (0.44, -0.60, -0.67)),
                      griffe("Left", (0.60, -0.30, -0.74),
                             (-0.22, -0.90, -0.36), 32))),
        (19, lambda: (L0(),)),
    ]


COMBOS = [("Repos", repos(), [30]),
          ("FrappeMagma1", frappe1(), [6]), ("FrappeMagma2", frappe2(), [7]),
          ("FrappeMagma3", frappe3(), [8]), ("EruptionFinale", finale(), [7, 11]),
          ("Poing1", poing1(), [6]), ("Poing2", poing2(), [6]),
          ("Balayage", balayage(), [8]), ("CoupDeGrace", coup_de_grace(), [8, 4]),
          ("BondAvant", bond_avant(), [10, 13, 20]),
          ("EsquiveFeline", esquive_feline(), [7, 14])]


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
    if FILTRE and nom not in FILTRE:
        continue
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
            # inclinaison du buste : angle de la ligne bassin -> nuque avec la
            # verticale. 0 = mannequin debout, 90 = corps a l'horizontale.
            bu = arm.pose.bones["neck"].matrix.translation - h
            buste = math.degrees(math.acos(max(-1.0, min(1.0, bu.z / bu.length))))
            dire("MESURE %s i%d : poing G av %.0f cm tendu %.0f/%.0f h %.0f | "
                 "D av %.0f cm tendu %.0f/%.0f h %.0f | %s ecart %.0f haut %.0f | "
                 "bassin %.0f | buste %.0f deg"
                 % (nom, frame, av("LeftHand"), tg, lg, zg,
                    av("RightHand"), td, ld, zd, pied,
                    (pv - h).to_2d().length * 100.0, pv.z * 100.0, h.z * 100.0,
                    buste))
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
    elif MODE == "export":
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
    else:
        # mode "mesure" (ou "verif" pour verifier_raccords.py) : ni rendu ni
        # FBX. Avant, tout mode inconnu declenchait un export complet — dix
        # minutes pour un simple controle de raccords.
        dire("%s : %d cles, duree %.2f s" % (nom, len(etapes), fin / 30.0))
if MODE not in ("apercu", "export"):
    # On DEBRANCHE l'action : sans cela l'armature reste pilotee par le
    # dernier clip, et tout script qui rejoue les poses ensuite (comme
    # verifier_raccords.py) lit une pose contaminee — 64 deg d'ecart fantome
    # mesures sur la jonction coup 1 -> coup 2 le 07/09.
    arm.animation_data_clear()
    raz()
dire("FIN")
