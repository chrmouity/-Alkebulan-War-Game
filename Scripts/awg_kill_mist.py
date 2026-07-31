# -*- coding: utf-8 -*-
"""Remove the waterfall mist spheres (giant emissive blobs washing the frame)
and thin the atmospheric fog."""
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/Maps/Arena_Beach")
n = 0
for a in list(eas.get_all_level_actors()):
    label = a.get_actor_label()
    if label.endswith("_Mist"):
        eas.destroy_actor(a)
        n += 1
    elif isinstance(a, unreal.ExponentialHeightFog):
        try:
            a.component.set_editor_property("fog_density", 0.0015)
        except Exception:
            pass
les.save_current_level()
unreal.log_warning("[AWG-MIST] %d mist spheres removed, fog thinned" % n)
