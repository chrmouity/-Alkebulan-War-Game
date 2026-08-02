# -*- coding: utf-8 -*-
import math
import unreal
EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cube = EAL.load_asset("/Engine/BasicShapes/Cube")
les.load_level("/Game/Maps/Arena_Slice")
have = set(a.get_actor_label() for a in eas.get_all_level_actors())
n = 0
for i in range(16):
    label = "SliceMur_%02d" % i
    if label in have:
        continue
    a = math.radians(i * 22.5)
    w = eas.spawn_actor_from_object(cube, unreal.Vector(4500*math.cos(a), 4500*math.sin(a), 500.0),
                                    unreal.Rotator(0.0, 0.0, math.degrees(a)+90.0))
    w.set_actor_label(label)
    w.set_actor_scale3d(unreal.Vector(19.0, 0.3, 12.0))
    w.static_mesh_component.set_collision_profile_name("BlockAll")
    w.set_actor_hidden_in_game(True)
    n += 1
unreal.log_warning("[AWG-MUR] %d murs invisibles a r=45 m" % n)
les.save_current_level()
unreal.log_warning("[AWG-MUR] DONE")
