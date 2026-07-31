# -*- coding: utf-8 -*-
"""Bind Meyo's 6 Meshy combat animations to her actual skeleton.

Each GLB import produced its own skeleton asset, so the clips could not play on
Meyo's mesh. Source and target rigs are byte-for-byte the same Meshy 24-bone rig
(same character, same generator), so retargeting across is effectively lossless.

Every produced clip is verified to actually move before being wired in.
"""
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

DEST = "/Game/Fighters/MeyoV3"
ANIM_DIR = DEST + "/Anims"
RT_DIR = DEST + "/Retarget"
OPS = ("/Script/IKRig.IKRetargetPelvisMotionOp",
       "/Script/IKRig.IKRetargetFKChainsOp",
       "/Script/IKRig.IKRetargetIKChainsOp")

CLIPS = ["Combo", "SpinJump", "Slide", "WaterDash", "WaterSurge"]


def say(m):
    unreal.log_warning("[AWG-BIND] " + m)


def scan(folder, cls):
    for ad in reg.get_assets_by_path(folder, recursive=True):
        a = ad.get_asset()
        if isinstance(a, cls):
            return a
    return None


def ik_rig(name, mesh):
    path = RT_DIR + "/" + name
    rig = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if not rig:
        rig = ASSET_TOOLS.create_asset(name, RT_DIR, unreal.IKRigDefinition,
                                       unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(mesh)
    c.apply_auto_generated_retarget_definition()
    EAL.save_loaded_asset(rig)
    return rig, len(c.get_retarget_chains())


def retargeter(name, src_rig, tgt_rig):
    path = RT_DIR + "/" + name
    rtg = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if not rtg:
        rtg = ASSET_TOOLS.create_asset(name, RT_DIR, unreal.IKRetargeter,
                                       unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, tgt_rig)
    if rc.get_num_retarget_ops() < 9:
        for op in OPS:
            rc.add_retarget_op(op)
    rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    try:
        rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET,
                                unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN)
    except Exception:
        pass
    EAL.save_loaded_asset(rtg)
    return rtg


def moving_bones(anim):
    try:
        tracks = [str(t) for t in AL.get_animation_track_names(anim)]
        picks = [t for t in tracks if any(k in t.lower() for k in
                 ("leg", "foot", "hand", "arm", "spine", "hips", "head"))][:12]
        d = anim.get_play_length()
        n = 0
        for b in picks:
            sigs = set()
            for f in (0.0, 0.2, 0.4, 0.6, 0.8):
                tr = AL.get_bone_pose_for_time(anim, b, d * f, False)
                r = tr.rotation.rotator()
                sigs.add("%.1f/%.1f/%.1f" % (r.pitch, r.yaw, r.roll))
            if len(sigs) > 1:
                n += 1
        return n, len(picks)
    except Exception:
        return -1, 0


target_mesh = EAL.load_asset(DEST + "/Meshy_AI_biped_Character_output")
if not target_mesh:
    target_mesh = scan(DEST, unreal.SkeletalMesh)
say("target mesh = %s" % (target_mesh.get_name() if target_mesh else "NOT FOUND"))
tgt_rig, tgt_chains = ik_rig("IK_MeyoV3", target_mesh)
say("target rig chains=%d" % tgt_chains)

