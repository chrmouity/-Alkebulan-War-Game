# -*- coding: utf-8 -*-
"""Physical lighting pass.

This project runs with the extended luminance range, i.e. real photometric
units. Previous passes lit the beach with 9–75 lux — twilight to a dim room —
and then forced MANUAL exposure, which correctly rendered that as near-black.

Real values: tropical sun ~75 000 lux, histogram auto-exposure, and emissive
surfaces in the thousands of nits or they vanish in daylight. This script sets
the level; a fresh M_AWG_EnergyV3 (EmissiveNits parameter) handles the powers.
"""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-PHYS] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


# ------------------------------------------------ 1. the level, in real units
les.load_level("/Game/Maps/Arena_Beach")
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    if isinstance(a, unreal.DirectionalLight):
        c = a.light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_intensity(75000.0)          # real tropical sun, in lux
        c.set_light_color(unreal.LinearColor(1.0, 0.98, 0.94, 1.0))
        say("%s -> 75000 lux" % label)
    elif isinstance(a, unreal.SkyLight):
        c = a.light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        try:
            c.set_editor_property("real_time_capture", True)
            c.set_editor_property("sky_distance_threshold", 150000.0)
        except Exception:
            pass
        c.set_intensity(1.0)              # scales the physically-lit capture
        a.set_actor_location(unreal.Vector(0.0, 0.0, 15000.0), False, False)
        say("%s -> capture x1.0" % label)
    elif isinstance(a, unreal.PostProcessVolume):
        s = a.get_editor_property("settings")
        s.set_editor_property("override_auto_exposure_method", True)
        s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
        s.set_editor_property("override_auto_exposure_bias", True)
        s.set_editor_property("auto_exposure_bias", 0.6)
        # keep adaptation quick so round starts never sit in the dark
        s.set_editor_property("override_auto_exposure_speed_up", True)
        s.set_editor_property("auto_exposure_speed_up", 10.0)
        s.set_editor_property("override_auto_exposure_speed_down", True)
        s.set_editor_property("auto_exposure_speed_down", 8.0)
        a.set_editor_property("settings", s)
        a.set_editor_property("unbound", True)
        say("%s -> histogram, bias 0.6" % label)
les.save_current_level()

# ------------------------------- 2. M_AWG_EnergyV3: daylight-visible emissive
NAME = "M_AWG_EnergyV3"
PATH = "/Game/FX/Materials/" + NAME
if EAL.does_asset_exist(PATH):
    say("V3 already exists")
