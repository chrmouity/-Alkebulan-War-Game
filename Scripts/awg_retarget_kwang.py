# -*- coding: utf-8 -*-
"""Paragon Kwang becomes the combat-animation base of the game.

 1. Retarget the melee set (PrimaryAttack A/B/C, hitreacts, knockbacks, death)
    from Kwang's skeleton onto Meyo and Panthere (proven 9-ops retargeter).
 2. Create /Game/Data/DT_Attacks (FAWGAttackRow) and fill rows G1..G3 for both
    fighters pointing at the retargeted Kwang swings — every timing editable
    in-editor without recompiling.
"""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()
RT_DIR = "/Game/Fighters/Retarget"


def say(m):
    unreal.log_warning("[AWG-KWANG] " + m)


def find_asset(root, name, klass):
    for ad in reg.get_assets_by_path(root, recursive=True):
        if str(ad.asset_name) == name:
            a = ad.get_asset()
            if isinstance(a, klass):
                return a
    return None


def find_anims(root, names):
    got = {}
    for ad in reg.get_assets_by_path(root, recursive=True):
        n = str(ad.asset_name)
        if n in names:
            a = ad.get_asset()
            if isinstance(a, unreal.AnimSequence):
                got[n] = a
    return got


# ---- source: Kwang ----
kwang_mesh = None
for ad in reg.get_assets_by_path("/Game/ParagonKwang", recursive=True):
    a = ad.get_asset()
    if isinstance(a, unreal.SkeletalMesh):
        kwang_mesh = a
        break
if not kwang_mesh:
    raise RuntimeError("Kwang skeletal mesh introuvable")
say("source: " + kwang_mesh.get_name())

WANTED = ["PrimaryAttack_A_Slow", "PrimaryAttack_B_Slow", "PrimaryAttack_C_Slow",
          "PrimaryAttack_C_Slow_B", "Hitreact_Fwd", "Hitreact_Bwd",
          "Hitreact_Left", "Hitreact_Right", "Knockback_Bwd", "Knockback_Fwd",
          "Death_Bwd", "Ability_RMB"]
anims = find_anims("/Game/ParagonKwang", set(WANTED))
say("anims kwang trouvees: %s" % ", ".join(sorted(anims.keys())))


def build_rig(name, mesh):
    path = RT_DIR + "/" + name
    rig = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if not rig:
        rig = ASSET_TOOLS.create_asset(name, RT_DIR, unreal.IKRigDefinition,
                                       unreal.IKRigDefinitionFactory())
    rc = unreal.IKRigController.get_controller(rig)
    rc.set_skeletal_mesh(mesh)
    rc.apply_auto_generated_retarget_definition()
    say("%s: chains=%d pelvis=%s" % (name, len(rc.get_retarget_chains()),
                                     rc.get_retarget_root()))
    EAL.save_loaded_asset(rig)
    return rig


def build_retargeter(name, src_rig, tgt_rig):
    path = RT_DIR + "/" + name
    rtg = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if not rtg:
        rtg = ASSET_TOOLS.create_asset(name, RT_DIR, unreal.IKRetargeter,
                                       unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, tgt_rig)
    # UE 5.7: a fresh retargeter's default op stack transfers NOTHING.
    if rc.get_num_retarget_ops() < 9:
        for op in ("/Script/IKRig.IKRetargetPelvisMotionOp",
                   "/Script/IKRig.IKRetargetFKChainsOp",
                   "/Script/IKRig.IKRetargetIKChainsOp"):
            rc.add_retarget_op(op)
    rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    try:
        rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET,
                                unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN)
    except Exception:
        pass
    EAL.save_loaded_asset(rtg)
    return rtg


kwang_rig = build_rig("IK_Kwang", kwang_mesh)

OUT = {}
for def_name, prefix in (("DA_Fighter_Meyo", "KWM_"), ("DA_Fighter_Panthere", "KWP_")):
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    tgt_mesh = da.get_editor_property("mesh") if da else None
    if not tgt_mesh:
        say(def_name + ": mesh manquant, saute")
        continue
    tgt_rig = build_rig("IK_" + tgt_mesh.get_name()[:40], tgt_mesh)
    rtg = build_retargeter("RTG_Kwang_to_" + prefix.rstrip("_"), kwang_rig, tgt_rig)
    folder = "/Game/Fighters/KwangSet/" + prefix.rstrip("_")
    asset_data = [unreal.AssetRegistryHelpers.create_asset_data(a)
                  for a in anims.values()]
    out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        asset_data, kwang_mesh, tgt_mesh, rtg,
        search="", replace="", prefix=prefix, suffix="",
        include_referenced_assets=False, overwrite_existing_files=True)
    moved = {}
    for ad in out:
        a = ad.get_asset()
        if not a:
            continue
        src_path = a.get_path_name().rsplit(".", 1)[0]
        dst_path = "%s/%s" % (folder, a.get_name())
        if not src_path.startswith(folder):
            if EAL.does_asset_exist(dst_path):
                EAL.delete_asset(dst_path)
            if EAL.rename_asset(src_path, dst_path):
                a = EAL.load_asset(dst_path)
        moved[a.get_name()] = a.get_path_name()
    OUT[prefix] = moved
    say("%s: %d anims retargetees" % (prefix, len(moved)))

# ---- DataTable ----
DT = "/Game/Data/DT_Attacks"
if not EAL.does_asset_exist(DT):
    f = unreal.DataTableFactory()
    f.set_editor_property("struct", unreal.AWGAttackRow.static_struct())
    dt = ASSET_TOOLS.create_asset("DT_Attacks", "/Game/Data", unreal.DataTable, f)
else:
    dt = EAL.load_asset(DT)

def anim_path(prefix, base):
    d = OUT.get(prefix, {})
    for k, v in d.items():
        if base in k:
            return v
    return ""

rows = []
header = ("Name,Anim,StartupFrames,ActiveFrames,RecoveryFrames,CancelFrame,"
          "Damage,HitstopFrames,HitstunFrames,BlockstunFrames,Knockback,Range,ChakraCost")
FRAMES = [
    ("G1", "PrimaryAttack_A_Slow", 10, 4, 12, 14, 8.0, 4, 16, 7, "(X=200,Y=40)", 250.0, 0.0),
    ("G2", "PrimaryAttack_B_Slow", 11, 4, 14, 16, 9.0, 5, 18, 8, "(X=260,Y=60)", 260.0, 0.0),
    ("G3", "PrimaryAttack_C_Slow", 14, 6, 20, 22, 12.0, 7, 24, 10, "(X=520,Y=220)", 280.0, 0.0),
]
for fighter, prefix in (("Meyo", "KWM_"), ("Panthere", "KWP_")):
    for slot, base, s, a, r, c, dmg, hs, ht, bs, kb, rng, ck in FRAMES:
        p = anim_path(prefix, base)
        if not p:
            say("!! anim absente pour %s_%s (%s)" % (fighter, slot, base))
            continue
        rows.append('%s_%s,"%s",%d,%d,%d,%d,%.1f,%d,%d,%d,"%s",%.0f,%.0f'
                    % (fighter, slot, p, s, a, r, c, dmg, hs, ht, bs, kb, rng, ck))
csv = header + "\n" + "\n".join(rows)
ok = unreal.DataTableFunctionLibrary.fill_data_table_from_csv_string(dt, csv)
EAL.save_loaded_asset(dt)
say("DT_Attacks: %d lignes, fill=%s" % (len(rows), ok))
say("KWANG DONE")
