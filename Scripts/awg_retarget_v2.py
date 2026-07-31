# -*- coding: utf-8 -*-
"""Rebuild retargeting properly for UE 5.7.

Root cause of the T-pose: UE 5.7 drives retargeting from a stack of retarget
"ops". A freshly created IKRetargeter has an EMPTY stack, so AutoMapChains had
nothing to map and every output animation was just the reference pose.

This script adds PelvisMotion + FKChains ops, maps the chains, aligns the
retarget pose, and re-runs the batch retarget with a wider clip list (adds a
proper non-additive Land clip to use as the hit reaction instead of a death
fall). It also re-grounds each fighter's mesh inside its capsule.
"""
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

CAPSULE_HALF_HEIGHT = 90.0
TARGET_HEIGHT_CM = 180.0


def say(m):
    unreal.log_warning("[AWG-RT2] " + m)


SOURCE_ANIMS = [
    "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Fall_Loop",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Jump",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Land",     # -> hit reaction
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Dash",     # -> dash
    "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_02",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_03",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_ChargedAttack",
]

FIGHTERS = {
    "Meyo": "/Game/Fighters/Meyo/Meyoprompted__1_",
    "Panthere": "/Game/Fighters/Panthere/nebuleusepanthere/SkeletalMeshes/nebuleusepanthere",
    "LeopardCloak": "/Game/Fighters/LeopardCloak/leopard+fur+cloak+3d+model/SkeletalMeshes/leopard+fur+cloak+3d+model",
    "GuerrierBleu": "/Game/Fighters/GuerrierBleu/blue-robed+warrior+3d+model/SkeletalMeshes/blue-robed+warrior+3d+model",
}


def find_mesh(path_hint, key):
    m = EAL.load_asset(path_hint)
    if m:
        return m
    for ad in reg.get_assets_by_path("/Game/Fighters/" + key, recursive=True):
        a = ad.get_asset()
        if isinstance(a, unreal.SkeletalMesh):
            return a
    return None


def build_ik_rig(name, folder, mesh):
    path = folder + "/" + name
    rig = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if not rig:
        rig = ASSET_TOOLS.create_asset(name, folder, unreal.IKRigDefinition,
                                       unreal.IKRigDefinitionFactory())
    ctrl = unreal.IKRigController.get_controller(rig)
    ctrl.set_skeletal_mesh(mesh)
    ok = ctrl.apply_auto_generated_retarget_definition()
    chains = ctrl.get_retarget_chains()
    say("   rig %-34s auto=%s chains=%d pelvis=%s"
        % (name, ok, len(chains), ctrl.get_retarget_root()))
    EAL.save_loaded_asset(rig)
    return rig, len(chains)


def build_retargeter(name, folder, src_rig, tgt_rig):
    path = folder + "/" + name
    # Always rebuild: the old ones were created with an empty op stack.
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    rtg = ASSET_TOOLS.create_asset(name, folder, unreal.IKRetargeter,
                                   unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, tgt_rig)

    say("   ops before: %d" % rc.get_num_retarget_ops())
    for op_type in ("/Script/IKRig.IKRetargetPelvisMotionOp",
                    "/Script/IKRig.IKRetargetFKChainsOp",
                    "/Script/IKRig.IKRetargetIKChainsOp"):
        try:
            idx = rc.add_retarget_op(op_type)
            say("   + %s -> index %s" % (op_type.rsplit(".", 1)[-1], idx))
        except Exception as e:
            say("   ! could not add %s: %r" % (op_type, e))
    say("   ops after: %d" % rc.get_num_retarget_ops())

    # Now that ops exist, chain mapping has somewhere to live.
    rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)

    # Align the target's retarget pose to the source (T-pose vs A-pose).
    try:
        rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET,
                                unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN)
        say("   retarget pose auto-aligned")
    except Exception as e:
        say("   auto-align unavailable: %r" % e)

    EAL.save_loaded_asset(rtg)
    return rtg


