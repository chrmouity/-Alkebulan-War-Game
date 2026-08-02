# -*- coding: utf-8 -*-
"""Slice fix 2 (3rd and last attempt on the black floor before stopping):
use the project's only PROVEN calibration — 75000 lux daylight — and lock
EV100 at the matching mid (floor ~11900 nits -> EV ~15.8)."""
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/Maps/Arena_Slice")
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Slice_Lumiere":
        a.light_component.set_editor_property("intensity", 75000.0)
        unreal.log_warning("[AWG-FIX2] lumiere 75000 lux (valeur prouvee du projet)")
    elif a.get_actor_label() == "Slice_Expo":
        s = a.get_editor_property("settings")
        s.set_editor_property("auto_exposure_min_brightness", 15.8)
        s.set_editor_property("auto_exposure_max_brightness", 15.8)
        a.set_editor_property("settings", s)
        unreal.log_warning("[AWG-FIX2] EV100 fige 15.8 (mid pour sol ~11900 nits)")
les.save_current_level()
unreal.log_warning("[AWG-FIX2] DONE")
