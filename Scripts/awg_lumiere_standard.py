# -*- coding: utf-8 -*-
"""Standard-scale lighting for both arenas: the free packs (and every stock
asset) are authored for Unreal's default exposure. Sun ~8, PPV exposure
overrides cleared, fixed exposure via ini. Storm-style: deterministic light."""
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

def say(m):
    unreal.log_warning("[AWG-STD] " + m)

for level in ("/Game/Maps/Arena_Slice", "/Game/Maps/Arena_Beach"):
    les.load_level(level)
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.DirectionalLight):
            a.light_component.set_editor_property("intensity", 8.0)
            say("%s %s -> 8 lux std" % (level.split('/')[-1], a.get_actor_label()))
        elif isinstance(a, unreal.SkyLight):
            try:
                a.light_component.set_editor_property("intensity", 1.0)
            except Exception:
                pass
        elif isinstance(a, unreal.PostProcessVolume):
            s = a.get_editor_property("settings")
            for prop in ("override_auto_exposure_method",
                         "override_auto_exposure_min_brightness",
                         "override_auto_exposure_max_brightness",
                         "override_auto_exposure_bias",
                         "override_auto_exposure_apply_physical_camera_exposure"):
                s.set_editor_property(prop, False)
            a.set_editor_property("settings", s)
            say("%s %s: overrides exposition effaces" % (level.split('/')[-1], a.get_actor_label()))
    les.save_current_level()
say("STD DONE")
