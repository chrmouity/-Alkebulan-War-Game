# -*- coding: utf-8 -*-
"""Remove the 'Champion d'Alkebulan' fighter: it is the same 3D character as
Panthere Nebuleuse (duplicate). Keeps the source mesh in Characters/ untouched."""
import unreal

EAL = unreal.EditorAssetLibrary


def say(m):
    unreal.log_warning("[AWG-CLEAN] " + m)


# The fighter definition
DEF = "/Game/Fighters/Defs/DA_Fighter_MeshyBiped"
if EAL.does_asset_exist(DEF):
    say("deleting %s -> %s" % (DEF, EAL.delete_asset(DEF)))
else:
    say("def already gone")

# Its retargeted animation set (used by nothing else)
FOLDER = "/Game/Fighters/MeshyBiped"
if EAL.does_directory_exist(FOLDER):
    say("deleting folder %s -> %s" % (FOLDER, EAL.delete_directory(FOLDER)))
else:
    say("folder %s not present" % FOLDER)

# Report the remaining roster
reg = unreal.AssetRegistryHelpers.get_asset_registry()
names = sorted(str(a.asset_name) for a in reg.get_assets_by_path("/Game/Fighters/Defs", recursive=True))
say("ROSTER: " + ", ".join(names))
