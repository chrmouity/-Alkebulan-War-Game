# -*- coding: utf-8 -*-
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/Maps/Arena_Slice")
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Slice_Lumiere":
        a.light_component.set_editor_property("atmosphere_sun_light", False)
        unreal.log_warning("[AWG-FLAG] atmosphere_sun_light -> False (etat des captures claires)")
les.save_current_level()
unreal.log_warning("[AWG-FLAG] DONE")
