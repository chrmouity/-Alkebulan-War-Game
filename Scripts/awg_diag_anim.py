# -*- coding: utf-8 -*-
"""Remove the duplicate fighter, then report why fighters render in T-pose:
per-anim frame count / duration / skeleton match, and real mesh heights."""
import unreal

EAL = unreal.EditorAssetLibrary


def say(m):
    unreal.log_warning("[AWG-ANIM] " + m)


# ---------- 1. Delete the duplicate fighter (same 3D character as Panthere) ----------
DEF = "/Game/Fighters/Defs/DA_Fighter_MeshyBiped"
if EAL.does_asset_exist(DEF):
    say("delete %s -> %s" % (DEF, EAL.delete_asset(DEF)))
FOLDER = "/Game/Fighters/MeshyBiped"
if EAL.does_directory_exist(FOLDER):
    say("delete folder %s -> %s" % (FOLDER, EAL.delete_directory(FOLDER)))

reg = unreal.AssetRegistryHelpers.get_asset_registry()
roster = sorted(str(a.asset_name) for a in reg.get_assets_by_path("/Game/Fighters/Defs", recursive=True))
say("ROSTER NOW: " + ", ".join(roster))

# ---------- 2. Diagnose each remaining fighter ----------
for name in roster:
    da = EAL.load_asset("/Game/Fighters/Defs/" + name)
    if not da:
        continue
    mesh = da.get_editor_property("mesh")
    say("=========== %s ===========" % name)
    if mesh:
        skel = mesh.skeleton
        b = mesh.get_bounds()
        h = b.box_extent.z * 2.0
        scale = da.get_editor_property("mesh_scale")
        say("mesh=%s skeleton=%s rawHeight=%.1f scale=%.3f -> onScreen=%.1f cm"
            % (mesh.get_name(), skel.get_name() if skel else "NONE", h, scale, h * scale))
        say("  bone count=%d" % len(skel.get_editor_property("bone_tree")) if skel else "  no skeleton")
    else:
        say("NO MESH")
        continue

    def check(label, anim):
        if not anim:
            say("  %-10s : NONE" % label)
            return
        try:
            frames = unreal.AnimationLibrary.get_num_frames(anim)
        except Exception:
            frames = -1
        dur = anim.get_play_length()
        a_skel = anim.get_editor_property("skeleton")
        match = "MATCH" if (a_skel and skel and a_skel.get_name() == skel.get_name()) else "!!MISMATCH!!"
        say("  %-10s : %-42s frames=%-4s dur=%.2fs skel=%s %s"
            % (label, anim.get_name(), frames, dur,
               a_skel.get_name() if a_skel else "NONE", match))

    check("idle", da.get_editor_property("idle_anim"))
    check("run", da.get_editor_property("run_anim"))
    check("jump", da.get_editor_property("jump_anim"))
    check("hit", da.get_editor_property("hit_react_anim"))
    check("death", da.get_editor_property("death_anim"))
    for i, atk in enumerate(da.get_editor_property("combo_chain")):
        check("combo%d" % (i + 1), atk.get_editor_property("anim"))
    check("power1", da.get_editor_property("power1").get_editor_property("anim"))
    check("power2", da.get_editor_property("power2").get_editor_property("anim"))

say("DIAG DONE")
