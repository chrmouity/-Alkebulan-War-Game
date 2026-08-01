# -*- coding: utf-8 -*-
"""Hand-built creatures — no Meshy base. Full control of silhouette, topology,
UVs and weights, so the living-water / living-storm materials finally read.

  LeviathanRoyal : elegant sea-serpent built on a tapered tube. U wraps the
                   girth, V runs tail->head (perfect flow UVs). Dorsal crest
                   fin, pectoral fins, sculpted head, hinged lower jaw.
                   16 spine bones + jaw, weights computed along the spine.
                   Loop: swim -> rear -> jaw-snap strike -> recover (4 s).

  PantherTempete : stylised feline mass (torso/chest/hips/neck/head/muzzle/
                   ears/4 legs/tail merged + voxel remesh). Real legs.
                   Rig: spine chain, neck/head/jaw, 4 legs, tail.
                   Loop: gallop (alternating diagonal pairs) + breathing ->
                   roar (jaw wide, head thrown) -> claw swipe (3.33 s).

    blender --background --python blender_creatures_maison.py
"""
import math
import os

import bpy
import bmesh
from mathutils import Vector

OUT = r"C:\wamp64\www\3D\_FX_Sources\rigged"
FPS = 30


def log(m):
    print("[MAISON] " + m, flush=True)


def wipe():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.actions,
                 bpy.data.materials, bpy.data.images):
        for item in list(coll):
            if item.users == 0:
                coll.remove(item)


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
        apply_scale_options="FBX_SCALE_ALL", path_mode="COPY")
    log("exported " + dest)


def win(t, a, b, ease=0.3):
    if t <= a or t >= b:
        return 0.0
    u = (t - a) / (b - a)
    s = u / ease if u < ease else ((1.0 - u) / ease if u > 1.0 - ease else 1.0)
    s = max(0.0, min(1.0, s))
    return s * s * (3.0 - 2.0 * s)


