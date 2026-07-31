# -*- coding: utf-8 -*-
"""Rebuild Meyo on the Meshy rig so her 6 downloaded combat animations play
natively instead of being retargeted.

Chris exported Meyo to Meshy and generated: Weapon_Combo_1, 360_Power_Spin_Jump,
slide_right, Swim_Forward, swimming_to_edge, Upside_Down_Rope_Hang. Those clips
are authored on a 24-bone Meshy rig, so adopting that rig gives clean motion
with no retarget loss. Only idle/run/jump/land/death still come from the
mannequin and are retargeted across.

Everything is decimated on import (Iris Xe, no Nanite).
"""
import os
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC = (r"C:\Users\chris\AppData\Local\Temp\claude"
       r"\C--Users-chris-Downloads-cecado-drive"
       r"\2e88ba6b-92bf-4dc7-aa3b-e009c81d4691\scratchpad\meyo_anims")

DEST = "/Game/Fighters/MeyoV3"
ANIM_DIR = DEST + "/Anims"
RT_DIR = DEST + "/Retarget"

# folder -> (file suffix, friendly name)
ANIMS = [
    ("z6", "Weapon_Combo_1", "Combo"),
    ("z1", "360_Power_Spin_Jump", "SpinJump"),
    ("z4", "slide_right", "Slide"),
    ("z5", "Swim_Forward", "WaterDash"),
    ("z2", "swimming_to_edge", "WaterSurge"),
]

CAPSULE_HALF = 90.0
TARGET_H = 180.0


def say(m):
    unreal.log_warning("[AWG-V3] " + m)


def import_glb(path, dest):
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    ASSET_TOOLS.import_asset_tasks([task])
    out = []
    for p in list(task.imported_object_paths):
        a = unreal.load_asset(p)
        if a:
            out.append(a)
    if not out:
        for ad in reg.get_assets_by_path(dest, recursive=True):
            a = ad.get_asset()
            if a:
                out.append(a)
    return out


def pick(assets, cls):
    return next((a for a in assets if isinstance(a, cls)), None)


def scan(folder, cls):
    for ad in reg.get_assets_by_path(folder, recursive=True):
        a = ad.get_asset()
        if isinstance(a, cls):
            return a
    return None


# ------------------------------------------------------- 1. character mesh
char_glb = os.path.join(SRC, "z6", "Meshy_AI_biped", "Meshy_AI_biped_Character_output.glb")
if not os.path.isfile(char_glb):
    say("character GLB missing: %s" % char_glb)
    raise SystemExit

say("importing Meyo (Meshy rig) ...")
assets = import_glb(char_glb, DEST)
mesh = pick(assets, unreal.SkeletalMesh) or scan(DEST, unreal.SkeletalMesh)
if not mesh:
    say("IMPORT FAILED")
    raise SystemExit
skel = mesh.skeleton
say("mesh=%s skeleton=%s" % (mesh.get_name(), skel.get_name()))

# Lighten: extra LODs, keep LOD0 intact so her silhouette stays exact up close.
try:
    skm = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    before = skm.get_lod_count(mesh)
    skm.regenerate_lod(mesh, 3)
    say("skeletal LODs %d -> %d" % (before, skm.get_lod_count(mesh)))
except Exception as e:
    say("LOD generation skipped: %r" % e)

for ad in reg.get_assets_by_path(DEST, recursive=True):
    t = ad.get_asset()
    if isinstance(t, unreal.Texture2D):
        try:
            t.set_editor_property("max_texture_size", 2048)
            EAL.save_loaded_asset(t)
        except Exception:
            pass
EAL.save_loaded_asset(mesh)

# ------------------------------------------------------ 2. native anim set
native = {}
for folder, fname, friendly in ANIMS:
    path = os.path.join(SRC, folder, "Meshy_AI_biped",
                        "Meshy_AI_biped_Animation_%s_withSkin.glb" % fname)
    if not os.path.isfile(path):
        say("missing %s" % fname)
        continue
    try:
        got = import_glb(path, ANIM_DIR + "/" + friendly)
        seq = pick(got, unreal.AnimSequence) or scan(ANIM_DIR + "/" + friendly, unreal.AnimSequence)
        if not seq:
            say("%s: no AnimSequence produced" % friendly)
            continue
        a_skel = seq.get_editor_property("skeleton")
        same = a_skel and a_skel.get_name() == skel.get_name()
        say("%-11s -> %-46s dur=%.2fs skeleton=%s"
            % (friendly, seq.get_name()[:46], seq.get_play_length(),
               "MATCH" if same else "different(%s)" % (a_skel.get_name() if a_skel else "none")))
        native[friendly] = (seq, same)
    except Exception:
        say("import %s failed:\n%s" % (friendly, traceback.format_exc()))

# ------------------------------------------- 3. locomotion from the mannequin
manny = EAL.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
manny_rig = EAL.load_asset("/Game/Fighters/Retarget/IK_Manny_Source")

LOCO = ["/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle",
        "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
        "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Fall_Loop",
        "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Land",
        "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01",
        "/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS"]
loco_src = [a for a in (EAL.load_asset(p) for p in LOCO) if a]

