# -*- coding: utf-8 -*-
"""Kwang retarget V2 — no post-batch rename (the rename/move step corrupted
packages: loading KWM_PrimaryAttack_A_Slow was fatal in -game).

 1. delete the corrupt KwangSet outputs and stray /Game-root copies
 2. re-run the batch, LEAVE assets exactly where the batch writes them
 3. resave packages, then list final paths
 4. rebuild DT_Attacks rows pointing at those exact paths
A separate verification session then loads each anim before any game launch.
"""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def say(m):
    unreal.log_warning("[AWG-KW2] " + m)


# ---- 1. purge corrupt outputs ----
for folder in ("/Game/Fighters/KwangSet",):
    if EAL.does_directory_exist(folder):
        EAL.delete_directory(folder)
        say("purge " + folder)
for ad in reg.get_assets_by_path("/Game", recursive=False):
    n = str(ad.asset_name)
    if n.startswith("KWM_") or n.startswith("KWP_"):
        EAL.delete_asset(str(ad.package_name))
        say("purge racine " + n)

# ---- 2. batch retarget, outputs untouched ----
kwang_mesh = None
for ad in reg.get_assets_by_path("/Game/ParagonKwang", recursive=True):
    a = ad.get_asset()
    if isinstance(a, unreal.SkeletalMesh):
        kwang_mesh = a
        break
WANTED = {"PrimaryAttack_A_Slow", "PrimaryAttack_B_Slow", "PrimaryAttack_C_Slow",
          "Hitreact_Fwd", "Hitreact_Bwd", "Hitreact_Left", "Hitreact_Right",
          "Knockback_Bwd", "Knockback_Fwd", "Death_Bwd", "Ability_RMB"}
anims = {}
for ad in reg.get_assets_by_path("/Game/ParagonKwang", recursive=True):
    n = str(ad.asset_name)
    if n in WANTED:
        a = ad.get_asset()
        if isinstance(a, unreal.AnimSequence):
            anims[n] = a

OUT = {}
for def_name, prefix in (("DA_Fighter_Meyo", "KWM_"), ("DA_Fighter_Panthere", "KWP_")):
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    tgt_mesh = da.get_editor_property("mesh") if da else None
    if not tgt_mesh:
        continue
    rtg = EAL.load_asset("/Game/Fighters/Retarget/RTG_Kwang_to_" + prefix.rstrip("_"))
    if not rtg:
        say("retargeter manquant pour " + prefix)
        continue
    asset_data = [unreal.AssetRegistryHelpers.create_asset_data(a)
                  for a in anims.values()]
    out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        asset_data, kwang_mesh, tgt_mesh, rtg,
        search="", replace="", prefix=prefix, suffix="",
        include_referenced_assets=False, overwrite_existing_files=True)
    paths = {}
    for ad in out:
        a = ad.get_asset()
        if a:
            EAL.save_loaded_asset(a)     # resave in place, no move, no rename
            paths[a.get_name()] = a.get_path_name()
    OUT[prefix] = paths
    say("%s: %d anims (laissees en place)" % (prefix, len(paths)))
    for n, p in sorted(paths.items()):
        say("   " + p)

# ---- 4. DT rows on the exact output paths ----
dt = EAL.load_asset("/Game/Data/DT_Attacks")
header = ("Name,Anim,StartupFrames,ActiveFrames,RecoveryFrames,CancelFrame,"
          "Damage,HitstopFrames,HitstunFrames,BlockstunFrames,Knockback,Range,ChakraCost")
FRAMES = [
    ("G1", "PrimaryAttack_A_Slow", 10, 4, 12, 14, 8.0, 4, 16, 7, "(X=200,Y=40)", 250.0, 0.0),
    ("G2", "PrimaryAttack_B_Slow", 11, 4, 14, 16, 9.0, 5, 18, 8, "(X=260,Y=60)", 260.0, 0.0),
    ("G3", "PrimaryAttack_C_Slow", 14, 6, 20, 22, 12.0, 7, 24, 10, "(X=520,Y=220)", 280.0, 0.0),
]
rows = []
for fighter, prefix in (("Meyo", "KWM_"), ("Panthere", "KWP_")):
    d = OUT.get(prefix, {})
    for slot, base, s, a, r, c, dmg, hs, ht, bs, kb, rng, ck in FRAMES:
        p = ""
        for k, v in d.items():
            if base in k:
                p = v
                break
        if not p:
            say("!! pas d'anim pour %s_%s" % (fighter, slot))
            continue
        rows.append('%s_%s,"%s",%d,%d,%d,%d,%.1f,%d,%d,%d,"%s",%.0f,%.0f'
                    % (fighter, slot, p, s, a, r, c, dmg, hs, ht, bs, kb, rng, ck))
csv = header + "\n" + "\n".join(rows)
ok = unreal.DataTableFunctionLibrary.fill_data_table_from_csv_string(dt, csv)
EAL.save_loaded_asset(dt)
say("DT_Attacks: %d lignes, fill=%s" % (len(rows), ok))
say("KW2 DONE")