# =====================================================================
#  LEVIATHAN ROYAL
# =====================================================================
def build_leviathan():
    wipe()
    me = bpy.data.meshes.new("levi")
    bm = bmesh.new()
    SEG, RING = 42, 14
    L = 6.0

    def radius(t):
        # tail whip -> full belly -> neck -> head bulge
        r = 0.05 + 0.40 * math.sin(math.pi * min(1.0, t * 1.12) ** 0.8)
        if t > 0.86:
            r = 0.16 + 0.24 * math.sin(math.pi * (t - 0.86) / 0.14)  # skull
        return max(0.045, r)

    rings = []
    for i in range(SEG + 1):
        t = i / SEG
        x = L * t
        r = radius(t)
        ring = []
        for j in range(RING):
            a = 2 * math.pi * j / RING
            # slightly flattened belly, taller back
            ry = r * 0.92
            rz = r * (1.12 if math.sin(a) > 0 else 0.85)
            ring.append(bm.verts.new((x, ry * math.cos(a), 0.9 + rz * math.sin(a))))
        rings.append(ring)
    for i in range(SEG):
        for j in range(RING):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % RING],
                          rings[i + 1][(j + 1) % RING], rings[i + 1][j]))
    # caps
    for idx, flip in ((0, True), (SEG, False)):
        c = bm.verts.new((L * (idx / SEG) + (0.14 if idx == SEG else -0.05), 0.0, 0.9))
        for j in range(RING):
            v1, v2 = rings[idx][j], rings[idx][(j + 1) % RING]
            bm.faces.new((c, v2, v1) if flip else (c, v1, v2))

    # dorsal crest fin: sawtooth blades along the spine top
    for i in range(6, SEG - 6, 3):
        t = i / SEG
        x = L * t
        r = radius(t)
        top = 0.9 + r * 1.12
        h = 0.10 + 0.16 * math.sin(math.pi * t)
        a1 = bm.verts.new((x - 0.10, 0.0, top - 0.02))
        a2 = bm.verts.new((x + 0.10, 0.0, top - 0.02))
        pk = bm.verts.new((x + 0.02, 0.0, top + h))
        bm.faces.new((a1, a2, pk))
    # pectoral fins near the head
    for side in (-1.0, 1.0):
        t = 0.80
        x = L * t
        r = radius(t)
        b1 = bm.verts.new((x - 0.05, side * r * 0.9, 0.86))
        b2 = bm.verts.new((x + 0.16, side * r * 0.9, 0.90))
        tip = bm.verts.new((x - 0.28, side * (r + 0.42), 0.70))
        bm.faces.new((b1, b2, tip) if side > 0 else (b1, tip, b2))
    # lower jaw: hinged plate under the skull
    jx = L * 0.93
    jr = radius(0.93)
    j1 = bm.verts.new((jx - 0.12, -jr * 0.5, 0.9 - jr * 0.75))
    j2 = bm.verts.new((jx - 0.12, jr * 0.5, 0.9 - jr * 0.75))
    j3 = bm.verts.new((jx + 0.42, jr * 0.28, 0.9 - jr * 0.95))
    j4 = bm.verts.new((jx + 0.42, -jr * 0.28, 0.9 - jr * 0.95))
    bm.faces.new((j1, j2, j3, j4))

    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("LeviathanRoyal", me)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()

    # UVs: U wraps, V runs the length — flow-perfect, by construction
    uv0 = me.uv_layers.new(name="UV_Surface")
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            ang = math.atan2(co.z - 0.9, co.y)
            uv0.data[li].uv = (ang / (2 * math.pi) + 0.5, (co.x / L) * 3.0)
    uv1 = me.uv_layers.new(name="UV_Flow")
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            ang = math.atan2(co.z - 0.9, co.y)
            uv1.data[li].uv = (ang / (2 * math.pi) + 0.5, (co.x / L) * 3.0)

    # rig: chain tail->head + jaw, weights smooth along X
    N = 16
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    arm = bpy.context.object
    arm.name = "LeviathanRoyal_Rig"
    eb = arm.data.edit_bones
    for b in list(eb):
        eb.remove(b)
    prev = None
    for i in range(N):
        b = eb.new("FX_%02d" % i)
        b.head = (L * i / N, 0, 0.9)
        b.tail = (L * (i + 1) / N, 0, 0.9)
        if prev:
            b.parent = prev
            b.use_connect = True
        prev = b
    jb = eb.new("FX_Jaw")
    jb.head = (L * 0.90, 0, 0.78)
    jb.tail = (L * 0.90 + 0.45, 0, 0.70)
    jb.parent = prev
    bpy.ops.object.mode_set(mode="OBJECT")

    obj.parent = arm
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    groups = {}
    for i in range(N):
        groups[i] = obj.vertex_groups.new(name="FX_%02d" % i)
    gj = obj.vertex_groups.new(name="FX_Jaw")
    for v in me.vertices:
        t = max(0.0, min(0.999, v.co.x / L))
        f = t * N - 0.5
        i0 = int(max(0, min(N - 1, math.floor(f))))
        i1 = min(N - 1, i0 + 1)
        w1 = max(0.0, min(1.0, f - i0))
        # jaw zone: below the skull centreline near the head
        if v.co.x > L * 0.86 and v.co.z < 0.86:
            gj.add([v.index], 0.85, "REPLACE")
            groups[i0].add([v.index], 0.15 * (1 - w1), "REPLACE")
            groups[i1].add([v.index], 0.15 * w1, "REPLACE")
        else:
            groups[i0].add([v.index], 1.0 - w1, "REPLACE")
            groups[i1].add([v.index], w1, "REPLACE")

    animate_leviathan(arm, 120)
    export(arm, obj, "LeviathanRoyal")
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    log("LeviathanRoyal: %d tris, 17 os" % tris)


def animate_leviathan(arm, cycle):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = cycle
    scene.render.fps = FPS
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    chain = [arm.pose.bones["FX_%02d" % i] for i in range(16)]
    jaw = arm.pose.bones["FX_Jaw"]
    n = len(chain)
    for f in range(1, cycle + 1):
        t = (f - 1) / float(cycle)
        ph = 2 * math.pi * t
        swim = 1.0 - 0.85 * win(t, 0.55, 0.80)
        rear = win(t, 0.52, 0.68)
        strike = win(t, 0.66, 0.80, ease=0.22)
        ripple = win(t, 0.76, 0.95)
        for i, pb in enumerate(chain):
            lead = i / (n - 1.0)
            headness = lead ** 2.2
            pb.rotation_mode = "XYZ"
            rz = swim * math.radians(42.0) * math.sin(2 * ph - lead * math.pi * 1.7)
            ry = swim * math.radians(14.0) * math.sin(ph - lead * math.pi) \
                + rear * headness * math.radians(-40.0) \
                + strike * headness * math.radians(58.0) \
                + ripple * math.radians(12.0) * math.sin(4 * ph - lead * 6.0) * (1 - lead)
            rx = swim * math.radians(9.0) * math.sin(ph + lead * 2.0)
            s = 1.0 + rear * 0.05 * headness
            pb.rotation_euler = (rx, ry, rz)
            pb.scale = (s, s, s)
            pb.keyframe_insert("rotation_euler", frame=f)
            pb.keyframe_insert("scale", frame=f)
        jaw.rotation_mode = "XYZ"
        jopen = 0.5 * rear + (1.0 - win(t, 0.70, 0.76, ease=0.5)) * strike * 0.95
        jaw.rotation_euler = (0.0, math.radians(34.0) * jopen
                              + math.radians(3.0) * math.sin(5 * ph), 0.0)
        jaw.keyframe_insert("rotation_euler", frame=f)
    act = arm.animation_data.action
    act.name = "LeviathanRoyal_Anim"
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
    bpy.ops.object.mode_set(mode="OBJECT")


