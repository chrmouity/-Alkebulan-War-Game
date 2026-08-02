# -*- coding: utf-8 -*-
"""Slice fix 1: the spawned DirectionalLight defaults to Atmosphere Sun Light;
with no SkyAtmosphere in the map its lighting contribution vanishes. Turn the
flag off so the light is a plain direct light."""
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/Maps/Arena_Slice")
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Slice_Lumiere":
        c = a.light_component
        before = c.get_editor_property("atmosphere_sun_light")
        c.set_editor_property("atmosphere_sun_light", False)
        unreal.log_warning("[AWG-FIX1] atmosphere_sun_light: %s -> False" % before)
les.save_current_level()
unreal.log_warning("[AWG-FIX1] DONE")
