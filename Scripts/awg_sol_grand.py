# -*- coding: utf-8 -*-
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/Maps/Arena_Slice")
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Slice_Sol":
        a.set_actor_scale3d(unreal.Vector(220.0, 220.0, 1.0))
        unreal.log_warning("[AWG-SOL] plateforme 220x220 m (le duel ne la quitte plus)")
les.save_current_level()
unreal.log_warning("[AWG-SOL] DONE")
