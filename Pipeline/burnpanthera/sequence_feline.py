# -*- coding: utf-8 -*-
"""La sequence d'acceptation : pose feline basse, torsion, appui, coup tournant.

CE QUI RENDAIT LES CLIPS PRECEDENTS MECANIQUES

Ce n'etaient pas les poses. C'etait le CADENCEMENT. L'ancien `cle(frame)`
posait une cle sur TOUS les os a chaque image cle : le bassin, le torse et
le membre atteignaient donc leur extreme au meme instant. Or dans un vrai
geste rien n'arrive ensemble — le bassin part, le torse suit, le membre
arrive en dernier et depasse. C'est la « rupture successive des
articulations », et sans elle un mouvement est raide quoi qu'on fasse.

CE QUE CE SCRIPT AJOUTE

  1. CLES PAR GROUPE. `cle()` accepte des decalages : le bassin est cle a
     l'image f, la colonne a f+1, les membres a f+3. Les courbes se
     desynchronisent, le corps se deroule.
  2. ANTICIPATION. Avant chaque action, le corps part une fraction dans le
     sens OPPOSE. Sans elle un coup surgit de nulle part.
  3. REPORT DE POIDS REEL. Le bassin se deplace AU-DESSUS du pied d'appui
     avant que l'autre ne se leve. L'ancien script deplacait le bassin de
     4 cm : on ne voyait rien.
  4. LA COLONNE EN CHAINE. Ses trois articulations tournent par gradient,
     la poitrine menant le bassin. Une seule articulation a 12 degres ne
     fait pas une torsion.
  5. LES DOIGTS. Le rig en a desormais trente ; la griffe cesse d'etre
     suggeree par un angle de poignet.
  6. PROLONGEMENT. Apres l'impact la rotation continue et se resorbe, au
     lieu de s'arreter net.

Modes : mesure (defaut), apercu (rendus), export (FBX).
"""
import sys, os, math, bpy
from mathutils import Vector, Matrix

def dire(m):
    print("AWG_SEQ " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC = a[0]
OUT = a[1]
MODE = a[2] if len(a) > 2 else "mesure"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
for pb in arm.pose.bones:
    pb.rotation_mode = "QUATERNION"

AXES = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}
NOMS = {b.name for b in arm.data.bones}
dire("squelette : %d os" % len(NOMS))


# ------------------------------------------------------------- groupes
def doigts(cote):
    return sorted(n for n in NOMS
                  if n.startswith(cote + "Hand") and n != cote + "Hand")


def orteils(cote):
    return sorted(n for n in NOMS if n.startswith(cote + "Toe")
                  and n != cote + "ToeBase")


GROUPES = {
    "bassin": ["Hips"],
    "colonne": [n for n in ("Spine02", "Spine01", "Spine") if n in NOMS],
    "tete": [n for n in ("neck", "Head") if n in NOMS],
    "bras_G": [n for n in ("LeftShoulder", "LeftArm", "LeftForeArm",
                           "LeftHand") if n in NOMS],
    "bras_D": [n for n in ("RightShoulder", "RightArm", "RightForeArm",
                           "RightHand") if n in NOMS],
    "jambe_G": [n for n in ("LeftUpLeg", "LeftLeg", "LeftFoot",
                            "LeftToeBase") if n in NOMS],
    "jambe_D": [n for n in ("RightUpLeg", "RightLeg", "RightFoot",
                            "RightToeBase") if n in NOMS],
    "doigts_G": doigts("Left"),
    "doigts_D": doigts("Right"),
    "orteils_G": orteils("Left"),
    "orteils_D": orteils("Right"),
}
# Les os de torsion ne sont JAMAIS cles : c'est le C++ qui les pilote en jeu,
# par decomposition axiale du roulis. Les animer ici entrerait en conflit.
TORSIONS = sorted(n for n in NOMS if "Twist" in n)
dire("groupes : %s ; torsions non clees : %d"
     % (", ".join("%s=%d" % (k, len(v)) for k, v in GROUPES.items() if v),
        len(TORSIONS)))