# =====================================================================
#  PANTHER TEMPETE
# =====================================================================
def add_part(kind, loc, scale, rot=(0, 0, 0)):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, location=loc)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, location=loc)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=10, location=loc)
    o = bpy.context.active_object
    o.scale = scale
    o.rotation_euler = rot
    return o


def build_panther():
    wipe()
    parts = []
    # body mass
    parts.append(add_part("sphere", (0.0, 0, 0.78), (0.72, 0.30, 0.36)))
    parts.append(add_part("sphere", (0.52, 0, 0.82), (0.44, 0.34, 0.40)))   # chest
    parts.append(add_part("sphere", (-0.52, 0, 0.76), (0.40, 0.28, 0.34)))  # hips
    parts.append(add_part("cyl", (0.86, 0, 0.96), (0.13, 0.13, 0.22), (0, math.radians(38), 0)))
    parts.append(add_part("sphere", (1.02, 0, 1.10), (0.24, 0.20, 0.20)))   # skull
    parts.append(add_part("sphere", (1.20, 0, 1.04), (0.14, 0.11, 0.09)))   # muzzle
    for sy in (-0.10, 0.10):
        parts.append(add_part("cone", (1.00, sy, 1.30), (0.05, 0.05, 0.09)))  # ears
    # legs: cylinders + paws
    for lx, name in ((0.48, "F"), (-0.52, "B")):
        for sy in (-0.20, 0.20):
            parts.append(add_part("cyl", (lx, sy, 0.42), (0.085, 0.085, 0.38)))
            parts.append(add_part("sphere", (lx + 0.04, sy, 0.09), (0.11, 0.10, 0.08)))
    # tail: 3 segments curling up
    tail_pts = [(-0.95, 0, 0.86), (-1.22, 0, 1.00), (-1.42, 0, 1.18)]
    for i, p in enumerate(tail_pts):
        parts.append(add_part("cyl", p, (0.05, 0.05, 0.16),
                              (0, math.radians(-35 - i * 18), 0)))
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = "PantherTempete"

    # unify into one organic mass
    rm = obj.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = 0.055
    bpy.ops.object.modifier_apply(modifier=rm.name)
    bpy.ops.object.shade_smooth()
    dec = obj.modifiers.new("Dec", "DECIMATE")
    dec.ratio = 0.5
    bpy.ops.object.modifier_apply(modifier=dec.name)

    me = obj.data
    # flow UVs: V nose->tail, U wraps around the body girth
    mnx = min(v.co.x for v in me.vertices)
    mxx = max(v.co.x for v in me.vertices)
    for name in ("UV_Surface", "UV_Flow"):
        uv = me.uv_layers.new(name=name)
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                ang = math.atan2(co.z - 0.75, co.y)
                uv.data[li].uv = (ang / (2 * math.pi) + 0.5,
                                  (mxx - co.x) / max(1e-5, (mxx - mnx)) * 2.5)

    # rig
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    arm = bpy.context.object
    arm.name = "PantherTempete_Rig"
    eb = arm.data.edit_bones
    for b in list(eb):
        eb.remove(b)

    def mk(name, h, t, parent=None):
        b = eb.new(name)
        b.head = h
        b.tail = t
        if parent:
            b.parent = eb[parent]
        return b

    mk("spine_0", (-0.75, 0, 0.78), (-0.25, 0, 0.80))
    mk("spine_1", (-0.25, 0, 0.80), (0.30, 0, 0.82), "spine_0")
    mk("spine_2", (0.30, 0, 0.82), (0.78, 0, 0.90), "spine_1")
    mk("neck", (0.78, 0, 0.90), (1.00, 0, 1.08), "spine_2")
    mk("head", (1.00, 0, 1.08), (1.32, 0, 1.06), "neck")
    mk("FX_Jaw", (1.06, 0, 1.00), (1.30, 0, 0.94), "head")
    for lx, tag in ((0.48, "F"), (-0.52, "B")):
        par = "spine_2" if tag == "F" else "spine_0"
        for sy, side in ((-0.20, "R"), (0.20, "L")):
            mk("leg_%s%s_up" % (tag, side), (lx, sy, 0.78), (lx, sy, 0.40), par)
            mk("leg_%s%s_lo" % (tag, side), (lx, sy, 0.40), (lx + 0.04, sy, 0.04),
               "leg_%s%s_up" % (tag, side))
    mk("tail_0", (-0.80, 0, 0.84), (-1.10, 0, 0.96), "spine_0")
    mk("tail_1", (-1.10, 0, 0.96), (-1.32, 0, 1.10), "tail_0")
    mk("tail_2", (-1.32, 0, 1.10), (-1.48, 0, 1.24), "tail_1")
    bpy.ops.object.mode_set(mode="OBJECT")

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    animate_panther(arm, 100)
    export(arm, obj, "PantherTempete")
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    log("PantherTempete: %d tris, %d os" % (tris, len(arm.pose.bones)))


