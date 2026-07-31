# -*- coding: utf-8 -*-
"""Session A: duplicate the template map and save it. Nothing else."""
import unreal

EAL = unreal.EditorAssetLibrary
SRC = "/Game/ThirdPerson/Lvl_ThirdPerson"
DST = "/Game/Maps/Arena_Battle"

if EAL.does_asset_exist(DST):
    unreal.log_warning("[AWG-DUP] already exists")
else:
    ok = EAL.duplicate_asset(SRC, DST)
    saved = EAL.save_asset(DST, only_if_is_dirty=False)
    unreal.log_warning("[AWG-DUP] duplicate=%s save=%s" % (ok is not None, saved))
