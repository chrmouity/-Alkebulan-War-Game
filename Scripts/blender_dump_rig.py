# -*- coding: utf-8 -*-
"""Print the exact bone names and hierarchy of each fighter's rig, so combat
animations can be authored against the real joints instead of guesses."""
import os
import bpy

TARGETS = [
    (r"C:\Users\chris\AppData\Local\Temp\claude\C--Users-chris-Downloads-cecado-drive"
     r"\2e88ba6b-92bf-4dc7-aa3b-e009c81d4691\scratchpad\meyo_anims\z6\Meshy_AI_biped"
     r"\Meshy_AI_biped_Character_output.glb", "Meyo"),
    (r"C:\Users\chris\Downloads\nebuleusepanthere.glb", "Panthere"),
]


def log(m):
    print("[RIGDUMP] " + m, flush=True)


for path, nice in TARGETS:
    if not os.path.isfile(path):
        log("MISSING %s" % path)
        continue
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=path)

    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if not arms:
        log("%s: no armature" % nice)
        continue
    arm = arms[0]
    log("=== %s : %d bones ===" % (nice, len(arm.data.bones)))
    for b in arm.data.bones:
        parent = b.parent.name if b.parent else "-"
        log("   %-22s parent=%-22s len=%.3f" % (b.name, parent, b.length))
