# -*- coding: utf-8 -*-
"""Flat FX card meshes, Storm-style building blocks. No rig, clean UVs.
  SM_Croissant   crescent wind blade (flies spinning)
  SM_ArcSheet    quarter-annulus sweep sheet (slash trails)
  SM_Etoile      8-spike impact star card
Export -> C:/wamp64/www/3D/_FX_Sources/rigged (FBX, metres x100)."""
import math
import os
import bpy
import bmesh

OUT = r"C:\wamp64\www\3D\_FX_Sources\rigged"


def wipe():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def export(obj, name):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,
        object_types={"MESH"}, mesh_smooth_type="FACE",
        apply_scale_options="FBX_SCALE_ALL", path_mode="COPY")
    print("[CARDS]", name)


def make(name, builder):
    wipe()
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    builder(bm)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    uv = me.uv_layers.new(name="UV0")
    # planar UVs from XY bounds
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    mnx, mxx, mny, mxy = min(xs), max(xs), min(ys), max(ys)
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((co.x - mnx) / max(1e-5, mxx - mnx),
                              (co.y - mny) / max(1e-5, mxy - mny))
    export(obj, name)


def croissant(bm):
    # crescent: outer arc r=0.5, inner arc r=0.34 offset, tapered tips
    N = 20
    outer, inner = [], []
    for i in range(N + 1):
        a = math.pi * (0.08 + 0.84 * i / N)
        outer.append(bm.verts.new((0.5 * math.cos(a), 0.5 * math.sin(a), 0)))
        t = i / N
        r2 = 0.34 + 0.12 * math.sin(math.pi * t)   # thick belly, sharp tips
        inner.append(bm.verts.new((r2 * math.cos(a), r2 * math.sin(a) - 0.04, 0)))
    for i in range(N):
        bm.faces.new((outer[i], outer[i + 1], inner[i + 1], inner[i]))


def arcsheet(bm):
    # quarter annulus, wide: slash sweep sheet
    N = 16
    outer, inner = [], []
    for i in range(N + 1):
        a = math.radians(-50 + 100 * i / N)
        outer.append(bm.verts.new((0.55 * math.cos(a), 0.55 * math.sin(a), 0)))
        inner.append(bm.verts.new((0.28 * math.cos(a), 0.28 * math.sin(a), 0)))
    for i in range(N):
        bm.faces.new((outer[i], outer[i + 1], inner[i + 1], inner[i]))


def etoile(bm):
    c = bm.verts.new((0, 0, 0))
    pts = []
    for i in range(16):
        a = 2 * math.pi * i / 16
        r = 0.5 if i % 2 == 0 else 0.14      # 8 long spikes
        pts.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0)))
    for i in range(16):
        bm.faces.new((c, pts[i], pts[(i + 1) % 16]))


make("SM_Croissant", croissant)
make("SM_ArcSheet", arcsheet)
make("SM_Etoile", etoile)
print("[CARDS] DONE")
