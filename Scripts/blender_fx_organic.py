# -*- coding: utf-8 -*-
"""ORGANIC pass on the two creatures: they must read as alive, not as glowing
props. Richer chains, a weighted jaw bone, and multi-phase baked loops built
from continuous windowed curves (loop-safe: every periodic term completes an
integer number of cycles).

  Leviathan  14 bones + jaw  4 s : swim (travelling S-wave, body roll)
                                   -> rear-up anticipation, jaw opens
                                   -> strike snap forward, jaw slams
                                   -> follow-through and recovery into swim
  Panther     8 bones + jaw  3.3s: gallop (2 strides, spine wave + bounce)
                                   + breathing throughout
                                   -> roar (jaw wide, head shake, chest swell)
                                   -> claw swipe (front lateral snap)

    blender --background --python blender_fx_organic.py
"""
import math
import os

import bpy
from mathutils import Vector

SRC = r"C:\Users\chris\Downloads"
OUT = r"C:\wamp64\www\3D\_FX_Sources\rigged"
FPS = 30

JOBS = [
    ("Meshy_AI_Cerulean_Leviathans_0730173530_texture.glb", "Leviathan", 40000, "dragon", 14, 120),
    ("Meshy_AI_Lion_of_the_Storm_0730175401_texture.glb", "PantherOfTheStorm", 45000, "panther", 8, 100),
]


def log(m):
    print("[BLENDER-ORG] " + m, flush=True)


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

    # UV channel 1 = FLOW: V runs head-to-tail down the longest axis, U wraps
    # the girth. Water/wind panned along V then STREAMS down the whole body in
    # one coherent direction instead of sparkling per UV island.
    bb = [v[:] for v in obj.bound_box]
    mn = [min(c[i] for c in bb) for i in range(3)]
    mx = [max(c[i] for c in bb) for i in range(3)]
    size = [mx[i] - mn[i] for i in range(3)]
    axis = max(range(3), key=lambda i: size[i])
    others = [i for i in range(3) if i != axis]
    flow = obj.data.uv_layers.new(name="UV_Flow")
    uvl = flow.data
    for poly in obj.data.polygons:
        for li in poly.loop_indices:
            co = obj.data.vertices[obj.data.loops[li].vertex_index].co
            v = (co[axis] - mn[axis]) / max(1e-5, size[axis])
            u = math.atan2(co[others[1]] - (mn[others[1]] + size[others[1]] * 0.5),
                           co[others[0]] - (mn[others[0]] + size[others[0]] * 0.5))
            uvl[li].uv = (u / (2.0 * math.pi) + 0.5, v * 3.0)
    if before > budget:
        mod = obj.modifiers.new(name="Decimate", type="DECIMATE")
        mod.ratio = max(0.02, float(budget) / float(before))
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    log("%-18s %7d -> %6d tris" % (nice, before, tri_count(obj)))
    return obj


def longest_axis(obj):
    bb = [Vector(c) for c in obj.bound_box]
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    size = mx - mn
    idx = max(range(3), key=lambda i: size[i])
    return idx, mn, mx, size


def head_is_at_max(obj, axis, mn, size):
    """The head is the fatter end: compare cross-sections of the two tips."""
    lo_r, lo_n, hi_r, hi_n = 0.0, 1, 0.0, 1
    lo_lim = mn[axis] + size[axis] * 0.18
    hi_lim = mn[axis] + size[axis] * 0.82
    other = [i for i in range(3) if i != axis]
    for v in obj.data.vertices:
        r = abs(v.co[other[0]]) + abs(v.co[other[1]])
        if v.co[axis] <= lo_lim:
            lo_r += r
            lo_n += 1
        elif v.co[axis] >= hi_lim:
            hi_r += r
            hi_n += 1
    return (hi_r / hi_n) >= (lo_r / lo_n)


def build_armature(obj, bone_count, jaw=True):
    """Chain along the length + a jaw bone weighted onto the head's lower half."""
    axis, mn, mx, size = longest_axis(obj)
    head_max = head_is_at_max(obj, axis, mn, size)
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
    order = range(bone_count) if head_max else range(bone_count - 1, -1, -1)
    # bone 0 = tail, last bone = head, whichever end the head is on
    for k, i in enumerate(order):
        head_p = centre.copy()
        tail_p = centre.copy()
        if head_max:
            head_p[axis] = mn[axis] + step * i
            tail_p[axis] = mn[axis] + step * (i + 1)
        else:
            head_p[axis] = mn[axis] + step * (i + 1)
            tail_p[axis] = mn[axis] + step * i
        bone = eb.new("FX_%02d" % k)
        bone.head = head_p
        bone.tail = tail_p
        if prev:
            bone.parent = prev
            bone.use_connect = True
        prev = bone

    jaw_bone_name = None
    if jaw:
        jb = eb.new("FX_Jaw")
        tip = mx[axis] if head_max else mn[axis]
        sign = 1.0 if head_max else -1.0
        p = centre.copy()
        p[axis] = tip - sign * step * 0.9
        p.z = centre.z - size.z * 0.15
        q = p.copy()
        q[axis] = tip
        q.z = p.z - size.z * 0.10
        jb.head = p
        jb.tail = q
        jb.parent = prev
        jaw_bone_name = jb.name
    bpy.ops.object.mode_set(mode="OBJECT")

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    # weight the jaw by hand: head-zone vertices BELOW the midline chew
    if jaw_bone_name:
        vg = obj.vertex_groups.get(jaw_bone_name)
        if vg is None:
            vg = obj.vertex_groups.new(name=jaw_bone_name)
        zone = size[axis] * 0.20
        tip = mx[axis] if head_max else mn[axis]
        z_mid = centre.z - size.z * 0.04
        n_jaw = 0
        for v in obj.data.vertices:
            d = abs(tip - v.co[axis])
            if d < zone and v.co.z < z_mid:
                fall = (1.0 - d / zone) * min(1.0, (z_mid - v.co.z) / (size.z * 0.18))
                if fall > 0.05:
                    vg.add([v.index], min(0.9, fall), "REPLACE")
                    n_jaw += 1
        log("jaw weighted on %d verts" % n_jaw)
    return arm, axis


