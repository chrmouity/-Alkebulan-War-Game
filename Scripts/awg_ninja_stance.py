# -*- coding: utf-8 -*-
"""Give the fighters a combat-ready ninja feel.

Two parts:
  1. Stance — the relaxed mannequin idle reads as "standing around". Retarget a
     guard-style idle (arms up, knees bent) and use it for idle + block.
  2. Timing — ninja combat is snappy: faster attack playback, shorter combo
     cancel windows so strings chain tightly, quicker recovery.
"""
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def say(m):
    unreal.log_warning("[AWG-NINJA] " + m)


# Candidate guard poses, best first. ADS idles hold both hands up with bent
# elbows — without a visible weapon that reads as a martial-arts guard.
STANCE_CANDIDATES = [
    "/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS",
    "/Game/Characters/Mannequins/Anims/Pistol/MF_Pistol_Idle_ADS",
    "/Game/Characters/Mannequins/Anims/Pistol/Aim/MF_Pistol_Idle_ADS1",
]
EXTRA = ["/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Dash"]

FIGHTERS = {
    "Meyo": ("/Game/Fighters/MeyoV2/Retarget", "RTG_Manny_to_MeyoV2", "M2_", "MeyoV2"),
    "Panthere": ("/Game/Fighters/Panthere/Retarget", "RTG_Manny_to_Panthere", "R2_Panthere_", "Panthere"),
    "LeopardCloak": ("/Game/Fighters/LeopardCloak/Retarget", "RTG_Manny_to_LeopardCloak", "R2_LeopardCloak_", "LeopardCloak"),
    "GuerrierBleu": ("/Game/Fighters/GuerrierBleu/Retarget", "RTG_Manny_to_GuerrierBleu", "R2_GuerrierBleu_", "GuerrierBleu"),
}


def is_additive(a):
    try:
        return a.get_editor_property("additive_anim_type") != unreal.AdditiveAnimationType.AAT_NONE
    except Exception:
        return False


def moving_bones(anim):
    try:
        tracks = [str(t) for t in AL.get_animation_track_names(anim)]
        picks = [t for t in tracks if any(k in t.lower() for k in
                 ("thigh", "calf", "foot", "hand", "forearm", "upperarm", "spine", "hip"))][:12]
        d = anim.get_play_length()
        n = 0
        for b in picks:
            sigs = set()
            for f in (0.0, 0.25, 0.5, 0.75):
                tr = AL.get_bone_pose_for_time(anim, b, d * f, False)
                r = tr.rotation.rotator()
                sigs.add("%.1f/%.1f/%.1f" % (r.pitch, r.yaw, r.roll))
            if len(sigs) > 1:
                n += 1
        return n
    except Exception:
        return -1


# ---- pick a usable stance clip ----
stance_src = None
for p in STANCE_CANDIDATES:
    a = EAL.load_asset(p)
    if not a:
        say("absent: %s" % p)
        continue
    add = is_additive(a)
    say("candidate %-34s additive=%s dur=%.2f" % (a.get_name(), add, a.get_play_length()))
    if not add and not stance_src:
        stance_src = a
if not stance_src:
    say("NO usable stance clip found - timing changes only")

extra_src = [a for a in (EAL.load_asset(p) for p in EXTRA) if a and not is_additive(a)]
to_retarget = ([stance_src] if stance_src else []) + extra_src
say("clips to retarget: %s" % [a.get_name() for a in to_retarget])

manny = EAL.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")


def find_mesh(folder_key):
    for ad in reg.get_assets_by_path("/Game/Fighters/" + folder_key, recursive=True):
        a = ad.get_asset()
        if isinstance(a, unreal.SkeletalMesh):
            return a
    return None


for key, (folder, rtg_name, prefix, mesh_key) in FIGHTERS.items():
    say("========== %s ==========" % key)
    try:
        da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_%s" % key)
        if not da:
            say("   def missing")
            continue
        mesh = da.get_editor_property("mesh") or find_mesh(mesh_key)
        rtg = EAL.load_asset(folder + "/" + rtg_name)

        produced = {}
        if to_retarget and mesh and rtg:
            data = [unreal.AssetRegistryHelpers.create_asset_data(a) for a in to_retarget]
            out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
                data, manny, mesh, rtg, search="", replace="",
                prefix=prefix, suffix="",
                include_referenced_assets=False, overwrite_existing_files=True)
            for ad in out:
                a = ad.get_asset()
                if not a:
                    continue
                cur = a.get_path_name().rsplit(".", 1)[0]
                dst = "%s/%s" % (folder, a.get_name())
                if not cur.startswith(folder):
                    if EAL.does_asset_exist(dst):
                        EAL.delete_asset(dst)
                    if EAL.rename_asset(cur, dst):
                        a = EAL.load_asset(dst)
                produced[a.get_name()] = a
                EAL.save_loaded_asset(a)
            say("   retargeted %d: %s" % (len(produced), list(produced.keys())))

        # ---- stance ----
        stance = None
        for nm, a in produced.items():
            if "idle_ads" in nm.lower():
                n = moving_bones(a)
                say("   stance %-34s movingBones=%d" % (nm, n))
                if n >= 1:          # a guard idle breathes; it must not be frozen
                    stance = a
        if stance:
            da.set_editor_property("idle_anim", stance)
            da.set_editor_property("block_anim", stance)
            say("   idle + block -> %s (posture de combat)" % stance.get_name())
        else:
            say("   keeping previous idle")

        # ---- ninja timing ----
        chain = list(da.get_editor_property("combo_chain"))
        for i, atk in enumerate(chain):
            last = (i == len(chain) - 1)
            atk.set_editor_property("play_rate", 1.45)          # snappy strikes
            atk.set_editor_property("combo_cancel_time", 0.42)  # tight chaining
            atk.set_editor_property("hit_window_start", 0.18)
            atk.set_editor_property("hit_window_end", 0.45)
            atk.set_editor_property("hit_stun", 0.30 if not last else 0.6)
            atk.set_editor_property("range", 240.0)
            atk.set_editor_property("knockback",
                                    unreal.Vector2D(900.0, 420.0) if last
                                    else unreal.Vector2D(180.0, 40.0))
            atk.set_editor_property("damage", 6.0 + i * 1.5)
        da.set_editor_property("combo_chain", chain)
        say("   %d combo hits retimed (rate 1.45, cancel 0.42)" % len(chain))

        for prop, rate, dmg in (("power1", 1.25, 16.0), ("power2", 1.3, 26.0)):
            atk = da.get_editor_property(prop)
            atk.set_editor_property("play_rate", rate)
            atk.set_editor_property("damage", dmg)
            atk.set_editor_property("hit_stun", 0.8)
            atk.set_editor_property("hit_shake", 1.8)
            da.set_editor_property(prop, atk)

        # A ninja closes distance fast.
        da.set_editor_property("run_speed", 700.0)
        da.set_editor_property("chakra_regen", 8.0)

        EAL.save_loaded_asset(da)
        say("   saved")
    except Exception:
        say("   FAILED %s:\n%s" % (key, traceback.format_exc()))

say("NINJA STANCE DONE")
