# -*- coding: utf-8 -*-
"""Make all arena lights fully dynamic (movable) so nothing needs baked lighting.
Required because the game runs in SM5 (no Lumen) and lighting was never built."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-LIGHT] " + m)


les.load_level("/Game/Maps/Arena_Sailspire")
actors = {a.get_actor_label(): a for a in eas.get_all_level_actors()}

sun = actors.get("AWG_Sun")
if sun:
    sun.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sun.light_component.set_intensity(6.0)
    say("sun -> movable, intensity 6")

sky = actors.get("AWG_SkyLight")
if sky:
    sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    try:
        sky.light_component.set_editor_property("real_time_capture", True)
    except Exception:
        pass
    sky.light_component.set_intensity(1.5)
    say("skylight -> movable, realtime, intensity 1.5")

fog = actors.get("AWG_Fog")
if fog:
    fog.component.set_editor_property("fog_density", 0.005)
    say("fog thinned")

# Static meshes: force no lightmap dependency issues by ensuring they're fine
# with dynamic lighting (nothing to do; static meshes accept movable lights).

les.save_current_level()
say("SAVED")
