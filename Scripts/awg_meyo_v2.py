# -*- coding: utf-8 -*-
"""Replace Meyo with the clean GLB version.

The old FBX Meyo has broken skin weights (the mesh smears/melts when animated).
The newly downloaded GLB uses the same 41-bone Tripo rig as the other fighters,
so it deforms correctly and shares their animation set.

Meyo's hand-made attacks (Vortex d'Eau) live on the OLD skeleton, so they are
retargeted across to the new one rather than lost.
"""
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC_GLB = r"C:\Users\chris\Downloads\blue+robe+character+3d+model.glb"
DEST = "/Game/Fighters/MeyoV2"
CAPSULE_HALF = 90.0
TARGET_H = 180.0


def say(m):
    unreal.log_warning("[AWG-MEYO2] " + m)


def import_glb(path, dest):
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    ASSET_TOOLS.import_asset_tasks([task])
    for p in list(task.imported_object_paths):
        a = unreal.load_asset(p)
        if isinstance(a, unreal.SkeletalMesh):
            return a
    for ad in reg.get_assets_by_path(dest, recursive=True):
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
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(mesh)
    ok = c.apply_auto_generated_retarget_definition()
    chains = c.get_retarget_chains()
    say("   rig %-24s auto=%s chains=%d pelvis=%s" % (name, ok, len(chains), c.get_retarget_root()))
    EAL.save_loaded_asset(rig)
    return rig


def build_retargeter(name, folder, src_rig, tgt_rig):
    path = folder + "/" + name
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    rtg = ASSET_TOOLS.create_asset(name, folder, unreal.IKRetargeter,
                                   unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, tgt_rig)
    rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    try:
        rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET,
                                unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN)
    except Exception as e:
        say("   align skipped: %r" % e)
    EAL.save_loaded_asset(rtg)
    say("   retargeter %s ops=%d" % (name, rc.get_num_retarget_ops()))
    return rtg


def run_batch(anims, src_mesh, tgt_mesh, rtg, folder, prefix):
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
        dst = "%s/%s" % (folder, a.get_name())
        if not cur.startswith(folder):
            if EAL.does_asset_exist(dst):
                EAL.delete_asset(dst)
            if EAL.rename_asset(cur, dst):
                a = EAL.load_asset(dst)
        res[a.get_name()] = a
        EAL.save_loaded_asset(a)
    return res


# ---------------------------------------------------------------- import
say("importing %s" % SRC_GLB)
new_mesh = import_glb(SRC_GLB, DEST)
if not new_mesh:
    say("IMPORT FAILED — aborting")
    raise SystemExit
say("new Meyo mesh = %s (skeleton %s)" % (new_mesh.get_name(), new_mesh.skeleton.get_name()))

folder = DEST + "/Retarget"
new_rig = build_ik_rig("IK_MeyoV2", folder, new_mesh)

# ---- A. mannequin locomotion / attacks -> new Meyo ----
manny = EAL.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
manny_rig = EAL.load_asset("/Game/Fighters/Retarget/IK_Manny_Source")
if not manny_rig:
    manny_rig = build_ik_rig("IK_Manny_Source", "/Game/Fighters/Retarget", manny)

MANNY_ANIMS = [
    "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Fall_Loop",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Jump",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Land",
    "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_02",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_03",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_ChargedAttack",
]
manny_anims = [a for a in (EAL.load_asset(p) for p in MANNY_ANIMS) if a]
rtg_a = build_retargeter("RTG_Manny_to_MeyoV2", folder, manny_rig, new_rig)
produced = run_batch(manny_anims, manny, new_mesh, rtg_a, folder, "M2_")
say("mannequin set -> %d clips" % len(produced))

# ---- B. Meyo's own hand-made attacks (old skeleton) -> new Meyo ----
old_mesh = EAL.load_asset("/Game/Fighters/Meyo/Meyoprompted__1_")
old_rig = EAL.load_asset("/Game/Fighters/Meyo/Retarget/IK_Meyo")
custom = []
for p in ("/Game/Fighters/Meyo/Anims/Hurricane_Kick",
          "/Game/Fighters/Meyo/Anims/Leg_Sweep__1_",
          "/Game/Fighters/Meyo/Anims/Meyo_attaque_par_moiArmature_Vortex_Eau_PressionAction",
          "/Game/Fighters/Meyo/Anims/Meyo_attaque_par_moiArmature_Vortex_Eau_BleuAction"):
    a = EAL.load_asset(p)
    if a:
        custom.append(a)
say("custom clips to carry over: %d" % len(custom))

carried = {}
if old_mesh and old_rig and custom:
    try:
        rtg_b = build_retargeter("RTG_OldMeyo_to_MeyoV2", folder, old_rig, new_rig)
        carried = run_batch(custom, old_mesh, new_mesh, rtg_b, folder, "MV_")
        say("carried over -> %d clips: %s" % (len(carried), list(carried.keys())))
    except Exception:
        say("carry-over failed:\n%s" % traceback.format_exc())
else:
    say("carry-over skipped (old mesh/rig missing)")

produced.update(carried)


def pick(*needles):
    for n in needles:
        for nm, a in produced.items():
            if n.lower() in nm.lower():
                return a
    return None


# ---------------------------------------------------------------- def
da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
if not da:
    say("DA_Fighter_Meyo missing")
    raise SystemExit

da.set_editor_property("mesh", new_mesh)
b = new_mesh.get_bounds()
raw_h = b.box_extent.z * 2.0
scale = round(TARGET_H / raw_h, 4) if raw_h > 1 else 1.0
min_z = (b.origin.z - b.box_extent.z) * scale
da.set_editor_property("mesh_scale", scale)
da.set_editor_property("mesh_z_offset", -CAPSULE_HALF - min_z)
say("grounding: rawH=%.1f scale=%.3f zOff=%.1f" % (raw_h, scale, -CAPSULE_HALF - min_z))

for prop, needles in (("idle_anim", ("MM_Idle",)),
                      ("run_anim", ("Jog_Fwd",)),
                      ("jump_anim", ("Fall_Loop", "MM_Jump")),
                      ("hit_react_anim", ("MM_Land",)),
                      ("block_anim", ("MM_Idle",)),
                      ("death_anim", ("Death",))):
    a = pick(*needles)
    if a:
        da.set_editor_property(prop, a)
        say("   %-15s = %s" % (prop, a.get_name()))

chain = list(da.get_editor_property("combo_chain"))
combo_sources = ["Attack_01", "Attack_02", "Attack_03", "Leg_Sweep", "Vortex_Eau_Bleu"]
for i, needle in enumerate(combo_sources):
    if i >= len(chain):
        break
    a = pick(needle)
    if a:
        chain[i].set_editor_property("anim", a)
        say("   combo%d = %s" % (i + 1, a.get_name()))
da.set_editor_property("combo_chain", chain)

p1 = da.get_editor_property("power1")
a = pick("Vortex_Eau_Pression", "ChargedAttack")
if a:
    p1.set_editor_property("anim", a)
    da.set_editor_property("power1", p1)
    say("   power1 = %s" % a.get_name())

p2 = da.get_editor_property("power2")
a = pick("Hurricane", "ChargedAttack")
if a:
    p2.set_editor_property("anim", a)
    da.set_editor_property("power2", p2)
    say("   power2 = %s" % a.get_name())

EAL.save_loaded_asset(da)
say("DA_Fighter_Meyo now uses the clean GLB mesh")
say("MEYO V2 DONE")
