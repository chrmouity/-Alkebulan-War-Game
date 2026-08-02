# -*- coding: utf-8 -*-
"""Ground truth: what is REALLY in the saved Arena_Beach — sun rotation,
ocean scale, every light/sky actor, and any actor whose label suggests sky."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-VRAI] " + m)


les.load_level("/Game/Maps/Arena_Slice")
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    cls = type(a).__name__
    if (isinstance(a, (unreal.DirectionalLight, unreal.SkyLight, unreal.SkyAtmosphere,
                       unreal.ExponentialHeightFog, unreal.PostProcessVolume))
            or label in ("Beach_Ocean", "Beach_Terrain", "Beach_Falaise")
            or "sky" in (label + cls).lower()):
        loc = a.get_actor_location()
        rot = a.get_actor_rotation()
        s = a.get_actor_scale3d()
        say("%-22s %-22s loc(%.0f %.0f %.0f) rot(%.0f %.0f %.0f) scale(%.2f %.2f %.2f)"
            % (label[:22], cls[:22], loc.x, loc.y, loc.z,
               rot.pitch, rot.yaw, rot.roll, s.x, s.y, s.z))
say("VERITE DONE")