# Decalage par defaut, en images. Le bassin mene, la tete traine.
DECALAGE = {"bassin": 0, "colonne": 1, "tete": 3, "bras_G": 2, "bras_D": 2,
            "jambe_G": 2, "jambe_D": 2, "doigts_G": 3, "doigts_D": 3,
            "orteils_G": 3, "orteils_D": 3}


def raz():
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


def cle(frame, decalages=None):
    """Pose les cles AVEC LEUR DECALAGE PROPRE. C'est toute la difference
    avec l'ancien systeme : chaque groupe a son instant."""
    d = dict(DECALAGE)
    if decalages:
        d.update(decalages)
    for groupe, os_liste in GROUPES.items():
        f = frame + d.get(groupe, 0)
        for nom in os_liste:
            pb = arm.pose.bones.get(nom)
            if not pb:
                continue
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if nom == "Hips":
                pb.keyframe_insert("location", frame=f)


def tourner(nom, axe, deg):
    pb = arm.pose.bones.get(nom)
    if not pb or abs(deg) < 1e-6:
        return
    bpy.context.view_layer.update()
    R = Matrix.Rotation(math.radians(deg), 4, AXES[axe])
    t = pb.matrix.translation.copy()
    pb.matrix = (Matrix.Translation(t) @ R @ Matrix.Translation(-t)) @ pb.matrix


def pointer(os_haut, os_bout, direction):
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


def deplacer(v):
    pb = arm.pose.bones["Hips"]
    bpy.context.view_layer.update()
    m = pb.matrix.copy()
    m.translation = m.translation + Vector(v)
    pb.matrix = m
    bpy.context.view_layer.update()


def jambe_ik(cote, cible, genou_vers=(0.0, -1.0, 0.0)):
    bpy.context.view_layer.update()
    cu = arm.pose.bones[cote + "UpLeg"]
    ti = arm.pose.bones[cote + "Leg"]
    pi = arm.pose.bones[cote + "Foot"]
    H = cu.matrix.translation.copy()
    a_ = (ti.matrix.translation - H).length
    b_ = (pi.matrix.translation - ti.matrix.translation).length
    D = Vector(cible) - H
    d = min(D.length, (a_ + b_) * 0.999)
    if d < 1e-5:
        return
    u = D.normalized()
    x = (d * d + a_ * a_ - b_ * b_) / (2.0 * d)
    h = max(a_ * a_ - x * x, 0.0) ** 0.5
    n = Vector(genou_vers) - u * Vector(genou_vers).dot(u)
    n = n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))
    K = H + u * x + n * h
    pointer(cote + "UpLeg", cote + "Leg", K - H)
    pointer(cote + "Leg", cote + "Foot", (H + u * d) - K)


raz()
bpy.context.view_layer.update()
REPOS = {b.name: arm.pose.bones[b.name].matrix.translation.copy()
         for b in arm.data.bones}
SOL = REPOS["LeftFoot"].z
HAUTEUR = REPOS["Head"].z - SOL
dire("sol a z=%.3f, hauteur du personnage %.3f" % (SOL, HAUTEUR))

D_REPOS = {}
for _c in ("Left", "Right"):
    D_REPOS[_c + "bras"] = (REPOS[_c + "ForeArm"] - REPOS[_c + "Arm"]).normalized()
    D_REPOS[_c + "avant"] = (REPOS[_c + "Hand"] - REPOS[_c + "ForeArm"]).normalized()
    D_REPOS[_c + "orteils"] = (REPOS[_c + "ToeBase"] - REPOS[_c + "Foot"]).normalized()


def planter(cote, cible, genou_vers, orteils_dir=None):
    jambe_ik(cote, cible, genou_vers=genou_vers)
    pointer(cote + "Foot", cote + "ToeBase",
            orteils_dir if orteils_dir is not None else D_REPOS[cote + "orteils"])


