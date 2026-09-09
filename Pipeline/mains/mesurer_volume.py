# -*- coding: utf-8 -*-
"""LA bonne mesure pour un os de torsion : la perte de volume du membre.

POURQUOI PAS L'ETIREMENT D'ARETE

J'ai mesure quatre fois l'etirement maximal des aretes sous roulis, et les
torsions sortaient systematiquement PIRES. La mesure etait mal choisie : un
os de torsion ne sert pas a limiter l'etirement de la peau, il sert a
empecher le membre de S'EFFONDRER quand on le vrille — l'effet papier de
bonbon. Sans torsion, tout le roulis est absorbe sur une seule
articulation : la section se pince et le rayon s'effondre. Avec, le roulis
se repartit et le membre garde son epaisseur.

On mesure donc le rayon moyen du membre autour de son axe, par tranches, au
repos puis sous roulis. La perte en pourcentage est la reponse.

Le roulis tourne autour de l'axe DU SEGMENT, pas de l'extremite : les deux
different de 11 degres au poignet et de 48,7 a la cheville (mesure), et
confondre les deux comparait deux mouvements differents.

Une seule charge de fichier pour tous les cas : la version precedente en
rechargeait six et depassait le temps imparti.
"""
import bpy, sys, math
from mathutils import Vector, Quaternion

def dire(m):
    print("AWG_VOL " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
V4, V6 = a[0], a[1]

CAS = [("avant-bras G", 'LeftForeArm', 'LeftHand', 90.0),
       ("avant-bras D", 'RightForeArm', 'RightHand', 90.0),
       ("mollet G", 'LeftLeg', 'LeftFoot', 45.0),
       ("cuisse G", 'LeftUpLeg', 'LeftLeg', 30.0)]
TRANCHES = 6


def charger(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    arm.data.pose_position = 'POSE'
    return arm, ms


def repos(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion()
    bpy.context.view_layer.update()


def positions(ms):
    out = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for o in ms:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        out[o.name] = [o.matrix_world @ v.co.copy() for v in me.vertices]
        ev.to_mesh_clear()
    return out


def rouler(arm, nom, axe_monde, angle):
    if nom not in arm.pose.bones:
        return False
    b = arm.data.bones[nom]
    axe = (b.matrix_local.to_3x3().inverted() @ axe_monde).normalized()
    pb = arm.pose.bones[nom]
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = Quaternion(axe, math.radians(angle))
    return True


def rayons(ms, P, tete, axe, L, idx):
    s = [0.0] * TRANCHES
    n = [0] * TRANCHES
    for nom_o, indices in idx.items():
        for vi in indices:
            d = P[nom_o][vi] - tete
            t = d.dot(axe) / L
            if t < 0.08 or t > 0.97:
                continue
            k = min(TRANCHES - 1, int(t * TRANCHES))
            s[k] += (d - axe * d.dot(axe)).length
            n[k] += 1
    return [(s[k] / n[k] if n[k] else 0.0) for k in range(TRANCHES)]


def mesurer(fichier, avec_torsions):
    arm, ms = charger(fichier)
    resultats = {}
    for etq, seg, ext, ang in CAS:
        if seg not in arm.data.bones or ext not in arm.data.bones:
            continue
        b = arm.data.bones[seg]
        tete = arm.matrix_world @ b.head_local
        v = (arm.matrix_world @ b.tail_local) - tete
        L = v.length
        axe = v.normalized()
        idx = {}
        for o in ms:
            noms = [g.name for g in o.vertex_groups]
            if seg not in noms:
                continue
            gi = noms.index(seg)
            idx[o.name] = [vv.index for vv in o.data.vertices
                           if any(g.group == gi and g.weight > 0.25
                                  for g in vv.groups)]
        repos(arm)
        r0 = rayons(ms, positions(ms), tete, axe, L, idx)
        rouler(arm, ext, axe, ang)
        n_t = 0
        if avec_torsions:
            n_t += rouler(arm, seg + 'Twist1', axe, ang / 3.0)
            n_t += rouler(arm, seg + 'Twist2', axe, ang * 2.0 / 3.0)
        bpy.context.view_layer.update()
        r1 = rayons(ms, positions(ms), tete, axe, L, idx)
        pertes = [(1.0 - r1[k] / r0[k]) * 100.0 if r0[k] > 1e-9 else 0.0
                  for k in range(TRANCHES)]
        resultats[etq] = (pertes, n_t)
        repos(arm)
    return resultats


dire('mesure sans torsions...')
A = mesurer(V4, False)
dire('mesure avec torsions...')
B = mesurer(V6, True)

dire('perte de rayon en %%, du haut du segment vers son extremite')
for etq, seg, ext, ang in CAS:
    if etq not in A or etq not in B:
        continue
    pa, _ = A[etq]
    pb_, nt = B[etq]
    gain = max(pa) - max(pb_)
    verdict = ('MIEUX' if gain > 0.5 else
               ('EGAL' if gain > -0.5 else 'PIRE'))
    dire('%-14s (roulis %d deg)' % (etq, ang))
    dire('   sans torsion : %s   pire %5.1f%%'
         % (' '.join('%5.1f' % x for x in pa), max(pa)))
    dire('   avec torsion : %s   pire %5.1f%%   %s (%+.1f pt, %d os)'
         % (' '.join('%5.1f' % x for x in pb_), max(pb_), verdict, gain, nt))
dire('FIN')
