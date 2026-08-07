# -*- coding: utf-8 -*-
"""Garde kunoichi v2 : posee en ESPACE MONDE, verifiee par rendu.

Le rig de Meyo a des rolls d'os inhabituels : les eulers locaux ne font pas
ce qu'on attend (mesure : X = balancement arriere, Y = torsion, Z = elevation).
On pose donc chaque os par rotations autour des AXES MONDE, appliquees en
descendant la hierarchie — deterministe quel que soit le roll.

Elle fait face a -Y. Sa gauche = +X. Le haut = +Z.
"""
import sys, os, math, bpy
from mathutils import Vector, Matrix, Euler

def dire(m):
    print("AWG_G2 " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
RIG, OUT, MODE = a[0], a[1], (a[2] if len(a) > 2 else "apercu")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=RIG)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.context.scene.objects if o.type == "MESH")
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"

AXES = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}


def tourner(nom, axe, deg):
    """Rotation MONDE autour du centre de la tete de l'os."""
    pb = arm.pose.bones.get(nom)
    if not pb:
        return
    bpy.context.view_layer.update()
    R = Matrix.Rotation(math.radians(deg), 4, AXES[axe])
    tete = pb.matrix.translation.copy()
    T = Matrix.Translation(tete) @ R @ Matrix.Translation(-tete)
    pb.matrix = T @ pb.matrix


def raz():
    for pb in arm.pose.bones:
        pb.rotation_euler = Euler((0, 0, 0), "XYZ")
        pb.location = Vector((0, 0, 0))
    bpy.context.view_layer.update()


DOIGTS = ("Thumb", "Index", "Middle", "Ring", "Pinky")


def doigts(deg):
    for pb in arm.pose.bones:
        if any(d in pb.name for d in DOIGTS):
            pb.rotation_euler = Euler((math.radians(deg), 0, 0), "XYZ")


def garde(fluct=0.0, doigt=-16.0):
    """La pose de garde. fluct module la respiration (-1..1)."""
    raz()
    # tour de bassin trois quarts + descente dans les appuis
    tourner("Hips", "Z", -18)
    arm.pose.bones["Hips"].location.z = -0.10 + 0.012 * fluct
    # le buste se redresse legerement face a l'ennemi, epaules engagees
    tourner("Spine", "Z", 6)
    tourner("Spine", "X", 7 + 1.5 * fluct)       # lean avant, respire
    tourner("Spine01", "X", 4)
    tourner("Spine02", "X", 2)
    tourner("neck", "Z", 10)                     # le regard revient sur l'ennemi
    tourner("neck", "X", -6)                     # releve le menton
    tourner("Head", "X", -8)
    # jambes : fente courte, genoux flechis
    tourner("LeftUpLeg", "X", -14)               # jambe avant (gauche) avancee
    tourner("LeftLeg", "X", 24)
    tourner("LeftFoot", "X", -12)
    tourner("RightUpLeg", "X", 10)               # jambe arriere pliee
    tourner("RightLeg", "X", 26)
    tourner("RightFoot", "X", -14)
    # BRAS GAUCHE : la paume de l'eau, tendue vers l'adversaire a hauteur de buste
    tourner("LeftArm", "Y", 52 - 2.0 * fluct)    # abaisse depuis la T-pose
    tourner("LeftArm", "X", -24)                 # l'epaule porte le bras en avant
    tourner("LeftForeArm", "X", -68 - 3.0 * fluct)  # coude plie : paume au buste
    tourner("LeftHand", "X", -14 - 4.0 * fluct)  # la paume se presente
    # BRAS DROIT : chambre pres de la hanche, coude plie, poing pret
    tourner("RightArm", "Y", -58)                # abaisse (cote droit : signe oppose)
    tourner("RightArm", "X", 6)                  # coude qui reste au corps
    tourner("RightForeArm", "X", -100 + 3.0 * fluct)  # chambre : poing a la taille
    tourner("RightHand", "X", -10)
    doigts(doigt)


def cle(frame):
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_euler", frame=frame)
        if pb.name == "Hips":
            pb.keyframe_insert("location", frame=frame)


if MODE == "apercu":
    # rendu seul, pour juger la pose
    garde(0.0)
    cam_d = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("cam", cam_d)
    bpy.context.collection.objects.link(cam)
    sun_d = bpy.data.lights.new("s", "SUN"); sun_d.energy = 4.0
    sun = bpy.data.objects.new("sun", sun_d)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    sc = bpy.context.scene; sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "SINGLE"
    sc.render.resolution_x = 520; sc.render.resolution_y = 640
    for nom, pos in (("34", Vector((2.4, -2.6, 1.25))),
                     ("face", Vector((0.0, -3.4, 1.15)))):
        cam.location = pos
        d = Vector((0, 0, 0.9)) - cam.location
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = "%s/garde2_%s.png" % (OUT, nom)
        bpy.ops.render.render(write_still=True)
        dire("rendu " + nom)
else:
    # cuisson de la boucle : 4 phases de respiration + retour
    for frame, f, dg in ((1, 0.0, -16), (24, 1.0, -8), (48, -0.6, -24),
                         (72, 0.6, -12), (96, 0.0, -16)):
        garde(f, dg)
        cle(frame)
    act = arm.animation_data.action
    act.name = "MEY_GardeKunoichi"
    act.use_fake_user = True
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "EASE_IN_OUT"
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.data.objects.remove(mesh, do_unlink=True)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 96
    bpy.context.scene.render.fps = 30
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    chemin = "%s/MEY_GardeKunoichi.fbx" % OUT
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
        object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
        bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
    dire("EXPORT MEY_GardeKunoichi (%d octets)" % os.path.getsize(chemin))
dire("FIN")
