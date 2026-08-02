# -*- coding: utf-8 -*-
"""Separate session: fully load every KW anim like the game would, and report.
If one is corrupt it dies HERE, named, not in the player's hands."""
import unreal
reg = unreal.AssetRegistryHelpers.get_asset_registry()
n_ok = 0
for ad in reg.get_assets_by_path("/Game", recursive=True):
    nm = str(ad.asset_name)
    if nm.startswith(("KWM_", "KWP_")):
        unreal.log_warning("[AWG-VERIF] charge %s ..." % str(ad.package_name))
        a = unreal.load_asset(str(ad.package_name))
        if isinstance(a, unreal.AnimSequence):
            unreal.log_warning("[AWG-VERIF]   OK %.2fs" % a.get_play_length())
            n_ok += 1
unreal.log_warning("[AWG-VERIF] %d anims chargees sans erreur" % n_ok)
