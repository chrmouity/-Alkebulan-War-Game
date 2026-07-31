# -*- coding: utf-8 -*-
"""Blender pass over the power meshes, run headless:
    blender --background --python blender_fx_cleanup.py

Meshy exports are dense triangle soup with arbitrary UVs and inconsistent
normals. That is why the energy material looks plastic: the scrolling noise has
no sane UV to flow along, and the fresnel rim breaks up on flipped faces.

For each power mesh this:
  1. merges doubles and recalculates normals outward  -> clean fresnel rim
  2. shades smooth with autosmooth                    -> no faceting
  3. Smart-UV-projects a fresh UV map                 -> the flow reads along
                                                         the shape instead of
                                                         smearing
  4. adds a second cylindrical UV channel             -> lets energy stream
                                                         head-to-tail
  5. decimates to a triangle budget                   -> keeps the Iris Xe happy
  6. exports FBX ready for Unreal
"""
import math
import os
import sys

import bpy

SRC = r"C:\Users\chris\Downloads"
OUT = r"C:\wamp64\www\3D\_FX_Sources\cleaned"

# file -> (nice name, triangle budget)
JOBS = {
    "Meshy_AI_Cerulean_Leviathans_0730173530_texture.glb": ("Leviathan", 40000),
    "Meshy_AI_Azure_Vortex_0730173755_texture.glb":        ("VortexEau", 22000),
    "Meshy_AI_Ice_Crown_Burst_0730173451_texture.glb":     ("SplashEau", 26000),
    "Meshy_AI_Lion_of_the_Storm_0730175401_texture.glb":   ("PantherOfTheStorm", 45000),
}


def log(m):
    print("[BLENDER-FX] " + m, flush=True)


def wipe():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def process(path, nice, budget):
    wipe()
    bpy.ops.import_scene.gltf(filepath=path)

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        log("%s: no mesh imported" % nice)
        return False

    # join everything into one object so the FX code drives a single component
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = nice
    before = tri_count(obj)

    # --- 1. clean topology and normals ---
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0002)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    # --- 2. smooth shading ---
    bpy.ops.object.shade_smooth()
    try:
        obj.data.use_auto_smooth = True
        obj.data.auto_smooth_angle = math.radians(45.0)
    except AttributeError:
        pass  # Blender 4.1+ dropped autosmooth in favour of a modifier

    # --- 3. fresh UV set the noise can flow along ---
    while obj.data.uv_layers:
        obj.data.uv_layers.remove(obj.data.uv_layers[0])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.uv_layers[0].name = "UV_Surface"

    # --- 4. second channel: cylindrical, so energy can stream head-to-tail ---
    obj.data.uv_layers.new(name="UV_Flow")
    obj.data.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cylinder_project(direction="ALIGN_TO_OBJECT", align="POLAR_ZY")
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.uv_layers.active_index = 0

    # --- 5. decimate to budget ---
    if before > budget:
        ratio = max(0.02, float(budget) / float(before))
        mod = obj.modifiers.new(name="Decimate", type="DECIMATE")
        mod.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=mod.name)
    after = tri_count(obj)

    # --- 6. export ---
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    dest = os.path.join(OUT, nice + ".fbx")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=dest,
        use_selection=True,
        apply_scale_options="FBX_SCALE_ALL",
        mesh_smooth_type="FACE",
        use_tspace=True,
        add_leaf_bones=False,
        bake_space_transform=False,
    )
    log("%-18s %7d -> %6d tris | UVs: %s | -> %s"
        % (nice, before, after, [l.name for l in obj.data.uv_layers], os.path.basename(dest)))
    return True


ok = 0
for fname, (nice, budget) in JOBS.items():
    path = os.path.join(SRC, fname)
    if not os.path.isfile(path):
        log("MISSING %s" % fname)
        continue
    try:
        if process(path, nice, budget):
            ok += 1
    except Exception as e:
        log("FAILED %s: %r" % (nice, e))

log("done: %d/%d meshes cleaned" % (ok, len(JOBS)))
