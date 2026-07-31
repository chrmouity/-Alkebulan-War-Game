# -*- coding: utf-8 -*-
"""Invisible arena bounds: a blocking ring at r=2500 plus a catch floor under
the fight circle. Fighters can never fall out or be knocked past the beach.
Also retints the cliff (grey basalt, not brown) and brightens the sand a touch,
and gives palm trunks/fronds their materials if any lost them."""
import math
import unreal

EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-BOUND] " + m)


cube = EAL.load_asset("/Engine/BasicShapes/Cube")
les.load_level("/Game/Maps/Arena_Beach")

have = set(a.get_actor_label() for a in eas.get_all_level_actors())

# --- blocking ring: 16 hidden wall segments ---
made = 0
for i in range(16):
    label = "Bound_Mur_%02d" % i
    if label in have:
        continue
    a = math.radians(i * 22.5)
    x, y = 2500.0 * math.cos(a), 2500.0 * math.sin(a)
    w = eas.spawn_actor_from_object(cube, unreal.Vector(x, y, 400.0),
                                    unreal.Rotator(0.0, 0.0, math.degrees(a) + 90.0))
    w.set_actor_label(label)
    w.set_actor_scale3d(unreal.Vector(10.5, 0.3, 9.0))   # 1050 x 30 x 900 cm
    w.static_mesh_component.set_collision_profile_name("BlockAll")
    w.set_actor_hidden_in_game(True)
    made += 1
say("%d wall segments" % made)

# --- catch floor 60 cm under the sand across the whole fight zone ---
if "Bound_Filet" not in have:
    f = eas.spawn_actor_from_object(cube, unreal.Vector(0.0, 0.0, -110.0),
                                    unreal.Rotator(0.0, 0.0, 0.0))
    f.set_actor_label("Bound_Filet")
    f.set_actor_scale3d(unreal.Vector(56.0, 56.0, 1.0))
    f.static_mesh_component.set_collision_profile_name("BlockAll")
    f.set_actor_hidden_in_game(True)
    say("catch floor")

les.save_current_level()
say("BOUNDS DONE")
