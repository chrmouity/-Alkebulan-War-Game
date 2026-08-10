# -*- coding: utf-8 -*-
"""Rendus face/profil/34 de BurnPanthera pour juger sa pose avant le rig."""
import sys, math, bpy
from mathutils import Vector

def dire(m):
    print("AWG_BPV " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = a[0], a[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

cam_d = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("cam", cam_d)
bpy.context.collection.objects.link(cam)
sun_d = bpy.data.lights.new("s", "SUN"); sun_d.energy = 4.0
sun = bpy.data.objects.new("sun", sun_d)
bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
sc = bpy.context.scene; sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "TEXTURE"
sc.render.resolution_x = 520; sc.render.resolution_y = 700
centre = Vector((0, 0, 0))
for nom, pos in (("face", Vector((0.0, -3.6, 0.1))),
                 ("profil", Vector((3.6, 0.0, 0.1))),
                 ("34", Vector((2.6, -2.6, 0.4)))):
    cam.location = pos
    d = centre - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = "%s/bp_%s.png" % (OUT, nom)
    bpy.ops.render.render(write_still=True)
    dire("rendu " + nom)
dire("FIN")