bound = {}
for clip in CLIPS:
    folder = ANIM_DIR + "/" + clip
    try:
        src_mesh = scan(folder, unreal.SkeletalMesh)
        src_anim = scan(folder, unreal.AnimSequence)
        if not src_mesh or not src_anim:
            say("%s: source assets missing" % clip)
            continue
        n0, tot0 = moving_bones(src_anim)
        say("=== %s : source moves %d/%d bones, dur=%.2fs" % (clip, n0, tot0, src_anim.get_play_length()))

        src_rig, sc = ik_rig("IK_src_" + clip, src_mesh)
        rtg = retargeter("RTG_%s_to_MeyoV3" % clip, src_rig, tgt_rig)

        data = [unreal.AssetRegistryHelpers.create_asset_data(src_anim)]
        out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
            data, src_mesh, target_mesh, rtg, search="", replace="",
            prefix="MY_%s_" % clip, suffix="",
            include_referenced_assets=False, overwrite_existing_files=True)
        got = None
        for ad in out:
            a = ad.get_asset()
            if not a:
                continue
            cur = a.get_path_name().rsplit(".", 1)[0]
            dst = "%s/MY_%s" % (ANIM_DIR, clip)
            if EAL.does_asset_exist(dst):
                EAL.delete_asset(dst)
            if EAL.rename_asset(cur, dst):
                a = EAL.load_asset(dst)
            EAL.save_loaded_asset(a)
            got = a
        if not got:
            say("   retarget produced nothing")
            continue
        n1, tot1 = moving_bones(got)
        say("   -> %s : moves %d/%d bones  %s"
            % (got.get_name(), n1, tot1, "OK" if n1 >= 3 else "*** STATIC ***"))
        if n1 >= 3:
            bound[clip] = got
    except Exception:
        say("   FAILED %s:\n%s" % (clip, traceback.format_exc()))

say("usable clips: %s" % sorted(bound.keys()))

# ---------------------------------------------------------------- rewire
da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
if da and bound:
    def mk(name, anim, dmg, chakra=0.0, hit=(0.25, 0.55), rng=240.0,
           knock=(200.0, 50.0), stun=0.35, rate=1.4, cancel=0.45, proj=-1.0, shake=1.0):
        atk = unreal.AWGAttack()
        atk.set_editor_property("name", name)
        atk.set_editor_property("anim", anim)
        atk.set_editor_property("damage", dmg)
        atk.set_editor_property("chakra_cost", chakra)
        atk.set_editor_property("hit_window_start", hit[0])
        atk.set_editor_property("hit_window_end", hit[1])
        atk.set_editor_property("range", rng)
        atk.set_editor_property("knockback", unreal.Vector2D(knock[0], knock[1]))
        atk.set_editor_property("hit_stun", stun)
        atk.set_editor_property("play_rate", rate)
        atk.set_editor_property("combo_cancel_time", cancel)
        atk.set_editor_property("projectile_spawn_time", proj)
        if proj >= 0:
            atk.set_editor_property("projectile_class", unreal.AWGProjectile)
        atk.set_editor_property("hit_shake", shake)
        return atk

    combo = bound.get("Combo")
    spin = bound.get("SpinJump")
    surge = bound.get("WaterSurge")

    chain = []
    if combo:
        chain += [
            mk("Frappe1", combo, 7.0, hit=(0.10, 0.22), rate=1.8, cancel=0.24),
            mk("Frappe2", combo, 8.0, hit=(0.34, 0.46), rate=1.8, cancel=0.50),
            mk("Frappe3", combo, 10.0, hit=(0.60, 0.74), rate=1.7, cancel=0.78,
               knock=(700.0, 300.0), stun=0.6),
        ]
    if spin:
        chain.append(mk("ToupieAquatique", spin, 13.0, hit=(0.30, 0.62), rng=300.0,
                        knock=(950.0, 480.0), stun=0.8, rate=1.35, shake=1.8))
    if chain:
        da.set_editor_property("combo_chain", chain)
        say("combo chain -> %d hits" % len(chain))
    if surge:
        da.set_editor_property("power1", mk("RafaleEau", surge, 16.0, chakra=30.0,
                                            proj=0.35, stun=0.7, knock=(700.0, 300.0),
                                            rate=1.5, shake=1.4))
        say("power1 -> RafaleEau")
    if spin:
        da.set_editor_property("power2", mk("DragonMarin", spin, 28.0, chakra=50.0,
                                            hit=(0.25, 0.75), rng=340.0,
                                            knock=(1100.0, 520.0), stun=1.0,
                                            rate=1.25, shake=2.2))
        say("power2 -> DragonMarin")
    EAL.save_loaded_asset(da)

say("BIND DONE")
