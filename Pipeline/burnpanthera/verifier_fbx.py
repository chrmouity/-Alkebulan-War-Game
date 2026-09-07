# -*- coding: utf-8 -*-
"""Mesure les os DANS le FBX exporte : dit si l'orientation est bonne avant
meme de passer par Unreal (tete au-dessus du bassin, pieds en dessous)."""
import sys, bpy

def dire(m):
    print("AWG_VER " + m); sys.stdout.flush()

FBX = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
dire("armature %s : rotation objet = (%.1f, %.1f, %.1f) deg"
     % (arm.name, *[a * 57.2958 for a in arm.rotation_euler]))
for nom in ("Hips", "Head", "LeftFoot", "RightHand"):
    b = arm.data.bones.get(nom)
    if b:
        p = arm.matrix_world @ b.head_local
        dire("  %-10s monde Z=%7.3f  (X=%6.3f Y=%6.3f)" % (nom, p.z, p.x, p.y))
    else:
        dire("  %-10s ABSENT" % nom)
h = arm.data.bones.get("Hips"); t = arm.data.bones.get("Head")
f = arm.data.bones.get("LeftFoot")
if h and t and f:
    zh = (arm.matrix_world @ h.head_local).z
    zt = (arm.matrix_world @ t.head_local).z
    zf = (arm.matrix_world @ f.head_local).z
    bon = zt > zh > zf
    dire("VERDICT : %s (tete %.2f > bassin %.2f > pieds %.2f)"
         % ("DEBOUT" if bon else "MAUVAISE ORIENTATION", zt, zh, zf))
dire("FIN")
