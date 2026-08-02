# -*- coding: utf-8 -*-
"""Storm-style sky rig for the slice (deterministic, no physical atmosphere):
 - remove SkyAtmosphere (it veiled the whole scene) and the realtime SkyLight
 - toon sky DOME: giant sphere, unlit emissive vertical gradient (azure->zenith)
 - fill directional light (no shadows) so characters' shadow side stays readable
"""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-CIEL2] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


P = "/Game/FX/Materials/M_AWG_CielToon"
if not EAL.does_asset_exist(P):
    mat = ASSET_TOOLS.create_asset("M_AWG_CielToon", "/Game/FX/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    horizon = ex(mat, unreal.MaterialExpressionVectorParameter, -700, -80)
    horizon.set_editor_property("parameter_name", "Horizon")
    horizon.set_editor_property("default_value", unreal.LinearColor(0.55, 0.78, 0.95, 1.0))
    zenith = ex(mat, unreal.MaterialExpressionVectorParameter, -700, 80)
    zenith.set_editor_property("parameter_name", "Zenith")
    zenith.set_editor_property("default_value", unreal.LinearColor(0.10, 0.35, 0.80, 1.0))
    nits = ex(mat, unreal.MaterialExpressionScalarParameter, -700, 220)
    nits.set_editor_property("parameter_name", "Nits")
    nits.set_editor_property("default_value", 9000.0)
    wp = ex(mat, unreal.MaterialExpressionWorldPosition, -700, 340)
    zmask = ex(mat, unreal.MaterialExpressionComponentMask, -560, 340)
    zmask.set_editor_property("r", False)
    zmask.set_editor_property("g", False)
    zmask.set_editor_property("b", True)
    zmask.set_editor_property("a", False)
    MEL.connect_material_expressions(wp, "", zmask, "")
    zdiv = ex(mat, unreal.MaterialExpressionMultiply, -430, 340)
    zdiv.set_editor_property("const_b", 0.000045)
    MEL.connect_material_expressions(zmask, "", zdiv, "A")
    zsat = ex(mat, unreal.MaterialExpressionSaturate, -310, 340)
    MEL.connect_material_expressions(zdiv, "", zsat, "")
    grad = ex(mat, unreal.MaterialExpressionLinearInterpolate, -190, 60)
    MEL.connect_material_expressions(horizon, "", grad, "A")
    MEL.connect_material_expressions(zenith, "", grad, "B")
    MEL.connect_material_expressions(zsat, "", grad, "Alpha")
    em = ex(mat, unreal.MaterialExpressionMultiply, -60, 120)
    MEL.connect_material_expressions(grad, "", em, "A")
    MEL.connect_material_expressions(nits, "", em, "B")
    MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_CielToon cree")

ciel = EAL.load_asset(P)
sphere = EAL.load_asset("/Engine/BasicShapes/Sphere")
les.load_level("/Game/Maps/Arena_Slice")
have = set()
for a in list(eas.get_all_level_actors()):
    label = a.get_actor_label()
    have.add(label)
    if label in ("Slice_Atmo", "Slice_SkyLight"):
        eas.destroy_actor(a)
        say("supprime " + label)
if "Slice_Dome" not in have:
    d = eas.spawn_actor_from_object(sphere, unreal.Vector(0, 0, 0),
                                    unreal.Rotator(0, 0, 0))
    d.set_actor_label("Slice_Dome")
    d.set_actor_scale3d(unreal.Vector(900.0, 900.0, 900.0))
    d.static_mesh_component.set_material(0, ciel)
    d.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    d.static_mesh_component.set_cast_shadow(False)
    say("dome de ciel toon pose (r=450 m)")
if "Slice_Fill" not in have:
    f = eas.spawn_actor_from_class(unreal.DirectionalLight,
                                   unreal.Vector(0, 0, 600),
                                   unreal.Rotator(0.0, -22.0, 140.0))  # roll,pitch,yaw
    f.set_actor_label("Slice_Fill")
    c = f.light_component
    c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity", 9000.0)
    c.set_editor_property("atmosphere_sun_light", False)
    c.set_editor_property("cast_shadows", False)
    c.set_editor_property("light_color", unreal.Color(190, 210, 255, 255))
    say("fill light 9000 lux sans ombres (debouchage personnages)")
les.save_current_level()
say("CIEL2 DONE")