def tendre(cote, direction, poignet=0.0):
    for _ in range(3):
        pointer(cote + "ForeArm", cote + "Hand", direction)
        pointer(cote + "Arm", cote + "Hand", direction)
    if abs(poignet) > 1e-6:
        tourner(cote + "Hand", "X", poignet)


def plier(cote, dir_bras, dir_avant, poignet=0.0):
    pointer(cote + "Arm", cote + "ForeArm", dir_bras)
    pointer(cote + "ForeArm", cote + "Hand", dir_avant)
    if abs(poignet) > 1e-6:
        tourner(cote + "Hand", "X", poignet)


def colonne(torsion, penche=0.0):
    """LA COLONNE EN CHAINE, avec gradient. Trois articulations seulement, il
    faut donc les utiliser toutes : la poitrine tourne le plus, le bas du dos
    le moins. Une seule articulation a douze degres ne fait pas une torsion,
    elle fait une cassure."""
    parts = (0.22, 0.33, 0.45)      # Spine02 (bas) -> Spine (haut)
    for nom, p in zip(("Spine02", "Spine01", "Spine"), parts):
        if nom in NOMS:
            tourner(nom, "Z", torsion * p)
            tourner(nom, "X", penche * p)


def griffe(cote, serrage=1.0, ecart=1.0):
    """LA VRAIE GRIFFE. Le rig porte desormais trente os de doigts : on plie
    les phalanges au lieu de suggerer la main par un angle de poignet.
    Les doigts se serrent inegalement — l'auriculaire plus que l'index, comme
    une main qui agrippe."""
    for i, doigt in enumerate(("Index", "Middle", "Ring", "Pinky")):
        # l'auriculaire ferme plus, l'index reste tendu : c'est ce decalage
        # qui distingue une griffe d'un poing
        force = serrage * (0.55 + 0.15 * i)
        for rang, angle in enumerate((-38.0, -58.0, -42.0)):
            nom = "%sHand%s%d" % (cote, doigt, rang + 1)
            if nom in NOMS:
                tourner(nom, "X", angle * force)
        # ecartement lateral, uniquement a la base
        base = "%sHand%s1" % (cote, doigt)
        if base in NOMS:
            tourner(base, "Y", (i - 1.5) * 5.0 * ecart)
    for rang, angle in enumerate((-24.0, -34.0, -28.0)):
        nom = "%sHandThumb%d" % (cote, rang + 1)
        if nom in NOMS:
            tourner(nom, "X", angle * serrage)


def R(deg, v):
    """Fait tourner une direction autour de la verticale.

    INDISPENSABLE DES QUE LE CORPS PIVOTE. Les directions passees a
    `tendre`, `plier` et `tendre_jambe` sont exprimees en coordonnees
    MONDE. Quand le bassin a tourne de 128 degres, viser (0,-1,0) fait
    viser derriere elle : au premier rendu, la jambe du coup de pied
    retombait simplement sous le bassin et la pose n'avait plus rien d'un
    coup tournant. On tourne donc les directions du meme angle que le corps.
    """
    return Matrix.Rotation(math.radians(deg), 3, "Z") @ Vector(v)


def tendre_jambe(cote, direction, portee=1.0, pied_x=0.0):
    """Jambe dans <direction>, plus ou moins tendue. <portee> = fraction de
    la longueur de jambe : 0,4 repliee sous elle, 1 tendue."""
    bpy.context.view_layer.update()
    H = arm.pose.bones[cote + "UpLeg"].matrix.translation.copy()
    a_ = (arm.pose.bones[cote + "Leg"].matrix.translation - H).length
    b_ = (arm.pose.bones[cote + "Foot"].matrix.translation
          - arm.pose.bones[cote + "Leg"].matrix.translation).length
    L = (a_ + b_) * min(max(portee, 0.2), 0.999)
    jambe_ik(cote, H + Vector(direction).normalized() * L, genou_vers=direction)
    if abs(pied_x) > 1e-6:
        tourner(cote + "Foot", "X", pied_x)


