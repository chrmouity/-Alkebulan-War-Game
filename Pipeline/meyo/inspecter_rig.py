# -*- coding: utf-8 -*-
"""Inspection LECTURE SEULE du rig source de Meyo. N'exporte rien.
Objectif : dire si le rig est recuperable ou non."""
import sys, bpy
from mathutils import Vector

def dire(m):
    print("AWG_RIG " + m); sys.stdout.flush()

src = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
dire("fichier: %s" % src)

arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
dire("armatures=%d  meshes=%d" % (len(arms), len(meshes)))

for o in meshes:
    d = o.dimensions
    dire("MESH %-28s echelle=(%.4f, %.4f, %.4f)  dimensions=(%.3f, %.3f, %.3f) m"
         % (o.name[:28], o.scale.x, o.scale.y, o.scale.z, d.x, d.y, d.z))
    dire("   vertices=%d  polygones=%d  UV=%d"
         % (len(o.data.vertices), len(o.data.polygons), len(o.data.uv_layers)))

for a in arms:
    dire("ARMATURE %-24s echelle=(%.4f, %.4f, %.4f)" % (a.name[:24], a.scale.x, a.scale.y, a.scale.z))
    dire("   os=%d" % len(a.data.bones))
    loin = []
    for b in a.data.bones:
        # longueur de l'os et distance a la racine, en espace armature
        tete = b.head_local
        dist = tete.length
        if b.name.lower() in ("hips","pelvis","spine","leftupleg","leftleg","leftfoot",
                              "lefttoebase","rightupleg","rightleg","rightfoot","head") \
           or b.length > 3.0 or dist > 3.0:
            loin.append((b.name, b.length, dist,
                         b.parent.name if b.parent else "-"))
    dire("   --- os cles / os anormaux (longueur ou distance > 3 m) ---")
    for nom, lg, dist, par in loin:
        marque = "  <<< ANORMAL" if (lg > 3.0 or dist > 3.0) else ""
        dire("     %-16s longueur=%8.4f m  dist_racine=%8.4f m  parent=%s%s"
             % (nom, lg, dist, par, marque))
    zmin = min((b.head_local.z for b in a.data.bones), default=0)
    zmax = max((b.tail_local.z for b in a.data.bones), default=0)
    dire("   etendue verticale du squelette: %.4f -> %.4f m (hauteur %.4f m)"
         % (zmin, zmax, zmax - zmin))

dire("FIN")
