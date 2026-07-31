# -*- coding: utf-8 -*-
"""Rebuild the physical lighting stack (labels Lum_* so level cleanups never
touch it again). Tropical daylight, real units, Iris Xe: everything Movable.
Must run WITH GPU: the sky capture crashes under -nullrhi."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-LUM] " + m)


les.load_level("/Game/Maps/Arena_Beach")

have = {}
for a in eas.get_all_level_actors():
    have[a.get_actor_label()] = a
    if isinstance(a, (unreal.DirectionalLight, unreal.SkyLight,
                      unreal.SkyAtmosphere, unreal.ExponentialHeightFog)):
        say("existing: %s (%s)" % (a.get_actor_label(), type(a).__name__))

if "Lum_Soleil" not in have:
    sun = eas.spawn_actor_from_class(unreal.DirectionalLight,
                                     unreal.Vector(0, 0, 8000),
                                     unreal.Rotator(-50.0, 0.0, 35.0))
    sun.set_actor_label("Lum_Soleil")
    c = sun.light_component
    c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity", 75000.0)          # tropical noon, lux
    c.set_editor_property("light_color", unreal.Color(255, 249, 235, 255))
    c.set_editor_property("atmosphere_sun_light", True)
    say("Lum_Soleil 75000 lux")

if "Lum_Atmosphere" not in have:
    atm = eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    atm.set_actor_label("Lum_Atmosphere")
    say("Lum_Atmosphere")

if "Lum_SkyLight" not in have:
    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500))
    sky.set_actor_label("Lum_SkyLight")
    c = sky.light_component
    c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("real_time_capture", True)
    say("Lum_SkyLight realtime capture")

if "Lum_Brume" not in have:
    fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    fog.set_actor_label("Lum_Brume")
    fog.component.set_editor_property("fog_density", 0.0015)
    say("Lum_Brume 0.0015")

les.save_current_level()
say("RELIGHT DONE")