retargeted = {}
try:
    rig_path = RT_DIR + "/IK_MeyoV3"
    rig = EAL.load_asset(rig_path) if EAL.does_asset_exist(rig_path) else None
    if not rig:
        rig = ASSET_TOOLS.create_asset("IK_MeyoV3", RT_DIR, unreal.IKRigDefinition,
                                       unreal.IKRigDefinitionFactory())
    rc = unreal.IKRigController.get_controller(rig)
    rc.set_skeletal_mesh(mesh)
    rc.apply_auto_generated_retarget_definition()
    say("IK rig chains=%d pelvis=%s" % (len(rc.get_retarget_chains()), rc.get_retarget_root()))
    EAL.save_loaded_asset(rig)

    rtg_path = RT_DIR + "/RTG_Manny_to_MeyoV3"
    rtg = EAL.load_asset(rtg_path) if EAL.does_asset_exist(rtg_path) else None
    if not rtg:
        rtg = ASSET_TOOLS.create_asset("RTG_Manny_to_MeyoV3", RT_DIR, unreal.IKRetargeter,
                                       unreal.IKRetargetFactory())
    trc = unreal.IKRetargeterController.get_controller(rtg)
    trc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, manny_rig)
    trc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, rig)
    # UE 5.7 needs these ops present before chains can map (default stack is inert).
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
    say("retargeter ops=%d" % trc.get_num_retarget_ops())

    data = [unreal.AssetRegistryHelpers.create_asset_data(a) for a in loco_src]
    out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        data, manny, mesh, rtg, search="", replace="", prefix="V3_", suffix="",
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
        retargeted[a.get_name()] = a
        EAL.save_loaded_asset(a)
    say("locomotion retargeted: %d clips" % len(retargeted))
except Exception:
    say("retarget stage failed:\n%s" % traceback.format_exc())


def loco(*needles):
    for n in needles:
        for nm, a in retargeted.items():
            if n.lower() in nm.lower():
                return a
    return None


# ------------------------------------------------------------- 4. the def
da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
if not da:
    say("DA_Fighter_Meyo missing")
    raise SystemExit

da.set_editor_property("mesh", mesh)
b = mesh.get_bounds()
raw_h = b.box_extent.z * 2.0
scale = round(TARGET_H / raw_h, 4) if raw_h > 1 else 1.0
min_z = (b.origin.z - b.box_extent.z) * scale
da.set_editor_property("mesh_scale", scale)
da.set_editor_property("mesh_z_offset", -CAPSULE_HALF - min_z)
say("grounding rawH=%.1f scale=%.3f zOff=%.1f" % (raw_h, scale, -CAPSULE_HALF - min_z))

stance = loco("Rifle_Idle_ADS")
idle = stance or loco("MM_Idle")
for prop, a in (("idle_anim", idle),
                ("block_anim", idle),
                ("run_anim", loco("Jog_Fwd")),
                ("jump_anim", loco("Fall_Loop")),
                ("hit_react_anim", loco("MM_Land")),
                ("death_anim", loco("Death"))):
    if a:
        da.set_editor_property(prop, a)
        say("   %-15s = %s" % (prop, a.get_name()))


def mk(name, anim, dmg, chakra=0.0, hit=(0.25, 0.55), rng=240.0, knock=(200.0, 50.0),
       stun=0.35, rate=1.4, cancel=0.45, proj=-1.0, shake=1.0):
    atk = unreal.AWGAttack()
    atk.set_editor_property("name", name)
    if anim:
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


combo_anim = native.get("Combo", (None, False))[0]
spin_anim = native.get("SpinJump", (None, False))[0]
surge_anim = native.get("WaterSurge", (None, False))[0]
dash_anim = native.get("WaterDash", (None, False))[0]

# Weapon_Combo_1 is one long string; play successive slices of it as the chain
# so each press reads as the next strike of the same choreography.
chain = []
if combo_anim:
    chain = [
        mk("Frappe1", combo_anim, 7.0, hit=(0.10, 0.22), rate=1.8, cancel=0.24),
        mk("Frappe2", combo_anim, 8.0, hit=(0.34, 0.46), rate=1.8, cancel=0.50),
        mk("Frappe3", combo_anim, 10.0, hit=(0.60, 0.74), rate=1.7, cancel=0.78,
           knock=(700.0, 300.0), stun=0.6),
    ]
if spin_anim:
    chain.append(mk("ToupieAquatique", spin_anim, 13.0, hit=(0.30, 0.62), rng=300.0,
                    knock=(950.0, 480.0), stun=0.8, rate=1.35, shake=1.8))
if chain:
    da.set_editor_property("combo_chain", chain)
    say("combo chain: %d hits" % len(chain))

if surge_anim:
    p1 = mk("RafaleEau", surge_anim, 16.0, chakra=30.0, proj=0.35, stun=0.7,
            knock=(700.0, 300.0), rate=1.5, shake=1.4)
    da.set_editor_property("power1", p1)
    say("power1 = RafaleEau (%s)" % surge_anim.get_name()[:40])
if spin_anim:
    p2 = mk("DragonMarin", spin_anim, 28.0, chakra=50.0, hit=(0.25, 0.75), rng=340.0,
            knock=(1100.0, 520.0), stun=1.0, rate=1.25, shake=2.2)
    da.set_editor_property("power2", p2)
    say("power2 = DragonMarin (%s)" % spin_anim.get_name()[:40])

EAL.save_loaded_asset(da)
say("MEYO V3 DONE — native Meshy combat animations")
