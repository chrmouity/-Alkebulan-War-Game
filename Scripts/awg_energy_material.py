# -*- coding: utf-8 -*-
"""Build M_AWG_Energy: a material that actually reads as water, and as wind.

The earlier version was a thin fresnel glow — pretty, but it looked like gas,
not liquid. What sells water is not brightness, it is:
  * body       — the volume is mostly opaque, you cannot see straight through it
  * refraction — the background bends as it passes through
  * foam       — white breaks up on the edges and wherever the churn is strongest
  * two noise layers scrolling against each other, so the surface never settles

Wind uses the same graph with foam and refraction dialled down and the flow
speed way up, so the two elements are unmistakably different without needing a
second material.

Parameters driven from C++: Color, Opacity, FlowSpeed, Foam, Refract,
BaseTex + TexAmount (used by the speed clones so they keep the fighter's skin).
"""
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary

MAT_DIR = "/Game/FX/Materials"
MAT_NAME = "M_AWG_Energy"
MAT_PATH = MAT_DIR + "/" + MAT_NAME


def say(m):
    unreal.log_warning("[AWG-MAT3] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


mat = EAL.load_asset(MAT_PATH)
if not mat:
    mat = ASSET_TOOLS.create_asset(MAT_NAME, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    say("created material")
else:
    say("rebuilding existing material in place (keeps every MID pointing at it)")

try:
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)

    # ---------------- parameters ----------------
    p_color = ex(mat, unreal.MaterialExpressionVectorParameter, -1900, -420)
    p_color.set_editor_property("parameter_name", "Color")
    p_color.set_editor_property("default_value", unreal.LinearColor(0.02, 0.28, 0.75, 1.0))

    p_op = ex(mat, unreal.MaterialExpressionScalarParameter, -1900, 520)
    p_op.set_editor_property("parameter_name", "Opacity")
    p_op.set_editor_property("default_value", 1.0)

    p_speed = ex(mat, unreal.MaterialExpressionScalarParameter, -1900, 40)
    p_speed.set_editor_property("parameter_name", "FlowSpeed")
    p_speed.set_editor_property("default_value", 0.85)

    p_foam = ex(mat, unreal.MaterialExpressionScalarParameter, -1900, 700)
    p_foam.set_editor_property("parameter_name", "Foam")
    p_foam.set_editor_property("default_value", 1.0)

    p_refract = ex(mat, unreal.MaterialExpressionScalarParameter, -1900, 860)
    p_refract.set_editor_property("parameter_name", "Refract")
    p_refract.set_editor_property("default_value", 0.55)

    p_tex = ex(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1900, -760)
    p_tex.set_editor_property("parameter_name", "BaseTex")

    p_texamt = ex(mat, unreal.MaterialExpressionScalarParameter, -1900, -600)
    p_texamt.set_editor_property("parameter_name", "TexAmount")
    p_texamt.set_editor_property("default_value", 0.0)

    # ---------------- churning body ----------------
    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1750, 160)

    pan1 = ex(mat, unreal.MaterialExpressionPanner, -1520, 90)
    pan1.set_editor_property("speed_x", 0.09)
    pan1.set_editor_property("speed_y", -0.24)
    MEL.connect_material_expressions(uv, "", pan1, "Coordinate")
    MEL.connect_material_expressions(p_speed, "", pan1, "Speed")

    pan2 = ex(mat, unreal.MaterialExpressionPanner, -1520, 300)
    pan2.set_editor_property("speed_x", -0.19)
    pan2.set_editor_property("speed_y", 0.11)
    MEL.connect_material_expressions(uv, "", pan2, "Coordinate")
    MEL.connect_material_expressions(p_speed, "", pan2, "Speed")

    n1 = ex(mat, unreal.MaterialExpressionNoise, -1280, 90)
    n1.set_editor_property("scale", 2.0)
    n1.set_editor_property("levels", 3)
    MEL.connect_material_expressions(pan1, "", n1, "Position")

    n2 = ex(mat, unreal.MaterialExpressionNoise, -1280, 300)
    n2.set_editor_property("scale", 7.0)
    n2.set_editor_property("levels", 2)
    MEL.connect_material_expressions(pan2, "", n2, "Position")

    churn = ex(mat, unreal.MaterialExpressionMultiply, -1050, 180)
    MEL.connect_material_expressions(n1, "", churn, "A")
    MEL.connect_material_expressions(n2, "", churn, "B")

    # keep a solid floor: water has body, it is not a wisp
    body = ex(mat, unreal.MaterialExpressionMultiply, -880, 180)
    body.set_editor_property("const_b", 0.55)
    MEL.connect_material_expressions(churn, "", body, "A")
    body_lift = ex(mat, unreal.MaterialExpressionAdd, -720, 180)
    body_lift.set_editor_property("const_b", 0.62)
    MEL.connect_material_expressions(body, "", body_lift, "A")

    # ---------------- rim + foam ----------------
    fres = ex(mat, unreal.MaterialExpressionFresnel, -1280, 620)
    fres.set_editor_property("exponent", 2.2)
    fres.set_editor_property("base_reflect_fraction", 0.18)

    # white water: crests where the churn peaks, plus a bright edge
    crest = ex(mat, unreal.MaterialExpressionPower, -880, 420)
    crest.set_editor_property("const_exponent", 7.0)
    MEL.connect_material_expressions(churn, "", crest, "Base")

    foam_sum = ex(mat, unreal.MaterialExpressionAdd, -720, 500)
    MEL.connect_material_expressions(crest, "", foam_sum, "A")
    MEL.connect_material_expressions(fres, "", foam_sum, "B")

    foam = ex(mat, unreal.MaterialExpressionMultiply, -560, 500)
    MEL.connect_material_expressions(foam_sum, "", foam, "A")
    MEL.connect_material_expressions(p_foam, "", foam, "B")

    foam_col = ex(mat, unreal.MaterialExpressionMultiply, -400, 500)
    foam_col.set_editor_property("const_b", 0.85)   # crests, not a whiteout
    MEL.connect_material_expressions(foam, "", foam_col, "A")

    # ---------------- tint (element colour, or the fighter's skin for clones) ----
    tint = ex(mat, unreal.MaterialExpressionLinearInterpolate, -1520, -520)
    MEL.connect_material_expressions(p_color, "", tint, "A")
    MEL.connect_material_expressions(p_tex, "RGB", tint, "B")
    MEL.connect_material_expressions(p_texamt, "", tint, "Alpha")

    # ---------------- emissive = deep colour + white crests ----------------
    deep = ex(mat, unreal.MaterialExpressionMultiply, -400, -300)
    MEL.connect_material_expressions(tint, "", deep, "A")
    MEL.connect_material_expressions(body_lift, "", deep, "B")

    deep_hot = ex(mat, unreal.MaterialExpressionMultiply, -240, -300)
    deep_hot.set_editor_property("const_b", 4.5)    # the colour is the signal
    MEL.connect_material_expressions(deep, "", deep_hot, "A")

    emissive = ex(mat, unreal.MaterialExpressionAdd, -80, -200)
    MEL.connect_material_expressions(deep_hot, "", emissive, "A")
    MEL.connect_material_expressions(foam_col, "", emissive, "B")

    # ---------------- opacity: mostly solid, thinning only at grazing angles ----
    rim_mix = ex(mat, unreal.MaterialExpressionMultiply, -1050, 620)
    rim_mix.set_editor_property("const_b", 0.30)
    MEL.connect_material_expressions(fres, "", rim_mix, "A")
    rim_base = ex(mat, unreal.MaterialExpressionAdd, -880, 620)
    rim_base.set_editor_property("const_b", 0.78)   # never see straight through
    MEL.connect_material_expressions(rim_mix, "", rim_base, "A")

    o1 = ex(mat, unreal.MaterialExpressionMultiply, -560, 700)
    MEL.connect_material_expressions(p_op, "", o1, "A")
    MEL.connect_material_expressions(rim_base, "", o1, "B")

    o2 = ex(mat, unreal.MaterialExpressionMultiply, -400, 700)
    MEL.connect_material_expressions(o1, "", o2, "A")
    MEL.connect_material_expressions(body_lift, "", o2, "B")

    depth = ex(mat, unreal.MaterialExpressionDepthFade, -560, 880)
    try:
        depth.set_editor_property("fade_distance_default", 90.0)
    except Exception:
        pass

    o3 = ex(mat, unreal.MaterialExpressionMultiply, -240, 760)
    MEL.connect_material_expressions(o2, "", o3, "A")
    MEL.connect_material_expressions(depth, "", o3, "B")

    op_sat = ex(mat, unreal.MaterialExpressionSaturate, -80, 760)
    MEL.connect_material_expressions(o3, "", op_sat, "")

    # ---------------- refraction: the background bends through the volume ----
    ref_amt = ex(mat, unreal.MaterialExpressionMultiply, -560, 1040)
    ref_amt.set_editor_property("const_b", 0.22)
    MEL.connect_material_expressions(churn, "", ref_amt, "A")
    ref_scaled = ex(mat, unreal.MaterialExpressionMultiply, -400, 1040)
    MEL.connect_material_expressions(ref_amt, "", ref_scaled, "A")
    MEL.connect_material_expressions(p_refract, "", ref_scaled, "B")
    ref_ior = ex(mat, unreal.MaterialExpressionAdd, -240, 1040)
    ref_ior.set_editor_property("const_b", 1.0)   # 1.0 = no bend, higher = more
    MEL.connect_material_expressions(ref_scaled, "", ref_ior, "A")

    MEL.connect_material_property(emissive, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(op_sat, "", unreal.MaterialProperty.MP_OPACITY)
    try:
        MEL.connect_material_property(ref_ior, "", unreal.MaterialProperty.MP_REFRACTION)
        say("refraction connected")
    except Exception as e:
        say("refraction not connected: %r" % e)

    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("material rebuilt: body 0.78 base opacity, foam crests, refraction, dual-noise churn")
except Exception:
    say("build failed:\n%s" % traceback.format_exc())

say("MATERIAL v3 DONE")
