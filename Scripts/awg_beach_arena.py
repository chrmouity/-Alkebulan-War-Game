# -*- coding: utf-8 -*-
"""Build the tropical African beach arena: flat white sand ringed by blue water
that drifts through pink.

Replaces the grey template box. Two materials are authored here rather than
imported, so there is nothing to download:

  M_AWG_Sand   - warm white sand, broken up with noise so it is not a flat slab
  M_AWG_Ocean  - blue water whose hue washes toward pink in slow patches, with
                 two scrolling normal-ish noise layers for surface movement

The fighting surface stays perfectly flat, as asked, so nothing interferes with
the duel.
"""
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
    unreal.log_warning("[AWG-BEACH] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


# ---------------------------------------------------------------- sand
def build_sand():
    path = MAT_DIR + "/M_AWG_Sand"
    mat = EAL.load_asset(path)
    if not mat:
        mat = ASSET_TOOLS.create_asset("M_AWG_Sand", MAT_DIR, unreal.Material,
                                       unreal.MaterialFactoryNew())
    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    uv.set_editor_property("u_tiling", 34.0)
    uv.set_editor_property("v_tiling", 34.0)

    grain = ex(mat, unreal.MaterialExpressionNoise, -700, 0)
    grain.set_editor_property("scale", 18.0)
    grain.set_editor_property("levels", 3)
    MEL.connect_material_expressions(uv, "", grain, "Position")

    # pale cream to bright white, so the surface has variation without pattern
    dark = ex(mat, unreal.MaterialExpressionConstant3Vector, -560, -160)
    dark.set_editor_property("constant", unreal.LinearColor(0.78, 0.72, 0.60, 1.0))
    light = ex(mat, unreal.MaterialExpressionConstant3Vector, -560, -40)
    light.set_editor_property("constant", unreal.LinearColor(0.97, 0.95, 0.88, 1.0))

    blend = ex(mat, unreal.MaterialExpressionLinearInterpolate, -360, -80)
    MEL.connect_material_expressions(dark, "", blend, "A")
    MEL.connect_material_expressions(light, "", blend, "B")
    MEL.connect_material_expressions(grain, "", blend, "Alpha")

    rough = ex(mat, unreal.MaterialExpressionConstant, -360, 200)
    rough.set_editor_property("r", 0.92)

    MEL.connect_material_property(blend, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("sand material ready")
    return mat


# ---------------------------------------------------------------- ocean
def build_ocean():
    path = MAT_DIR + "/M_AWG_Ocean"
    mat = EAL.load_asset(path)
    if not mat:
        mat = ASSET_TOOLS.create_asset("M_AWG_Ocean", MAT_DIR, unreal.Material,
                                       unreal.MaterialFactoryNew())
    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1500, 200)
    uv.set_editor_property("u_tiling", 9.0)
    uv.set_editor_property("v_tiling", 9.0)

    # two swell layers drifting against each other
    pan1 = ex(mat, unreal.MaterialExpressionPanner, -1300, 120)
    pan1.set_editor_property("speed_x", 0.012)
    pan1.set_editor_property("speed_y", 0.020)
    MEL.connect_material_expressions(uv, "", pan1, "Coordinate")

    pan2 = ex(mat, unreal.MaterialExpressionPanner, -1300, 320)
    pan2.set_editor_property("speed_x", -0.017)
    pan2.set_editor_property("speed_y", 0.009)
    MEL.connect_material_expressions(uv, "", pan2, "Coordinate")

    w1 = ex(mat, unreal.MaterialExpressionNoise, -1100, 120)
    w1.set_editor_property("scale", 3.0)
    w1.set_editor_property("levels", 3)
    MEL.connect_material_expressions(pan1, "", w1, "Position")

    w2 = ex(mat, unreal.MaterialExpressionNoise, -1100, 320)
    w2.set_editor_property("scale", 9.0)
    w2.set_editor_property("levels", 2)
    MEL.connect_material_expressions(pan2, "", w2, "Position")

    swell = ex(mat, unreal.MaterialExpressionMultiply, -900, 220)
    MEL.connect_material_expressions(w1, "", swell, "A")
    MEL.connect_material_expressions(w2, "", swell, "B")

    # --- the pink wash: slow patches, not a global tint ---
    pan3 = ex(mat, unreal.MaterialExpressionPanner, -1300, 540)
    pan3.set_editor_property("speed_x", 0.004)
    pan3.set_editor_property("speed_y", -0.006)
    MEL.connect_material_expressions(uv, "", pan3, "Coordinate")

    patch = ex(mat, unreal.MaterialExpressionNoise, -1100, 540)
    patch.set_editor_property("scale", 0.8)      # broad, lazy blobs
    patch.set_editor_property("levels", 2)
    MEL.connect_material_expressions(pan3, "", patch, "Position")

    # tighten the blobs so the pink appears here and there, not everywhere
    patch_sharp = ex(mat, unreal.MaterialExpressionPower, -900, 540)
    patch_sharp.set_editor_property("const_exponent", 3.0)
    MEL.connect_material_expressions(patch, "", patch_sharp, "Base")

    blue = ex(mat, unreal.MaterialExpressionConstant3Vector, -900, -180)
    blue.set_editor_property("constant", unreal.LinearColor(0.02, 0.30, 0.62, 1.0))
    pink = ex(mat, unreal.MaterialExpressionConstant3Vector, -900, -60)
    pink.set_editor_property("constant", unreal.LinearColor(0.85, 0.32, 0.52, 1.0))

    hue = ex(mat, unreal.MaterialExpressionLinearInterpolate, -700, -120)
    MEL.connect_material_expressions(blue, "", hue, "A")
    MEL.connect_material_expressions(pink, "", hue, "B")
    MEL.connect_material_expressions(patch_sharp, "", hue, "Alpha")

    # swell lightens the crests
    lit = ex(mat, unreal.MaterialExpressionMultiply, -520, 40)
    lit.set_editor_property("const_b", 0.55)
    MEL.connect_material_expressions(swell, "", lit, "A")
    lift = ex(mat, unreal.MaterialExpressionAdd, -380, 40)
    lift.set_editor_property("const_b", 0.75)
    MEL.connect_material_expressions(lit, "", lift, "A")

    base = ex(mat, unreal.MaterialExpressionMultiply, -220, -80)
    MEL.connect_material_expressions(hue, "", base, "A")
    MEL.connect_material_expressions(lift, "", base, "B")

    rough = ex(mat, unreal.MaterialExpressionMultiply, -380, 300)
    rough.set_editor_property("const_b", 0.14)
    MEL.connect_material_expressions(swell, "", rough, "A")
    rough_base = ex(mat, unreal.MaterialExpressionAdd, -220, 300)
    rough_base.set_editor_property("const_b", 0.06)
    MEL.connect_material_expressions(rough, "", rough_base, "A")

    spec = ex(mat, unreal.MaterialExpressionConstant, -220, 420)
    spec.set_editor_property("r", 1.0)

    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(rough_base, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("ocean material ready (blue washing through pink)")
    return mat


# ---------------------------------------------------------------- map
def build_map(sand_mat, ocean_mat):
    if EAL.does_asset_exist(MAP):
        les.load_level(MAP)
    else:
        les.new_level(MAP)

    existing = {a.get_actor_label(): a for a in eas.get_all_level_actors()}

    def spawn(label, cls, loc, rot=unreal.Rotator(0, 0, 0)):
        if label in existing:
            return existing[label]
        a = eas.spawn_actor_from_class(cls, loc, rot)
        a.set_actor_label(label)
        return a

    plane = EAL.load_asset("/Engine/BasicShapes/Plane")
    cyl = EAL.load_asset("/Engine/BasicShapes/Cylinder")

    # --- the ocean: a very large flat plane, sitting just below the sand ---
    ocean = spawn("Beach_Ocean", unreal.StaticMeshActor, unreal.Vector(0, 0, -14))
    ocean.static_mesh_component.set_static_mesh(plane)
    ocean.set_actor_scale3d(unreal.Vector(420.0, 420.0, 1.0))
    ocean.static_mesh_component.set_material(0, ocean_mat)
    ocean.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)

    # --- the sand: a wide flat disc the duel happens on ---
    sand = spawn("Beach_Sand", unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    sand.static_mesh_component.set_static_mesh(cyl)
    sand.set_actor_scale3d(unreal.Vector(46.0, 46.0, 0.06))
    sand.static_mesh_component.set_material(0, sand_mat)
    sand.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)

    # --- light: high tropical sun, warm ---
    sun = spawn("Beach_Sun", unreal.DirectionalLight, unreal.Vector(0, 0, 2600),
                unreal.Rotator(-52, 30, 0))
    sun.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sun.light_component.set_intensity(9.0)
    sun.light_component.set_light_color(unreal.LinearColor(1.0, 0.96, 0.88, 1.0))
    try:
        sun.light_component.set_editor_property("atmosphere_sun_light", True)
    except Exception:
        pass

    spawn("Beach_Atmosphere", unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))

    sky = spawn("Beach_SkyLight", unreal.SkyLight, unreal.Vector(0, 0, 900))
    sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    # Real-time capture is what smeared the fighters across the sky before.
    try:
        sky.light_component.set_editor_property("real_time_capture", False)
        sky.light_component.set_editor_property(
            "source_type", unreal.SkyLightSourceType.SLS_CAPTURED_SCENE)
    except Exception:
        pass
    sky.light_component.set_intensity(2.2)

    fog = spawn("Beach_Fog", unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    try:
        fog.component.set_editor_property("fog_density", 0.006)
        fog.component.set_editor_property("fog_inscattering_luminance",
                                          unreal.LinearColor(0.35, 0.55, 0.7, 1.0))
    except Exception:
        pass

    # --- duel spawns, facing each other on the flat sand ---
    spawn("AWG_Start_P1", unreal.PlayerStart, unreal.Vector(-420, 0, 120))
    spawn("AWG_Start_P2", unreal.PlayerStart, unreal.Vector(420, 0, 120),
          unreal.Rotator(0, 180, 0))

    les.save_current_level()
    labels = sorted(a.get_actor_label() for a in eas.get_all_level_actors())
    say("map saved with: %s" % ", ".join(labels))


try:
    sand_mat = build_sand()
    ocean_mat = build_ocean()
    build_map(sand_mat, ocean_mat)
    say("BEACH ARENA DONE")
except Exception:
    say("failed:\n%s" % traceback.format_exc())
