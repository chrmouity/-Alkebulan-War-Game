# -*- coding: utf-8 -*-
"""Beach_Exposure PPV -> unbound: the select-screen camera sits outside its
box and rendered with default (dim) exposure. One exposure for the whole map."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/Maps/Arena_Beach")
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.PostProcessVolume):
        a.set_editor_property("unbound", True)
        unreal.log_warning("[AWG-PPV] %s -> unbound" % a.get_actor_label())
les.save_current_level()
unreal.log_warning("[AWG-PPV] DONE")
