# -*- coding: utf-8 -*-
import unreal
EAL = unreal.EditorAssetLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()
def say(m): unreal.log_warning("[AWG-TEX] " + m)
NAMES = ["MI_Wind_Slash_Aura", "MI_Disk", "MI_Wind_whirlwind", "MI_Impact", "MI_Wind_Panner"]
for ad in reg.get_assets_by_path("/Game/VFX_Wind_Pack", recursive=True):
    if str(ad.asset_name) in NAMES:
        mi = ad.get_asset()
        say("=== %s (parent %s)" % (mi.get_name(), mi.get_editor_property("parent").get_name()))
        for tpv in mi.get_editor_property("texture_parameter_values"):
            t = tpv.get_editor_property("parameter_value")
            say("   T %s = %s" % (tpv.get_editor_property("parameter_info").get_editor_property("name"),
                                  t.get_name() if t else "None"))
        # also parent's texture params (inherited defaults)
        par = mi.get_editor_property("parent")
        try:
            base = par.get_base_material()
            for name in unreal.MaterialEditingLibrary.get_texture_parameter_names(base):
                say("   (parent expose) %s" % name)
        except Exception as e:
            say("   parent params err %r" % e)
say("TEX DONE")