def pied_a_plat(cote, cible, genou_vers):
    """Pied pose au sol, semelle a plat, a l'altitude du sol de repos."""
    c = Vector(cible)
    c.z = SOL
    planter(cote, c, genou_vers)


# =====================================================================
#  LA SEQUENCE
# =====================================================================
# 30 images par seconde. Les phases suivent la demande de Chris :
# pose feline basse -> torsion du torse -> changement d'appui ->
# coup de pied tournant -> reception.
PG = REPOS["LeftFoot"].copy()      # appui gauche au repos
PD = REPOS["RightFoot"].copy()     # appui droit au repos
ETAPES = []


def etape(f, fn, decalages=None):
    ETAPES.append((f, fn, decalages))


# --- 0 : depart, debout neutre ---------------------------------------
def p_depart():
    raz()


etape(0, p_depart)


# --- 3 : ANTICIPATION de la descente : elle se GRANDIT d'abord -------
# Sans ce petit contre-mouvement, la descente commence de nulle part.
def p_anticipe_descente():
    raz()
    deplacer((0.0, 0.0, 0.04))
    colonne(0.0, -4.0)
    pied_a_plat("Left", PG, (0.1, -1.0, 0.0))
    pied_a_plat("Right", PD, (-0.1, -1.0, 0.0))


etape(3, p_anticipe_descente)


# --- 14 : POSE FELINE BASSE ------------------------------------------
# Centre de gravite bas, genoux tres flechis, torse penche, une main vers
# le sol. Le bassin descend de 22 cm : c'est la mesure qui distingue une
# pose felinne d'un simple flechissement.
def p_feline():
    """POSE FELINE BASSE — refaite apres jugement de Chris : la premiere
    version etait basse mais DROITE et symetrique, donc sans elan.

    Ce qui fait un felin pret a bondir :
      - le bassin tres bas ET RECULE, le poids sur la jambe arriere ;
      - le buste qui PLONGE vers l'avant, pas seulement qui penche ;
      - une main qui descend pres du sol, l'autre armee en arriere ;
      - une silhouette ASYMETRIQUE : jambe avant repliee sous elle, jambe
        arriere allongee — c'est le ressort ;
      - la tete basse mais le regard releve sur la cible.
    """
    raz()
    deplacer((0.05, 0.12, -0.33))        # tres bas, et le poids part en arriere
    colonne(-12.0, 52.0)                 # le buste PLONGE
    tourner("neck", "X", -34.0)          # la tete se releve : le regard reste
    # jambe avant repliee sous elle, jambe arriere allongee : le ressort
    pied_a_plat("Left", PG + Vector((0.10, -0.26, 0.0)), (0.62, -0.75, 0.0))
    pied_a_plat("Right", PD + Vector((-0.10, 0.24, 0.0)), (-0.42, -0.55, 0.0))
    # LA MAIN GAUCHE DESCEND VERS LE SOL, coude PLIE. Un bras tendu en appui
    # ne tient pas : c'est le coude flechi qui absorbe et qui permet de
    # repartir. (Signale par Chris sur le premier rendu.)
    plier("Left", (0.30, -0.30, -0.90), (0.16, -0.62, -0.77), 34)
    griffe("Left", 1.0, 1.0)
    # la droite s'arme en arriere, coude serre
    plier("Right", (-0.42, 0.66, -0.62), (0.06, 0.40, -0.91), 26)
    griffe("Right", 0.85, 0.7)


etape(14, p_feline, {"bras_G": 1, "doigts_G": 2, "tete": 4})


# --- 22 : ANTICIPATION de la torsion : contre-rotation ---------------
def p_anticipe_torsion():
    p_feline()
    colonne(14.0, 4.0)                   # elle vrille D'ABORD dans l'autre sens
    tourner("Hips", "Z", 5.0)


etape(22, p_anticipe_torsion, {"colonne": 0, "bassin": 1})