else:
    mat = ASSET_TOOLS.create_asset(NAME, "/Game/FX/Materials", unreal.Material,
                                   unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mat.set_editor_property("used_with_morph_targets", True)

    p_color = ex(mat, unreal.MaterialExpressionVectorParameter, -1700, -400)
    p_color.set_editor_property("parameter_name", "Color")
    p_color.set_editor_property("default_value", unreal.LinearColor(0.03, 0.32, 0.85, 1.0))

    p_op = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, 420)
    p_op.set_editor_property("parameter_name", "Opacity")
    p_op.set_editor_property("default_value", 1.0)

    p_speed = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, 40)
    p_speed.set_editor_property("parameter_name", "FlowSpeed")
    p_speed.set_editor_property("default_value", 0.85)

    p_foam = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, 560)
    p_foam.set_editor_property("parameter_name", "Foam")
    p_foam.set_editor_property("default_value", 1.0)

    # Emissive strength in real nits, so powers glow against a 75k lux beach.
    p_nits = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, 200)
    p_nits.set_editor_property("parameter_name", "EmissiveNits")
    p_nits.set_editor_property("default_value", 3200.0)

    p_tex = ex(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1700, -700)
    p_tex.set_editor_property("parameter_name", "BaseTex")

    p_texamt = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, -540)
    p_texamt.set_editor_property("parameter_name", "TexAmount")
    p_texamt.set_editor_property("default_value", 0.0)

    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1550, 160)
    pan1 = ex(mat, unreal.MaterialExpressionPanner, -1350, 90)
    pan1.set_editor_property("speed_x", 0.10)
    pan1.set_editor_property("speed_y", -0.26)
    MEL.connect_material_expressions(uv, "", pan1, "Coordinate")
    MEL.connect_material_expressions(p_speed, "", pan1, "Speed")
    pan2 = ex(mat, unreal.MaterialExpressionPanner, -1350, 290)
    pan2.set_editor_property("speed_x", -0.20)
    pan2.set_editor_property("speed_y", 0.12)
    MEL.connect_material_expressions(uv, "", pan2, "Coordinate")
    MEL.connect_material_expressions(p_speed, "", pan2, "Speed")

    n1 = ex(mat, unreal.MaterialExpressionNoise, -1150, 90)
    n1.set_editor_property("scale", 2.2)
    n1.set_editor_property("levels", 3)
    MEL.connect_material_expressions(pan1, "", n1, "Position")
    n2 = ex(mat, unreal.MaterialExpressionNoise, -1150, 290)
    n2.set_editor_property("scale", 7.5)
    n2.set_editor_property("levels", 2)
    MEL.connect_material_expressions(pan2, "", n2, "Position")

    churn = ex(mat, unreal.MaterialExpressionMultiply, -950, 190)
    MEL.connect_material_expressions(n1, "", churn, "A")
    MEL.connect_material_expressions(n2, "", churn, "B")
    body = ex(mat, unreal.MaterialExpressionAdd, -790, 190)
    body.set_editor_property("const_b", 0.55)
    MEL.connect_material_expressions(churn, "", body, "A")

    fres = ex(mat, unreal.MaterialExpressionFresnel, -1150, 520)
    fres.set_editor_property("exponent", 2.2)
    fres.set_editor_property("base_reflect_fraction", 0.15)
    crest = ex(mat, unreal.MaterialExpressionPower, -790, 420)
    crest.set_editor_property("const_exponent", 6.0)
    MEL.connect_material_expressions(churn, "", crest, "Base")
    foam_sum = ex(mat, unreal.MaterialExpressionAdd, -640, 470)
    MEL.connect_material_expressions(crest, "", foam_sum, "A")
    MEL.connect_material_expressions(fres, "", foam_sum, "B")
    foam = ex(mat, unreal.MaterialExpressionMultiply, -500, 470)
    MEL.connect_material_expressions(foam_sum, "", foam, "A")
    MEL.connect_material_expressions(p_foam, "", foam, "B")

    tint = ex(mat, unreal.MaterialExpressionLinearInterpolate, -1350, -460)
    MEL.connect_material_expressions(p_color, "", tint, "A")
    MEL.connect_material_expressions(p_tex, "RGB", tint, "B")
    MEL.connect_material_expressions(p_texamt, "", tint, "Alpha")

    deep = ex(mat, unreal.MaterialExpressionMultiply, -360, -260)
    MEL.connect_material_expressions(tint, "", deep, "A")
    MEL.connect_material_expressions(body, "", deep, "B")

    mixed = ex(mat, unreal.MaterialExpressionAdd, -220, -200)
    MEL.connect_material_expressions(deep, "", mixed, "A")
    MEL.connect_material_expressions(foam, "", mixed, "B")

    # scale the whole emissive into real-world nits
    emissive = ex(mat, unreal.MaterialExpressionMultiply, -80, -180)
    MEL.connect_material_expressions(mixed, "", emissive, "A")
    MEL.connect_material_expressions(p_nits, "", emissive, "B")

    rim_mix = ex(mat, unreal.MaterialExpressionMultiply, -950, 620)
    rim_mix.set_editor_property("const_b", 0.35)
    MEL.connect_material_expressions(fres, "", rim_mix, "A")
    rim_base = ex(mat, unreal.MaterialExpressionAdd, -790, 620)
    rim_base.set_editor_property("const_b", 0.55)
    MEL.connect_material_expressions(rim_mix, "", rim_base, "A")
    o1 = ex(mat, unreal.MaterialExpressionMultiply, -500, 660)
    MEL.connect_material_expressions(p_op, "", o1, "A")
    MEL.connect_material_expressions(rim_base, "", o1, "B")
    o2 = ex(mat, unreal.MaterialExpressionMultiply, -360, 660)
    MEL.connect_material_expressions(o1, "", o2, "A")
    MEL.connect_material_expressions(body, "", o2, "B")
    op_sat = ex(mat, unreal.MaterialExpressionSaturate, -220, 660)
    MEL.connect_material_expressions(o2, "", op_sat, "")

    MEL.connect_material_property(emissive, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(op_sat, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_EnergyV3 created (EmissiveNits=3200, skeletal usage on)")

# --------------------------- 3. waterfalls visible in daylight
WF2 = "/Game/Arena/Beach/Materials/M_AWG_WaterfallV2"
if not EAL.does_asset_exist(WF2):
    mat = ASSET_TOOLS.create_asset("M_AWG_WaterfallV2", "/Game/Arena/Beach/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)

    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1100, 100)
    uv.set_editor_property("v_tiling", 6.0)
    fast = ex(mat, unreal.MaterialExpressionPanner, -950, 40)
    fast.set_editor_property("speed_y", -2.6)
    MEL.connect_material_expressions(uv, "", fast, "Coordinate")
    slow = ex(mat, unreal.MaterialExpressionPanner, -950, 240)
    slow.set_editor_property("speed_y", -1.1)
    MEL.connect_material_expressions(uv, "", slow, "Coordinate")
    n1 = ex(mat, unreal.MaterialExpressionNoise, -800, 40)
    n1.set_editor_property("scale", 14.0)
    n1.set_editor_property("levels", 2)
    MEL.connect_material_expressions(fast, "", n1, "Position")
    n2 = ex(mat, unreal.MaterialExpressionNoise, -800, 240)
    n2.set_editor_property("scale", 5.0)
    n2.set_editor_property("levels", 3)
    MEL.connect_material_expressions(slow, "", n2, "Position")
    streaks = ex(mat, unreal.MaterialExpressionMultiply, -640, 140)
    MEL.connect_material_expressions(n1, "", streaks, "A")
    MEL.connect_material_expressions(n2, "", streaks, "B")
    body = ex(mat, unreal.MaterialExpressionAdd, -500, 140)
    body.set_editor_property("const_b", 0.5)
    MEL.connect_material_expressions(streaks, "", body, "A")

    tintc = ex(mat, unreal.MaterialExpressionConstant3Vector, -500, -120)
    tintc.set_editor_property("constant", unreal.LinearColor(0.78, 0.90, 0.98, 1.0))
    em0 = ex(mat, unreal.MaterialExpressionMultiply, -340, -60)
    MEL.connect_material_expressions(tintc, "", em0, "A")
    MEL.connect_material_expressions(body, "", em0, "B")
    em = ex(mat, unreal.MaterialExpressionMultiply, -200, -60)
    em.set_editor_property("const_b", 5200.0)     # daylight nits
    MEL.connect_material_expressions(em0, "", em, "A")

    op = ex(mat, unreal.MaterialExpressionMultiply, -200, 260)
    op.set_editor_property("const_b", 0.8)
    MEL.connect_material_expressions(body, "", op, "A")
    ops = ex(mat, unreal.MaterialExpressionSaturate, -60, 260)
    MEL.connect_material_expressions(op, "", ops, "")

    MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(ops, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_WaterfallV2 created (5200 nits)")

wf2 = EAL.load_asset(WF2)
les.load_level("/Game/Maps/Arena_Beach")
n = 0
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and a.get_actor_label().startswith("Beach_Fall"):
        a.static_mesh_component.set_material(0, wf2)
        n += 1
les.save_current_level()
say("%d waterfall surfaces switched to V2" % n)
say("PHYSICAL LIGHT DONE")
