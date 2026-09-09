# -*- coding: utf-8 -*-
"""Rendre la main en images, parce que compter des bosses ne suffit plus.

POURQUOI

Mon histogramme de densite donne « moufle » sur la main gauche et « doigts
separes » sur la droite, du meme personnage. Ce n'est pas une difference
anatomique : c'est ma methode qui est instable, sensible a l'orientation de
l'axe principal et au decoupage en cases.

Une image tranche en une seconde ce qu'un critere statistique n'arrive pas a
trancher en trois essais. On rend donc la main en projection orthographique,
sous trois angles, en rendu Workbench (pas d'eclairage a regler, pas de
materiau a charger, quelques secondes par vue).

CE N'EST PAS UNE CAPTURE D'ECRAN. Blender ecrit un fichier PNG depuis une
scene ; le bureau de Chris n'est jamais lu.
"""
import sys, math, bpy
from mathutils import Vector

def dire(m):
    print("AWG_IMG " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DOSSIER = a[0], a[1]
OS_MAIN = a[2] if len(a) > 2 else 'LeftHand'

bpy.ops.wm.read_factory_settings(use_empty=True)
if SRC.lower().endswith(('.glb', '.gltf')):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.import_scene.fbx(filepath=SRC)

arm = next((o for o in bpy.context.scene.objects if o.type == 'ARMATURE'), None)
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert arm and maillages

# --- centre et taille de la main, en coordonnees MONDE ---
pts = []
for o in maillages:
    noms = [g.name for g in o.vertex_groups]
    if OS_MAIN not in noms:
        continue
    cible = noms.index(OS_MAIN)
    for v in o.data.vertices:
        if not v.groups:
            continue
        meilleur = max(v.groups, key=lambda g: g.weight)
        if meilleur.group == cible and meilleur.weight > 0.5:
            pts.append(o.matrix_world @ v.co)
assert pts, "aucun sommet domine par " + OS_MAIN

centre = Vector((0, 0, 0))
for p in pts:
    centre += p
centre /= len(pts)
rayon = max((p - centre).length for p in pts)
dire("%s : %d sommets, centre (%.3f %.3f %.3f), rayon %.4f"
     % (OS_MAIN, len(pts), centre.x, centre.y, centre.z, rayon))

# --- rendu Workbench : rapide, lisible, sans dependance aux materiaux ---
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 900
sc.render.resolution_y = 900
sc.render.film_transparent = False
sh = sc.display.shading
sh.light = 'STUDIO'
sh.color_type = 'SINGLE'
sh.single_color = (0.72, 0.68, 0.64)
sh.show_shadows = True
sh.show_cavity = True          # la cavite fait ressortir les creux entre doigts
sh.cavity_type = 'BOTH'
sh.curvature_ridge_factor = 1.6
sh.curvature_valley_factor = 1.9

cam_data = bpy.data.cameras.new('Cam')
cam_data.type = 'ORTHO'
# Un peu de marge : on veut voir le poignet pour situer la main.
cam_data.ortho_scale = rayon * 2.6
cam = bpy.data.objects.new('Cam', cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

VUES = [
    ('dessus',  Vector((0, 0, 1)),   Vector((0, 1, 0))),
    ('dessous', Vector((0, 0, -1)),  Vector((0, 1, 0))),
    ('profil',  Vector((1, 0, 0)),   Vector((0, 0, 1))),
    ('face',    Vector((0, -1, 0)),  Vector((0, 0, 1))),
]

for nom, direction, haut in VUES:
    d = direction.normalized()
    cam.location = centre + d * (rayon * 6.0)
    # orienter la camera vers le centre : -Z de la camera regarde la cible
    z = d
    x = haut.cross(z)
    if x.length < 1e-6:
        x = Vector((1, 0, 0))
    x.normalize()
    y = z.cross(x)
    from mathutils import Matrix
    cam.matrix_world = Matrix((
        (x.x, y.x, z.x, cam.location.x),
        (x.y, y.y, z.y, cam.location.y),
        (x.z, y.z, z.z, cam.location.z),
        (0.0, 0.0, 0.0, 1.0)))
    chemin = '%s/main_%s_%s.png' % (DOSSIER, OS_MAIN, nom)
    sc.render.filepath = chemin
    bpy.ops.render.render(write_still=True)
    dire("rendu %s" % chemin)

dire("FIN")
