# -*- coding: utf-8 -*-
"""Tropical daylight back: sun higher (-48), still over the ocean side."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/Maps/Arena_Beach")
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Lum_Soleil":
        a.set_actor_rotation(unreal.Rotator(-48.0, 0.0, -80.0), False)
        unreal.log_warning("[AWG-SUN] soleil -48 / -80: midi tropical sur l'ocean")
les.save_current_level()
unreal.log_warning("[AWG-SUN] DONE")
