# -*- coding: utf-8 -*-
"""Cut the roster down to Meyo and Panthere Nebuleuse only.

With a two-fighter roster the opponent is unambiguous: whichever one the player
does not take. The other two are removed for now — they will be rebuilt later
through the same pipeline that worked for these two.
"""
import unreal

EAL = unreal.EditorAssetLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()

KEEP = {"DA_Fighter_Meyo", "DA_Fighter_Panthere"}
DROP_FOLDERS = ["/Game/Fighters/LeopardCloak", "/Game/Fighters/GuerrierBleu"]


def say(m):
    unreal.log_warning("[AWG-ROSTER] " + m)


# --- remove the two extra fighter definitions ---
for ad in list(reg.get_assets_by_path("/Game/Fighters/Defs", recursive=True)):
    name = str(ad.asset_name)
    if name in KEEP:
        continue
    path = str(ad.package_name)
    say("deleting def %s -> %s" % (name, EAL.delete_asset(path)))

# --- and their asset folders, to reclaim the disk ---
for folder in DROP_FOLDERS:
    if EAL.does_directory_exist(folder):
        say("deleting folder %s -> %s" % (folder, EAL.delete_directory(folder)))

# --- report what remains ---
remaining = sorted(str(a.asset_name)
                   for a in reg.get_assets_by_path("/Game/Fighters/Defs", recursive=True))
say("roster now: %s" % remaining)

for n in remaining:
    da = EAL.load_asset("/Game/Fighters/Defs/" + n)
    if not da:
        continue
    fx = da.get_editor_property("fx")
    say("%-22s %-22s element=%s  combo=%d power=%d fatal=%d"
        % (n, da.get_editor_property("display_name"),
           str(fx.get_editor_property("element")).split(".")[-1].rstrip(">"),
           len(da.get_editor_property("combo_chain")),
           len(da.get_editor_property("power_combo")),
           len(da.get_editor_property("fatal_combo"))))

say("ROSTER TRIM DONE")
