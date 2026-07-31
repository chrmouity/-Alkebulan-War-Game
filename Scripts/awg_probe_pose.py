# -*- coding: utf-8 -*-
"""Decide whether the retargeted anims actually contain motion.
Samples an animated bone track at several times; identical samples mean the
retarget produced only the reference pose (T-pose)."""
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary


def say(m):
    unreal.log_warning("[AWG-POSE] " + m)


def sample(anim_path, prefer):
    try:
        anim = EAL.load_asset(anim_path)
        if not anim:
            say("MISSING %s" % anim_path)
            return
        try:
            tracks = [str(t) for t in AL.get_animation_track_names(anim)]
        except Exception as e:
            say("%s: cannot list tracks: %r" % (anim.get_name(), e))
            tracks = []
        say("%s: %d tracks, dur=%.2f" % (anim.get_name(), len(tracks), anim.get_play_length()))
        if not tracks:
            say("   *** NO BONE TRACKS -> animation is empty ***")
            return
        say("   tracks sample: %s" % tracks[:6])

        bone = None
        for p in prefer:
            for t in tracks:
                if p.lower() in t.lower():
                    bone = t
                    break
            if bone:
                break
        if not bone:
            bone = tracks[min(3, len(tracks) - 1)]

        dur = anim.get_play_length()
        sigs = []
        for t in (0.0, dur * 0.33, dur * 0.66):
            try:
                tr = AL.get_bone_pose_for_time(anim, bone, t, False)
                r = tr.rotation.rotator()
                l = tr.translation
                sig = "(%.2f,%.2f,%.2f)r(%.1f,%.1f,%.1f)" % (l.x, l.y, l.z, r.pitch, r.yaw, r.roll)
            except Exception as e:
                sig = "ERR:%r" % e
            sigs.append(sig)
            say("   t=%.2f %s -> %s" % (t, bone, sig))
        say("   VERDICT %s : %s" % (bone, "ANIMATED" if len(set(sigs)) > 1 else "*** STATIC ***"))
    except Exception:
        say("sample() failed for %s:\n%s" % (anim_path, traceback.format_exc()))


say("=== control 1: source mannequin idle ===")
sample("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle", ["upperarm_l", "spine"])

say("=== control 2: Meyo native mixamo Hurricane Kick ===")
sample("/Game/Fighters/Meyo/Anims/Hurricane_Kick", ["LeftArm", "Spine"])

say("=== suspect 1: Meyo retargeted idle ===")
sample("/Game/Fighters/Meyo/Retarget/RTG_Meyo_MM_Idle", ["LeftArm", "Spine"])

say("=== suspect 2: Panthere retargeted idle ===")
sample("/Game/Fighters/Panthere/Retarget/RTG_Panthere_MM_Idle", ["Upperarm", "Spine"])

say("=== retarget chain inspection ===")
for p in ("/Game/Fighters/Meyo/Retarget/RTG_SKM_Manny_Simple_to_Meyoprompted__1_",
          "/Game/Fighters/Panthere/Retarget/RTG_SKM_Manny_Simple_to_nebuleusepanthere"):
    try:
        rtg = EAL.load_asset(p)
        if not rtg:
            say("retargeter MISSING: %s" % p)
            continue
        rc = unreal.IKRetargeterController.get_controller(rtg)
        for side, label in ((unreal.RetargetSourceOrTarget.SOURCE, "SRC"),
                            (unreal.RetargetSourceOrTarget.TARGET, "TGT")):
            rig = rc.get_ik_rig(side)
            if not rig:
                say("   %s rig = NONE" % label)
                continue
            ikc = unreal.IKRigController.get_controller(rig)
            chains = ikc.get_retarget_chains()
            say("   %s rig=%-34s chains=%d %s" % (
                label, rig.get_name(), len(chains),
                [str(c.chain_name) for c in chains][:10]))
            say("       pelvis=%s" % ikc.get_retarget_root())
    except Exception:
        say("chain inspect failed for %s:\n%s" % (p, traceback.format_exc()))

say("PROBE DONE")
