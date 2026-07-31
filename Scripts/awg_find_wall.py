# -*- coding: utf-8 -*-
"""Which actor is the giant rock wall? List every visible actor whose world
bounds are huge or whose top exceeds 25 m."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-WALL] " + m)


les.load_level("/Game/Maps/Arena_Beach")
for a in eas.get_all_level_actors():
    try:
        o, ext = a.get_actor_bounds(False)
    except Exception:
        continue
    top = o.z + ext.z
    span = max(ext.x, ext.y) * 2.0
    if top > 2500.0 or span > 20000.0:
        loc = a.get_actor_location()
        s = a.get_actor_scale3d()
        say("%-28s %-22s loc(%.0f %.0f %.0f) scale(%.2f %.2f %.2f) top=%.0fm span=%.0fm"
            % (a.get_actor_label()[:28], type(a).__name__[:22],
               loc.x, loc.y, loc.z, s.x, s.y, s.z, top / 100.0, span / 100.0))
say("WALL SCAN DONE")