# --- 32 : TORSION DU TORSE -------------------------------------------
# Le bassin reste ; c'est le torse qui vrille. L'ecart entre les deux est
# la torsion, et c'est lui qui charge le coup.
def p_torsion():
    p_feline()
    colonne(-34.0, 8.0)
    tourner("Hips", "Z", -8.0)
    tourner("neck", "Z", 16.0)           # la tete reste sur la cible
    plier("Left", (0.62, -0.30, -0.72), (0.05, -0.55, -0.83), 26)
    griffe("Left", 1.0, 1.0)
    plier("Right", (-0.70, -0.40, -0.10), (0.45, -0.80, 0.05), 14)
    griffe("Right", 0.7, 0.5)


etape(32, p_torsion, {"bassin": 0, "colonne": 2, "bras_G": 4, "tete": 5})


# --- 44 : CHANGEMENT D'APPUI -----------------------------------------
# Le bassin passe AU-DESSUS du pied droit avant que le gauche ne se leve.
# C'est le report de poids ; sans lui, le coup part d'un corps en equilibre
# impossible.
def p_appui():
    raz()
    cible = Vector((PD.x * 0.85, PD.y - 0.04, 0.0))
    deplacer((cible.x, cible.y, -0.19))
    colonne(-26.0, 20.0)
    tourner("Hips", "Z", -14.0)
    pied_a_plat("Right", PD, (-0.45, -0.85, 0.0))
    # le pied gauche s'allege : talon leve, pointe encore au sol
    planter("Left", PG + Vector((0.02, 0.03, 0.035)), (0.50, -0.80, 0.10),
            (0.25, -0.70, -0.67))
    plier("Left", (0.55, -0.20, -0.60), (0.10, -0.70, -0.70), 20)
    griffe("Left", 0.9, 0.8)
    plier("Right", (-0.72, -0.30, -0.05), (0.50, -0.78, 0.10), 12)
    griffe("Right", 0.6, 0.5)


etape(44, p_appui, {"bassin": 0, "colonne": 2, "jambe_G": 3, "jambe_D": 1})


# --- 48 : ANTICIPATION du coup : le bassin recule encore -------------
def p_anticipe_coup():
    p_appui()
    tourner("Hips", "Z", -10.0)
    colonne(-10.0, 4.0)


etape(48, p_anticipe_coup, {"bassin": 0, "colonne": 1, "jambe_G": 2})


# --- 58 : IMPACT DU COUP DE PIED TOURNANT ----------------------------
# La rotation part du bassin, le torse suit, la jambe arrive EN DERNIER :
# c'est le fouet. Les decalages ci-dessous font ce fouet.
def p_impact():
    raz()
    deplacer((PD.x * 0.7, PD.y - 0.06, -0.10))
    tourner("Hips", "Z", 128.0)          # le corps a pivote
    colonne(38.0, -6.0)
    tourner("neck", "Z", -26.0)
    A = 128.0                             # l'angle dont le corps a pivote
    # appui droit sur la plante : le pied reste OU IL EST, il pivote sur place
    planter("Right", PD + Vector((0.0, 0.0, 0.045)), R(A, (-0.30, -0.90, 0.10)),
            R(A, (0.35, -0.55, -0.76)))
    # JAMBE GAUCHE TENDUE, a hauteur de poitrine, dans la direction du corps
    # apres rotation. Une cible calculee sur la position de repos de la hanche
    # visait derriere elle et la jambe retombait sous le bassin.
    tendre_jambe("Left", R(A, (0.16, -0.72, 0.68)), portee=0.99)
    pointer("LeftFoot", "LeftToeBase", R(A, (0.28, -0.80, -0.53)))
    # LES BRAS SE RENTRENT. On ne tourne pas vite les bras deployes : un
    # patineur ferme les bras pour accelerer sa rotation, un combattant fait
    # de meme. Le premier essai tendait le bras droit — Chris l'a vu tout de
    # suite, et il avait raison. Les deux coudes restent donc serres pres du
    # buste, mains en garde.
    plier("Right", R(A, (-0.52, -0.55, -0.10)), R(A, (0.30, -0.72, 0.30)), 18)
    griffe("Right", 0.9, 0.5)
    plier("Left", R(A, (0.30, 0.40, -0.42)), R(A, (-0.10, -0.34, -0.42)), 20)
    griffe("Left", 0.8, 0.4)