def ground_mesh(da, mesh):
    """Scale to human height and sit the feet on the capsule bottom."""
    b = mesh.get_bounds()
    origin_z = b.origin.z
    ext_z = b.box_extent.z
    raw_h = ext_z * 2.0
    scale = round(TARGET_HEIGHT_CM / raw_h, 4) if raw_h > 1 else 1.0
    # Lowest point of the mesh in its own space, scaled.
    min_z = (origin_z - ext_z) * scale
    z_off = -CAPSULE_HALF_HEIGHT - min_z
    da.set_editor_property("mesh_scale", scale)
    da.set_editor_property("mesh_z_offset", z_off)
    say("   grounding: rawH=%.1f scale=%.3f minZ=%.1f -> zOffset=%.1f"
        % (raw_h, scale, min_z, z_off))


# ------------------------------------------------------------------ main
src_mesh = EAL.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
src_anims = [a for a in (EAL.load_asset(p) for p in SOURCE_ANIMS) if a]
say("source mesh=%s anims=%d" % (src_mesh.get_name() if src_mesh else "NONE", len(src_anims)))

src_rig, src_chains = build_ik_rig("IK_Manny_Source", "/Game/Fighters/Retarget", src_mesh)

for key, hint in FIGHTERS.items():
    say("========== %s ==========" % key)
    try:
        mesh = find_mesh(hint, key)
        if not mesh:
            say("   mesh NOT FOUND, skipping")
            continue
        folder = "/Game/Fighters/%s/Retarget" % key
        tgt_rig, tgt_chains = build_ik_rig("IK_%s" % key, folder, mesh)
        if tgt_chains == 0:
            say("   !! target rig has no chains — retarget will not work")

        rtg = build_retargeter("RTG_Manny_to_%s" % key, folder, src_rig, tgt_rig)

        asset_data = [unreal.AssetRegistryHelpers.create_asset_data(a) for a in src_anims]
        out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
            asset_data, src_mesh, mesh, rtg,
            search="", replace="", prefix="R2_%s_" % key, suffix="",
            include_referenced_assets=False, overwrite_existing_files=True)

        produced = {}
        for ad in out:
            a = ad.get_asset()
            if not a:
                continue
            src_path = a.get_path_name().rsplit(".", 1)[0]
            dst = "%s/%s" % (folder, a.get_name())
            if not src_path.startswith(folder):
                if EAL.does_asset_exist(dst):
                    EAL.delete_asset(dst)
                if EAL.rename_asset(src_path, dst):
                    a = EAL.load_asset(dst)
            produced[a.get_name()] = a
            EAL.save_loaded_asset(a)
        say("   retargeted %d clips" % len(produced))

        def pick(*needles):
            for n in needles:
                for nm, a in produced.items():
                    if n.lower() in nm.lower():
                        return a
            return None

        # ---- wire the fighter def ----
        dpath = "/Game/Fighters/Defs/DA_Fighter_%s" % key
        da = EAL.load_asset(dpath)
        if not da:
            say("   def missing: %s" % dpath)
            continue

        ground_mesh(da, mesh)

        for prop, needles in (("idle_anim", ("MM_Idle",)),
                              ("run_anim", ("Jog_Fwd",)),
                              ("jump_anim", ("Fall_Loop", "MM_Jump")),
                              ("hit_react_anim", ("MM_Land",)),
                              ("block_anim", ("MM_Idle",)),
                              ("death_anim", ("Death",))):
            a = pick(*needles)
            if a:
                da.set_editor_property(prop, a)

        chain = list(da.get_editor_property("combo_chain"))
        for i, needle in enumerate(("Attack_01", "Attack_02", "Attack_03")):
            a = pick(needle)
            if a and i < len(chain):
                chain[i].set_editor_property("anim", a)
        da.set_editor_property("combo_chain", chain)

        # Powers: keep Meyo's hand-made clips, refresh the others.
        if key != "Meyo":
            for prop in ("power1", "power2"):
                atk = da.get_editor_property(prop)
                a = pick("ChargedAttack", "Attack_03")
                if a:
                    atk.set_editor_property("anim", a)
                    da.set_editor_property(prop, atk)

        EAL.save_loaded_asset(da)
        say("   def updated")
    except Exception:
        say("   FAILED %s:\n%s" % (key, traceback.format_exc()))

say("RETARGET V2 DONE")
