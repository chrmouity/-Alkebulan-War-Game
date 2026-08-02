# -*- coding: utf-8 -*-
"""Toon clouds: big flat white cards drifting high over the beach — the sky
gets life without volumetrics (SM5-friendly, Storm-style flats)."""
import math
import random
import unreal

random.seed(31)
EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-NUAGE] " + m)


MI = "/Game/Arena/Beach/Materials/MI_AWG_Nuage"
if not EAL.does_asset_exist(MI):
    parent = EAL.load_asset("/Game/FX/Materials/M_AWG_ToonFXV1")
    foam = EAL.load_asset("/Game/FX/Textures/T_FoamShapes")
    f = unreal.MaterialInstanceConstantFactoryNew()
    mi = ASSET_TOOLS.create_asset("MI_AWG_Nuage", "/Game/Arena/Beach/Materials",
                                  unreal.MaterialInstanceConstant, f)
    mi.set_editor_property("parent", parent)
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
        mi, "Color", unreal.LinearColor(0.96, 0.97, 1.0, 1.0))
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
        mi, "Opacity", 0.85)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
        mi, "FlowSpeed", 0.008)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
        mi, "EmissiveNits", 12000.0)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
        mi, "UVTile", 0.45)
    if foam:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(
            mi, "PatternTex", foam)
    EAL.save_loaded_asset(mi)
    say("MI_AWG_Nuage cree")

mi = EAL.load_asset(MI)
plane = EAL.load_asset("/Engine/BasicShapes/Plane")
les.load_level("/Game/Maps/Arena_Beach")
have = set(a.get_actor_label() for a in eas.get_all_level_actors())
n = 0
for i in range(7):
    label = "Ciel_Nuage_%02d" % i
    if label in have:
        continue
    a = math.radians(random.uniform(0, 360))
    r = random.uniform(6000, 22000)
    act = eas.spawn_actor_from_object(plane,
        unreal.Vector(r * math.cos(a), r * math.sin(a), random.uniform(7500, 11000)),
        unreal.Rotator(0.0, 0.0, random.uniform(0, 360)))   # (roll,pitch,yaw)!
    act.set_actor_label(label)
    s = random.uniform(28.0, 60.0)
    act.set_actor_scale3d(unreal.Vector(s, s * random.uniform(0.5, 0.8), 1.0))
    act.static_mesh_component.set_material(0, mi)
    act.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    act.static_mesh_component.set_cast_shadow(False)
    n += 1
say("%d nuages poses" % n)
les.save_current_level()
say("NUAGES DONE")
