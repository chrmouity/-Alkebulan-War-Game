# -*- coding: utf-8 -*-
"""Sort les images empaquetees dans le GLB vers des PNG sur disque."""
import sys, os, bpy
def dire(m):
    print("AWG_TEX " + m); sys.stdout.flush()
a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
os.makedirs(OUT, exist_ok=True)
n = 0
for img in bpy.data.images:
    if img.size[0] == 0:
        continue
    nom = "".join(c if c.isalnum() or c in "._-" else "_" for c in img.name)
    if not nom.lower().endswith(".png"):
        nom += ".png"
    chemin = os.path.join(OUT, nom)
    img.file_format = "PNG"
    img.save_render(chemin) if img.type == "RENDER_RESULT" else img.save(filepath=chemin)
    dire("%s -> %dx%d, %d octets" % (nom, img.size[0], img.size[1], os.path.getsize(chemin)))
    n += 1
# quel materiau utilise quelle image ?
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    for nd in m.node_tree.nodes:
        if nd.type == "TEX_IMAGE" and nd.image:
            liens = [l.to_socket.name for o in nd.outputs for l in o.links]
            dire("MAT %s : %s -> %s" % (m.name, nd.image.name, ", ".join(liens) or "-"))
dire("total %d images" % n)
