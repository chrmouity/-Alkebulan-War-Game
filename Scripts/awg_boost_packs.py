# -*- coding: utf-8 -*-
"""Align the FREE PACKS to the proven physical world (the reverse of moving
the world to the packs): every MaterialInstanceConstant under the packs gets
its emissive-like scalar parameters boosted x4000 into the nits scale.
Originals saved to Saved/pack_boost_backup.json for rollback."""
import json
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()

def say(m):
    unreal.log_warning("[AWG-BOOST] " + m)

KEY = ("emissive", "intensity", "bright", "power", "glow", "opacity_boost")
FACTOR = 4000.0
backup = {}
n_mi = n_par = 0
for root in ("/Game/VFX_Wind_Pack", "/Game/NiagaraExamples"):
    for ad in reg.get_assets_by_path(root, recursive=True):
        a = ad.get_asset()
        if not isinstance(a, unreal.MaterialInstanceConstant):
            continue
        path = a.get_path_name()
        changed = False
        for spv in a.get_editor_property("scalar_parameter_values"):
            pname = str(spv.get_editor_property("parameter_info").get_editor_property("name"))
            if any(k in pname.lower() for k in KEY):
                val = spv.get_editor_property("parameter_value")
                if val <= 0 or val > 500:   # deja grand ou nul: ne pas toucher
                    continue
                backup.setdefault(path, {})[pname] = val
                MEL.set_material_instance_scalar_parameter_value(a, pname, val * FACTOR)
                changed = True
                n_par += 1
        if changed:
            EAL.save_loaded_asset(a)
            n_mi += 1
say("%d instances boostees, %d parametres (x%d)" % (n_mi, n_par, int(FACTOR)))
with open(r"C:\Dev\Unreal Projects\Alkebulan_War_Game\Saved\pack_boost_backup.json", "w") as f:
    json.dump(backup, f, indent=1)
say("backup ecrit")
say("BOOST DONE")