def animate_panther(arm, cycle):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = cycle
    scene.render.fps = FPS
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm.pose.bones
    for b in pb:
        b.rotation_mode = "XYZ"
    for f in range(1, cycle + 1):
        t = (f - 1) / float(cycle)
        ph = 2 * math.pi * t
        gallop = 1.0 - 0.75 * win(t, 0.50, 0.74)
        roar = win(t, 0.50, 0.72)
        swipe = win(t, 0.78, 0.90, ease=0.25)
        stride = 2 * ph * 2.0     # 2 strides per loop

        # spine: bound and gather, chest breathing (3 cycles)
        for i, name in enumerate(("spine_0", "spine_1", "spine_2")):
            b = pb[name]
            bend = gallop * math.radians(10.0) * math.sin(stride - i * 0.8)
            b.rotation_euler = (0.0, bend + roar * math.radians(-8.0 * i), 0.0)
            s = 1.0 + 0.05 * math.sin(3 * ph) * (1 if name == "spine_2" else 0.4) \
                + roar * (0.10 if name == "spine_2" else 0.03)
            b.scale = (s, s, s)
            b.keyframe_insert("rotation_euler", frame=f)
            b.keyframe_insert("scale", frame=f)
        # neck + head: gallop nod, roar throw-back and shake
        pb["neck"].rotation_euler = (0.0, gallop * math.radians(6.0) * math.sin(stride)
                                     + roar * math.radians(-24.0), 0.0)
        pb["neck"].keyframe_insert("rotation_euler", frame=f)
        pb["head"].rotation_euler = (roar * math.radians(7.0) * math.sin(10 * ph),
                                     gallop * math.radians(4.0) * math.sin(stride + 0.5)
                                     + roar * math.radians(-14.0), 0.0)
        pb["head"].keyframe_insert("rotation_euler", frame=f)
        pb["FX_Jaw"].rotation_euler = (0.0, math.radians(30.0) * (roar * 0.95 + swipe * 0.25)
                                       + math.radians(2.5) * math.sin(6 * ph), 0.0)
        pb["FX_Jaw"].keyframe_insert("rotation_euler", frame=f)
        # legs: diagonal pairs (FL+BR vs FR+BL)
        for tag, side, phase in (("F", "L", 0.0), ("B", "R", 0.0),
                                 ("F", "R", math.pi), ("B", "L", math.pi)):
            up = pb["leg_%s%s_up" % (tag, side)]
            lo = pb["leg_%s%s_lo" % (tag, side)]
            sw = gallop * math.sin(stride + phase)
            up.rotation_euler = (0.0, math.radians(34.0) * sw, 0.0)
            lo.rotation_euler = (0.0, math.radians(22.0) * max(0.0, -sw), 0.0)
            if tag == "F" and side == "L":
                up.rotation_euler = (swipe * math.radians(30.0),
                                     up.rotation_euler[1] + swipe * math.radians(-70.0), 0.0)
            up.keyframe_insert("rotation_euler", frame=f)
            lo.keyframe_insert("rotation_euler", frame=f)
        # tail: alive lash
        for i, name in enumerate(("tail_0", "tail_1", "tail_2")):
            b = pb[name]
            b.rotation_euler = (math.radians(16.0) * math.sin(2 * ph - i * 1.1),
                                math.radians(8.0) * math.sin(3 * ph - i * 0.8), 0.0)
            b.keyframe_insert("rotation_euler", frame=f)
    act = arm.animation_data.action
    act.name = "PantherTempete_Anim"
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
    bpy.ops.object.mode_set(mode="OBJECT")


build_leviathan()
build_panther()
log("DONE: 2 creatures maison")
