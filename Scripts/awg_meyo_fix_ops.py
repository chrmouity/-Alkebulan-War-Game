# -*- coding: utf-8 -*-
"""Meyo V2 came out in T-pose because its retargeters were built with only the
6 default ops. The other fighters animate because they got PelvisMotion +
FKChains + IKChains added before chain mapping. Rebuild Meyo's retargeters the
same way and re-run the batch, then verify the output actually moves."""
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
AL = unreal.AnimationLibrary

FOLDER = "/Game/Fighters/MeyoV2/Retarget"
OPS = ("/Script/IKRig.IKRetargetPelvisMotionOp",
       "/Script/IKRig.IKRetargetFKChainsOp",
       "/Script/IKRig.IKRetargetIKChainsOp")


def say(m):
    unreal.log_warning("[AWG-FIXOPS] " + m)


def build_retargeter(name, src_rig, tgt_rig):
    # delete_asset does not reliably free the package name in an unattended
    # commandlet, so reconfigure the existing asset instead of recreating it.
    path = FOLDER + "/" + name
    rtg = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if rtg:
        say("   %s: reusing existing asset" % name)
    else:
        rtg = ASSET_TOOLS.create_asset(name, FOLDER, unreal.IKRetargeter,
                                       unreal.IKRetargetFactory())
    if not rtg:
        raise RuntimeError("could not obtain retargeter %s" % name)
    rc = unreal.IKRetargeterController.get_controller(rtg)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, tgt_rig)
    before = rc.get_num_retarget_ops()
    say("   %s ops before=%d" % (name, before))
    # Only top up once; re-running must not stack duplicate ops.
    if before < len(OPS) + 6:
        for op in OPS:
            try:
                rc.add_retarget_op(op)
            except Exception as e:
                say("   ! add %s: %r" % (op, e))
    say("   %s ops after=%d" % (name, rc.get_num_retarget_ops()))
    rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    try:
        rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET,
                                unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN)
    except Exception as e:
        say("   align skipped: %r" % e)
    EAL.save_loaded_asset(rtg)
    return rtg


def run_batch(anims, src_mesh, tgt_mesh, rtg, prefix):
    data = [unreal.AssetRegistryHelpers.create_asset_data(a) for a in anims]
    out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        data, src_mesh, tgt_mesh, rtg, search="", replace="",
        prefix=prefix, suffix="",
        include_referenced_assets=False, overwrite_existing_files=True)
    res = {}
    for ad in out:
        a = ad.get_asset()
        if not a:
            continue
        cur = a.get_path_name().rsplit(".", 1)[0]
        dst = "%s/%s" % (FOLDER, a.get_name())
        if not cur.startswith(FOLDER):
            if EAL.does_asset_exist(dst):
                EAL.delete_asset(dst)
            if EAL.rename_asset(cur, dst):
                a = EAL.load_asset(dst)
        res[a.get_name()] = a
        EAL.save_loaded_asset(a)
    return res


def moves(anim):
    """True if the clip's pose actually changes over time."""
    try:
        tracks = [str(t) for t in AL.get_animation_track_names(anim)]
        bone = next((t for t in tracks if "forearm" in t.lower() or "hand" in t.lower()), None)
        if not bone:
            bone = tracks[min(5, len(tracks) - 1)]
        d = anim.get_play_length()
        sigs = set()
        for f in (0.0, 0.3, 0.6, 0.9):
            tr = AL.get_bone_pose_for_time(anim, bone, d * f, False)
            r = tr.rotation.rotator()
            sigs.add("%.1f/%.1f/%.1f" % (r.pitch, r.yaw, r.roll))
        return len(sigs) > 1, bone
    except Exception:
        return None, "?"


new_mesh = EAL.load_asset("/Game/Fighters/MeyoV2/blue+robe+character+3d+model")
if not new_mesh:
    for ad in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(
            "/Game/Fighters/MeyoV2", recursive=True):
        a = ad.get_asset()
        if isinstance(a, unreal.SkeletalMesh):
            new_mesh = a
            break
say("target mesh = %s" % (new_mesh.get_name() if new_mesh else "NOT FOUND"))

new_rig = EAL.load_asset(FOLDER + "/IK_MeyoV2")
manny = EAL.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
manny_rig = EAL.load_asset("/Game/Fighters/Retarget/IK_Manny_Source")

MANNY = ["/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle",
         "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
         "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Fall_Loop",
         "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Land",
         "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01",
         "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01",
         "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_02",
         "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_03",
         "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_ChargedAttack"]
manny_anims = [a for a in (EAL.load_asset(p) for p in MANNY) if a]

produced = {}
try:
    rtg = build_retargeter("RTG_Manny_to_MeyoV2", manny_rig, new_rig)
    produced = run_batch(manny_anims, manny, new_mesh, rtg, "M2_")
    say("mannequin clips -> %d" % len(produced))
except Exception:
    say("mannequin retarget failed:\n%s" % traceback.format_exc())

old_mesh = EAL.load_asset("/Game/Fighters/Meyo/Meyoprompted__1_")
old_rig = EAL.load_asset("/Game/Fighters/Meyo/Retarget/IK_Meyo")
custom = [a for a in (EAL.load_asset(p) for p in (
    "/Game/Fighters/Meyo/Anims/Hurricane_Kick",
    "/Game/Fighters/Meyo/Anims/Leg_Sweep__1_",
    "/Game/Fighters/Meyo/Anims/Meyo_attaque_par_moiArmature_Vortex_Eau_PressionAction",
    "/Game/Fighters/Meyo/Anims/Meyo_attaque_par_moiArmature_Vortex_Eau_BleuAction")) if a]
try:
    rtg2 = build_retargeter("RTG_OldMeyo_to_MeyoV2", old_rig, new_rig)
    produced.update(run_batch(custom, old_mesh, new_mesh, rtg2, "MV_"))
    say("custom clips carried -> total %d" % len(produced))
except Exception:
    say("custom retarget failed:\n%s" % traceback.format_exc())

say("=== motion check ===")
for name in sorted(produced):
    ok, bone = moves(produced[name])
    say("   %-52s %s (%s)" % (name, "MOVES" if ok else "*** STATIC ***", bone))


def pick(*needles):
    for n in needles:
        for nm, a in produced.items():
            if n.lower() in nm.lower():
                return a
    return None


da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
if da:
    da.set_editor_property("mesh", new_mesh)
    for prop, needles in (("idle_anim", ("MM_Idle",)),
                          ("run_anim", ("Jog_Fwd",)),
                          ("jump_anim", ("Fall_Loop",)),
                          ("hit_react_anim", ("MM_Land",)),
                          ("block_anim", ("MM_Idle",)),
                          ("death_anim", ("Death",))):
        a = pick(*needles)
        if a:
            da.set_editor_property(prop, a)
    chain = list(da.get_editor_property("combo_chain"))
    for i, needle in enumerate(("Attack_01", "Attack_02", "Attack_03",
                                "Leg_Sweep", "Vortex_Eau_Bleu")):
        if i < len(chain):
            a = pick(needle)
            if a:
                chain[i].set_editor_property("anim", a)
    da.set_editor_property("combo_chain", chain)
    for prop, needles in (("power1", ("Vortex_Eau_Pression", "ChargedAttack")),
                          ("power2", ("Hurricane", "ChargedAttack"))):
        atk = da.get_editor_property(prop)
        a = pick(*needles)
        if a:
            atk.set_editor_property("anim", a)
            da.set_editor_property(prop, atk)
    EAL.save_loaded_asset(da)
    say("DA_Fighter_Meyo rewired")

say("FIXOPS DONE")
