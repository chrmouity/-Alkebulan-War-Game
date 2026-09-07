# -*- coding: utf-8 -*-
"""Liste ses os et leur orientation au repos : necessaire pour poser en
espace monde (les rolls du rig Meshy ne sont pas standard)."""
import sys, bpy

def dire(m):
    print("AWG_RIG " + m); sys.stdout.flush()

GLB = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
dire("armature %s : %d os, echelle objet %.3f" % (arm.name, len(arm.data.bones), arm.scale.x))
dire("hierarchie :")
def montrer(b, prof=0):
    p = arm.matrix_world @ b.head_local
    dire("  %s%-14s tete=(%6.3f,%6.3f,%6.3f) long=%.3f" % ("  " * prof, b.name, p.x, p.y, p.z, b.length))
    for e in b.children:
        montrer(e, prof + 1)
for b in arm.data.bones:
    if not b.parent:
        montrer(b)
dire("FIN")
