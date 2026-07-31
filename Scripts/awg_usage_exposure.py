# -*- coding: utf-8 -*-
"""Two renderer-level fixes found from the latest screenshot.

1. Usage flags. The powers are skeletal meshes now, and in -game a material
   without bUsedWithSkeletalMesh silently falls back to the flat grey default —
   which is why the apparitions render as lit stone instead of glowing energy.

2. Exposure. The project ships with auto-exposure disabled, so a 75 lux sun
   tone-maps to a dull mid-grey. An unbound post-process volume with a fixed
   exposure bias brings the beach to actual daylight.
"""
import unreal

EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-EXPO] " + m)


# ---- 1. materials usable on skeletal meshes ----
for path in ("/Game/FX/Materials/M_AWG_EnergyV2",
             "/Game/FX/Materials/M_AWG_Energy",
             "/Game/Arena/Beach/Materials/M_AWG_Waterfall"):
    mat = EAL.load_asset(path)
    if not mat:
        say("missing %s" % path)
        continue
    changed = []
    for prop in ("used_with_skeletal_mesh", "used_with_morph_targets"):
        try:
            if not mat.get_editor_property(prop):
                mat.set_editor_property(prop, True)
                changed.append(prop)
        except Exception as e:
            say("   %s: %r" % (prop, e))
    if changed:
        unreal.MaterialEditingLibrary.recompile_material(mat)
        EAL.save_loaded_asset(mat)
    say("%s -> %s" % (path.rsplit("/", 1)[-1], changed if changed else "already flagged"))

# ---- 2. daylight exposure on the beach ----
les.load_level("/Game/Maps/Arena_Beach")
existing = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
if "Beach_Exposure" not in existing:
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_actor_label("Beach_Exposure")
else:
    ppv = existing["Beach_Exposure"]

ppv.set_editor_property("unbound", True)
settings = ppv.get_editor_property("settings")
settings.set_editor_property("override_auto_exposure_bias", True)
settings.set_editor_property("auto_exposure_bias", 2.4)
settings.set_editor_property("override_auto_exposure_method", True)
settings.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
ppv.set_editor_property("settings", settings)
say("exposure volume set: manual, bias +2.4")

les.save_current_level()
say("EXPO DONE")
