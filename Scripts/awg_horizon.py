# -*- coding: utf-8 -*-
"""Open the horizon: the cliff walls off the whole sky from the duel camera.
Lower it (x0.62) and push it back (x1.30), then re-seat the falls into the
scaled cliff's channels. Sky and daylight finally frame the fight."""
import math
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-HRZN] " + m)


les.load_level("/Game/Maps/Arena_Beach")
falls = []
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    if label == "Beach_Falaise":
        a.set_actor_scale3d(unreal.Vector(1.30, 1.30, 0.62))
        say("falaise abaissee et reculee")
    elif label.startswith("Beach_Fall_"):
        falls.append(a)

# channels of the SCALED cliff: r = 6420*1.30, heights * 0.62
CY = -4600.0 * 1.30
R = 6420.0 * 1.30
k = 0
for i in range(5, 15):
    a_deg = (90.0 + 360.0 * i) / 13.0
    if not (125.0 <= a_deg <= 415.0):
        continue
    for wide, (dz, dh, ddeg) in enumerate([(1020.0, 20.5, 0.0), (780.0, 15.5, 3.2)]):
        if k >= len(falls):
            break
        a = math.radians(a_deg + ddeg)
        f = falls[k]
        f.set_actor_location(unreal.Vector(R * math.cos(a), R * math.sin(a) + CY, dz), False, False)
        f.set_actor_rotation(unreal.Rotator(-90.0, a_deg + 180.0 + ddeg, 0.0), False)
        s = f.get_actor_scale3d()
        f.set_actor_scale3d(unreal.Vector(s.x, dh, 1.0))
        k += 1
say("%d falls re-seated" % k)
les.save_current_level()
say("HORIZON DONE")
