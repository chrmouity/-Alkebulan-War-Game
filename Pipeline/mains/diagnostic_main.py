# -*- coding: utf-8 -*-
"""La main est-elle SEPARABLE ? Diagnostic avant de re-regler un algorithme.

Mon premier regroupement a trouve deux doigts au lieu de cinq. Deux causes
possibles, et elles appellent des reponses opposees :

  A. les doigts sont bien distincts mais mon critere de coupe est mauvais
     -> il faut changer d'algorithme ;
  B. les doigts se touchent, ou sont fusionnes dans le maillage
     -> aucun regroupement ne les separera, et il faudra les placer
        autrement (par gabarit anatomique cale sur la main).

On ne peut pas trancher en devinant. On imprime donc la DENSITE des sommets
en travers de la main, tranche par tranche le long de l'axe. Cinq doigts
distincts donnent cinq bosses separees par des creux ; une moufle donne une
seule bosse ; des doigts colles donnent cinq bosses aux creux peu profonds.

Le dessin est en texte : il faut pouvoir le lire dans un journal, sans
ouvrir Blender.
"""
import sys, json, bpy
from mathutils import Vector

def dire(m):
    print("AWG_DX " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, NOM = a[0], a[1]
OS_MAIN = a[2] if len(a) > 2 else 'LeftHand'

bpy.ops.wm.read_factory_settings(use_empty=True)
if SRC.lower().endswith(('.glb', '.gltf')):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.import_scene.fbx(filepath=SRC)

arm = next((o for o in bpy.context.scene.objects if o.type == 'ARMATURE'), None)
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
vers_arm = arm.matrix_world.inverted()

# DOMINANCE, pas seuil. Un sommet appartient a la main s'il est PLUS
# influence par elle que par n'importe quel autre os. Un seuil a 0,25
# ramassait toute la zone de fondu avec l'avant-bras.
pts = []
for o in maillages:
    noms = [g.name for g in o.vertex_groups]
    if OS_MAIN not in noms:
        continue
    cible = noms.index(OS_MAIN)
    m = vers_arm @ o.matrix_world
    for v in o.data.vertices:
        if not v.groups:
            continue
        meilleur = max(v.groups, key=lambda g: g.weight)
        if meilleur.group == cible and meilleur.weight > 0.5:
            pts.append(m @ v.co)

dire("%s / %s : %d sommets DOMINES par la main" % (NOM, OS_MAIN, len(pts)))
if len(pts) < 40:
    dire("ABANDON : pas assez de sommets")
    sys.exit(0)

centre = Vector((0, 0, 0))
for p in pts:
    centre += p
centre /= len(pts)

cov = [[0.0] * 3 for _ in range(3)]
for p in pts:
    d = p - centre
    for i in range(3):
        for j in range(3):
            cov[i][j] += d[i] * d[j]
v = Vector((1.0, 1.0, 1.0)).normalized()
for _ in range(40):
    w = Vector((cov[0][0]*v.x + cov[0][1]*v.y + cov[0][2]*v.z,
                cov[1][0]*v.x + cov[1][1]*v.y + cov[1][2]*v.z,
                cov[2][0]*v.x + cov[2][1]*v.y + cov[2][2]*v.z))
    if w.length < 1e-12:
        break
    v = w.normalized()
axe = v
poignet = arm.data.bones[OS_MAIN].head_local.copy()
if (centre - poignet).dot(axe) < 0:
    axe = -axe

ref = Vector((0, 0, 1))
if abs(axe.dot(ref)) > 0.9:
    ref = Vector((1, 0, 0))
lat = axe.cross(ref).normalized()

proj = [((p - poignet).dot(axe), (p - poignet).dot(lat)) for p in pts]
amin = min(x[0] for x in proj)
amax = max(x[0] for x in proj)
lmin = min(x[1] for x in proj)
lmax = max(x[1] for x in proj)
dire("avance de %.3f a %.3f (portee %.3f) ; lateral de %.3f a %.3f (largeur %.3f)"
     % (amin, amax, amax - amin, lmin, lmax, lmax - lmin))

# Cinq tranches le long de la main, du poignet a la pointe.
CASES = 46
for t in range(5):
    a0 = amin + (amax - amin) * (t / 5.0)
    a1 = amin + (amax - amin) * ((t + 1) / 5.0)
    tranche = [x[1] for x in proj if a0 <= x[0] < a1]
    if not tranche:
        dire("tranche %d/5 : vide" % (t + 1))
        continue
    hist = [0] * CASES
    for l in tranche:
        i = int((l - lmin) / max(lmax - lmin, 1e-9) * (CASES - 1))
        hist[min(max(i, 0), CASES - 1)] += 1
    pic = max(hist) or 1
    ligne = ''.join(' ' if h == 0 else
                    ('.' if h < pic * 0.15 else
                     (':' if h < pic * 0.4 else
                      ('o' if h < pic * 0.7 else '#')))
                    for h in hist)
    # bosses : suites non vides separees par au moins deux cases vides
    bosses, vide = 0, 2
    for h in hist:
        if h > pic * 0.08:
            if vide >= 2:
                bosses += 1
            vide = 0
        else:
            vide += 1
    dire("tranche %d/5 [%6.2f..%6.2f] |%s|  %d bosse(s), %d sommets"
         % (t + 1, a0, a1, ligne, bosses, len(tranche)))

dire("LECTURE : cinq bosses nettes dans les deux dernieres tranches = doigts "
     "separables. Une seule bosse = doigts fusionnes ou moufle.")
