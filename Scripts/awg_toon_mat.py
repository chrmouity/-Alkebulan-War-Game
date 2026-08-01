# -*- coding: utf-8 -*-
"""M_AWG_ToonFXV1 — the Storm-4 look: FLAT two-tone shapes, hard edges,
scrolling pattern textures, white rim. Unlit: it reads by shape and value
contrast, exactly like the reference captures.

Params: Color, AccentColor, Opacity, FlowSpeed, EmissiveNits, UVTile,
        PatternTex (T_ZigzagScroll eau / T_RibbonStrokes vent /
        T_FlakeAtlas eclats / T_FoamShapes rafales), Dissolve, RippleCm.
Imports the storm textures first."""
import os
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
SRC = r"C:\wamp64\www\3D\_FX_Sources\textures"
TEXES = ["T_FoamShapes", "T_RibbonStrokes", "T_ZigzagScroll", "T_FlakeAtlas"]


def say(m):
    unreal.log_warning("[AWG-TOON] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


tasks = []
for n in TEXES:
    t = unreal.AssetImportTask()
    t.automated = True
    t.filename = os.path.join(SRC, n + ".png")
    t.destination_path = "/Game/FX/Textures"
    t.destination_name = n
    t.replace_existing = True
    t.save = True
    tasks.append(t)
ASSET_TOOLS.import_asset_tasks(tasks)
tex = {}
for n in TEXES:
    a = EAL.load_asset("/Game/FX/Textures/%s.%s" % (n, n))
    if a:
        a.set_editor_property("srgb", False)
        EAL.save_loaded_asset(a)
        tex[n] = a
say("%d textures storm importees" % len(tex))

P = "/Game/FX/Materials/M_AWG_ToonFXV1"
if not EAL.does_asset_exist(P) and len(tex) == len(TEXES):
    mat = ASSET_TOOLS.create_asset("M_AWG_ToonFXV1", "/Game/FX/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mat.set_editor_property("used_with_morph_targets", True)

    def scalar(nm, dv, x, y):
        p = ex(mat, unreal.MaterialExpressionScalarParameter, x, y)
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", dv)
        return p

    def vec(nm, c, x, y):
        p = ex(mat, unreal.MaterialExpressionVectorParameter, x, y)
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", unreal.LinearColor(*c))
        return p

    p_col = vec("Color", (0.30, 0.62, 0.95, 1.0), -1500, -260)
    p_acc = vec("AccentColor", (0.97, 0.99, 1.0, 1.0), -1500, -120)
    p_op = scalar("Opacity", 0.95, -1500, 320)
    p_speed = scalar("FlowSpeed", 1.0, -1500, 60)
    p_nits = scalar("EmissiveNits", 1400.0, -1500, 180)
    p_tile = scalar("UVTile", 1.0, -1500, 440)
    p_dis = scalar("Dissolve", 0.0, -1500, 560)
    p_wpo = scalar("RippleCm", 4.0, -1500, 680)
    p_pat = ex(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1500, -520)
    p_pat.set_editor_property("parameter_name", "PatternTex")
    p_pat.set_editor_property("texture", tex["T_ZigzagScroll"])
    p_pat.set_editor_property("sampler_type",
                              unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1350, 40)
    uv.set_editor_property("coordinate_index", 1)
    tiled = ex(mat, unreal.MaterialExpressionMultiply, -1230, 60)
    MEL.connect_material_expressions(uv, "", tiled, "A")
    MEL.connect_material_expressions(p_tile, "", tiled, "B")
    pan = ex(mat, unreal.MaterialExpressionPanner, -1110, 60)
    pan.set_editor_property("speed_x", 0.0)
    pan.set_editor_property("speed_y", -0.5)
    MEL.connect_material_expressions(tiled, "", pan, "Coordinate")
    MEL.connect_material_expressions(p_speed, "", pan, "Speed")
    MEL.connect_material_expressions(pan, "", p_pat, "UVs")

    # hard body mask and white-accent mask: STEP transitions, toon style
    hard = ex(mat, unreal.MaterialExpressionSmoothStep, -900, -20)
    hard.set_editor_property("const_min", 0.42)
    hard.set_editor_property("const_max", 0.5)
    MEL.connect_material_expressions(p_pat, "R", hard, "Value")
    accm = ex(mat, unreal.MaterialExpressionSmoothStep, -900, 120)
    accm.set_editor_property("const_min", 0.78)
    accm.set_editor_property("const_max", 0.86)
    MEL.connect_material_expressions(p_pat, "R", accm, "Value")

    fres = ex(mat, unreal.MaterialExpressionFresnel, -900, 260)
    fres.set_editor_property("exponent", 2.0)
    fres.set_editor_property("base_reflect_fraction", 0.02)
    rim = ex(mat, unreal.MaterialExpressionSmoothStep, -760, 260)
    rim.set_editor_property("const_min", 0.55)
    rim.set_editor_property("const_max", 0.70)
    MEL.connect_material_expressions(fres, "", rim, "Value")

    accor = ex(mat, unreal.MaterialExpressionMax, -640, 180)
    MEL.connect_material_expressions(accm, "", accor, "A")
    MEL.connect_material_expressions(rim, "", accor, "B")
    col = ex(mat, unreal.MaterialExpressionLinearInterpolate, -520, -80)
    MEL.connect_material_expressions(p_col, "", col, "A")
    MEL.connect_material_expressions(p_acc, "", col, "B")
    MEL.connect_material_expressions(accor, "", col, "Alpha")

    hmod = ex(mat, unreal.MaterialExpressionMultiply, -640, 40)
    hmod.set_editor_property("const_b", 0.35)
    MEL.connect_material_expressions(hard, "", hmod, "A")
    hbase = ex(mat, unreal.MaterialExpressionAdd, -520, 40)
    hbase.set_editor_property("const_b", 0.75)
    MEL.connect_material_expressions(hmod, "", hbase, "A")
    lit = ex(mat, unreal.MaterialExpressionMultiply, -400, -40)
    MEL.connect_material_expressions(col, "", lit, "A")
    MEL.connect_material_expressions(hbase, "", lit, "B")
    em = ex(mat, unreal.MaterialExpressionMultiply, -280, -40)
    MEL.connect_material_expressions(lit, "", em, "A")
    MEL.connect_material_expressions(p_nits, "", em, "B")

    # opacity: body where pattern, boosted at accents; billow dissolve; depth fade
    o0 = ex(mat, unreal.MaterialExpressionMultiply, -640, 380)
    o0.set_editor_property("const_b", 0.55)
    MEL.connect_material_expressions(hard, "", o0, "A")
    o1 = ex(mat, unreal.MaterialExpressionAdd, -520, 380)
    o1.set_editor_property("const_b", 0.45)
    MEL.connect_material_expressions(o0, "", o1, "A")
    o2 = ex(mat, unreal.MaterialExpressionMultiply, -400, 380)
    MEL.connect_material_expressions(p_op, "", o2, "A")
    MEL.connect_material_expressions(o1, "", o2, "B")
    o3 = ex(mat, unreal.MaterialExpressionAdd, -280, 380)
    MEL.connect_material_expressions(o2, "", o3, "A")
    ob = ex(mat, unreal.MaterialExpressionMultiply, -400, 470)
    ob.set_editor_property("const_b", 0.35)
    MEL.connect_material_expressions(accm, "", ob, "A")
    MEL.connect_material_expressions(ob, "", o3, "B")
    sD = ex(mat, unreal.MaterialExpressionTextureSample, -640, 560)
    sD.set_editor_property("texture",
        EAL.load_asset("/Game/FX/Textures/T_DissolveBillow.T_DissolveBillow")
        or tex["T_FoamShapes"])
    sD.set_editor_property("sampler_type",
                           unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    uv0 = ex(mat, unreal.MaterialExpressionTextureCoordinate, -800, 560)
    MEL.connect_material_expressions(uv0, "", sD, "UVs")
    dstep = ex(mat, unreal.MaterialExpressionSmoothStep, -460, 580)
    dstep.set_editor_property("const_max", 1.0)
    MEL.connect_material_expressions(p_dis, "", dstep, "Min")
    MEL.connect_material_expressions(sD, "R", dstep, "Value")
    o4 = ex(mat, unreal.MaterialExpressionMultiply, -160, 440)
    MEL.connect_material_expressions(o3, "", o4, "A")
    MEL.connect_material_expressions(dstep, "", o4, "B")
    osat = ex(mat, unreal.MaterialExpressionSaturate, -60, 440)
    MEL.connect_material_expressions(o4, "", osat, "")
    dfade = ex(mat, unreal.MaterialExpressionDepthFade, 40, 440)
    dfade.set_editor_property("fade_distance_default", 30.0)
    MEL.connect_material_expressions(osat, "", dfade, "InOpacity")

    # WPO ripple along flow V
    tim = ex(mat, unreal.MaterialExpressionTime, -1350, 760)
    tmul = ex(mat, unreal.MaterialExpressionMultiply, -1230, 760)
    tmul.set_editor_property("const_b", 4.5)
    MEL.connect_material_expressions(tim, "", tmul, "A")
    vmask = ex(mat, unreal.MaterialExpressionComponentMask, -1350, 680)
    vmask.set_editor_property("r", False)
    vmask.set_editor_property("g", True)
    vmask.set_editor_property("b", False)
    vmask.set_editor_property("a", False)
    MEL.connect_material_expressions(uv, "", vmask, "")
    vf = ex(mat, unreal.MaterialExpressionMultiply, -1230, 680)
    vf.set_editor_property("const_b", 12.56)
    MEL.connect_material_expressions(vmask, "", vf, "A")
    ph = ex(mat, unreal.MaterialExpressionSubtract, -1110, 720)
    MEL.connect_material_expressions(vf, "", ph, "A")
    MEL.connect_material_expressions(tmul, "", ph, "B")
    sn = ex(mat, unreal.MaterialExpressionSine, -990, 720)
    MEL.connect_material_expressions(ph, "", sn, "")
    vn = ex(mat, unreal.MaterialExpressionVertexNormalWS, -990, 800)
    wamp = ex(mat, unreal.MaterialExpressionMultiply, -870, 760)
    MEL.connect_material_expressions(sn, "", wamp, "A")
    MEL.connect_material_expressions(p_wpo, "", wamp, "B")
    wpo = ex(mat, unreal.MaterialExpressionMultiply, -750, 760)
    MEL.connect_material_expressions(wamp, "", wpo, "A")
    MEL.connect_material_expressions(vn, "", wpo, "B")

    MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(dfade, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_ToonFXV1 cree (aplat deux tons, bords durs, motif defilant)")
say("TOON DONE")
