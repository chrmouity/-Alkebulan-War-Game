# -*- coding: utf-8 -*-
"""Hunt the template's aurora night-sky: list EVERY mesh actor with its mesh
name, then destroy anything sky-ish that is not ours. The SkyAtmosphere
(Lum_*) must remain the only sky."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-SKY] " + m)


les.load_level("/Game/Maps/Arena_Beach")
SKYWORDS = ("sky", "aurora", "dome", "hdri", "backdrop", "sphere", "stars",
            "night", "nebula", "bp_")
doomed = []
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    cls = type(a).__name__
    meshname = ""
    try:
        c = a.get_editor_property("static_mesh_component")
        m = c.static_mesh if c else None
        meshname = m.get_name() if m else ""
    except Exception:
        pass
    text = (label + " " + cls + " " + meshname).lower()
    hit = any(w in text for w in SKYWORDS)
    if hit and not label.startswith(("Lum_", "Beach_", "Bound_")):
        doomed.append(a)
        say("PURGE  %-34s %-24s mesh=%s" % (label[:34], cls[:24], meshname[:30]))
    elif "sphere" in meshname.lower() or hit:
        say("KEEP?  %-34s %-24s mesh=%s" % (label[:34], cls[:24], meshname[:30]))

for a in doomed:
    eas.destroy_actor(a)
say("%d actors sky purges" % len(doomed))
les.save_current_level()
say("SKY HUNT DONE")
