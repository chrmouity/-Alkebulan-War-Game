# -*- coding: utf-8 -*-
"""Met le rig a l'epreuve : torsions a fond, orteils recroquevilles.

POURQUOI UNE POSE EXTREME

Au repos, toute ponderation a l'air correcte. C'est en poussant les
articulations qu'on voit ce qui dechire — et les os de torsion, en
particulier, ne servent QUE dans les poses extremes : leur raison d'etre
est d'eviter que l'avant-bras se vrille comme une chaussette a 90 degres
de poignet. Les eprouver au repos ne prouverait rien.

Trois epreuves, chacune isolee pour que la mesure designe un coupable :
  1. torsion des avant-bras et des mollets a 70 degres ;
  2. orteils recroquevilles a 55 degres ;
  3. les deux a la fois, plus les poings, pour voir si elles se genent.

Verdict : le rapport d'etirement maximal des aretes, avec les groupes de
sommets aux extremites. Un facteur 4 environ correspond a de la peau qui
s'etire normalement ; au-dela de 8, c'est une dechirure.
"""
import sys, math, bpy
from mathutils import Euler

def dire(m):
    print("AWG_EPR " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC = a[0]
DOSSIER = a[1] if len(a) > 1 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
noms = [b.name for b in arm.data.bones]
dire("%d os ; torsions %d, orteils %d, doigts %d"
     % (len(noms),
        len([n for n in noms if 'Twist' in n]),
        len([n for n in noms if 'Toe' in n and n[-1].isdigit()]),
        len([n for n in noms if any(d in n for d in
             ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')) and 'Toe' not in n])))


def positions():
    out = {}
    for o in maillages:
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        out[o.name] = [o.matrix_world @ v.co.copy() for v in me.vertices]
        ev.to_mesh_clear()
    return out


def repos():
    arm.data.pose_position = 'POSE'
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = Euler((0, 0, 0))
    bpy.context.view_layer.update()


def mesurer(etiquette, avant):
    apres = positions()
    pire = (0.0, None, None, None)
    for o in maillages:
        idx_nom = {i: g.name for i, g in enumerate(o.vertex_groups)}
        r, p = avant[o.name], apres[o.name]
        for e in o.data.edges:
            i, j = e.vertices
            l0 = (r[i] - r[j]).length
            if l0 < 1e-9:
                continue
            f = (p[i] - p[j]).length / l0
            if f > pire[0]:
                pire = (f, o, i, j)
    f, o, i, j = pire
    def grp(vi):
        idx_nom = {k: g.name for k, g in enumerate(o.vertex_groups)}
        v = o.data.vertices[vi]
        g = sorted(((gg.weight, idx_nom.get(gg.group, '?')) for gg in v.groups),
                   reverse=True)[:2]
        return ', '.join('%s=%.2f' % (n, w) for w, n in g) or 'AUCUN'
    verdict = 'OK' if f < 5.0 else ('LIMITE' if f < 8.0 else 'DECHIRURE')
    dire("%-26s etirement max x%.1f  %s" % (etiquette, f, verdict))
    if f >= 5.0:
        dire("    A: %s" % grp(i))
        dire("    B: %s" % grp(j))
    return f


repos()
base = positions()

# --- 1. torsions seules ---
repos()
n = 0
for pb in arm.pose.bones:
    if 'Twist2' in pb.name:
        pb.rotation_euler = Euler((0.0, math.radians(70.0), 0.0))
        n += 1
    elif 'Twist1' in pb.name:
        pb.rotation_euler = Euler((0.0, math.radians(35.0), 0.0))
        n += 1
bpy.context.view_layer.update()
dire("epreuve 1 : %d os de torsion tournes" % n)
f1 = mesurer('torsions a 70 deg', base)

# --- 2. orteils seuls ---
repos()
n = 0
for pb in arm.pose.bones:
    if 'Toe' in pb.name and pb.name[-1].isdigit():
        pb.rotation_euler = Euler((math.radians(-55.0), 0.0, 0.0))
        n += 1
bpy.context.view_layer.update()
dire("epreuve 2 : %d os d'orteil plies" % n)
f2 = mesurer('orteils recroquevilles', base)

# --- 3. tout ensemble ---
repos()
for pb in arm.pose.bones:
    nom = pb.name
    if 'Twist2' in nom:
        pb.rotation_euler = Euler((0.0, math.radians(70.0), 0.0))
    elif 'Twist1' in nom:
        pb.rotation_euler = Euler((0.0, math.radians(35.0), 0.0))
    elif 'Toe' in nom and nom[-1].isdigit():
        pb.rotation_euler = Euler((math.radians(-55.0), 0.0, 0.0))
    elif any(d in nom for d in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')):
        rang = int(nom[-1]) - 1
        ang = [-55.0, -75.0, -60.0][rang] * (0.55 if 'Thumb' in nom else 1.0)
        pb.rotation_euler = Euler((math.radians(ang), 0.0, 0.0))
bpy.context.view_layer.update()
f3 = mesurer('tout ensemble', base)

# --- rendus ---
if DOSSIER:
    from mathutils import Vector, Matrix
    for o in maillages:
        o.color = (0.62, 0.60, 0.58, 1.0)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x = 1000
    sc.render.resolution_y = 1000
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'SINGLE'
    sh.single_color = (0.72, 0.68, 0.64)
    sh.show_shadows = True
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    cam_data = bpy.data.cameras.new('Cam')
    cam_data.type = 'ORTHO'
    cam = bpy.data.objects.new('Cam', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    for nom_os, etiq, direction in (('LeftForeArm', 'avantbras',
                                     Vector((0, -1, 0))),
                                    ('LeftToeBase', 'pied', Vector((0, 0, -1)))):
        if nom_os not in arm.data.bones:
            continue
        pts = []
        for o in maillages:
            if nom_os not in [g.name for g in o.vertex_groups]:
                continue
            gi = o.vertex_groups[nom_os].index
            for v in o.data.vertices:
                if any(g.group == gi and g.weight > 0.4 for g in v.groups):
                    pts.append(o.matrix_world @ v.co)
        if not pts:
            continue
        c = sum(pts, Vector((0, 0, 0))) / len(pts)
        rayon = max((p - c).length for p in pts)
        cam_data.ortho_scale = rayon * 2.8
        z = direction.normalized()
        haut = Vector((0, 0, 1)) if abs(z.z) < 0.9 else Vector((0, 1, 0))
        x = haut.cross(z)
        x.normalize()
        y = z.cross(x)
        loc = c + z * (rayon * 6.0)
        cam.matrix_world = Matrix(((x.x, y.x, z.x, loc.x),
                                   (x.y, y.y, z.y, loc.y),
                                   (x.z, y.z, z.z, loc.z),
                                   (0.0, 0.0, 0.0, 1.0)))
        sc.render.filepath = '%s/epreuve_%s.png' % (DOSSIER, etiq)
        bpy.ops.render.render(write_still=True)
        dire("rendu %s" % sc.render.filepath)

dire("VERDICT torsions x%.1f | orteils x%.1f | ensemble x%.1f" % (f1, f2, f3))
dire("FIN")