etape(58, p_impact, {"bassin": 0, "colonne": 2, "jambe_G": 5, "jambe_D": 1,
                     "bras_D": 3, "bras_G": 3, "tete": 4, "doigts_G": 6,
                     "doigts_D": 4})


# --- 68 : PROLONGEMENT : la rotation continue, la jambe retombe ------
# Sans ce depassement, le coup s'arrete net comme un mecanisme.
def p_prolongement():
    raz()
    deplacer((PD.x * 0.55, PD.y - 0.10, -0.16))
    tourner("Hips", "Z", 168.0)
    colonne(20.0, 12.0)
    tourner("neck", "Z", -14.0)
    A = 168.0
    planter("Right", PD + Vector((0.0, -0.01, 0.02)), R(A, (-0.20, -0.92, 0.10)),
            R(A, (0.30, -0.62, -0.72)))
    # la jambe redescend, encore ecartee : le geste se resorbe au lieu de
    # s'arreter net
    tendre_jambe("Left", R(A, (0.34, -0.72, -0.30)), portee=0.88)
    tendre("Right", R(A, (-0.55, -0.60, -0.20)), 8)
    griffe("Right", 0.6, 0.6)
    plier("Left", R(A, (0.25, 0.35, -0.55)), R(A, (-0.20, 0.40, -0.72)), 12)
    griffe("Left", 0.4, 0.4)


etape(68, p_prolongement, {"bassin": 0, "colonne": 2, "jambe_G": 4, "tete": 4})


# --- 80 : RECEPTION : le pied se pose, les genoux absorbent ----------
def p_reception():
    raz()
    deplacer((PD.x * 0.30, PD.y - 0.12, -0.26))
    tourner("Hips", "Z", 182.0)
    colonne(6.0, 24.0)
    tourner("neck", "X", -10.0)
    A = 182.0
    pied_a_plat("Right", PD + Vector((0.02, -0.02, 0.0)), R(A, (-0.50, -0.82, 0.0)))
    # le pied gauche se repose DEVANT elle, dans sa nouvelle orientation
    pose_g = PD + R(A, Vector((0.16, -0.22, 0.0)))
    pied_a_plat("Left", pose_g, R(A, (0.52, -0.80, 0.0)))
    plier("Left", R(A, (0.45, -0.45, -0.72)), R(A, (0.15, -0.50, -0.85)), 24)
    griffe("Left", 0.9, 0.9)
    plier("Right", R(A, (-0.60, -0.50, -0.40)), R(A, (0.30, -0.80, -0.20)), 20)
    griffe("Right", 0.75, 0.7)


etape(80, p_reception, {"bassin": 0, "colonne": 2, "jambe_G": 3, "jambe_D": 3,
                        "tete": 5})


# --- 92 : retour vers la garde ---------------------------------------
def p_garde():
    raz()
    deplacer((PD.x * 0.12, PD.y * 0.3, -0.14))
    tourner("Hips", "Z", 180.0)
    colonne(-10.0, 12.0)
    A = 180.0
    pied_a_plat("Right", PD + Vector((0.0, 0.02, 0.0)), R(A, (-0.40, -0.88, 0.0)))
    pied_a_plat("Left", PD + R(A, Vector((0.20, -0.10, 0.0))),
                R(A, (0.42, -0.86, 0.0)))
    plier("Left", R(A, (0.50, -0.55, -0.60)), R(A, (0.05, -0.85, -0.50)), 20)
    griffe("Left", 0.7, 0.8)
    plier("Right", R(A, (-0.58, -0.62, -0.42)), R(A, (0.28, -0.86, -0.30)), 18)
    griffe("Right", 0.7, 0.7)


