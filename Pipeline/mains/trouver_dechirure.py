# -*- coding: utf-8 -*-
"""Quelles aretes s'etirent quand le poing se ferme, et qui les tient ?

TROIS HYPOTHESES ELIMINEES PAR LA MESURE

  1. un os capturant un sommet lointain — le plus eloigne est a 1,6 cm,
     donc non ;
  2. la frontiere entre sommets repondérés et non repondérés — tous les
     sommets influences le sont desormais, la membrane est restee ;
  3. un os d'un doigt tirant la chair d'un autre — les chaines sont
     isolees, la membrane est restee.

On cesse donc de supposer. On ferme le poing, on compare la longueur de
CHAQUE arete avant et apres, et on imprime les pires avec les groupes de
sommets qui les tiennent. La cause se nomme d'elle-meme.
"""
import sys, math, bpy
from mathutils import Vector, Euler

def dire(m):
    print("AWG_DCH " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC = a[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
dire("os dans l'armature : %d" % len(arm.data.bones))


def positions(o):
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    out = [o.matrix_world @ v.co.copy() for v in me.vertices]
    ev.to_mesh_clear()
    return out


arm.data.pose_position = 'POSE'
for pb in arm.pose.bones:
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = Euler((0, 0, 0))
bpy.context.view_layer.update()
repos = {o.name: positions(o) for o in maillages}

COURBURE = [math.radians(-55), math.radians(-75), math.radians(-60)]
plies = 0
for pb in arm.pose.bones:
    n = pb.name
    if not any(d in n for d in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')):
        continue
    rang = int(n[-1]) - 1
    ang = COURBURE[rang] * (0.55 if 'Thumb' in n else 1.0)
    pb.rotation_euler = Euler((ang, 0.0, 0.0))
    plies += 1
bpy.context.view_layer.update()
dire("os plies : %d" % plies)
pose = {o.name: positions(o) for o in maillages}

for o in maillages:
    idx_nom = {i: g.name for i, g in enumerate(o.vertex_groups)}
    r, p = repos[o.name], pose[o.name]
    etirements = []
    for e in o.data.edges:
        i, j = e.vertices
        l0 = (r[i] - r[j]).length
        l1 = (p[i] - p[j]).length
        if l0 < 1e-9:
            continue
        etirements.append((l1 / l0, i, j, l0, l1))
    etirements.sort(reverse=True)
    dire("%s : %d aretes ; pire etirement x%.1f"
         % (o.name, len(etirements), etirements[0][0]))

    def groupes(vi):
        v = o.data.vertices[vi]
        g = sorted(((gg.weight, idx_nom.get(gg.group, '?')) for gg in v.groups),
                   reverse=True)[:3]
        return ', '.join('%s=%.2f' % (n, w) for w, n in g) or 'AUCUN'

    dire("  les huit aretes les plus etirees :")
    vus = set()
    montrees = 0
    for f, i, j, l0, l1 in etirements:
        if montrees >= 8:
            break
        cle = (min(i, j) // 50, max(i, j) // 50)
        if cle in vus:
            continue
        vus.add(cle)
        montrees += 1
        dire("    x%-6.1f  %.4f -> %.4f  (%.2f %.2f %.2f)"
             % (f, l0, l1, r[i].x, r[i].y, r[i].z))
        dire("        A: %s" % groupes(i))
        dire("        B: %s" % groupes(j))
