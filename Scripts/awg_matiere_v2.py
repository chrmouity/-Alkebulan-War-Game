# -*- coding: utf-8 -*-
"""Second PBR material pass (fresh assets, never in-place):

  M_AWG_EnergyLitV2  adds animated normals (two panning noises) and DepthFade
                     so powers meet the ground softly. Loaded first by C++.
  M_AWG_SandV3       fine warm-white grain, no more marble gravel.
  M_AWG_RocheV2      dark layered basalt, two noise scales, no red cast.
Reassigned to terrain / cliff / boulders in Arena_Beach.
"""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-MAT2] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


# ---------------- energy V2 ----------------
LIT2 = "/Game/FX/Materials/M_AWG_EnergyLitV2"
if not EAL.does_asset_exist(LIT2):
    mat = ASSET_TOOLS.create_asset("M_AWG_EnergyLitV2", "/Game/FX/Materials",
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

    base = ex(mat, unreal.MaterialExpressionMultiply, -400, -260)
    MEL.connect_material_expressions(tint, "", base, "A")
    MEL.connect_material_expressions(body, "", base, "B")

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

    em = ex(mat, unreal.MaterialExpressionMultiply, -240, 60)
    MEL.connect_material_expressions(tint, "", em, "A")
    MEL.connect_material_expressions(p_nits, "", em, "B")

    rough = ex(mat, unreal.MaterialExpressionConstant, -240, 300)
    rough.set_editor_property("r", 0.12)
    spec = ex(mat, unreal.MaterialExpressionConstant, -240, 380)
    spec.set_editor_property("r", 1.0)

    # animated surface normals: the skin itself ripples
    nrmx = ex(mat, unreal.MaterialExpressionAdd, -820, -40)
    nrmx.set_editor_property("const_b", -0.5)
    MEL.connect_material_expressions(n1, "", nrmx, "A")
    nrmy = ex(mat, unreal.MaterialExpressionAdd, -820, 40)
    nrmy.set_editor_property("const_b", -0.5)
    MEL.connect_material_expressions(n2, "", nrmy, "A")
    nsx = ex(mat, unreal.MaterialExpressionMultiply, -700, -40)
    nsx.set_editor_property("const_b", 1.6)
    MEL.connect_material_expressions(nrmx, "", nsx, "A")
    nsy = ex(mat, unreal.MaterialExpressionMultiply, -700, 40)
    nsy.set_editor_property("const_b", 1.6)
    MEL.connect_material_expressions(nrmy, "", nsy, "A")
    app1 = ex(mat, unreal.MaterialExpressionAppendVector, -560, 0)
    MEL.connect_material_expressions(nsx, "", app1, "A")
    MEL.connect_material_expressions(nsy, "", app1, "B")
    one = ex(mat, unreal.MaterialExpressionConstant, -560, 90)
    one.set_editor_property("r", 1.0)
    app2 = ex(mat, unreal.MaterialExpressionAppendVector, -430, 20)
    MEL.connect_material_expressions(app1, "", app2, "A")
    MEL.connect_material_expressions(one, "", app2, "B")
    nrm = ex(mat, unreal.MaterialExpressionNormalize, -300, 20)
    MEL.connect_material_expressions(app2, "", nrm, "")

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
    # soft contact with sand and water: no hard clipping line
    dfade = ex(mat, unreal.MaterialExpressionDepthFade, 110, 560)
    dfade.set_editor_property("fade_distance_default", 42.0)
    MEL.connect_material_expressions(osat, "", dfade, "InOpacity")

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
    MEL.connect_material_property(nrm, "", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(dfade, "", unreal.MaterialProperty.MP_OPACITY)
    try:
        MEL.connect_material_property(refb, "", unreal.MaterialProperty.MP_REFRACTION)
    except Exception:
        pass
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_EnergyLitV2 (normales animees + depth fade)")


def ground_mat(name, col, col2, rough_v, fine, broad):
    path = "/Game/Arena/Beach/Materials/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    mat = ASSET_TOOLS.create_asset(name, "/Game/Arena/Beach/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    wp = ex(mat, unreal.MaterialExpressionWorldPosition, -900, 60)
    nf = ex(mat, unreal.MaterialExpressionNoise, -700, 20)
    nf.set_editor_property("scale", fine)
    nf.set_editor_property("levels", 2)
    MEL.connect_material_expressions(wp, "", nf, "Position")
    nb = ex(mat, unreal.MaterialExpressionNoise, -700, 220)
    nb.set_editor_property("scale", broad)
    nb.set_editor_property("levels", 3)
    MEL.connect_material_expressions(wp, "", nb, "Position")
    ca = ex(mat, unreal.MaterialExpressionConstant3Vector, -700, -180)
    ca.set_editor_property("constant", unreal.LinearColor(*col))
    cb = ex(mat, unreal.MaterialExpressionConstant3Vector, -700, -60)
    cb.set_editor_property("constant", unreal.LinearColor(*col2))
    mixed = ex(mat, unreal.MaterialExpressionLinearInterpolate, -520, -100)
    MEL.connect_material_expressions(ca, "", mixed, "A")
    MEL.connect_material_expressions(cb, "", mixed, "B")
    MEL.connect_material_expressions(nb, "", mixed, "Alpha")
    # fine grain modulates gently (0.9..1.1), never marble contrast
    g1 = ex(mat, unreal.MaterialExpressionMultiply, -520, 60)
    g1.set_editor_property("const_b", 0.2)
    MEL.connect_material_expressions(nf, "", g1, "A")
    g2 = ex(mat, unreal.MaterialExpressionAdd, -400, 60)
    g2.set_editor_property("const_b", 0.9)
    MEL.connect_material_expressions(g1, "", g2, "A")
    fin = ex(mat, unreal.MaterialExpressionMultiply, -260, -40)
    MEL.connect_material_expressions(mixed, "", fin, "A")
    MEL.connect_material_expressions(g2, "", fin, "B")
    r = ex(mat, unreal.MaterialExpressionConstant, -260, 200)
    r.set_editor_property("r", rough_v)
    MEL.connect_material_property(fin, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say(name + " created")
    return mat


sand3 = ground_mat("M_AWG_SandV3", (0.62, 0.57, 0.47, 1.0), (0.55, 0.50, 0.40, 1.0),
                   0.78, 0.9, 0.004)
rock2 = ground_mat("M_AWG_RocheV2", (0.14, 0.135, 0.13, 1.0), (0.22, 0.21, 0.19, 1.0),
                   0.92, 0.15, 0.0025)

les.load_level("/Game/Maps/Arena_Beach")
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    if label == "Beach_Terrain":
        a.static_mesh_component.set_material(0, sand3)
    elif label == "Beach_Falaise" or label.startswith("Beach_Rocher"):
        a.static_mesh_component.set_material(0, rock2)
les.save_current_level()
say("terrain -> SandV3, falaise+rochers -> RocheV2 | MAT2 DONE")
