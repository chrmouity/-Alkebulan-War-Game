# -*- coding: utf-8 -*-
"""Rend des images d'un clip sur le mesh de Meyo, pour VOIR les poses.

Composer des poses en aveugle ne marche pas : cet outil charge le rig AVEC
son mesh, applique un clip exporté, et rend des frames choisies en PNG
(vue trois quarts + vue face). On itère ensuite sur les angles en regardant
les images, comme un animateur devant sa viewport.
"""
import sys, os, math, bpy
from mathutils import Vector

def dire(m):
    print("AWG_PV " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
RIG, CLIP, OUT, FRAMES = a[0], a[1], a[2], [int(x) for x in a[3].split(",")]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=RIG)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.context.scene.objects if o.type == "MESH")

# applique le clip : import de l'armature animee, copie de l'action
avant = set(bpy.context.scene.objects)
bpy.ops.import_scene.fbx(filepath=CLIP)
src = next(o for o in bpy.context.scene.objects
           if o.type == "ARMATURE" and o not in avant)
act = src.animation_data.action if src.animation_data else None
if act is None:
    dire("ECHEC: pas d'action dans le clip"); sys.exit(1)
if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = act
for o in [x for x in bpy.context.scene.objects if x not in (arm, mesh)]:
    bpy.data.objects.remove(o, do_unlink=True)

# camera + lumiere
h = 1.75
cam_d = bpy.data.cameras.new("c")
cam = bpy.data.objects.new("cam", cam_d)
bpy.context.collection.objects.link(cam)
sun_d = bpy.data.lights.new("s", "SUN")
sun_d.energy = 4.0
sun = bpy.data.objects.new("sun", sun_d)
bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), 0, math.radians(30))

sc = bpy.context.scene
sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "SINGLE"   # silhouette griseee : on juge la POSE
sc.render.resolution_x = 640
sc.render.resolution_y = 780
sc.render.image_settings.file_format = "PNG"

VUES = {
    "34": (Vector((2.6, -2.6, h * 0.72)), math.radians(45)),
    "face": (Vector((0.0, -3.6, h * 0.66)), 0.0),
}
for f in FRAMES:
    sc.frame_set(f)
    for nom, (pos, yaw) in VUES.items():
        cam.location = pos
        # vise le centre du buste
        cible = Vector((0, 0, h * 0.55))
        d = cible - cam.location
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = "%s/pose_f%03d_%s.png" % (OUT, f, nom)
        bpy.ops.render.render(write_still=True)
        dire("rendu f%d %s" % (f, nom))
dire("FIN")