def win(t, a, b, ease=0.35):
    """Smooth 0->1->0 window over [a, b] (loop-safe: zero outside)."""
    if t <= a or t >= b:
        return 0.0
    u = (t - a) / (b - a)
    if u < ease:
        s = u / ease
    elif u > 1.0 - ease:
        s = (1.0 - u) / ease
    else:
        s = 1.0
    return s * s * (3.0 - 2.0 * s)


def animate(arm, style, cycle, axis):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = cycle
    scene.render.fps = FPS

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    chain = [b for b in arm.pose.bones if b.name != "FX_Jaw"]
    jaw = arm.pose.bones.get("FX_Jaw")
    n = len(chain)
    bend_a = (axis + 1) % 3
    bend_b = (axis + 2) % 3

    for f in range(1, cycle + 1):
        t = (f - 1) / float(cycle)
        ph = 2.0 * math.pi * t
        jaw_open = 0.0

        for i, pb in enumerate(chain):
            pb.rotation_mode = "XYZ"
            rot = [0.0, 0.0, 0.0]
            scale = 1.0
            lead = i / max(1.0, float(n - 1))
            headness = lead ** 2.2          # motions that belong to the head end

            if style == "dragon":
                # -- base swim: travelling S-wave + slow body roll (2 + 1 cycles)
                swim = 1.0 - 0.85 * win(t, 0.55, 0.80)   # body straightens to strike
                rot[bend_a] += swim * math.radians(46.0) * math.sin(2 * ph - lead * math.pi * 1.7)
                rot[bend_b] += swim * math.radians(18.0) * math.sin(ph - lead * math.pi)
                rot[axis] += swim * math.radians(10.0) * math.sin(ph + lead * 2.0)
                # -- anticipation: head rears up and back
                rear = win(t, 0.52, 0.68)
                rot[bend_a] += rear * headness * math.radians(-38.0)
                scale += rear * 0.06 * headness
                # -- strike: whole front whips forward-down, fast attack window
                strike = win(t, 0.66, 0.80, ease=0.22)
                rot[bend_a] += strike * headness * math.radians(55.0)
                # -- follow-through ripple running back down the body
                ripple = win(t, 0.76, 0.95)
                rot[bend_a] += ripple * math.radians(14.0) * math.sin(4 * ph - lead * 6.0) * (1.0 - lead)
                jaw_open = 0.5 * rear + (1.0 - win(t, 0.70, 0.76, ease=0.5)) * strike * 0.9
            else:  # panther
                # -- gallop: 2 strides; spine wave, pitch bounce, haunch drive
                gallop = 1.0 - 0.7 * win(t, 0.50, 0.72)   # slows to roar
                stride = 2 * ph
                rot[bend_a] += gallop * math.radians(17.0) * math.sin(stride - lead * math.pi * 1.1)
                rot[bend_b] += gallop * math.radians(7.0) * math.sin(stride * 0.5 - lead * 2.0)
                scale += gallop * 0.05 * math.sin(stride - lead * 2.5)
                # -- breathing, 3 full cycles, chest-weighted (mid bones)
                chest = math.sin(math.pi * lead)
                scale += 0.05 * chest * math.sin(3 * ph)
                # -- roar: chest swells, head throws back then shakes
                roar = win(t, 0.50, 0.72)
                rot[bend_a] += roar * headness * math.radians(-30.0)
                rot[bend_b] += roar * headness * math.radians(9.0) * math.sin(10 * ph)
                scale += roar * 0.12 * chest
                # -- claw swipe: front half snaps sideways, fast in, eased out
                swipe = win(t, 0.78, 0.90, ease=0.25)
                rot[bend_b] += swipe * headness * math.radians(42.0)
                rot[axis] += swipe * headness * math.radians(18.0)
                jaw_open = roar * 0.95 + swipe * 0.25

            pb.rotation_euler = rot
            pb.scale = (scale, scale, scale)
            pb.keyframe_insert("rotation_euler", frame=f)
            pb.keyframe_insert("scale", frame=f)

        if jaw is not None:
            jaw.rotation_mode = "XYZ"
            jrot = [0.0, 0.0, 0.0]
            # small idle chatter keeps the mouth alive between actions
            jrot[bend_a] = math.radians(38.0) * jaw_open + math.radians(3.0) * math.sin(5 * ph)
            jaw.rotation_euler = jrot
            jaw.keyframe_insert("rotation_euler", frame=f)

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
        filepath=dest, use_selection=True, add_leaf_bones=False,
        bake_anim=True, bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,
        mesh_smooth_type="FACE", use_tspace=True,
        apply_scale_options="FBX_SCALE_ALL",
        path_mode="COPY", embed_textures=True)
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
        arm, axis = build_armature(obj, bones, jaw=True)
        animate(arm, style, cycle, axis)
        dest = export(arm, obj, nice)
        log("%-18s ORGANIQUE: %d os + machoire, %d frames -> %s"
            % (nice, bones, cycle, os.path.basename(dest)))
        ok += 1
    except Exception as e:
        log("FAILED %s: %r" % (nice, e))

log("done: %d/%d creatures vivantes" % (ok, len(JOBS)))
