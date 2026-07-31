# -*- coding: utf-8 -*-
"""Reposition the island so its top sits just below the fight platform."""
import unreal

EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-FIX] " + m)


les.load_level("/Game/Maps/Arena_Sailspire")
actors = {a.get_actor_label(): a for a in eas.get_all_level_actors()}

isl = actors.get("AWG_Island")
if isl:
    origin, extent = isl.get_actor_bounds(False)
    top = origin.z + extent.z
    say("island bounds: origin.z=%.0f extent.z=%.0f top=%.0f" % (origin.z, extent.z, top))
    delta = -80.0 - top  # put the island's peak 80cm below the platform
    loc = isl.get_actor_location()
    isl.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + delta), False, False)
    origin2, extent2 = isl.get_actor_bounds(False)
    say("island moved by %.0f; new top=%.0f" % (delta, origin2.z + extent2.z))
else:
    say("AWG_Island not found!")

# Sanity: report where everything sits
for label in ("AWG_Platform", "AWG_Start_P1", "AWG_Start_P2", "AWG_Sun", "AWG_SkyLight"):
    a = actors.get(label)
    if a:
        l = a.get_actor_location()
        say("%s at (%.0f, %.0f, %.0f)" % (label, l.x, l.y, l.z))

les.save_current_level()
say("SAVED")
