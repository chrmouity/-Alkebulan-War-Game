# -*- coding: utf-8 -*-
"""Rig and ANIMATE the power meshes in Blender, then export them for Unreal.

    blender --background --python blender_fx_rig.py

Until now the powers were rigid props that code slid through the air, which is
exactly why they read as dead. Here each one gets a real skeleton and a looping
deformation baked into an FBX, so the mesh itself lives:

  Leviathan          - a bone chain down its length, undulating like a swimming
                       serpent (travelling sine wave, each bone phase-shifted)
  VortexEau          - a column that twists around its own axis and pulses
  SplashEau          - blooms open from nothing, then settles
  PantherOfTheStorm  - breathes, sways and lunges forward on a beat

Each also gets clean normals, smooth shading, fresh UVs and decimation, since
the same pass has to keep the meshes light for an Iris Xe.
"""
import math
import os

import bpy
from mathutils import Vector

SRC = r"C:\Users\chris\Downloads"
OUT = r"C:\wamp64\www\3D\_FX_Sources\rigged"
FPS = 30

# file -> (name, tri budget, motion style, bone count, cycle length in frames)
JOBS = [
    ("Meshy_AI_Cerulean_Leviathans_0730173530_texture.glb", "Leviathan", 40000, "serpent", 9, 60),
    ("Meshy_AI_Azure_Vortex_0730173755_texture.glb", "VortexEau", 22000, "twist", 6, 40),
    ("Meshy_AI_Ice_Crown_Burst_0730173451_texture.glb", "SplashEau", 26000, "bloom", 5, 30),
    ("Meshy_AI_Lion_of_the_Storm_0730175401_texture.glb", "PantherOfTheStorm", 45000, "beast", 5, 50),
]


def log(m):
    print("[BLENDER-RIG] " + m, flush=True)


def wipe():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.actions,
                 bpy.data.materials, bpy.data.images):
        for item in list(coll):
            if item.users == 0:
                coll.remove(item)


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def prepare_mesh(nice, budget):
    """Join, clean, smooth, unwrap and decimate. Returns the mesh object."""
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = nice
    before = tri_count(obj)

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0002)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth()
    try:
        obj.data.use_auto_smooth = True
        obj.data.auto_smooth_angle = math.radians(45.0)
    except AttributeError:
        pass

    while obj.data.uv_layers:
        obj.data.uv_layers.remove(obj.data.uv_layers[0])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.uv_layers[0].name = "UV_Surface"

    # Decimate BEFORE skinning so weights are computed on the final topology.
    if before > budget:
        mod = obj.modifiers.new(name="Decimate", type="DECIMATE")
        mod.ratio = max(0.02, float(budget) / float(before))
        bpy.ops.object.modifier_apply(modifier=mod.name)

    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    log("%-18s %7d -> %6d tris" % (nice, before, tri_count(obj)))
    return obj


def longest_axis(obj):
    """Which local axis the shape runs along, and its extent."""
    bb = [Vector(c) for c in obj.bound_box]
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    size = mx - mn
    idx = max(range(3), key=lambda i: size[i])
    return idx, mn, mx, size


def build_armature(obj, bone_count):
    """A straight chain of bones running down the shape's longest axis."""
    axis, mn, mx, size = longest_axis(obj)
    centre = (mn + mx) * 0.5

    bpy.ops.object.armature_add(enter_editmode=False, location=(0, 0, 0))
    arm = bpy.context.object
    arm.name = obj.name + "_Rig"
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for b in list(eb):
        eb.remove(b)

    step = size[axis] / bone_count
    prev = None
    for i in range(bone_count):
        head = centre.copy()
        tail = centre.copy()
        head[axis] = mn[axis] + step * i
        tail[axis] = mn[axis] + step * (i + 1)
        bone = eb.new("FX_%02d" % i)
        bone.head = head
        bone.tail = tail
        if prev:
            bone.parent = prev
            bone.use_connect = True
        prev = bone
    bpy.ops.object.mode_set(mode="OBJECT")

    # skin with automatic weights so the whole surface follows the chain
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    return arm, axis


