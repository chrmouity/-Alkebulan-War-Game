# -*- coding: utf-8 -*-
"""PBR rebalance - quality comes from lighting, never from brightness.

  M_AWG_EnergyLit    lit translucent water/wind: sun speculars, roughness,
                     refraction, faint emissive accent. The sun shapes it.
  M_AWG_WaterfallLit lit translucent falling water, zero emissive.
  M_AWG_OceanV2      rougher, dimmer specular: no more white mirror.
  PPV                bloom 0.15, bias 0, lens flare off.
"""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-PBR] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


# ---------------- lit energy ----------------
LIT = "/Game/FX/Materials/M_AWG_EnergyLit"
if not EAL.does_asset_exist(LIT):
    mat = ASSET_TOOLS.create_asset("M_AWG_EnergyLit", "/Game/FX/Materials",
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

    p_color = ex(mat, unreal.MaterialExpressionVectorParameter, -1500, -300)
    p_color.set_editor_property("parameter_name", "Color")
    p_color.set_editor_property("default_value", unreal.LinearColor(0.03, 0.30, 0.80, 1.0))
    p_op = ex(mat, unreal.MaterialExpressionScalarParameter, -1500, 420)
    p_op.set_editor_property("parameter_name", "Opacity")
    p_op.set_editor_property("default_value", 1.0)
    p_speed = ex(mat, unreal.MaterialExpressionScalarParameter, -1500, 40)
    p_speed.set_editor_property("parameter_name", "FlowSpeed")
    p_speed.set_editor_property("default_value", 0.85)
    p_foam = ex(mat, unreal.MaterialExpressionScalarParameter, -1500, 540)
    p_foam.set_editor_property("parameter_name", "Foam")
    p_foam.set_editor_property("default_value", 1.0)
    p_nits = ex(mat, unreal.MaterialExpressionScalarParameter, -1500, 180)
    p_nits.set_editor_property("parameter_name", "EmissiveNits")
    p_nits.set_editor_property("default_value", 60.0)
    p_tex = ex(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1500, -620)
    p_tex.set_editor_property("parameter_name", "BaseTex")
    p_texamt = ex(mat, unreal.MaterialExpressionScalarParameter, -1500, -470)
    p_texamt.set_editor_property("parameter_name", "TexAmount")
    p_texamt.set_editor_property("default_value", 0.0)

    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1350, 140)
    pan1 = ex(mat, unreal.MaterialExpressionPanner, -1180, 80)
    pan1.set_editor_property("speed_x", 0.10)
    pan1.set_editor_property("speed_y", -0.26)
    MEL.connect_material_expressions(uv, "", pan1, "Coordinate")
    MEL.connect_material_expressions(p_speed, "", pan1, "Speed")
    pan2 = ex(mat, unreal.MaterialExpressionPanner, -1180, 260)
    pan2.set_editor_property("speed_x", -0.20)
    pan2.set_editor_property("speed_y", 0.12)
    MEL.connect_material_expressions(uv, "", pan2, "Coordinate")
    MEL.connect_material_expressions(p_speed, "", pan2, "Speed")
    n1 = ex(mat, unreal.MaterialExpressionNoise, -1000, 80)
    n1.set_editor_property("scale", 2.2)
    n1.set_editor_property("levels", 3)
    MEL.connect_material_expressions(pan1, "", n1, "Position")
    n2 = ex(mat, unreal.MaterialExpressionNoise, -1000, 260)
    n2.set_editor_property("scale", 7.5)
    n2.set_editor_property("levels", 2)
    MEL.connect_material_expressions(pan2, "", n2, "Position")
    churn = ex(mat, unreal.MaterialExpressionMultiply, -820, 170)
    MEL.connect_material_expressions(n1, "", churn, "A")
    MEL.connect_material_expressions(n2, "", churn, "B")
    body = ex(mat, unreal.MaterialExpressionAdd, -670, 170)
    body.set_editor_property("const_b", 0.55)
    MEL.connect_material_expressions(churn, "", body, "A")

    tint = ex(mat, unreal.MaterialExpressionLinearInterpolate, -1180, -380)
    MEL.connect_material_expressions(p_color, "", tint, "A")
    MEL.connect_material_expressions(p_tex, "RGB", tint, "B")
    MEL.connect_material_expressions(p_texamt, "", tint, "Alpha")

    # BASE COLOUR carries the element; the sun does the lighting.
    base = ex(mat, unreal.MaterialExpressionMultiply, -400, -260)
    MEL.connect_material_expressions(tint, "", base, "A")
    MEL.connect_material_expressions(body, "", base, "B")

    # crests whiten the base colour (foam), not the emissive
    crest = ex(mat, unreal.MaterialExpressionPower, -670, 380)
    crest.set_editor_property("const_exponent", 6.0)
    MEL.connect_material_expressions(churn, "", crest, "Base")
    foam_amt = ex(mat, unreal.MaterialExpressionMultiply, -520, 400)
    MEL.connect_material_expressions(crest, "", foam_amt, "A")
    MEL.connect_material_expressions(p_foam, "", foam_amt, "B")
    white = ex(mat, unreal.MaterialExpressionConstant3Vector, -520, -120)
    white.set_editor_property("constant", unreal.LinearColor(0.95, 0.97, 1.0, 1.0))
    base2 = ex(mat, unreal.MaterialExpressionLinearInterpolate, -240, -200)
    MEL.connect_material_expressions(base, "", base2, "A")
    MEL.connect_material_expressions(white, "", base2, "B")
    MEL.connect_material_expressions(foam_amt, "", base2, "Alpha")

    # faint inner glow only
    em = ex(mat, unreal.MaterialExpressionMultiply, -240, 60)
    MEL.connect_material_expressions(tint, "", em, "A")
    MEL.connect_material_expressions(p_nits, "", em, "B")

    rough = ex(mat, unreal.MaterialExpressionConstant, -240, 300)
    rough.set_editor_property("r", 0.12)
    spec = ex(mat, unreal.MaterialExpressionConstant, -240, 380)
    spec.set_editor_property("r", 1.0)

    fres = ex(mat, unreal.MaterialExpressionFresnel, -670, 560)
    fres.set_editor_property("exponent", 2.2)
    fres.set_editor_property("base_reflect_fraction", 0.2)
    rim = ex(mat, unreal.MaterialExpressionMultiply, -520, 580)
    rim.set_editor_property("const_b", 0.35)
    MEL.connect_material_expressions(fres, "", rim, "A")
    rimb = ex(mat, unreal.MaterialExpressionAdd, -400, 580)
    rimb.set_editor_property("const_b", 0.55)
    MEL.connect_material_expressions(rim, "", rimb, "A")
    o1 = ex(mat, unreal.MaterialExpressionMultiply, -240, 560)
    MEL.connect_material_expressions(p_op, "", o1, "A")
    MEL.connect_material_expressions(rimb, "", o1, "B")
    o2 = ex(mat, unreal.MaterialExpressionMultiply, -110, 560)
    MEL.connect_material_expressions(o1, "", o2, "A")
    MEL.connect_material_expressions(body, "", o2, "B")
    osat = ex(mat, unreal.MaterialExpressionSaturate, 0, 560)
    MEL.connect_material_expressions(o2, "", osat, "")

    refr = ex(mat, unreal.MaterialExpressionMultiply, -400, 760)
    refr.set_editor_property("const_b", 0.12)
    MEL.connect_material_expressions(churn, "", refr, "A")
    refb = ex(mat, unreal.MaterialExpressionAdd, -240, 760)
    refb.set_editor_property("const_b", 1.0)
    MEL.connect_material_expressions(refr, "", refb, "A")

    MEL.connect_material_property(base2, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.connect_material_property(osat, "", unreal.MaterialProperty.MP_OPACITY)
    try:
        MEL.connect_material_property(refb, "", unreal.MaterialProperty.MP_REFRACTION)
    except Exception:
        pass
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_EnergyLit created (lit, refractive, emissive=accent)")

# ---------------- lit waterfall ----------------
WFL = "/Game/Arena/Beach/Materials/M_AWG_WaterfallLit"
if not EAL.does_asset_exist(WFL):
    mat = ASSET_TOOLS.create_asset("M_AWG_WaterfallLit", "/Game/Arena/Beach/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property("two_sided", True)
    try:
        mat.set_editor_property("translucency_lighting_mode",
                                unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    except Exception:
        pass
    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -900, 100)
    uv.set_editor_property("v_tiling", 6.0)
    fast = ex(mat, unreal.MaterialExpressionPanner, -760, 60)
    fast.set_editor_property("speed_y", -2.4)
    MEL.connect_material_expressions(uv, "", fast, "Coordinate")
    n1 = ex(mat, unreal.MaterialExpressionNoise, -620, 60)
    n1.set_editor_property("scale", 12.0)
    n1.set_editor_property("levels", 2)
    MEL.connect_material_expressions(fast, "", n1, "Position")
    body = ex(mat, unreal.MaterialExpressionAdd, -480, 60)
    body.set_editor_property("const_b", 0.35)
    MEL.connect_material_expressions(n1, "", body, "A")
    white = ex(mat, unreal.MaterialExpressionConstant3Vector, -480, -120)
    white.set_editor_property("constant", unreal.LinearColor(0.88, 0.94, 0.99, 1.0))
    rough = ex(mat, unreal.MaterialExpressionConstant, -300, 240)
    rough.set_editor_property("r", 0.25)
    op = ex(mat, unreal.MaterialExpressionMultiply, -300, 380)
    op.set_editor_property("const_b", 0.65)
    MEL.connect_material_expressions(body, "", op, "A")
    ops = ex(mat, unreal.MaterialExpressionSaturate, -160, 380)
    MEL.connect_material_expressions(op, "", ops, "")
    MEL.connect_material_property(white, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(ops, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_WaterfallLit created (lit, zero emissive)")

# ---------------- calmer ocean ----------------
OC2 = "/Game/Arena/Beach/Materials/M_AWG_OceanV2"
if not EAL.does_asset_exist(OC2):
    mat = ASSET_TOOLS.create_asset("M_AWG_OceanV2", "/Game/Arena/Beach/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1100, 200)
    uv.set_editor_property("u_tiling", 9.0)
    uv.set_editor_property("v_tiling", 9.0)
    pan1 = ex(mat, unreal.MaterialExpressionPanner, -950, 140)
    pan1.set_editor_property("speed_x", 0.012)
    pan1.set_editor_property("speed_y", 0.020)
    MEL.connect_material_expressions(uv, "", pan1, "Coordinate")
    w1 = ex(mat, unreal.MaterialExpressionNoise, -800, 140)
    w1.set_editor_property("scale", 3.0)
    w1.set_editor_property("levels", 3)
    MEL.connect_material_expressions(pan1, "", w1, "Position")
    pan3 = ex(mat, unreal.MaterialExpressionPanner, -950, 420)
    pan3.set_editor_property("speed_x", 0.004)
    pan3.set_editor_property("speed_y", -0.006)
    MEL.connect_material_expressions(uv, "", pan3, "Coordinate")
    patch = ex(mat, unreal.MaterialExpressionNoise, -800, 420)
    patch.set_editor_property("scale", 0.8)
    patch.set_editor_property("levels", 2)
    MEL.connect_material_expressions(pan3, "", patch, "Position")
    psh = ex(mat, unreal.MaterialExpressionPower, -660, 420)
    psh.set_editor_property("const_exponent", 3.0)
    MEL.connect_material_expressions(patch, "", psh, "Base")
    blue = ex(mat, unreal.MaterialExpressionConstant3Vector, -660, -140)
    blue.set_editor_property("constant", unreal.LinearColor(0.02, 0.28, 0.58, 1.0))
    pink = ex(mat, unreal.MaterialExpressionConstant3Vector, -660, -20)
    pink.set_editor_property("constant", unreal.LinearColor(0.80, 0.30, 0.50, 1.0))
    hue = ex(mat, unreal.MaterialExpressionLinearInterpolate, -480, -80)
    MEL.connect_material_expressions(blue, "", hue, "A")
    MEL.connect_material_expressions(pink, "", hue, "B")
    MEL.connect_material_expressions(psh, "", hue, "Alpha")
    rough = ex(mat, unreal.MaterialExpressionMultiply, -480, 260)
    rough.set_editor_property("const_b", 0.20)
    MEL.connect_material_expressions(w1, "", rough, "A")
    rb = ex(mat, unreal.MaterialExpressionAdd, -340, 260)
    rb.set_editor_property("const_b", 0.18)      # never a mirror
    MEL.connect_material_expressions(rough, "", rb, "A")
    spec = ex(mat, unreal.MaterialExpressionConstant, -340, 380)
    spec.set_editor_property("r", 0.5)
    MEL.connect_material_property(hue, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(rb, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_OceanV2 created (rough 0.18+, spec 0.5)")

# ---------------- apply to level + PPV ----------------
wfl = EAL.load_asset(WFL)
oc2 = EAL.load_asset(OC2)
les.load_level("/Game/Maps/Arena_Beach")
n = 0
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    if isinstance(a, unreal.StaticMeshActor) and label.startswith("Beach_Fall"):
        a.static_mesh_component.set_material(0, wfl)
        n += 1
    elif label == "Beach_Ocean":
        a.static_mesh_component.set_material(0, oc2)
        say("ocean -> V2")
    elif isinstance(a, unreal.PostProcessVolume):
        s = a.get_editor_property("settings")
        s.set_editor_property("override_bloom_intensity", True)
        s.set_editor_property("bloom_intensity", 0.15)
        s.set_editor_property("override_auto_exposure_bias", True)
        s.set_editor_property("auto_exposure_bias", 0.0)
        s.set_editor_property("override_lens_flare_intensity", True)
        s.set_editor_property("lens_flare_intensity", 0.0)
        a.set_editor_property("settings", s)
        say("PPV: bloom 0.15, bias 0, lens flare off")
say("%d falls -> lit" % n)
les.save_current_level()
say("PBR REBALANCE DONE")
