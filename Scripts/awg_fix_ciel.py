# -*- coding: utf-8 -*-
"""The 'aurora band' = the dusk-shadowed cliff + leftover teal waterfall planes
(their removal was in the sleep-interrupted chain). Remove the falls, raise the
sun toward zenith so the cliff face is lit, brighten the rock a touch."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-CIEL] " + m)


les.load_level("/Game/Maps/Arena_Beach")
n = 0
for a in list(eas.get_all_level_actors()):
    label = a.get_actor_label()
    if label.startswith("Beach_Fall_"):
        eas.destroy_actor(a)
        n += 1
    elif label == "Lum_Soleil":
        a.set_actor_rotation(unreal.Rotator(-62.0, 0.0, -55.0), False)
        say("soleil quasi-zenith (-62), la falaise recoit la lumiere")
say("%d plans de cascade retires" % n)
les.save_current_level()
say("CIEL FIXE")
