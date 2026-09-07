# -*- coding: utf-8 -*-
"""Compare, os par os, ce que le clip pilote et ce que la POSE DE REFERENCE
du squelette attend. Le rapport donne le facteur exact a appliquer — plus
aucune supposition."""
import unreal

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary


def say(m):
    unreal.log_warning("[AWG-RATIO] " + m)


mesh = EAL.load_asset("/Game/Fighters/BP/SK_BurnPantheraV4")
say("API SkeletalMesh (ref/bone) : %s"
    % ", ".join([n for n in dir(mesh) if "ref" in n.lower() or "bone" in n.lower()][:12]))

src = EAL.load_asset("/Game/Fighters/BP/Natifs/Course/BPANIM_Course")
say("clip source : %s" % (src.get_name() if src else "ABSENT"))

# reference : les clips de Meyo QUI MARCHENT, sur son propre squelette
da_meyo = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
ref_meyo = da_meyo.get_editor_property("run_anim")
say("reference Meyo (fonctionne en jeu) : %s" % ref_meyo.get_name())

for os_ in ("Hips", "Spine", "Head", "LeftUpLeg", "LeftLeg", "LeftFoot"):
    a = b = None
    try:
        a = AL.get_bone_pose_for_frame(src, os_, 0, False).translation
    except Exception:
        pass
    try:
        b = AL.get_bone_pose_for_frame(ref_meyo, os_, 0, False).translation
    except Exception:
        pass
    if a and b:
        r = (b.z / a.z) if abs(a.z) > 1e-9 else float("nan")
        say("  %-10s BP=(%9.4f,%9.4f,%9.4f)  MEYO=(%9.4f,%9.4f,%9.4f)  ratioZ=%.3f"
            % (os_, a.x, a.y, a.z, b.x, b.y, b.z, r))
    else:
        say("  %-10s BP=%s MEYO=%s" % (os_, a, b))
say("FIN")
