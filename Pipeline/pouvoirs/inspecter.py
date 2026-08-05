# -*- coding: utf-8 -*-
"""Inventaire LECTURE SEULE d'un .blend de pouvoir."""
import sys, bpy

def dire(m):
    print("AWG_POW " + m); sys.stdout.flush()

dire("=== %s ===" % bpy.data.filepath)
dire("scenes=%d  objets=%d  actions=%d  armatures=%d"
     % (len(bpy.data.scenes), len(bpy.data.objects), len(bpy.data.actions),
        len([o for o in bpy.data.objects if o.type == "ARMATURE"])))
sc = bpy.context.scene
dire("frames %d -> %d  (fps %d)" % (sc.frame_start, sc.frame_end, sc.render.fps))

for o in bpy.data.objects:
    infos = "type=%-9s" % o.type
    if o.type == "MESH" and o.data:
        d = o.dimensions
        infos += " verts=%-7d polys=%-7d dims=(%.2f, %.2f, %.2f)" % (
            len(o.data.vertices), len(o.data.polygons), d.x, d.y, d.z)
    if o.type == "ARMATURE" and o.data:
        infos += " os=%-4d echelle=(%.3f,%.3f,%.3f)" % (
            len(o.data.bones), o.scale.x, o.scale.y, o.scale.z)
    anim = o.animation_data.action.name if (o.animation_data and o.animation_data.action) else "-"
    mods = ",".join(m.type for m in o.modifiers) if o.modifiers else "-"
    dire("OBJ %-34s %s  action=%-22s mods=%s" % (o.name[:34], infos, anim[:22], mods))

for a in bpy.data.actions:
    fr = a.frame_range
    dire("ACTION %-30s frames %.0f->%.0f  fcurves=%d" % (a.name[:30], fr[0], fr[1], len(a.fcurves)))
for m in bpy.data.materials:
    dire("MAT %s" % m.name)
dire("FIN")
