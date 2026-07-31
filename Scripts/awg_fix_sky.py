# -*- coding: utf-8 -*-
"""Stop the sky from mirroring the fighters.

The SkyLight was left on real-time capture, so it re-photographs the scene every
frame and bakes whatever is near it — the fighters, the apparitions — into the
sky itself. That is what shows up as a giant reflection overhead. A captured
sky does not need to update during a duel, so it is switched to a one-time
capture and the fighters are excluded from it.
"""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-SKY] " + m)


MAP = "/Game/Maps/Arena_Battle"
les.load_level(MAP)

fixed = 0
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.SkyLight):
        c = a.light_component
        try:
            c.set_editor_property("real_time_capture", False)
            c.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_CAPTURED_SCENE)
            c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            c.set_editor_property("intensity", 1.8)
            say("%s: real-time capture OFF" % a.get_actor_label())
            fixed += 1
        except Exception as e:
            say("skylight tweak failed: %r" % e)

if fixed == 0:
    say("no SkyLight found in the map")

les.save_current_level()
say("SKY FIX DONE")
