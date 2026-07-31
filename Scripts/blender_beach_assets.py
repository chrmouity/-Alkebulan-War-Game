# -*- coding: utf-8 -*-
"""Beach arena ASSETS authored in Blender (assembly stays in Unreal).

Outputs (FBX, metres * 100 -> UE cm) to C:/wamp64/www/3D/_Arenes/Plage_Alkebulan/:
  SM_Terrain_Plage  sculpted sand: flat 25 m fight circle, dunes beyond,
                    shore ramp sinking toward the ocean side (+Y).
  SM_Falaise        rock cliff arc with smooth vertical channels for the falls.
  SM_Palmier_A/B    low-poly palms, bent trunk + drooping fronds.
  SM_Rocher_A/B/C   displaced boulders.
All meshes: cleaned normals, Smart UV, sub-metre polycounts.
"""
import bpy
import bmesh
import math
import os
import random

OUT = r"C:\wamp64\www\3D\_Arenes\Plage_Alkebulan"
os.makedirs(OUT, exist_ok=True)
random.seed(7)


def wipe():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)


def finish(obj, name, smooth=True):
    obj.name = name
    obj.data.name = name
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.001)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    if smooth:
        bpy.ops.object.shade_smooth()


def export(name):
    bpy.ops.object.select_all(action="DESELECT")
    obj = bpy.data.objects[name]
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, name + ".fbx"),
        use_selection=True, global_scale=100.0,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        object_types={"MESH"}, use_mesh_modifiers=True,
        mesh_smooth_type="FACE", path_mode="COPY", embed_textures=True)
    print("[BEACH] exported", name, len(obj.data.polygons), "tris-ish")


def fbm(x, y, f0=0.05, octaves=4, seed=0.0):
    v, amp, f = 0.0, 1.0, f0
    for _ in range(octaves):
        v += amp * math.sin(x * f * 1.7 + seed + math.cos(y * f * 1.3 + seed * 2.1))
        v += amp * math.cos(y * f * 2.1 - seed * 0.7 + math.sin(x * f * 0.9))
        amp *= 0.5
        f *= 2.0
    return v * 0.25


# ---------------- terrain ----------------
wipe()
bpy.ops.mesh.primitive_grid_add(x_subdivisions=140, y_subdivisions=140, size=120)
ter = bpy.context.active_object
for v in ter.data.vertices:
    x, y = v.co.x, v.co.y
    r = math.hypot(x, y)
    # dunes grow past the flat 25 m fight circle
    dune = max(0.0, (r - 25.0) / 35.0)
    h = fbm(x, y, 0.06, 4, 3.3) * 2.6 * min(dune, 1.6)
    # ocean side (+Y): the beach ramps down under the waterline
    if y > 18.0:
        h -= (y - 18.0) * 0.16
    # forest/cliff side (-Y): ground swells up toward the cliff base
    if y < -34.0:
        h += (-y - 34.0) * 0.22
    v.co.z = h
finish(ter, "SM_Terrain_Plage")
export("SM_Terrain_Plage")

# ---------------- cliff ----------------
wipe()
me = bpy.data.meshes.new("cliff")
bm = bmesh.new()
SEG, ROWS = 96, 26
R0, H = 68.0, 34.0
grid = []
for j in range(ROWS + 1):
    t = j / ROWS
    row = []
    for i in range(SEG + 1):
        a = math.radians(120 + 300 * i / SEG)      # arc wrapping the forest side
        # vertical fall channels: smooth notches carved at regular angles
        chan = math.sin(a * 13.0)
        notch = max(0.0, chan - 0.55) * 6.0
        wob = fbm(a * 40.0, t * 30.0, 0.11, 3, 1.7) * 3.0
        r = R0 + wob - notch * (0.35 + 0.65 * t)
        # cliff leans back as it rises
        r += t * t * 6.0
        row.append(bm.verts.new((r * math.cos(a), r * math.sin(a) - 46.0, t * H)))
    grid.append(row)
bm.verts.index_update()
for j in range(ROWS):
    for i in range(SEG):
        bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
bm.to_mesh(me)
bm.free()
obj = bpy.data.objects.new("SM_Falaise", me)
bpy.context.collection.objects.link(obj)
finish(obj, "SM_Falaise")
export("SM_Falaise")

# ---------------- palms ----------------
for variant, lean, fronds in (("A", 0.16, 9), ("B", 0.24, 7)):
    wipe()
    me = bpy.data.meshes.new("palm")
    bm = bmesh.new()
    SEG, RINGS, H = 8, 10, 7.5
    rings = []
    for j in range(RINGS + 1):
        t = j / RINGS
        z = t * H
        off = lean * z * z / H            # trunk bends toward the sun
        rad = 0.22 * (1.0 - 0.45 * t) + (0.05 if j == 0 else 0.0)
        ring = []
        for i in range(SEG):
            a = 2 * math.pi * i / SEG
            ring.append(bm.verts.new((off + rad * math.cos(a), rad * math.sin(a), z)))
        rings.append(ring)
    for j in range(RINGS):
        for i in range(SEG):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % SEG],
                          rings[j + 1][(i + 1) % SEG], rings[j + 1][i]))
    top = (lean * H, 0.0, H)
    for k in range(fronds):
        a = 2 * math.pi * k / fronds + random.uniform(-0.15, 0.15)
        L, W = random.uniform(2.6, 3.4), 0.5
        droop = random.uniform(0.45, 0.75)
        pts = []
        for s in (0.0, 0.45, 1.0):
            d = L * s
            z = top[2] + 0.3 - droop * d * d / L
            cx = top[0] + d * math.cos(a)
            cy = top[1] + d * math.sin(a)
            w = W * (1.0 - 0.85 * s)
            px, py = -math.sin(a) * w, math.cos(a) * w
            pts.append((bm.verts.new((cx + px, cy + py, z)),
                        bm.verts.new((cx - px, cy - py, z))))
        for s in range(2):
            bm.faces.new((pts[s][0], pts[s][1], pts[s + 1][1], pts[s + 1][0]))
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("SM_Palmier_" + variant, me)
    bpy.context.collection.objects.link(obj)
    finish(obj, "SM_Palmier_" + variant)
    export("SM_Palmier_" + variant)

# ---------------- rocks ----------------
for variant, scale in (("A", 1.6), ("B", 1.0), ("C", 0.6)):
    wipe()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=scale)
    obj = bpy.context.active_object
    s = random.uniform(0.0, 9.0)
    for v in obj.data.vertices:
        n = fbm(v.co.x * 3.0, v.co.y * 3.0 + v.co.z * 2.0, 0.5, 3, s)
        v.co *= (1.0 + 0.35 * n)
        v.co.z *= 0.75                     # boulders sit squat, not spherical
    finish(obj, "SM_Rocher_" + variant)
    export("SM_Rocher_" + variant)

print("[BEACH] ALL ASSETS DONE ->", OUT)
