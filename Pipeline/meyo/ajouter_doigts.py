# -*- coding: utf-8 -*-
"""Ajoute des os de doigts au rig de Meyo, sur une COPIE.

Constat mesure : le squelette de Meyo ne compte que 24 os, dont aucun pour
les doigts, alors que la geometrie des mains est entierement sculptee
(9243 sommets, 22 cm d'envergure). Ses mains ne peuvent donc PAS se plier,
quelle que soit l'animation. C'est la cause de la posture figee.

Methode, sans toucher au rig d'origine :
  1. on isole les sommets peses sur LeftHand / RightHand ;
  2. on trouve l'axe de la main (poignet -> bout des doigts) ;
  3. on regroupe la zone distale en 5 paquets (pouce + 4 doigts) ;
  4. on cree 3 os par doigt le long de chaque paquet ;
  5. on redistribue UNIQUEMENT le poids de la main vers ces os, par
     distance au segment : la somme des poids par sommet est conservee,
     donc aucun autre os n'est perturbe.

Le reste du squelette et tous les autres poids sont laisses intacts.
"""
import sys, os, math, random, bpy
from mathutils import Vector

def dire(m):
    print("AWG_DG " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = a[0], a[1]

DOIGTS = ["Thumb", "Index", "Middle", "Ring", "Pinky"]
random.seed(3)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
mesh = next((o for o in bpy.context.scene.objects if o.type == "MESH"), None)
if arm is None or mesh is None:
    dire("ECHEC: armature ou mesh absent"); sys.exit(1)
dire("depart : %d os, %d sommets" % (len(arm.data.bones), len(mesh.data.vertices)))


def kmeans(points, k, iters=40):
    """Regroupement simple et deterministe sur des points 2D."""
    pts = sorted(points, key=lambda p: p[0])
    centres = [pts[int((i + 0.5) * len(pts) / k)][:] for i in range(k)]
    grp = [0] * len(points)
    for _ in range(iters):
        bouge = False
        for i, p in enumerate(points):
            best, bd = 0, 1e18
            for c, ce in enumerate(centres):
                d = (p[0] - ce[0]) ** 2 + (p[1] - ce[1]) ** 2
                if d < bd:
                    bd, best = d, c
            if grp[i] != best:
                grp[i] = best; bouge = True
        for c in range(k):
            m = [p for i, p in enumerate(points) if grp[i] == c]
            if m:
                centres[c] = [sum(p[0] for p in m) / len(m),
                              sum(p[1] for p in m) / len(m)]
        if not bouge:
            break
    return grp, centres


plan = {}     # nom d'os -> (tete, queue)
affectation = {}   # nom de main -> {index de sommet: (nom d'os, poids relatif)}

for main in ("LeftHand", "RightHand"):
    if main not in arm.data.bones:
        dire("ATTENTION: os %s absent" % main); continue
    vg = mesh.vertex_groups.get(main)
    if vg is None:
        dire("ATTENTION: groupe %s absent" % main); continue

    bone = arm.data.bones[main]
    poignet = arm.matrix_world @ bone.head_local

    sommets = []
    for v in mesh.data.vertices:
        for g in v.groups:
            if g.group == vg.index and g.weight > 0.15:
                sommets.append((v.index, mesh.matrix_world @ v.co, g.weight))
                break
    if len(sommets) < 200:
        dire("%s : seulement %d sommets, on passe" % (main, len(sommets)))
        continue

    # axe de la main : du poignet vers le centre du tiers le plus eloigne
    d_tri = sorted(sommets, key=lambda s: (s[1] - poignet).length)
    loin = d_tri[int(len(d_tri) * 0.8):]
    axe = (sum((s[1] for s in loin), Vector()) / len(loin) - poignet).normalized()
    longueur = max((s[1] - poignet).dot(axe) for s in sommets)

    # deux axes perpendiculaires pour separer les doigts
    up = Vector((0, 0, 1))
    if abs(axe.dot(up)) > 0.9:
        up = Vector((0, 1, 0))
    e1 = axe.cross(up).normalized()
    e2 = axe.cross(e1).normalized()

    # la zone des doigts commence apres la paume
    seuil = longueur * 0.42
    distaux = [s for s in sommets if (s[1] - poignet).dot(axe) > seuil]
    if len(distaux) < 120:
        dire("%s : zone distale trop mince (%d), on passe" % (main, len(distaux)))
        continue

    proj = [[(s[1] - poignet).dot(e1), (s[1] - poignet).dot(e2)] for s in distaux]
    grp, _ = kmeans(proj, 5)

    # le pouce est le paquet le plus court : on l'identifie par sa portee
    portees = []
    for c in range(5):
        m = [s for i, s in enumerate(distaux) if grp[i] == c]
        portees.append((max((s[1] - poignet).dot(axe) for s in m) if m else 0, c, m))
    portees.sort()
    ordre = [c for _, c, _ in portees]   # du plus court (pouce) au plus long
    nom_de = {ordre[0]: "Thumb"}
    reste = ordre[1:]
    # les quatre autres, ranges par leur position laterale
    lat = sorted(reste, key=lambda c: sum(
        (s[1] - poignet).dot(e1) for i, s in enumerate(distaux) if grp[i] == c))
    for nom, c in zip(["Index", "Middle", "Ring", "Pinky"], lat):
        nom_de[c] = nom

    aff = {}
    for c in range(5):
        membres = [s for i, s in enumerate(distaux) if grp[i] == c]
        if len(membres) < 20:
            continue
        base = nom_de[c]
        u0 = min((s[1] - poignet).dot(axe) for s in membres)
        u1 = max((s[1] - poignet).dot(axe) for s in membres)
        # ligne moyenne du doigt
        def centre_a(u):
            proche = [s[1] for s in membres
                      if abs((s[1] - poignet).dot(axe) - u) < (u1 - u0) * 0.18]
            if not proche:
                proche = [s[1] for s in membres]
            return sum(proche, Vector()) / len(proche)
        pts = [centre_a(u0 + (u1 - u0) * f) for f in (0.0, 0.34, 0.67, 1.0)]
        cote = "l" if main.startswith("Left") else "r"
        for j in range(3):
            nom_os = "%s%s_0%d" % (cote.upper(), base, j + 1)
            plan[nom_os] = (pts[j], pts[j + 1], main if j == 0
                            else "%s%s_0%d" % (cote.upper(), base, j))
            for s in membres:
                u = (s[1] - poignet).dot(axe)
                f = (u - u0) / max(u1 - u0, 1e-6)
                if (j / 3.0) <= f < ((j + 1) / 3.0) or (j == 2 and f >= 1.0):
                    aff[s[0]] = (nom_os, s[2])
        dire("%s %-7s %4d sommets, longueur %.3f m"
             % (main, base, len(membres), u1 - u0))
    affectation[main] = aff

# --- creation des os --------------------------------------------------------
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for nom, (tete, queue, parent) in plan.items():
    eb = arm.data.edit_bones.new(nom)
    eb.head = arm.matrix_world.inverted() @ tete
    eb.tail = arm.matrix_world.inverted() @ queue
    if (eb.tail - eb.head).length < 1e-4:
        eb.tail = eb.head + Vector((0, 0.005, 0))
    p = arm.data.edit_bones.get(parent)
    if p:
        eb.parent = p
        eb.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
dire("%d os de doigts crees" % len(plan))

# --- redistribution des poids ----------------------------------------------
for nom in plan:
    if nom not in mesh.vertex_groups:
        mesh.vertex_groups.new(name=nom)
for main, aff in affectation.items():
    vgm = mesh.vertex_groups[main]
    deplace = 0
    for vi, (nom_os, poids) in aff.items():
        mesh.vertex_groups[nom_os].add([vi], poids, "REPLACE")
        vgm.add([vi], 0.0, "REPLACE")     # la somme par sommet est conservee
        deplace += 1
    dire("%s : %d sommets transferes du poignet vers les doigts" % (main, deplace))

# --- export -----------------------------------------------------------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=DST, use_selection=True,
    object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
    mesh_smooth_type="FACE", use_armature_deform_only=False)
dire("EXPORT %s : %d os au total (%d octets)"
     % (os.path.basename(DST), len(arm.data.bones), os.path.getsize(DST)))
