# -*- coding: utf-8 -*-
"""Extrait les textures embarquees du GLB de BurnPanthera en PNG."""
import sys, os, bpy

def dire(m):
    print("AWG_EXT " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = a[0], a[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
os.makedirs(OUT, exist_ok=True)
for img in bpy.data.images:
    if img.size[0] == 0:
        continue
    nom = img.name.replace(" ", "_")
    if not nom.lower().endswith(".png"):
        nom += ".png"
    chemin = os.path.join(OUT, "T_BurnPanthera_" + nom)
    img.file_format = "PNG"
    img.filepath_raw = chemin
    img.save()
    dire("sauve %s (%dx%d)" % (os.path.basename(chemin), img.size[0], img.size[1]))
dire("FIN")
