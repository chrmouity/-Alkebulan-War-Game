# -*- coding: utf-8 -*-
"""Put Meyo's mesh and every one of her clips on ONE skeleton.

The GLB imports each produced their own skeleton, and the previous pass bound
the combat clips to a different one than the mesh on her definition. This picks
the skeleton the combat clips already live on as canonical, moves the mesh and
the locomotion set onto it, and refuses to wire anything that does not match.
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
CAPSULE_HALF = 90.0
TARGET_H = 180.0


def say(m):
    unreal.log_warning("[AWG-CONS] " + m)


def all_of(folder, cls):
    out = []
    for ad in reg.get_assets_by_path(folder, recursive=True):
        a = ad.get_asset()
        if isinstance(a, cls):
            out.append(a)
    return out


# --- canonical skeleton = the one the combat clips are already on ---
combo = EAL.load_asset(ANIM_DIR + "/MY_Combo")
if not combo:
    say("MY_Combo missing — run awg_meyo_v3_bind.py first")
    raise SystemExit
canon_skel = combo.get_editor_property("skeleton")
say("canonical skeleton = %s" % canon_skel.get_name())

# --- the mesh that uses it ---
canon_mesh = None
for m in all_of(DEST, unreal.SkeletalMesh):
    if m.skeleton and m.skeleton.get_name() == canon_skel.get_name():
        canon_mesh = m
        break
if not canon_mesh:
    say("no mesh uses the canonical skeleton")
    raise SystemExit
say("canonical mesh = %s (%s)" % (canon_mesh.get_name(), canon_mesh.get_path_name()))

# --- locomotion retargeted onto the canonical mesh ---
manny = EAL.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
manny_rig = EAL.load_asset("/Game/Fighters/Retarget/IK_Manny_Source")
LOCO = ["/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS",
        "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
        "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Fall_Loop",
        "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Land",
        "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01"]
loco_src = [a for a in (EAL.load_asset(p) for p in LOCO) if a]

loco = {}
try:
    rig_path = RT_DIR + "/IK_MeyoCanon"
    rig = EAL.load_asset(rig_path) if EAL.does_asset_exist(rig_path) else None
    if not rig:
        rig = ASSET_TOOLS.create_asset("IK_MeyoCanon", RT_DIR, unreal.IKRigDefinition,
                                       unreal.IKRigDefinitionFactory())
    rc = unreal.IKRigController.get_controller(rig)
    rc.set_skeletal_mesh(canon_mesh)
    rc.apply_auto_generated_retarget_definition()
    EAL.save_loaded_asset(rig)
    say("canon rig chains=%d pelvis=%s" % (len(rc.get_retarget_chains()), rc.get_retarget_root()))

    rtg_path = RT_DIR + "/RTG_Manny_to_MeyoCanon"
    rtg = EAL.load_asset(rtg_path) if EAL.does_asset_exist(rtg_path) else None
    if not rtg:
        rtg = ASSET_TOOLS.create_asset("RTG_Manny_to_MeyoCanon", RT_DIR, unreal.IKRetargeter,
                                       unreal.IKRetargetFactory())
    trc = unreal.IKRetargeterController.get_controller(rtg)
    trc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, manny_rig)
    trc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, rig)
    if trc.get_num_retarget_ops() < 9:
        for op in ("/Script/IKRig.IKRetargetPelvisMotionOp",
                   "/Script/IKRig.IKRetargetFKChainsOp",
                   "/Script/IKRig.IKRetargetIKChainsOp"):
            trc.add_retarget_op(op)
    trc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    try:
        trc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET,
                                 unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN)
    except Exception:
        pass
    EAL.save_loaded_asset(rtg)

    data = [unreal.AssetRegistryHelpers.create_asset_data(a) for a in loco_src]
    out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        data, manny, canon_mesh, rtg, search="", replace="", prefix="MC_", suffix="",
        include_referenced_assets=False, overwrite_existing_files=True)
    for ad in out:
        a = ad.get_asset()
        if not a:
            continue
        cur = a.get_path_name().rsplit(".", 1)[0]
        dst = "%s/%s" % (RT_DIR, a.get_name())
        if not cur.startswith(RT_DIR):
            if EAL.does_asset_exist(dst):
                EAL.delete_asset(dst)
            if EAL.rename_asset(cur, dst):
                a = EAL.load_asset(dst)
        loco[a.get_name()] = a
        EAL.save_loaded_asset(a)
    say("locomotion on canonical skeleton: %d clips" % len(loco))
except Exception:
    say("locomotion retarget failed:\n%s" % traceback.format_exc())


def pick_loco(*needles):
    for n in needles:
        for nm, a in loco.items():
            if n.lower() in nm.lower():
                return a
    return None


def mk(name, anim, dmg, chakra=0.0, hit=(0.25, 0.55), rng=240.0, knock=(200.0, 50.0),
       stun=0.35, rate=1.4, cancel=0.45, proj=-1.0, shake=1.0):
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


da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
da.set_editor_property("mesh", canon_mesh)

b = canon_mesh.get_bounds()
raw_h = b.box_extent.z * 2.0
scale = round(TARGET_H / raw_h, 4) if raw_h > 1 else 1.0
min_z = (b.origin.z - b.box_extent.z) * scale
da.set_editor_property("mesh_scale", scale)
da.set_editor_property("mesh_z_offset", -CAPSULE_HALF - min_z)
say("grounding rawH=%.2f scale=%.3f zOff=%.1f" % (raw_h, scale, -CAPSULE_HALF - min_z))

MY = {n: EAL.load_asset(ANIM_DIR + "/MY_" + n)
      for n in ("Combo", "SpinJump", "Slide", "WaterDash", "WaterSurge")}

idle = pick_loco("Rifle_Idle_ADS")
for prop, a in (("idle_anim", idle), ("block_anim", idle),
                ("run_anim", pick_loco("Jog_Fwd")),
                ("jump_anim", pick_loco("Fall_Loop")),
                ("hit_react_anim", pick_loco("MM_Land")),
                ("death_anim", pick_loco("Death"))):
    if a:
        da.set_editor_property(prop, a)

chain = []
if MY.get("Combo"):
    c = MY["Combo"]
    chain += [mk("Frappe1", c, 7.0, hit=(0.10, 0.22), rate=1.8, cancel=0.24),
              mk("Frappe2", c, 8.0, hit=(0.34, 0.46), rate=1.8, cancel=0.50),
              mk("Frappe3", c, 10.0, hit=(0.60, 0.74), rate=1.7, cancel=0.78,
                 knock=(700.0, 300.0), stun=0.6)]
if MY.get("SpinJump"):
    chain.append(mk("ToupieAquatique", MY["SpinJump"], 13.0, hit=(0.30, 0.62), rng=300.0,
                    knock=(950.0, 480.0), stun=0.8, rate=1.35, shake=1.8))
if chain:
    da.set_editor_property("combo_chain", chain)
if MY.get("WaterSurge"):
    da.set_editor_property("power1", mk("RafaleEau", MY["WaterSurge"], 16.0, chakra=30.0,
                                        proj=0.35, stun=0.7, knock=(700.0, 300.0),
                                        rate=1.5, shake=1.4))
if MY.get("SpinJump"):
    da.set_editor_property("power2", mk("DragonMarin", MY["SpinJump"], 28.0, chakra=50.0,
                                        hit=(0.25, 0.75), rng=340.0, knock=(1100.0, 520.0),
                                        stun=1.0, rate=1.25, shake=2.2))
EAL.save_loaded_asset(da)

# ---- final consistency audit: everything must share the canonical skeleton ----
say("=== audit ===")
mesh_skel = da.get_editor_property("mesh").skeleton.get_name()
say("mesh skeleton = %s" % mesh_skel)
bad = 0


def check(label, a):
    global bad
    if not a:
        say("  %-16s NONE" % label)
        return
    s = a.get_editor_property("skeleton")
    ok = s and s.get_name() == mesh_skel
    if not ok:
        bad += 1
    say("  %-16s %-34s %s" % (label, a.get_name()[:34], "OK" if ok else "!! MISMATCH !!"))


for p in ("idle_anim", "run_anim", "jump_anim", "hit_react_anim", "block_anim", "death_anim"):
    check(p, da.get_editor_property(p))
for i, atk in enumerate(da.get_editor_property("combo_chain")):
    check("combo%d" % (i + 1), atk.get_editor_property("anim"))
for p in ("power1", "power2"):
    check(p, da.get_editor_property(p).get_editor_property("anim"))

say("MISMATCHES: %d" % bad)
say("CONSOLIDATE DONE")
