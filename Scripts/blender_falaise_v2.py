# -*- coding: utf-8 -*-
"""SM_FalaiseV2: a BACKDROP, not a prison. 135-degree rock arc on a 150 m
circle centred on the arena (forest side only), 30 m tall, carved fall
channels. From the duel the sky always clears its crest."""
import bpy
import bmesh
import math
import os

OUT = r"C:\wamp64\www\3D\_Arenes\Plage_Alkebulan"


def fbm(x, y, f0=0.05, octaves=4, seed=0.0):
    v, amp, f = 0.0, 1.0, f0
    for _ in range(octaves):
        v += amp * math.sin(x * f * 1.7 + seed + math.cos(y * f * 1.3 + seed * 2.1))
        v += amp * math.cos(y * f * 2.1 - seed * 0.7 + math.sin(x * f * 0.9))
        amp *= 0.5
        f *= 2.0
    return v * 0.25


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

me = bpy.data.meshes.new("falaise2")
bm = bmesh.new()
SEG, ROWS = 84, 22
R0, H = 150.0, 30.0
grid = []
for j in range(ROWS + 1):
    t = j / ROWS
    row = []
    for i in range(SEG + 1):
        a = math.radians(202.5 + 135.0 * i / SEG)   # forest side only
        chan = math.sin(a * 13.0)
        notch = max(0.0, chan - 0.55) * 10.0
        wob = fbm(a * 40.0, t * 30.0, 0.11, 3, 1.7) * 5.0
        r = R0 + wob - notch * (0.35 + 0.65 * t) + t * t * 8.0
        row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), t * H)))
    grid.append(row)
for j in range(ROWS):
    for i in range(SEG):
        bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
bm.to_mesh(me)
bm.free()
obj = bpy.data.objects.new("SM_FalaiseV2", me)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()
bpy.ops.export_scene.fbx(
    filepath=os.path.join(OUT, "SM_FalaiseV2.fbx"),
    use_selection=True, global_scale=100.0,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
    object_types={"MESH"}, use_mesh_modifiers=True,
    mesh_smooth_type="FACE", path_mode="COPY")
print("[FAL2] SM_FalaiseV2 exported:", len(obj.data.polygons), "polys")
