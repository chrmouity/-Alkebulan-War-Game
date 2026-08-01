# -*- coding: utf-8 -*-
"""M_AWG_CreatureV1 — the living-body material for the summoned beasts.

Built for the UV_Flow channel (V runs head-to-tail): everything streams down
the body in ONE coherent direction.
  - two LOW-frequency smooth noises -> broad waves of light, zero sparkle
  - foam/streak bands: smoothstep crest bands sliding along the flow
  - fresnel depth: dark dense core, bright translucent edges
  - animated normals from the same waves
  - World Position Offset: the surface itself ripples head-to-tail
  - refraction + accent emissive (60 nits)
Wind and water share the graph; parameters set the temperament.
"""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary


def say(m):
    unreal.log_warning("[AWG-CREA] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


P = "/Game/FX/Materials/M_AWG_CreatureV1"
if EAL.does_asset_exist(P):
    say("existe deja")
else:
    mat = ASSET_TOOLS.create_asset("M_AWG_CreatureV1", "/Game/FX/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mat.set_editor_property("used_with_morph_targets", True)
    try:
        mat.set_editor_property("translucency_lighting_mode",
                                unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    except Exception:
        pass

    p_color = ex(mat, unreal.MaterialExpressionVectorParameter, -1700, -320)
    p_color.set_editor_property("parameter_name", "Color")
    p_color.set_editor_property("default_value", unreal.LinearColor(0.02, 0.24, 0.70, 1.0))
    p_deep = ex(mat, unreal.MaterialExpressionVectorParameter, -1700, -180)
    p_deep.set_editor_property("parameter_name", "DeepColor")
    p_deep.set_editor_property("default_value", unreal.LinearColor(0.004, 0.05, 0.18, 1.0))
    p_op = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, 420)
    p_op.set_editor_property("parameter_name", "Opacity")
    p_op.set_editor_property("default_value", 0.9)
    p_speed = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, 40)
    p_speed.set_editor_property("parameter_name", "FlowSpeed")
    p_speed.set_editor_property("default_value", 1.0)
    p_foam = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, 540)
    p_foam.set_editor_property("parameter_name", "Foam")
    p_foam.set_editor_property("default_value", 1.0)
    p_nits = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, 180)
    p_nits.set_editor_property("parameter_name", "EmissiveNits")
    p_nits.set_editor_property("default_value", 60.0)
    p_tex = ex(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1700, -640)
    p_tex.set_editor_property("parameter_name", "BaseTex")
    p_texamt = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, -480)
    p_texamt.set_editor_property("parameter_name", "TexAmount")
    p_texamt.set_editor_property("default_value", 0.25)
    p_wpo = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, 700)
    p_wpo.set_editor_property("parameter_name", "RippleCm")
    p_wpo.set_editor_property("default_value", 5.0)
    # 0 = full body; higher values erode the flesh into ragged energy streams.
    # Animated from C++ so the storm-panther's core keeps tearing open/reforming.
    p_diss = ex(mat, unreal.MaterialExpressionScalarParameter, -1700, 820)
    p_diss.set_editor_property("parameter_name", "Dissolve")
    p_diss.set_editor_property("default_value", 0.0)

    # ---- the flow: UV channel 1, V = along the body ----
    uvf = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1500, 120)
    uvf.set_editor_property("coordinate_index", 1)
    pan1 = ex(mat, unreal.MaterialExpressionPanner, -1330, 60)
    pan1.set_editor_property("speed_x", 0.02)
    pan1.set_editor_property("speed_y", -0.35)      # head-to-tail stream
    MEL.connect_material_expressions(uvf, "", pan1, "Coordinate")
    MEL.connect_material_expressions(p_speed, "", pan1, "Speed")
    pan2 = ex(mat, unreal.MaterialExpressionPanner, -1330, 240)
    pan2.set_editor_property("speed_x", -0.015)
    pan2.set_editor_property("speed_y", -0.22)
    MEL.connect_material_expressions(uvf, "", pan2, "Coordinate")
    MEL.connect_material_expressions(p_speed, "", pan2, "Speed")

    # LOW-frequency smooth waves — light breathes over the body, no glitter
    n1 = ex(mat, unreal.MaterialExpressionNoise, -1150, 60)
    n1.set_editor_property("scale", 0.9)
    n1.set_editor_property("levels", 2)
    MEL.connect_material_expressions(pan1, "", n1, "Position")
    n2 = ex(mat, unreal.MaterialExpressionNoise, -1150, 240)
    n2.set_editor_property("scale", 2.2)
    n2.set_editor_property("levels", 1)
    MEL.connect_material_expressions(pan2, "", n2, "Position")
    waves0 = ex(mat, unreal.MaterialExpressionAdd, -990, 150)
    MEL.connect_material_expressions(n1, "", waves0, "A")
    MEL.connect_material_expressions(n2, "", waves0, "B")
    waves = ex(mat, unreal.MaterialExpressionMultiply, -860, 150)
    waves.set_editor_property("const_b", 0.5)
    MEL.connect_material_expressions(waves0, "", waves, "A")

    # ---- depth: dense core -> luminous edge ----
    fres = ex(mat, unreal.MaterialExpressionFresnel, -1150, -120)
    fres.set_editor_property("exponent", 2.6)
    fres.set_editor_property("base_reflect_fraction", 0.06)
    tint = ex(mat, unreal.MaterialExpressionLinearInterpolate, -1330, -260)
    MEL.connect_material_expressions(p_deep, "", tint, "A")
    MEL.connect_material_expressions(p_color, "", tint, "B")
    MEL.connect_material_expressions(fres, "", tint, "Alpha")
    texmix = ex(mat, unreal.MaterialExpressionLinearInterpolate, -1150, -320)
    MEL.connect_material_expressions(tint, "", texmix, "A")
    MEL.connect_material_expressions(p_tex, "RGB", texmix, "B")
    MEL.connect_material_expressions(p_texamt, "", texmix, "Alpha")

    # waves modulate brightness gently (0.75..1.15)
    wmod0 = ex(mat, unreal.MaterialExpressionMultiply, -720, 150)
    wmod0.set_editor_property("const_b", 0.4)
    MEL.connect_material_expressions(waves, "", wmod0, "A")
    wmod = ex(mat, unreal.MaterialExpressionAdd, -600, 150)
    wmod.set_editor_property("const_b", 0.75)
    MEL.connect_material_expressions(wmod0, "", wmod, "A")
    lit0 = ex(mat, unreal.MaterialExpressionMultiply, -480, -140)
    MEL.connect_material_expressions(texmix, "", lit0, "A")
    MEL.connect_material_expressions(wmod, "", lit0, "B")

    # ---- crest bands: clean foam lines sliding along the flow ----
    crest0 = ex(mat, unreal.MaterialExpressionSmoothStep, -720, 330)
    crest0.set_editor_property("const_min", 0.62)
    crest0.set_editor_property("const_max", 0.78)
    MEL.connect_material_expressions(waves, "", crest0, "Value")
    crest = ex(mat, unreal.MaterialExpressionMultiply, -580, 330)
    MEL.connect_material_expressions(crest0, "", crest, "A")
    MEL.connect_material_expressions(p_foam, "", crest, "B")
    white = ex(mat, unreal.MaterialExpressionConstant3Vector, -580, -40)
    white.set_editor_property("constant", unreal.LinearColor(0.92, 0.96, 1.0, 1.0))
    base = ex(mat, unreal.MaterialExpressionLinearInterpolate, -330, -100)
    MEL.connect_material_expressions(lit0, "", base, "A")
    MEL.connect_material_expressions(white, "", base, "B")
    MEL.connect_material_expressions(crest, "", base, "Alpha")

    em = ex(mat, unreal.MaterialExpressionMultiply, -330, 80)
    MEL.connect_material_expressions(tint, "", em, "A")
    MEL.connect_material_expressions(p_nits, "", em, "B")

    # roughness follows the churn: still patches mirror the sun, churned ones
    # scatter it — water identity even in greyscale.
    ri0 = ex(mat, unreal.MaterialExpressionOneMinus, -480, 240)
    MEL.connect_material_expressions(waves, "", ri0, "")
    ri1 = ex(mat, unreal.MaterialExpressionMultiply, -400, 240)
    ri1.set_editor_property("const_b", 0.26)
    MEL.connect_material_expressions(ri0, "", ri1, "A")
    rough = ex(mat, unreal.MaterialExpressionAdd, -330, 240)
    rough.set_editor_property("const_b", 0.05)
    MEL.connect_material_expressions(ri1, "", rough, "A")
    spec = ex(mat, unreal.MaterialExpressionConstant, -330, 320)
    spec.set_editor_property("r", 1.0)

    # animated normals from the same smooth waves
    na = ex(mat, unreal.MaterialExpressionAdd, -990, 470)
    na.set_editor_property("const_b", -0.5)
    MEL.connect_material_expressions(n1, "", na, "A")
    nb = ex(mat, unreal.MaterialExpressionAdd, -990, 550)
    nb.set_editor_property("const_b", -0.5)
    MEL.connect_material_expressions(n2, "", nb, "A")
    nsx = ex(mat, unreal.MaterialExpressionMultiply, -860, 470)
    nsx.set_editor_property("const_b", 1.3)
    MEL.connect_material_expressions(na, "", nsx, "A")
    nsy = ex(mat, unreal.MaterialExpressionMultiply, -860, 550)
    nsy.set_editor_property("const_b", 1.3)
    MEL.connect_material_expressions(nb, "", nsy, "A")
    ap1 = ex(mat, unreal.MaterialExpressionAppendVector, -730, 500)
    MEL.connect_material_expressions(nsx, "", ap1, "A")
    MEL.connect_material_expressions(nsy, "", ap1, "B")
    one = ex(mat, unreal.MaterialExpressionConstant, -730, 590)
    one.set_editor_property("r", 1.0)
    ap2 = ex(mat, unreal.MaterialExpressionAppendVector, -600, 520)
    MEL.connect_material_expressions(ap1, "", ap2, "A")
    MEL.connect_material_expressions(one, "", ap2, "B")
    nrm = ex(mat, unreal.MaterialExpressionNormalize, -480, 520)
    MEL.connect_material_expressions(ap2, "", nrm, "")

    # opacity: rim-weighted body, crests solid
    o0 = ex(mat, unreal.MaterialExpressionMultiply, -330, 430)
    MEL.connect_material_expressions(p_op, "", o0, "A")
    orim0 = ex(mat, unreal.MaterialExpressionMultiply, -480, 620)
    orim0.set_editor_property("const_b", 0.45)
    MEL.connect_material_expressions(fres, "", orim0, "A")
    orim = ex(mat, unreal.MaterialExpressionAdd, -480, 700)
    orim.set_editor_property("const_b", 0.62)
    MEL.connect_material_expressions(orim0, "", orim, "A")
    MEL.connect_material_expressions(orim, "", o0, "B")
    o1 = ex(mat, unreal.MaterialExpressionAdd, -200, 470)
    MEL.connect_material_expressions(o0, "", o1, "A")
    MEL.connect_material_expressions(crest, "", o1, "B")
    # dissolve: waves below the moving threshold erode to nothing — the body
    # tears into ragged streams and reforms as the threshold falls back.
    dth_hi = ex(mat, unreal.MaterialExpressionAdd, -420, 840)
    dth_hi.set_editor_property("const_b", 0.18)
    MEL.connect_material_expressions(p_diss, "", dth_hi, "A")
    dmask = ex(mat, unreal.MaterialExpressionSmoothStep, -290, 800)
    MEL.connect_material_expressions(waves, "", dmask, "Value")
    MEL.connect_material_expressions(p_diss, "", dmask, "Min")
    MEL.connect_material_expressions(dth_hi, "", dmask, "Max")
    o2 = ex(mat, unreal.MaterialExpressionMultiply, -160, 620)
    MEL.connect_material_expressions(o1, "", o2, "A")
    MEL.connect_material_expressions(dmask, "", o2, "B")
    osat = ex(mat, unreal.MaterialExpressionSaturate, -90, 470)
    MEL.connect_material_expressions(o2, "", osat, "")
    dfade = ex(mat, unreal.MaterialExpressionDepthFade, 20, 470)
    dfade.set_editor_property("fade_distance_default", 40.0)
    MEL.connect_material_expressions(osat, "", dfade, "InOpacity")

    refr0 = ex(mat, unreal.MaterialExpressionMultiply, -330, 620)
    refr0.set_editor_property("const_b", 0.10)
    MEL.connect_material_expressions(waves, "", refr0, "A")
    refr = ex(mat, unreal.MaterialExpressionAdd, -200, 620)
    refr.set_editor_property("const_b", 1.02)
    MEL.connect_material_expressions(refr0, "", refr, "A")

    # WPO: the flesh itself ripples head-to-tail
    tim = ex(mat, unreal.MaterialExpressionTime, -1150, 760)
    tmul = ex(mat, unreal.MaterialExpressionMultiply, -1020, 760)
    tmul.set_editor_property("const_b", 4.0)
    MEL.connect_material_expressions(tim, "", tmul, "A")
    vmask = ex(mat, unreal.MaterialExpressionComponentMask, -1150, 680)
    vmask.set_editor_property("r", False)
    vmask.set_editor_property("g", True)
    vmask.set_editor_property("b", False)
    vmask.set_editor_property("a", False)
    MEL.connect_material_expressions(uvf, "", vmask, "")
    vf = ex(mat, unreal.MaterialExpressionMultiply, -1020, 680)
    vf.set_editor_property("const_b", 12.56)   # 2 ripples per body length
    MEL.connect_material_expressions(vmask, "", vf, "A")
    ph = ex(mat, unreal.MaterialExpressionSubtract, -890, 720)
    MEL.connect_material_expressions(vf, "", ph, "A")
    MEL.connect_material_expressions(tmul, "", ph, "B")
    sn = ex(mat, unreal.MaterialExpressionSine, -760, 720)
    MEL.connect_material_expressions(ph, "", sn, "")
    vn = ex(mat, unreal.MaterialExpressionVertexNormalWS, -760, 800)
    wamp = ex(mat, unreal.MaterialExpressionMultiply, -630, 760)
    MEL.connect_material_expressions(sn, "", wamp, "A")
    MEL.connect_material_expressions(p_wpo, "", wamp, "B")
    wpo = ex(mat, unreal.MaterialExpressionMultiply, -500, 760)
    MEL.connect_material_expressions(wamp, "", wpo, "A")
    MEL.connect_material_expressions(vn, "", wpo, "B")

    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.connect_material_property(nrm, "", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(dfade, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    try:
        MEL.connect_material_property(refr, "", unreal.MaterialProperty.MP_REFRACTION)
    except Exception:
        pass
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_CreatureV1 cree (flux coherent, vagues lisses, ondulation WPO)")
say("CREATURE MAT DONE")
