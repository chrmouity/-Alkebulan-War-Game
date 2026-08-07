# -*- coding: utf-8 -*-
"""Impose une posture de main aux clips de Meyo, et cree les versions miroir.

Deux constats mesures :
  - les clips d'attaque de Kwang animent bien les 30 os de doigts, mais dans
    une prise d'epee a deux mains : sur une Meyo a mains nues elle serre une
    lame invisible ;
  - le clip Cast n'anime AUCUN doigt (0/30) : la main y reste plate.

On ecrase donc la pose des doigts par une posture choisie :
    poing   -> frappes (les doigts se ferment vraiment)
    paume   -> invocations et sceaux (main ouverte, doigts joints)
    souple  -> deplacements et attente (demi-flexion naturelle)

Option miroir : produit la variante gauche/droite d'un clip, ce qui double
le repertoire de frappes sans nouvelle source.
"""
import sys, os, math, bpy
from mathutils import Euler

def dire(m):
    print("AWG_PM " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DST, POSTURE = a[0], a[1], a[2]
MIROIR = len(a) > 3 and a[3] == "miroir"

# flexion en degres par phalange (proximale, intermediaire, distale)
POSTURES = {
    "poing":  {"doigt": (-62.0, -78.0, -55.0), "pouce": (-30.0, -42.0, -34.0)},
    "paume":  {"doigt": (-6.0, -4.0, -3.0),    "pouce": (-8.0, -6.0, -4.0)},
    "souple": {"doigt": (-24.0, -30.0, -20.0), "pouce": (-14.0, -18.0, -12.0)},
}
if POSTURE not in POSTURES:
    dire("ECHEC: posture inconnue %s" % POSTURE); sys.exit(1)
P = POSTURES[POSTURE]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
if arm is None:
    dire("ECHEC: pas d'armature"); sys.exit(1)
act = arm.animation_data.action if arm.animation_data else None
if act is None:
    dire("ECHEC: pas d'action"); sys.exit(1)

DOIGTS = ("Thumb", "Index", "Middle", "Ring", "Pinky")


def phalange(nom):
    """-> (famille, index de phalange 0..2) ou None."""
    for d in DOIGTS:
        if d in nom:
            for j in (1, 2, 3):
                if nom.endswith("_0%d" % j):
                    return ("pouce" if d == "Thumb" else "doigt", j - 1)
    return None


# --- 1. posture des doigts : on efface leurs courbes et on pose une valeur
d, f = int(act.frame_range[0]), int(act.frame_range[1])
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")

vises = [b for b in arm.pose.bones if phalange(b.name)]
a_virer = [fc for fc in act.fcurves
           if '["' in fc.data_path
           and phalange(fc.data_path.split('["')[1].split('"]')[0])]
for fc in a_virer:
    act.fcurves.remove(fc)

# Une frappe respire : la main s'ouvre a l'arme, se ferme sur l'impact, se
# relache a la recuperation. Une posture figee reste inerte a l'ecran.
if POSTURE == "poing":
    etapes = [(0.00, 0.35), (0.34, 1.00), (0.62, 1.00), (1.00, 0.45)]
else:
    etapes = [(0.00, 1.00), (1.00, 1.00)]

for pb in vises:
    fam, j = phalange(pb.name)
    plein = math.radians(P[fam][j])
    pb.rotation_mode = "XYZ"
    for t, force in etapes:
        fr = d + (f - d) * t
        pb.rotation_euler = Euler((plein * force, 0.0, 0.0), "XYZ")
        pb.keyframe_insert("rotation_euler", frame=fr)
dire("%s : posture '%s' sur %d phalanges, %d cles (%d courbes remplacees)"
     % (os.path.basename(DST), POSTURE, len(vises), len(etapes), len(a_virer)))

# --- 2. miroir eventuel -----------------------------------------------------
if MIROIR:
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.pose.copy()
    # Blender ne sait pas mirroir une action entiere d'un coup : on inverse
    # frame par frame en collant la pose retournee.
    for fr in range(d, f + 1):
        bpy.context.scene.frame_set(fr)
        bpy.ops.pose.select_all(action="SELECT")
        bpy.ops.pose.copy()
        bpy.ops.pose.paste(flipped=True)
        bpy.ops.anim.keyframe_insert_by_name(type="BUILTIN_KSI_LocRotScale")
    dire("  miroir applique sur %d frames" % (f - d + 1))

bpy.ops.object.mode_set(mode="OBJECT")

# l'exporteur ne voit l'action que si elle est explicitement assignee
nact = arm.animation_data.action
if nact:
    nact.use_fake_user = True
bpy.context.scene.frame_start, bpy.context.scene.frame_end = d, f
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(filepath=DST, use_selection=True,
    object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
    bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
dire("EXPORT %s (%d octets)" % (os.path.basename(DST), os.path.getsize(DST)))
