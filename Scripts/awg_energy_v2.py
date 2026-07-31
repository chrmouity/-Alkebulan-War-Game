# -*- coding: utf-8 -*-
"""Create M_AWG_EnergyV2 as a FRESH asset.

The old M_AWG_Energy was rebuilt in place several times; the API cannot clear a
material's old nodes, so every rebuild stacked a duplicate graph with duplicate
parameter names on top of the previous one until the material stopped compiling.
A material that fails to compile renders as the engine's flat grey default —
which is exactly the dead grey beast on screen.

This one is created once, never rebuilt in place. If it ever needs to change,
bump the version and make a V3.
"""
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary

MAT_DIR = "/Game/FX/Materials"
NAME = "M_AWG_EnergyV2"
PATH = MAT_DIR + "/" + NAME


def say(m):
    unreal.log_warning("[AWG-V2MAT] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


if EAL.does_asset_exist(PATH):
    say("V2 already exists — leaving it untouched")
    raise SystemExit

try:
    mat = ASSET_TOOLS.create_asset(NAME, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)

    # ---- parameters (each name exists exactly once) ----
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

    p_tex = ex(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1700, -700)
    p_tex.set_editor_property("parameter_name", "BaseTex")

    p_texamt = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, -540)
    p_texamt.set_editor_property("parameter_name", "TexAmount")
    p_texamt.set_editor_property("default_value", 0.0)

    # ---- churning body: two noise layers moving against each other ----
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

    # ---- rim + white crests ----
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

    foam_hot = ex(mat, unreal.MaterialExpressionMultiply, -360, 470)
    foam_hot.set_editor_property("const_b", 1.1)
    MEL.connect_material_expressions(foam, "", foam_hot, "A")

    # ---- tint: element colour, optionally grained by the mesh's own artwork ----
    tint = ex(mat, unreal.MaterialExpressionLinearInterpolate, -1350, -460)
    MEL.connect_material_expressions(p_color, "", tint, "A")
    MEL.connect_material_expressions(p_tex, "RGB", tint, "B")
    MEL.connect_material_expressions(p_texamt, "", tint, "Alpha")

    deep = ex(mat, unreal.MaterialExpressionMultiply, -360, -260)
    MEL.connect_material_expressions(tint, "", deep, "A")
    MEL.connect_material_expressions(body, "", deep, "B")

    deep_hot = ex(mat, unreal.MaterialExpressionMultiply, -220, -260)
    deep_hot.set_editor_property("const_b", 5.0)
    MEL.connect_material_expressions(deep, "", deep_hot, "A")

    emissive = ex(mat, unreal.MaterialExpressionAdd, -80, -180)
    MEL.connect_material_expressions(deep_hot, "", emissive, "A")
    MEL.connect_material_expressions(foam_hot, "", emissive, "B")

    # ---- opacity: solid heart, breathing edges ----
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

    ok = MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)

    # A material that fails to compile silently falls back to flat grey, which is
    # the exact bug this replaces — so verify and shout.
    stats = None
    try:
        stats = unreal.MaterialEditingLibrary.get_statistics(mat)
    except Exception:
        pass
    say("M_AWG_EnergyV2 created, recompile=%s stats=%s" % (ok, stats))
except Exception:
    say("failed:\n%s" % traceback.format_exc())
say("V2 MATERIAL DONE")
