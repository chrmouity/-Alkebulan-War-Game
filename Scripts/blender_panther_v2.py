# -*- coding: utf-8 -*-
"""PantherTempete V2 — real feline anatomy, verified by RENDER before export.

Big-cat proportions (metres): low-slung 2.1 m body, withers a touch above the
hips, deep chest, tucked belly, angled 3-segment legs (shoulder/elbow/wrist,
hip/knee/hock), broad short muzzle, small round ears, long lashing tail.
Renders 3 turntable views to PNG for visual sign-off, then rigs, animates the
hunt loop and exports FBX.

    blender --background --python blender_panther_v2.py [-- render_only]
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

OUT = r"C:\wamp64\www\3D\_FX_Sources\rigged"
PREVIEW = r"C:\Users\chris\AppData\Local\Temp\claude\C--Users-chris-Downloads-cecado-drive\2e88ba6b-92bf-4dc7-aa3b-e009c81d4691\scratchpad"
FPS = 30
RENDER_ONLY = "render_only" in sys.argv


def log(m):
    print("[PANTHER2] " + m, flush=True)


def wipe():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def part(kind, loc, scale, rot=(0, 0, 0)):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, location=loc)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, location=loc)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=12, location=loc)
    o = bpy.context.active_object
    o.scale = scale
    o.rotation_euler = Euler((math.radians(rot[0]), math.radians(rot[1]),
                              math.radians(rot[2])))
    return o


def capsule(p1, p2, r1, r2):
    """Tapered limb segment between two points: cylinder + end spheres."""
    p1, p2 = Vector(p1), Vector(p2)
    mid = (p1 + p2) / 2
    d = p2 - p1
    length = d.length
    o = part("cyl", mid, ((r1 + r2) / 2, (r1 + r2) / 2, length / 2))
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    a = part("sphere", p1, (r1, r1, r1))
    b = part("sphere", p2, (r2, r2, r2))
    return [o, a, b]


def build_body():
    parts = []
    # --- torso: withers high, hips a touch lower, belly tucked ---
    parts.append(part("sphere", (0.35, 0, 0.98), (0.46, 0.28, 0.33)))     # ribcage
    parts.append(part("sphere", (0.62, 0, 1.01), (0.32, 0.26, 0.31)))     # shoulders/withers
    parts.append(part("sphere", (0.14, 0, 0.97), (0.40, 0.26, 0.30)))     # blend rib->mid
    parts.append(part("sphere", (-0.05, 0, 0.96), (0.42, 0.24, 0.28)))    # mid, tucked belly
    parts.append(part("sphere", (-0.28, 0, 0.955), (0.34, 0.235, 0.275))) # blend mid->hip
    parts.append(part("sphere", (-0.45, 0, 0.95), (0.31, 0.24, 0.29)))    # hips
    # shoulder blades
    for sy in (-0.16, 0.16):
        parts.append(part("sphere", (0.58, sy, 1.14), (0.14, 0.08, 0.12)))
    # --- neck angled up-forward, thick at base ---
    parts += capsule((0.78, 0, 1.06), (1.02, 0, 1.24), 0.16, 0.12)
    # --- head: round skull + broad short muzzle + jaw + ears ---
    parts.append(part("sphere", (1.10, 0, 1.30), (0.155, 0.135, 0.135)))  # skull
    parts.append(part("sphere", (1.24, 0, 1.24), (0.105, 0.085, 0.075))) # muzzle
    parts.append(part("sphere", (1.22, 0, 1.17), (0.085, 0.065, 0.045))) # lower jaw
    for sy in (-0.085, 0.085):
        parts.append(part("sphere", (1.04, sy, 1.42), (0.045, 0.03, 0.055)))  # ears
        parts.append(part("sphere", (1.20, sy * 0.62, 1.33), (0.02, 0.02, 0.02)))  # brow
    # --- front legs: shoulder -> elbow (back) -> wrist (fwd) -> paw ---
    for sy in (-0.17, 0.17):
        parts += capsule((0.60, sy, 1.00), (0.52, sy, 0.60), 0.145, 0.105)  # upper
        parts += capsule((0.52, sy, 0.60), (0.58, sy, 0.26), 0.10, 0.075)   # forearm
        parts += capsule((0.58, sy, 0.26), (0.62, sy, 0.10), 0.075, 0.065)  # pastern
        parts.append(part("sphere", (0.66, sy, 0.07), (0.115, 0.10, 0.065)))  # paw
    # --- back legs: hip -> knee (fwd) -> hock (back) -> paw ---
    for sy in (-0.16, 0.16):
        parts += capsule((-0.48, sy, 0.90), (-0.30, sy, 0.56), 0.165, 0.11)  # thigh
        parts += capsule((-0.30, sy, 0.56), (-0.50, sy, 0.28), 0.10, 0.075)  # shank
        parts += capsule((-0.50, sy, 0.28), (-0.44, sy, 0.09), 0.07, 0.06)   # metatarsus
        parts.append(part("sphere", (-0.38, sy, 0.07), (0.115, 0.10, 0.065)))
    # --- tail: long, low then curling ---
    tail = [(-0.72, 0, 1.00), (-1.00, 0, 0.92), (-1.26, 0, 0.94),
            (-1.46, 0, 1.06), (-1.58, 0, 1.22)]
    for i in range(len(tail) - 1):
        r = 0.05 - i * 0.007
        parts += capsule(tail[i], tail[i + 1], r + 0.007, r)
    return parts


def unify(parts):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = "PantherTempete"
    rm = obj.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = 0.032
    bpy.ops.object.modifier_apply(modifier=rm.name)
    # heavy relaxation kills the sphere ribbing without losing the limbs
    sm = obj.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 1.1
    sm.iterations = 22
    bpy.ops.object.modifier_apply(modifier=sm.name)
    dec = obj.modifiers.new("Dec", "DECIMATE")
    dec.ratio = 0.40
    bpy.ops.object.modifier_apply(modifier=dec.name)
    sm2 = obj.modifiers.new("Smooth2", "SMOOTH")
    sm2.factor = 0.8
    sm2.iterations = 6
    bpy.ops.object.modifier_apply(modifier=sm2.name)
    bpy.ops.object.shade_smooth()
    return obj


def render_views(tag):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    views = [("side", (0.0, -4.2, 1.1), (90, 0, 0)),
             ("front34", (3.4, -2.8, 1.5), (80, 0, 50)),
             ("front", (4.3, 0.0, 1.2), (88, 0, 90))]
    for name, loc, rot in views:
        bpy.ops.object.camera_add(location=loc)
        cam = bpy.context.active_object
        cam.rotation_euler = Euler((math.radians(rot[0]), math.radians(rot[1]),
                                    math.radians(rot[2])))
        scene.camera = cam
        scene.render.filepath = os.path.join(PREVIEW, "panther_%s_%s.png" % (tag, name))
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam)
    log("renders -> panther_%s_*.png" % tag)


wipe()
obj = unify(build_body())
tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
log("mesh: %d tris" % tris)
render_views("v2")

if RENDER_ONLY:
    log("render only, stop")
    raise SystemExit(0)

# ---------------- UVs: flow head->tail ----------------
me = obj.data
mnx = min(v.co.x for v in me.vertices)
mxx = max(v.co.x for v in me.vertices)
for name in ("UV_Surface", "UV_Flow"):
    uv = me.uv_layers.new(name=name)
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            ang = math.atan2(co.z - 0.9, co.y)
            uv.data[li].uv = (ang / (2 * math.pi) + 0.5,
                              (mxx - co.x) / max(1e-5, (mxx - mnx)) * 2.5)

# ---------------- rig on the V2 anatomy ----------------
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


mk("spine_0", (-0.72, 0, 0.95), (-0.25, 0, 0.97))
mk("spine_1", (-0.25, 0, 0.97), (0.30, 0, 0.99), "spine_0")
mk("spine_2", (0.30, 0, 0.99), (0.78, 0, 1.04), "spine_1")
mk("neck", (0.78, 0, 1.04), (1.04, 0, 1.27), "spine_2")
mk("head", (1.04, 0, 1.27), (1.34, 0, 1.24), "neck")
mk("FX_Jaw", (1.12, 0, 1.17), (1.30, 0, 1.11), "head")
for lx, tag, par in ((0.58, "F", "spine_2"), (-0.44, "B", "spine_0")):
    for sy, side in ((-0.17, "R"), (0.17, "L")):
        mk("leg_%s%s_up" % (tag, side), (lx, sy, 1.00), (lx - 0.07, sy, 0.58), par)
        mk("leg_%s%s_lo" % (tag, side), (lx - 0.07, sy, 0.58), (lx + 0.06, sy, 0.07),
           "leg_%s%s_up" % (tag, side))
mk("tail_0", (-0.72, 0, 0.98), (-1.02, 0, 0.92), "spine_0")
mk("tail_1", (-1.02, 0, 0.92), (-1.30, 0, 0.96), "tail_0")
mk("tail_2", (-1.30, 0, 0.96), (-1.58, 0, 1.20), "tail_1")
bpy.ops.object.mode_set(mode="OBJECT")

bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")


# ---------------- hunt loop ----------------
def animate(arm, cycle):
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
        stride = 4 * math.pi * t          # 2 full strides

        for i, name in enumerate(("spine_0", "spine_1", "spine_2")):
            b = pb[name]
            bend = gallop * math.radians(11.0) * math.sin(stride - i * 0.8)
            b.rotation_euler = (0.0, bend + roar * math.radians(-8.0 * i), 0.0)
            s = 1.0 + 0.05 * math.sin(3 * ph) * (1 if name == "spine_2" else 0.4) \
                + roar * (0.10 if name == "spine_2" else 0.03)
            b.scale = (s, s, s)
            b.keyframe_insert("rotation_euler", frame=f)
            b.keyframe_insert("scale", frame=f)
        pb["neck"].rotation_euler = (0.0, gallop * math.radians(6.0) * math.sin(stride)
                                     + roar * math.radians(-26.0), 0.0)
        pb["neck"].keyframe_insert("rotation_euler", frame=f)
        pb["head"].rotation_euler = (roar * math.radians(7.0) * math.sin(10 * ph),
                                     gallop * math.radians(4.0) * math.sin(stride + 0.5)
                                     + roar * math.radians(-15.0), 0.0)
        pb["head"].keyframe_insert("rotation_euler", frame=f)
        pb["FX_Jaw"].rotation_euler = (0.0, math.radians(32.0) * (roar * 0.95 + swipe * 0.25)
                                       + math.radians(2.5) * math.sin(6 * ph), 0.0)
        pb["FX_Jaw"].keyframe_insert("rotation_euler", frame=f)
        for tag, side, phase in (("F", "L", 0.0), ("B", "R", 0.0),
                                 ("F", "R", math.pi), ("B", "L", math.pi)):
            up = pb["leg_%s%s_up" % (tag, side)]
            lo = pb["leg_%s%s_lo" % (tag, side)]
            sw = gallop * math.sin(stride + phase)
            up.rotation_euler = (0.0, math.radians(36.0) * sw, 0.0)
            lo.rotation_euler = (0.0, math.radians(24.0) * max(0.0, -sw), 0.0)
            if tag == "F" and side == "L":
                up.rotation_euler = (swipe * math.radians(30.0),
                                     up.rotation_euler[1] + swipe * math.radians(-72.0), 0.0)
            up.keyframe_insert("rotation_euler", frame=f)
            lo.keyframe_insert("rotation_euler", frame=f)
        for i, name in enumerate(("tail_0", "tail_1", "tail_2")):
            b = pb[name]
            b.rotation_euler = (math.radians(17.0) * math.sin(2 * ph - i * 1.1),
                                math.radians(9.0) * math.sin(3 * ph - i * 0.8), 0.0)
            b.keyframe_insert("rotation_euler", frame=f)
    act = arm.animation_data.action
    act.name = "PantherTempeteV2_Anim"
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
    bpy.ops.object.mode_set(mode="OBJECT")


obj.name = "PantherTempeteV2"
animate(arm, 100)

if not os.path.isdir(OUT):
    os.makedirs(OUT)
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
obj.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(
    filepath=os.path.join(OUT, "PantherTempeteV2.fbx"),
    use_selection=True, add_leaf_bones=False,
    bake_anim=True, bake_anim_use_all_bones=True,
    bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
    bake_anim_force_startend_keying=True,
    mesh_smooth_type="FACE", use_tspace=True,
    apply_scale_options="FBX_SCALE_ALL", path_mode="COPY")
log("PantherTempeteV2.fbx exporte (%d os)" % len(arm.pose.bones))
