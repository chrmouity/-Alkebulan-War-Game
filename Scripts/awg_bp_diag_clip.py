# -*- coding: utf-8 -*-
"""Mesure ce que le clip DRIVE reellement, os par os, et le compare a la
pose de reference du squelette. Dit si le probleme est une echelle de
translation et de quel facteur."""
import unreal

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary


def say(m):
    unreal.log_warning("[AWG-DIAG] " + m)


mesh = EAL.load_asset("/Game/Fighters/BP/SK_BurnPantheraV4")
skel = mesh.skeleton
clip = EAL.load_asset("/Game/Fighters/BP/Natifs/Course/BPANIM_Course")
if not clip:
    for p in EAL.list_assets("/Game/Fighters/BP/Natifs", recursive=True):
        a = EAL.load_asset(p)
        if isinstance(a, unreal.AnimSequence):
            clip = a
            break
say("clip = %s (%.2fs) sur %s" % (clip.get_name(), clip.get_play_length(),
                                  clip.get_editor_property("skeleton").get_name()))

# API disponibles pour le mode de retarget des translations
noms = [n for n in dir(skel) if "retarget" in n.lower() or "translation" in n.lower()]
say("API squelette pertinentes : %s" % (", ".join(noms) or "aucune"))
noms2 = [n for n in dir(AL) if "bone" in n.lower()][:14]
say("API AnimationLibrary : %s" % ", ".join(noms2))

for os_ in ("Hips", "Spine", "Head", "LeftUpLeg", "LeftFoot"):
    try:
        t = AL.get_bone_pose_for_frame(clip, os_, 0, False)
        loc = t.translation
        say("  clip %-10s translation = (%.3f, %.3f, %.3f)"
            % (os_, loc.x, loc.y, loc.z))
    except Exception as e:
        say("  clip %-10s illisible : %r" % (os_, e))
say("FIN")
