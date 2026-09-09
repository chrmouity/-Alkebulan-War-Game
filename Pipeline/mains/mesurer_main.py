# -*- coding: utf-8 -*-
"""La main de ce personnage a-t-elle des doigts MODELISES ?

METHODE

Un os ne peut rien plier dans une moufle. Avant de poser des os de doigts,
il faut donc savoir ce que la geometrie contient. On isole les sommets
proches de l'os de la main et on regarde leur forme :

  - une main a doigts s'etend LOIN du poignet dans une direction (les
    doigts font a peu près la longueur de la paume) et sa section se
    divise en plusieurs lobes ;
  - une moufle est courte et compacte, d'un seul tenant.

Le critere retenu : l'allongement (longueur / largeur) du nuage de sommets
au-dela du poignet, et le nombre de composantes connexes dans la tranche
la plus eloignee. Cinq lobes = cinq doigts.
"""
import sys, math, bpy, bmesh
from mathutils import Vector

def dire(m):
    print("AWG_MN " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC = a[0]
NOM = a[1] if len(a) > 1 else "?"

bpy.ops.wm.read_factory_settings(use_empty=True)
if SRC.lower().endswith('.glb') or SRC.lower().endswith('.gltf'):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.import_scene.fbx(filepath=SRC)

arm = next((o for o in bpy.context.scene.objects if o.type == 'ARMATURE'), None)
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
dire("%s : %d maillage(s), armature=%s, %d os"
     % (NOM, len(maillages), arm.name if arm else 'AUCUNE',
        len(arm.data.bones) if arm else 0))
if not arm or not maillages:
    dire("ABANDON : il faut une armature et un maillage")
    sys.exit(0)

# l'os de main : on accepte les conventions rencontrees dans le projet
noms_main = [b.name for b in arm.data.bones
             if any(k in b.name.lower() for k in
                    ('hand', 'main', 'wrist', 'poignet'))]
dire("os de main trouves : %s" % (', '.join(noms_main) or 'AUCUN'))
if not noms_main:
    sys.exit(0)

# on prend la main gauche, ou la premiere venue
cible = next((n for n in noms_main if '_l' in n.lower() or 'left' in n.lower()
              or n.lower().startswith('l_')), noms_main[0])
os_main = arm.data.bones[cible]
tete = arm.matrix_world @ os_main.head_local
queue = arm.matrix_world @ os_main.tail_local
axe = (queue - tete)
longueur_os = axe.length
axe = axe.normalized() if longueur_os > 1e-6 else Vector((0, 0, 1))
dire("main analysee : %s, longueur de l'os = %.3f m" % (cible, longueur_os))

# L'ECHELLE NE SE DEVINE PAS. Ces fichiers arrivent a des echelles
# arbitraires (mesure : un os de main annonce a 16,9 « metres »), et un
# rayon d'analyse calcule sur la longueur de l'os avalait alors le corps
# entier — 30 000 sommets pour une main. On se cale donc sur la TAILLE DU
# PERSONNAGE, seule grandeur fiable : une main fait environ un dixieme de
# la hauteur totale, quelle que soit l'unite du fichier.
zs = []
for o in maillages:
    mw = o.matrix_world
    for v in o.data.vertices:
        zs.append((mw @ v.co).z)
hauteur = (max(zs) - min(zs)) if zs else 1.0
rayon = hauteur * 0.11
dire("hauteur du personnage = %.3f (unites du fichier) -> rayon d'analyse "
     "de la main = %.3f" % (hauteur, rayon))
pts = []
for o in maillages:
    mw = o.matrix_world
    for v in o.data.vertices:
        p = mw @ v.co
        d = p - tete
        avance = d.dot(axe)
        if avance < -0.01 or avance > rayon:
            continue
        lateral = (d - axe * avance).length
        if lateral > rayon * 0.7:
            continue
        pts.append((avance, lateral, p))

if len(pts) < 20:
    dire("VERDICT %s : trop peu de sommets (%d) — main non identifiable"
         % (NOM, len(pts)))
    sys.exit(0)

portee = max(p[0] for p in pts)
largeur = 2.0 * max(p[1] for p in pts)
dire("%d sommets autour de la main ; portee au-dela du poignet = %.3f m, "
     "largeur = %.3f m, allongement = %.2f"
     % (len(pts), portee, largeur, portee / max(largeur, 1e-6)))

# La tranche la plus lointaine : s'il y a des doigts, elle se divise.
seuil = portee * 0.72
loin = [p[2] for p in pts if p[0] >= seuil]
dire("sommets dans la tranche distale (>%.0f %% de la portee) : %d"
     % (72, len(loin)))

# Comptage de lobes : regroupement simple par distance.
lobes = []
tolerance = max(portee * 0.13, 0.006)
for p in loin:
    place = False
    for g in lobes:
        if (p - g[0]).length < tolerance:
            g.append(p)
            place = True
            break
    if not place:
        lobes.append([p])
gros = [g for g in lobes if len(g) >= 3]
dire("lobes distincts dans la tranche distale : %d (dont %d consequents)"
     % (len(lobes), len(gros)))

verdict = "MOUFLE (aucun doigt modelise)"
# Le critere se lit en fraction de la taille du personnage, pas en unites
# du fichier : des doigts s'avancent d'au moins 4 % de la hauteur totale.
if len(gros) >= 4 and portee > hauteur * 0.04:
    verdict = "MAIN A DOIGTS (%d lobes)" % len(gros)
elif len(gros) >= 2:
    verdict = "PARTIELLE (%d lobes : pouce separe, doigts fusionnes ?)" % len(gros)
dire("VERDICT %s : %s" % (NOM, verdict))
