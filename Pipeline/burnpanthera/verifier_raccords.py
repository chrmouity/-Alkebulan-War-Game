# -*- coding: utf-8 -*-
"""Controle des raccords : la DERNIERE image d'un coup doit coincider avec la
PREMIERE du suivant, os par os. Sans fondu dans le moteur, tout ecart se voit
comme un saut. On mesure l'ecart angulaire maximal a chaque jonction."""
import sys, os, math, importlib.util, bpy
from mathutils import Vector, Matrix

def dire(m):
    print("AWG_RAC " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
GLB, SCRIPT = a[0], a[1]

# on rejoue le script de poses pour disposer des memes fonctions
spec = importlib.util.spec_from_file_location("cp", SCRIPT)
sys.argv = ["blender", "--", GLB, os.path.dirname(SCRIPT), "verif"]
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

arm = mod.arm
noms = [b.name for b in arm.data.bones]


def pose_monde(fn):
    mod.raz()
    fn()
    bpy.context.view_layer.update()
    return {n: (arm.matrix_world @ arm.pose.bones[n].matrix).to_quaternion()
            for n in noms}


JONCTIONS = [("coup 1 -> coup 2", mod.frappe1()[-1][1], mod.frappe2()[0][1]),
             ("coup 2 -> coup 3", mod.frappe2()[-1][1], mod.frappe3()[0][1]),
             ("coup 3 -> coup 4", mod.frappe3()[-1][1], mod.frappe4()[0][1])
             if hasattr(mod, "frappe4") else
             ("coup 3 -> finale", mod.frappe3()[-1][1], mod.finale()[0][1])]

tout_bon = True
for nom, fin, debut in JONCTIONS:
    a1 = pose_monde(lambda: fin())
    a2 = pose_monde(lambda: debut())
    pire, os_pire = 0.0, ""
    for n in noms:
        d = math.degrees(a1[n].rotation_difference(a2[n]).angle)
        if d > pire:
            pire, os_pire = d, n
    ok = pire < 0.5
    tout_bon = tout_bon and ok
    dire("  [%s] %-18s ecart max %.3f deg (%s)"
         % ("OK " if ok else "ECART", nom, pire, os_pire))
dire("RACCORDS %s" % ("CONTINUS" if tout_bon else "A CORRIGER"))
dire("FIN")
