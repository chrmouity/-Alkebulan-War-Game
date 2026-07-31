# -*- coding: utf-8 -*-
"""Inventory Arena_Beach and purge leftover TEMPLATE actors (teleport triggers,
demo-stage platforms...) that keep snapping the fighters onto the old elevated
stage at fixed points ~(-2126,1768,1472)/(-1646,2121,2342).

Whitelist: our actors (Beach_/Lum_/Bound_ prefixes), the two valid PlayerStarts,
engine infrastructure. Everything else Blueprint/trigger/volume-ish is logged
and destroyed."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-PURGE] " + m)


KEEP_PREFIX = ("Beach_", "Lum_", "Bound_")
_names = ["WorldSettings", "Brush", "LevelBounds", "PostProcessVolume",
          "PlayerStart", "WorldDataLayers", "AbstractNavData", "NavigationData",
          "GameModeBase", "GameStateBase", "PlayerController", "HUD",
          "PlayerCameraManager", "Pawn", "Character"]
KEEP_CLASSES = tuple(getattr(unreal, n) for n in _names if hasattr(unreal, n))

les.load_level("/Game/Maps/Arena_Beach")
doomed = []
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    cls = type(a).__name__
    loc = a.get_actor_location()
    keep = label.startswith(KEEP_PREFIX) or isinstance(a, KEEP_CLASSES)
    say("%-42s %-28s (%.0f %.0f %.0f) %s"
        % (label[:42], cls[:28], loc.x, loc.y, loc.z, "KEEP" if keep else "PURGE"))
    if not keep:
        doomed.append(a)

for a in doomed:
    eas.destroy_actor(a)
say("%d template actors purged" % len(doomed))
les.save_current_level()
say("PURGE DONE")