etape(92, p_garde, {"tete": 4})


# =====================================================================
#  POSE, MESURE, EXPORT
# =====================================================================
bpy.ops.object.mode_set(mode="POSE")
if arm.animation_data:
    arm.animation_data_clear()
arm.animation_data_create()
act = bpy.data.actions.new("BPANIM_SequenceFeline")
arm.animation_data.action = act

mesures = []
for f, fn, dec in ETAPES:
    fn()
    bpy.context.view_layer.update()
    cle(f, dec)
    # .copy() OBLIGATOIRE : `pb.matrix` rend une matrice temporaire, et le
    # Vector rendu par `.translation` ne survit pas forcement a sa
    # destruction. Sans la copie, deux os differents ont annonce la MEME
    # hauteur (le pied et la tete a 120,5 cm), et le rendu disait le
    # contraire. On ne regle pas une pose contre un instrument faux.
    h = arm.pose.bones["Hips"].matrix.translation.copy()
    pg = arm.pose.bones["LeftFoot"].matrix.translation.copy()
    pd = arm.pose.bones["RightFoot"].matrix.translation.copy()
    tete = arm.pose.bones["Head"].matrix.translation.copy()
    # l'ecart de torsion : angle entre la ligne des epaules et celle des hanches
    eg = arm.pose.bones["LeftShoulder"].matrix.translation.copy()
    ed = arm.pose.bones["RightShoulder"].matrix.translation.copy()
    hg = arm.pose.bones["LeftUpLeg"].matrix.translation.copy()
    hd = arm.pose.bones["RightUpLeg"].matrix.translation.copy()
    v_ep = (ed - eg).to_2d()
    v_ha = (hd - hg).to_2d()
    tors = 0.0
    if v_ep.length > 1e-6 and v_ha.length > 1e-6:
        c = max(-1.0, min(1.0, v_ep.normalized().dot(v_ha.normalized())))
        tors = math.degrees(math.acos(c))
    # LE PIED QUI FRAPPE SE MESURE AUSSI. Sans sa hauteur et son allonge, on
    # ne sait pas si le coup porte : au premier essai il montait a hauteur de
    # hanche et la pose ressemblait a un pas en avant.
    haut_g, haut_d = pg.z - SOL, pd.z - SOL
    frappeur = "G" if haut_g > haut_d else "D"
    p_frappe = pg if haut_g > haut_d else pd
    allonge = (p_frappe - h).to_2d().length
    mesures.append((f, h.z - SOL, min(haut_g, haut_d), tete.z - SOL, tors,
                    max(haut_g, haut_d), allonge))
    dire("i%-3d bassin %5.1f | appui %+5.1f | pied %s haut %5.1f allonge %5.1f "
         "| tete %5.1f | torsion %4.1f deg"
         % (f, (h.z - SOL) * 100, min(haut_g, haut_d) * 100, frappeur,
            max(haut_g, haut_d) * 100, allonge * 100, (tete.z - SOL) * 100,
            tors))

# --- controles qui refusent une pose fausse plutot que de l'exporter ---
pire_enfoncement = min(m[2] for m in mesures)
bassin_bas = min(m[1] for m in mesures)
torsion_max = max(m[4] for m in mesures)
dire("CONTROLE enfoncement du pied le plus bas : %+.1f cm (tolerance -2,0)"
     % (pire_enfoncement * 100))
dire("CONTROLE bassin le plus bas : %.1f cm sur %.1f de hauteur (%.0f %%)"
     % (bassin_bas * 100, HAUTEUR * 100, 100 * bassin_bas / HAUTEUR))
dire("CONTROLE torsion maximale epaules/hanches : %.1f deg" % torsion_max)
assert pire_enfoncement > -0.02, \
    "un pied s'enfonce de %.1f cm dans le sol" % (-pire_enfoncement * 100)
assert torsion_max > 18.0, \
    "torsion maximale de %.1f deg : le torse ne vrille pas assez" % torsion_max