def animate(arm, style, cycle, axis):
    """Bake a looping deformation into the chain."""
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = cycle
    scene.render.fps = FPS

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    bones = list(arm.pose.bones)
    n = len(bones)
    # bend across the two axes that are NOT the length axis
    bend_a = (axis + 1) % 3
    bend_b = (axis + 2) % 3

    for f in range(1, cycle + 1):
        t = (f - 1) / float(cycle)          # 0..1 across the loop
        phase = 2.0 * math.pi * t
        for i, pb in enumerate(bones):
            pb.rotation_mode = "XYZ"
            rot = [0.0, 0.0, 0.0]
            scale = 1.0
            lead = i / max(1.0, float(n - 1))   # 0 at the root, 1 at the tip

            if style == "serpent":
                # travelling wave down the body: each bone lags the one before,
                # which is what makes it read as swimming rather than wobbling
                rot[bend_a] = math.radians(52.0) * math.sin(phase - lead * math.pi * 1.6)
                rot[bend_b] = math.radians(22.0) * math.sin(phase * 0.5 - lead * math.pi)
            elif style == "twist":
                # the column screws around its own length and breathes
                rot[axis] = math.radians(85.0) * lead * math.sin(phase)
                rot[bend_a] = math.radians(16.0) * math.sin(phase * 2.0 - lead * math.pi)
                scale = 1.0 + 0.22 * math.sin(phase * 2.0 + lead * 2.0)
            elif style == "bloom":
                # opens outward fast, then eases back — an impact, not a loop
                grow = math.sin(math.pi * t) ** 0.6
                rot[bend_a] = math.radians(55.0) * lead * grow
                rot[bend_b] = math.radians(18.0) * lead * math.sin(phase * 3.0)
                scale = 0.45 + 0.85 * grow
            else:  # beast
                # breathes, sways, then lunges on the back half of the cycle
                lunge = max(0.0, math.sin(phase)) ** 2
                rot[bend_a] = math.radians(24.0) * math.sin(phase - lead * 1.2)
                rot[bend_b] = math.radians(6.0) * math.sin(phase * 0.7)
                scale = 1.0 + 0.30 * lunge * (0.4 + lead)

            pb.rotation_euler = rot
            pb.scale = (scale, scale, scale)
            pb.keyframe_insert("rotation_euler", frame=f)
            pb.keyframe_insert("scale", frame=f)

    # smooth interpolation so the loop has no visible steps
    if arm.animation_data and arm.animation_data.action:
        act = arm.animation_data.action
        act.name = arm.name + "_Anim"
        for fc in act.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
    bpy.ops.object.mode_set(mode="OBJECT")


def export(arm, obj, nice):
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    dest = os.path.join(OUT, nice + ".fbx")
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(
        filepath=dest,
        use_selection=True,
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,
        mesh_smooth_type="FACE",
        use_tspace=True,
        apply_scale_options="FBX_SCALE_ALL",
        path_mode="COPY",
        embed_textures=True,
    )
    return dest


ok = 0
for fname, nice, budget, style, bones, cycle in JOBS:
    path = os.path.join(SRC, fname)
    if not os.path.isfile(path):
        log("MISSING %s" % fname)
        continue
    try:
        wipe()
        bpy.ops.import_scene.gltf(filepath=path)
        obj = prepare_mesh(nice, budget)
        if not obj:
            log("%s: no mesh" % nice)
            continue
        arm, axis = build_armature(obj, bones)
        animate(arm, style, cycle, axis)
        dest = export(arm, obj, nice)
        log("%-18s rigged: %d bones, %s motion, %d frames -> %s"
            % (nice, bones, style, cycle, os.path.basename(dest)))
        ok += 1
    except Exception as e:
        log("FAILED %s: %r" % (nice, e))

log("done: %d/%d powers rigged and animated" % (ok, len(JOBS)))
