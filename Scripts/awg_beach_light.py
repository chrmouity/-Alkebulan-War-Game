# -*- coding: utf-8 -*-
"""Light the beach properly.

The arena was built with a 9 lux sun — dusk. Bright sand still caught enough to
read, but the fighters went to black silhouettes, which is what makes the scene
look broken. Tropical noon is what this arena needs, plus real ambient fill so
nothing sits in dead shadow.
"""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-LIGHT] " + m)


les.load_level("/Game/Maps/Arena_Beach")

for a in eas.get_all_level_actors():
    label = a.get_actor_label()

    if isinstance(a, unreal.DirectionalLight):
        c = a.light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        # Tropical midday. 9 lux was dusk; this is what actually lights skin.
        c.set_intensity(75.0)
        c.set_light_color(unreal.LinearColor(1.0, 0.97, 0.92, 1.0))
        a.set_actor_rotation(unreal.Rotator(-48.0, 25.0, 0.0), False)
        try:
            c.set_editor_property("atmosphere_sun_light", True)
            c.set_editor_property("dynamic_shadow_distance_movable_light", 12000.0)
        except Exception:
            pass
        say("%s -> 75 lux tropical sun" % label)

    elif isinstance(a, unreal.SkyLight):
        c = a.light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        try:
            # Capture live so the sky actually contributes ambient, but push the
            # capture origin high and keep the sky-distance threshold large, so
            # the fighters below are never mirrored into the dome.
            c.set_editor_property("real_time_capture", True)
            c.set_editor_property("sky_distance_threshold", 200000.0)
            c.set_editor_property("lower_hemisphere_is_black", False)
        except Exception as e:
            say("skylight props partial: %r" % e)
        c.set_intensity(3.0)
        a.set_actor_location(unreal.Vector(0.0, 0.0, 12000.0), False, False)
        say("%s -> ambient 3.0, capture origin lifted to 12000" % label)

    elif isinstance(a, unreal.ExponentialHeightFog):
        try:
            a.component.set_editor_property("fog_density", 0.004)
            a.component.set_editor_property(
                "fog_inscattering_luminance", unreal.LinearColor(0.55, 0.72, 0.85, 1.0))
        except Exception:
            pass
        say("%s -> light haze" % label)

les.save_current_level()
say("BEACH LIGHT DONE")