# --- courbes : lent a l'armement, sec a l'impact ---
# L'ACCELERATION SUIT CHAQUE OS A SON PROPRE INSTANT. Caler l'ease sur la
# seule image 58 laissait la jambe — clee a 63 par le decalage — en
# interpolation douce : le corps claquait, le coup non.
F_IMPACT, F_ARME = 58, 48
DEC = dict(DECALAGE)
DEC.update({"bassin": 0, "colonne": 2, "jambe_G": 5, "jambe_D": 1,
            "bras_D": 3, "bras_G": 3, "tete": 4, "doigts_G": 6, "doigts_D": 4})
OS_GROUPE = {}
for g, liste in GROUPES.items():
    for n in liste:
        OS_GROUPE[n] = g
for fc in act.fcurves:
    # le chemin vaut pose.bones["Nom"].rotation_quaternion
    nom_os = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
    d = DEC.get(OS_GROUPE.get(nom_os, ""), 0)
    for kp in fc.keyframe_points:
        f = round(kp.co.x)
        if abs(f - (F_ARME + d)) <= 2:
            kp.interpolation = "QUAD"; kp.easing = "EASE_IN"
        elif abs(f - (F_IMPACT + d)) <= 2:
            kp.interpolation = "QUAD"; kp.easing = "EASE_OUT"
        else:
            kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"

fin = max(f for f, _, _ in ETAPES) + 8
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, fin
bpy.context.scene.render.fps = 30
bpy.context.scene.render.fps_base = 1
dire("%d etapes, %d images, %.2f s" % (len(ETAPES), fin, fin / 30.0))

if MODE == "apercu":
    # REGARDER, PAS SEULEMENT MESURER. Deux verdicts statistiques
    # contradictoires sur la main de ce personnage ont ete tranches en une
    # seconde par un rendu ; une pose se juge de la meme facon.
    # On prend la silhouette de trois quarts, l'angle sous lequel une pose
    # de combat se lit le mieux.
    from mathutils import Matrix as M4
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x = 700
    sc.render.resolution_y = 900
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "SINGLE"
    sh.single_color = (0.70, 0.66, 0.62)
    sh.show_shadows = True
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = HAUTEUR * 2.1
    cam = bpy.data.objects.new("Cam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    centre = Vector((0.0, 0.0, SOL + HAUTEUR * 0.5))
    d = Vector((0.72, -0.66, 0.20)).normalized()   # trois quarts avant
    haut = Vector((0.0, 0.0, 1.0))
    x = haut.cross(d)
    x.normalize()
    y = d.cross(x)
    loc = centre + d * (HAUTEUR * 3.0)
    cam.matrix_world = M4(((x.x, y.x, d.x, loc.x),
                           (x.y, y.y, d.y, loc.y),
                           (x.z, y.z, d.z, loc.z),
                           (0.0, 0.0, 0.0, 1.0)))
    bpy.ops.object.mode_set(mode="OBJECT")
    # LES IMAGES DU FOUET. La cle de la jambe est decalee de +5 : le bassin
    # arrive a 58, la jambe a 63. Rendre seulement 58 montrait une jambe en
    # vol et faisait croire a une pose ratee — alors que c'est precisement le
    # decalage recherche. On rend donc la sequence du coup, pas un instant.
    for f_ap in (14, 32, 44, 58, 61, 63, 66, 80):
        sc.frame_set(f_ap)
        sc.render.filepath = "%s/seq_i%02d.png" % (OUT, f_ap)
        bpy.ops.render.render(write_still=True)
        dire("rendu %s" % sc.render.filepath)
    bpy.ops.object.mode_set(mode="POSE")

if MODE == "export":
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    chemin = "%s/BPANIM_SequenceFeline.fbx" % OUT
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
        object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
        bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z", axis_up="Y")
    dire("EXPORT %s (%d octets)" % (os.path.basename(chemin),
                                    os.path.getsize(chemin)))
dire("FIN")
