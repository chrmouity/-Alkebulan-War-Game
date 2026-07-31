# -*- coding: utf-8 -*-
"""The Blender FBX exports applied unit scale twice: every decor asset came in
x100 (terrain 12 km, cliff 29 km, palms 1 km). Scale the ACTORS by 0.01 so the
world matches the fighters. Falls were already placed in real metres."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-SCALE] " + m)


les.load_level("/Game/Maps/Arena_Beach")
n = 0
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    if (label in ("Beach_Terrain", "Beach_Falaise")
            or label.startswith("Beach_Palmier")
            or label.startswith("Beach_Rocher")):
        s = a.get_actor_scale3d()
        if s.x > 0.5:   # only the x100 victims, never re-shrink twice
            a.set_actor_scale3d(unreal.Vector(s.x * 0.01, s.y * 0.01, s.z * 0.01))
            n += 1
say("%d acteurs remis a l'echelle reelle" % n)

# sanity report
for a in eas.get_all_level_actors():
    if a.get_actor_label() in ("Beach_Terrain", "Beach_Falaise"):
        o, ext = a.get_actor_bounds(False)
        say("%s: top=%.1fm span=%.0fm" % (a.get_actor_label(),
            (o.z + ext.z) / 100.0, max(ext.x, ext.y) * 2 / 100.0))
les.save_current_level()
say("SCALE FIX DONE")
