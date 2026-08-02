# -*- coding: utf-8 -*-
"""Restore the PROVEN lighting on both arenas: 75000 lux + histogram EV100
locked 15.8 (the only config that ever lit floor+fighters, slice3 evidence)."""
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

def say(m):
    unreal.log_warning("[AWG-PROUVE] " + m)

for level in ("/Game/Maps/Arena_Slice", "/Game/Maps/Arena_Beach"):
    les.load_level(level)
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.DirectionalLight):
            a.light_component.set_editor_property("intensity", 75000.0)
        elif isinstance(a, unreal.PostProcessVolume):
            s = a.get_editor_property("settings")
            s.set_editor_property("override_auto_exposure_method", True)
            s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
            s.set_editor_property("override_auto_exposure_min_brightness", True)
            s.set_editor_property("auto_exposure_min_brightness", 15.8)
            s.set_editor_property("override_auto_exposure_max_brightness", True)
            s.set_editor_property("auto_exposure_max_brightness", 15.8)
            s.set_editor_property("override_auto_exposure_bias", True)
            s.set_editor_property("auto_exposure_bias", 0.0)
            s.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
            s.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
            a.set_editor_property("settings", s)
    say(level + " -> 75000 lux / EV 15.8")
    les.save_current_level()
say("PROUVE DONE")
