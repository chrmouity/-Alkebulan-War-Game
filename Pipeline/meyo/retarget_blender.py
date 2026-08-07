# -*- coding: utf-8 -*-
"""Retarget dans Blender : rotations Manny -> squelette de Meyo.

L'IKRetargetBatchOperation d'Unreal se bloque (98 min sans sortie) et la
compatibilite de squelette deforme la pose. On transfere donc les rotations
os par os avec des contraintes Copy Rotation, puis on cuit le resultat.

Seules les ROTATIONS sont transferees : les longueurs d'os de Meyo sont
conservees telles quelles, ce qui evite l'etirement observe.
La translation n'est reprise que sur le bassin, mise a l'echelle du rapport
de taille entre les deux squelettes.
"""
import sys, os, bpy
from mathutils import Vector

def dire(m):
    print("AWG_RB " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
RIG_MEYO, ANIM_MANNY, DST, NOM = a[0], a[1], a[2], a[3]

# UE5 (Manny) -> Mixamo (Meyo)
MAP = {
    "pelvis": "Hips",
    "spine_01": "Spine", "spine_02": "Spine01", "spine_03": "Spine02",
    "neck_01": "neck", "head": "Head",
    "clavicle_l": "LeftShoulder", "upperarm_l": "LeftArm",
    "lowerarm_l": "LeftForeArm", "hand_l": "LeftHand",
    "clavicle_r": "RightShoulder", "upperarm_r": "RightArm",
    "lowerarm_r": "RightForeArm", "hand_r": "RightHand",
    "thigh_l": "LeftUpLeg", "calf_l": "LeftLeg", "foot_l": "LeftFoot",
    "ball_l": "LeftToeBase",
    "thigh_r": "RightUpLeg", "calf_r": "RightLeg", "foot_r": "RightFoot",
    "ball_r": "RightToeBase",
}

# Doigts : ajoutes au rig V6 (ajouter_doigts.py). Sans eux les mains de Meyo
# restaient figees quelle que soit l'animation source.
for _d in ("thumb", "index", "middle", "ring", "pinky"):
    for _j in (1, 2, 3):
        MAP["%s_0%d_l" % (_d, _j)] = "L%s_0%d" % (_d.capitalize(), _j)
        MAP["%s_0%d_r" % (_d, _j)] = "R%s_0%d" % (_d.capitalize(), _j)

bpy.ops.wm.read_factory_settings(use_empty=True)

# --- rig cible : Meyo -------------------------------------------------------
bpy.ops.import_scene.fbx(filepath=RIG_MEYO)
meyo = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
if meyo is None:
    dire("ECHEC: pas d'armature Meyo"); sys.exit(1)
meyo.name = "MEYO"
os_meyo = {b.name for b in meyo.data.bones}
for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
    bpy.data.objects.remove(o, do_unlink=True)

# --- source : Manny ---------------------------------------------------------
avant = set(bpy.context.scene.objects)
bpy.ops.import_scene.fbx(filepath=ANIM_MANNY)
manny = next((o for o in bpy.context.scene.objects
              if o.type == "ARMATURE" and o not in avant), None)
if manny is None:
    dire("ECHEC: pas d'armature Manny"); sys.exit(1)
manny.name = "MANNY"
os_manny = {b.name for b in manny.data.bones}
for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
    bpy.data.objects.remove(o, do_unlink=True)

paires = [(s, c) for s, c in MAP.items() if s in os_manny and c in os_meyo]
dire("%s : %d os Manny, %d os Meyo, %d paires mappees"
     % (NOM, len(os_manny), len(os_meyo), len(paires)))
if len(paires) < 10:
    dire("  os Manny: %s" % ", ".join(sorted(os_manny)[:12]))
    dire("  os Meyo : %s" % ", ".join(sorted(os_meyo)[:12]))
    dire("ECHEC: trop peu de correspondances"); sys.exit(1)

# rapport de taille, pour la translation du bassin uniquement
def hauteur(arm):
    zs = [b.head_local.z for b in arm.data.bones] + [b.tail_local.z for b in arm.data.bones]
    return max(zs) - min(zs) if zs else 1.0
ratio = hauteur(meyo) / max(hauteur(manny), 1e-6)
dire("  hauteur Manny=%.3f  Meyo=%.3f  ratio=%.4f"
     % (hauteur(manny), hauteur(meyo), ratio))

# --- contraintes ------------------------------------------------------------
bpy.context.view_layer.objects.active = meyo
bpy.ops.object.mode_set(mode="POSE")
for src, dst in paires:
    pb = meyo.pose.bones[dst]
    c = pb.constraints.new("COPY_ROTATION")
    c.target = manny
    c.subtarget = src
    c.target_space = "LOCAL_OWNER_ORIENT"  # rotations locales : pas d'etirement
    c.owner_space = "LOCAL"
racine = MAP.get("pelvis")
if racine and racine in meyo.pose.bones:
    pb = meyo.pose.bones[racine]
    c = pb.constraints.new("COPY_LOCATION")
    c.target = manny
    c.subtarget = "pelvis"
    c.target_space = "LOCAL_OWNER_ORIENT"
    c.owner_space = "LOCAL"
    c.influence = 1.0

# --- cuisson ----------------------------------------------------------------
act = manny.animation_data.action if manny.animation_data else None
if act is None:
    dire("ECHEC: pas d'action sur Manny"); sys.exit(1)
d, f = int(act.frame_range[0]), int(act.frame_range[1])
bpy.context.scene.frame_start, bpy.context.scene.frame_end = d, f
dire("  cuisson des frames %d a %d" % (d, f))
bpy.ops.pose.select_all(action="SELECT")
bpy.ops.nla.bake(frame_start=d, frame_end=f, only_selected=True,
                 visual_keying=True, clear_constraints=True,
                 clear_parents=False, use_current_action=True, bake_types={"POSE"})
bpy.ops.object.mode_set(mode="OBJECT")

# mise a l'echelle de la translation du bassin
nact = meyo.animation_data.action if meyo.animation_data else None
if nact:
    nact.name = NOM
    n = 0
    for fc in nact.fcurves:
        if fc.data_path.endswith('["%s"].location' % racine) or \
           (racine in fc.data_path and fc.data_path.endswith(".location")):
            for kp in fc.keyframe_points:
                kp.co.y *= ratio
                kp.handle_left.y *= ratio
                kp.handle_right.y *= ratio
            n += 1
    dire("  %d courbes de translation du bassin mises a l'echelle" % n)

bpy.data.objects.remove(manny, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
meyo.select_set(True)
bpy.context.view_layer.objects.active = meyo
# l'action doit etre poussee en NLA sinon l'exporteur ne la voit pas
if nact:
    if not meyo.animation_data:
        meyo.animation_data_create()
    meyo.animation_data.action = nact
    nact.use_fake_user = True
bpy.context.scene.frame_start, bpy.context.scene.frame_end = d, f
bpy.ops.export_scene.fbx(filepath=DST, use_selection=True,
    object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
    bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
dire("EXPORT %s (%d octets)" % (os.path.basename(DST), os.path.getsize(DST)))
