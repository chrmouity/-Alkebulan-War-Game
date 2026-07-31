# -*- coding: utf-8 -*-
"""Add the forest cliff and its countless waterfalls to the beach arena.

A wall of dark tropical green rises on one side of the bay, and water pours off
it in dozens of separate falls at different widths, heights and speeds — which
is what makes it read as "countless" rather than as a repeated prop. Each fall
is a thin plane with water scrolling down it, plus a bloom of mist where it
meets the sea.
"""
import math
import random
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

MAT_DIR = "/Game/Arena/Beach/Materials"
MAP = "/Game/Maps/Arena_Beach"


def say(m):
    unreal.log_warning("[AWG-FALLS] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


def build_forest():
    name = "M_AWG_Forest"
    mat = EAL.load_asset(MAT_DIR + "/" + name)
    if not mat:
        mat = ASSET_TOOLS.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    uv.set_editor_property("u_tiling", 26.0)
    uv.set_editor_property("v_tiling", 26.0)

    # canopy broken into clumps of light and shadow
    clump = ex(mat, unreal.MaterialExpressionNoise, -700, 0)
    clump.set_editor_property("scale", 7.0)
    clump.set_editor_property("levels", 4)
    MEL.connect_material_expressions(uv, "", clump, "Position")

    deep = ex(mat, unreal.MaterialExpressionConstant3Vector, -560, -180)
    deep.set_editor_property("constant", unreal.LinearColor(0.015, 0.075, 0.030, 1.0))
    leaf = ex(mat, unreal.MaterialExpressionConstant3Vector, -560, -60)
    leaf.set_editor_property("constant", unreal.LinearColor(0.10, 0.34, 0.13, 1.0))

    blend = ex(mat, unreal.MaterialExpressionLinearInterpolate, -360, -100)
    MEL.connect_material_expressions(deep, "", blend, "A")
    MEL.connect_material_expressions(leaf, "", blend, "B")
    MEL.connect_material_expressions(clump, "", blend, "Alpha")

    rough = ex(mat, unreal.MaterialExpressionConstant, -360, 200)
    rough.set_editor_property("r", 0.95)

    MEL.connect_material_property(blend, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("forest material ready")
    return mat


def build_waterfall():
    name = "M_AWG_Waterfall"
    mat = EAL.load_asset(MAT_DIR + "/" + name)
    if not mat:
        mat = ASSET_TOOLS.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)

    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1300, 120)
    uv.set_editor_property("u_tiling", 1.0)
    uv.set_editor_property("v_tiling", 6.0)

    # falling water: streaks racing downward, fast layer over slow layer
    fast = ex(mat, unreal.MaterialExpressionPanner, -1100, 40)
    fast.set_editor_property("speed_x", 0.0)
    fast.set_editor_property("speed_y", -2.6)
    MEL.connect_material_expressions(uv, "", fast, "Coordinate")

    slow = ex(mat, unreal.MaterialExpressionPanner, -1100, 240)
    slow.set_editor_property("speed_x", 0.0)
    slow.set_editor_property("speed_y", -1.1)
    MEL.connect_material_expressions(uv, "", slow, "Coordinate")

    n1 = ex(mat, unreal.MaterialExpressionNoise, -900, 40)
    n1.set_editor_property("scale", 14.0)
    n1.set_editor_property("levels", 2)
    MEL.connect_material_expressions(fast, "", n1, "Position")

    n2 = ex(mat, unreal.MaterialExpressionNoise, -900, 240)
    n2.set_editor_property("scale", 5.0)
    n2.set_editor_property("levels", 3)
    MEL.connect_material_expressions(slow, "", n2, "Position")

    streaks = ex(mat, unreal.MaterialExpressionMultiply, -700, 140)
    MEL.connect_material_expressions(n1, "", streaks, "A")
    MEL.connect_material_expressions(n2, "", streaks, "B")

    lift = ex(mat, unreal.MaterialExpressionMultiply, -540, 140)
    lift.set_editor_property("const_b", 1.6)
    MEL.connect_material_expressions(streaks, "", lift, "A")
    body = ex(mat, unreal.MaterialExpressionAdd, -400, 140)
    body.set_editor_property("const_b", 0.55)
    MEL.connect_material_expressions(lift, "", body, "A")

    tint = ex(mat, unreal.MaterialExpressionConstant3Vector, -540, -140)
    tint.set_editor_property("constant", unreal.LinearColor(0.72, 0.88, 0.98, 1.0))

    emissive = ex(mat, unreal.MaterialExpressionMultiply, -240, -80)
    MEL.connect_material_expressions(tint, "", emissive, "A")
    MEL.connect_material_expressions(body, "", emissive, "B")

    # thicker in the middle of the fall, feathered at the edges
    opacity = ex(mat, unreal.MaterialExpressionMultiply, -240, 300)
    opacity.set_editor_property("const_b", 0.85)
    MEL.connect_material_expressions(body, "", opacity, "A")
    op_sat = ex(mat, unreal.MaterialExpressionSaturate, -90, 300)
    MEL.connect_material_expressions(opacity, "", op_sat, "")

    MEL.connect_material_property(emissive, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(op_sat, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("waterfall material ready")
    return mat


def build(forest_mat, fall_mat):
    les.load_level(MAP)
    existing = {a.get_actor_label(): a for a in eas.get_all_level_actors()}

    def spawn(label, cls, loc, rot=unreal.Rotator(0, 0, 0)):
        if label in existing:
            return existing[label]
        a = eas.spawn_actor_from_class(cls, loc, rot)
        a.set_actor_label(label)
        return a

    cube = EAL.load_asset("/Engine/BasicShapes/Cube")
    plane = EAL.load_asset("/Engine/BasicShapes/Plane")

    # --- the cliff: a green wall across the far side of the bay ---
    CLIFF_Y = 3800.0
    cliff = spawn("Beach_Cliff", unreal.StaticMeshActor, unreal.Vector(0, CLIFF_Y, 900))
    cliff.static_mesh_component.set_static_mesh(cube)
    cliff.set_actor_scale3d(unreal.Vector(72.0, 8.0, 19.0))
    cliff.static_mesh_component.set_material(0, forest_mat)
    cliff.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)

    # a second, taller ridge behind it for depth
    ridge = spawn("Beach_Ridge", unreal.StaticMeshActor, unreal.Vector(600, CLIFF_Y + 1500, 1500))
    ridge.static_mesh_component.set_static_mesh(cube)
    ridge.set_actor_scale3d(unreal.Vector(90.0, 10.0, 31.0))
    ridge.static_mesh_component.set_material(0, forest_mat)
    ridge.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)

    # --- the falls: many, all different, so none of them reads as a copy ---
    rng = random.Random(20260731)
    made = 0
    for i in range(26):
        label = "Beach_Fall_%02d" % i
        if label in existing:
            continue
        x = rng.uniform(-3200.0, 3200.0)
        width = rng.uniform(0.5, 2.6)
        top = rng.uniform(900.0, 1750.0)
        height = top / 100.0 * rng.uniform(0.85, 1.0)
        # sit just in front of the cliff face so it is never z-fighting
        y = CLIFF_Y - 405.0 - rng.uniform(0.0, 60.0)

        fall = eas.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(x, y, top * 0.5),
            unreal.Rotator(90.0, 0.0, 0.0))
        fall.set_actor_label(label)
        fall.static_mesh_component.set_static_mesh(plane)
        fall.set_actor_scale3d(unreal.Vector(width, height, 1.0))
        fall.static_mesh_component.set_material(0, fall_mat)
        fall.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        fall.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        made += 1

        # mist where it lands
        mist = eas.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(x, y + 40.0, 20.0))
        mist.set_actor_label(label + "_Mist")
        mist.static_mesh_component.set_static_mesh(EAL.load_asset("/Engine/BasicShapes/Sphere"))
        mist.set_actor_scale3d(unreal.Vector(width * 1.6, width * 1.6, 0.5))
        mist.static_mesh_component.set_material(0, fall_mat)
        mist.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        mist.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)

    les.save_current_level()
    say("cliff + %d waterfalls placed" % made)


try:
    build(build_forest(), build_waterfall())
    say("FALLS DONE")
except Exception:
    say("failed:\n%s" % traceback.format_exc())
