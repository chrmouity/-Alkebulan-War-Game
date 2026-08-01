# -*- coding: utf-8 -*-
"""Texture-driven creature material + render-validated creature import.

 1. Import the authored FX texture pack -> /Game/FX/Textures (linear).
 2. Build M_AWG_CreatureV2: crisp AAA shapes sampled from textures —
    flow streaks (2 parallax layers), foam bands, caustics (water),
    wind ribbons (WindMode), flow normal map, billow dissolve,
    fresnel depth, refraction, WPO ripple. Same parameter interface as V1.
 3. Import the render-validated creatures as LeviathanRoyalV2 /
    PantherTempeteV2 (fresh names: skeletal reimport trap) and rewire defs.
"""
import os
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()

TEXSRC = r"C:\wamp64\www\3D\_FX_Sources\textures"
FBXSRC = r"C:\wamp64\www\3D\_FX_Sources\rigged"
TEXES = ["T_FlowStreaks", "T_FlowNormal", "T_FoamBands",
         "T_Caustics", "T_WindRibbons", "T_DissolveBillow"]


def say(m):
    unreal.log_warning("[AWG-V2] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


# ---------- 1. textures ----------
tasks = []
for n in TEXES:
    t = unreal.AssetImportTask()
    t.automated = True
    t.filename = os.path.join(TEXSRC, n + ".png")
    t.destination_path = "/Game/FX/Textures"
    t.destination_name = n
    t.replace_existing = True
    t.save = True
    tasks.append(t)
ASSET_TOOLS.import_asset_tasks(tasks)
texassets = {}
for n in TEXES:
    a = EAL.load_asset("/Game/FX/Textures/%s.%s" % (n, n))
    if a:
        a.set_editor_property("srgb", False)
        try:
            a.set_editor_property("compression_settings",
                                  unreal.TextureCompressionSettings.TC_DEFAULT)
        except Exception:
            pass
        EAL.save_loaded_asset(a)
        texassets[n] = a
say("%d/%d textures importees (lineaires)" % (len(texassets), len(TEXES)))


# ---------- 2. material ----------
P = "/Game/FX/Materials/M_AWG_CreatureV2"
if not EAL.does_asset_exist(P) and len(texassets) == len(TEXES):
    mat = ASSET_TOOLS.create_asset("M_AWG_CreatureV2", "/Game/FX/Materials",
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

    def tsample(tex, x, y):
        s = ex(mat, unreal.MaterialExpressionTextureSample, x, y)
        s.set_editor_property("texture", texassets[tex])
        s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        return s

    p_color = vec("Color", (0.02, 0.24, 0.70, 1.0), -2100, -360)
    p_deep = vec("DeepColor", (0.004, 0.05, 0.18, 1.0), -2100, -220)
    p_op = scalar("Opacity", 0.9, -2100, 420)
    p_speed = scalar("FlowSpeed", 1.0, -2100, 40)
    p_foam = scalar("Foam", 1.0, -2100, 540)
    p_nits = scalar("EmissiveNits", 60.0, -2100, 180)
    p_texamt = scalar("TexAmount", 0.25, -2100, -500)
    p_wind = scalar("WindMode", 0.0, -2100, 300)
    p_dis = scalar("Dissolve", 0.0, -2100, 660)
    p_wpo = scalar("RippleCm", 5.0, -2100, 780)
    p_tex = ex(mat, unreal.MaterialExpressionTextureSampleParameter2D, -2100, -680)
    p_tex.set_editor_property("parameter_name", "BaseTex")

    uvf = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1950, 100)
    uvf.set_editor_property("coordinate_index", 1)

    def panner(px, py, x, y, coord=None):
        pa = ex(mat, unreal.MaterialExpressionPanner, x, y)
        pa.set_editor_property("speed_x", px)
        pa.set_editor_property("speed_y", py)
        MEL.connect_material_expressions(coord or uvf, "", pa, "Coordinate")
        MEL.connect_material_expressions(p_speed, "", pa, "Speed")
        return pa

    # flow streaks, two parallax layers
    panA = panner(0.0, -0.35, -1780, 40)
    sA = tsample("T_FlowStreaks", -1600, 20)
    MEL.connect_material_expressions(panA, "", sA, "UVs")
    uv17 = ex(mat, unreal.MaterialExpressionMultiply, -1780, 180)
    uv17.set_editor_property("const_b", 1.7)
    MEL.connect_material_expressions(uvf, "", uv17, "A")
    panB = panner(0.02, -0.55, -1660, 180, coord=uv17)
    sB = tsample("T_FlowStreaks", -1500, 180)
    MEL.connect_material_expressions(panB, "", sB, "UVs")
    sB08 = ex(mat, unreal.MaterialExpressionMultiply, -1340, 190)
    sB08.set_editor_property("const_b", 0.8)
    MEL.connect_material_expressions(sB, "R", sB08, "A")
    flow = ex(mat, unreal.MaterialExpressionMax, -1200, 100)
    MEL.connect_material_expressions(sA, "R", flow, "A")
    MEL.connect_material_expressions(sB08, "", flow, "B")

    # wind ribbons
    panC = panner(0.0, -0.85, -1780, 330)
    sR = tsample("T_WindRibbons", -1600, 330)
    MEL.connect_material_expressions(panC, "", sR, "UVs")
    pattern = ex(mat, unreal.MaterialExpressionLinearInterpolate, -1050, 180)
    MEL.connect_material_expressions(flow, "", pattern, "A")
    MEL.connect_material_expressions(sR, "R", pattern, "B")
    MEL.connect_material_expressions(p_wind, "", pattern, "Alpha")

    # foam bands
    panD = panner(0.0, -0.28, -1780, 480)
    sF = tsample("T_FoamBands", -1600, 480)
    MEL.connect_material_expressions(panD, "", sF, "UVs")
    foam = ex(mat, unreal.MaterialExpressionMultiply, -1420, 490)
    MEL.connect_material_expressions(sF, "R", foam, "A")
    MEL.connect_material_expressions(p_foam, "", foam, "B")

    # caustics (water only)
    panE = panner(0.03, -0.12, -1780, 630)
    sC = tsample("T_Caustics", -1600, 630)
    MEL.connect_material_expressions(panE, "", sC, "UVs")
    onemw = ex(mat, unreal.MaterialExpressionOneMinus, -1600, 740)
    MEL.connect_material_expressions(p_wind, "", onemw, "")
    caus = ex(mat, unreal.MaterialExpressionMultiply, -1420, 660)
    MEL.connect_material_expressions(sC, "R", caus, "A")
    MEL.connect_material_expressions(onemw, "", caus, "B")

    # depth tint + base texture grain
    fres = ex(mat, unreal.MaterialExpressionFresnel, -1780, -140)
    fres.set_editor_property("exponent", 2.6)
    fres.set_editor_property("base_reflect_fraction", 0.06)
    tint = ex(mat, unreal.MaterialExpressionLinearInterpolate, -1600, -260)
    MEL.connect_material_expressions(p_deep, "", tint, "A")
    MEL.connect_material_expressions(p_color, "", tint, "B")
    MEL.connect_material_expressions(fres, "", tint, "Alpha")
    texmix = ex(mat, unreal.MaterialExpressionLinearInterpolate, -1420, -320)
    MEL.connect_material_expressions(tint, "", texmix, "A")
    MEL.connect_material_expressions(p_tex, "RGB", texmix, "B")
    MEL.connect_material_expressions(p_texamt, "", texmix, "Alpha")

    pm0 = ex(mat, unreal.MaterialExpressionMultiply, -900, 120)
    pm0.set_editor_property("const_b", 0.55)
    MEL.connect_material_expressions(pattern, "", pm0, "A")
    pm1 = ex(mat, unreal.MaterialExpressionAdd, -780, 120)
    pm1.set_editor_property("const_b", 0.65)
    MEL.connect_material_expressions(pm0, "", pm1, "A")
    body0 = ex(mat, unreal.MaterialExpressionMultiply, -660, -120)
    MEL.connect_material_expressions(texmix, "", body0, "A")
    MEL.connect_material_expressions(pm1, "", body0, "B")
    causcol = ex(mat, unreal.MaterialExpressionMultiply, -660, 40)
    MEL.connect_material_expressions(p_color, "", causcol, "A")
    MEL.connect_material_expressions(caus, "", causcol, "B")
    caus05 = ex(mat, unreal.MaterialExpressionMultiply, -540, 40)
    caus05.set_editor_property("const_b", 0.5)
    MEL.connect_material_expressions(causcol, "", caus05, "A")
    body1 = ex(mat, unreal.MaterialExpressionAdd, -420, -80)
    MEL.connect_material_expressions(body0, "", body1, "A")
    MEL.connect_material_expressions(caus05, "", body1, "B")
    white = ex(mat, unreal.MaterialExpressionConstant3Vector, -540, -220)
    white.set_editor_property("constant", unreal.LinearColor(0.93, 0.97, 1.0, 1.0))
    fsat = ex(mat, unreal.MaterialExpressionSaturate, -540, 300)
    MEL.connect_material_expressions(foam, "", fsat, "")
    base = ex(mat, unreal.MaterialExpressionLinearInterpolate, -280, -140)
    MEL.connect_material_expressions(body1, "", base, "A")
    MEL.connect_material_expressions(white, "", base, "B")
    MEL.connect_material_expressions(fsat, "", base, "Alpha")

    emm = ex(mat, unreal.MaterialExpressionMultiply, -280, 40)
    MEL.connect_material_expressions(tint, "", emm, "A")
    MEL.connect_material_expressions(pm1, "", emm, "B")
    em = ex(mat, unreal.MaterialExpressionMultiply, -160, 40)
    MEL.connect_material_expressions(emm, "", em, "A")
    MEL.connect_material_expressions(p_nits, "", em, "B")

    rough = ex(mat, unreal.MaterialExpressionConstant, -160, 200)
    rough.set_editor_property("r", 0.07)
    spec = ex(mat, unreal.MaterialExpressionConstant, -160, 270)
    spec.set_editor_property("r", 1.0)

    # flow normal map (sampled linear, remapped)
    sN = tsample("T_FlowNormal", -1600, 850)
    MEL.connect_material_expressions(panA, "", sN, "UVs")
    n2x = ex(mat, unreal.MaterialExpressionMultiply, -1420, 850)
    n2x.set_editor_property("const_b", 2.0)
    MEL.connect_material_expressions(sN, "RGB", n2x, "A")
    nsub = ex(mat, unreal.MaterialExpressionAdd, -1300, 850)
    nsub.set_editor_property("const_b", -1.0)
    MEL.connect_material_expressions(n2x, "", nsub, "A")
    nrm = ex(mat, unreal.MaterialExpressionNormalize, -1180, 850)
    MEL.connect_material_expressions(nsub, "", nrm, "")

    # opacity: body rim + pattern + foam, then billow dissolve, then depth fade
    orim0 = ex(mat, unreal.MaterialExpressionMultiply, -900, 420)
    orim0.set_editor_property("const_b", 0.45)
    MEL.connect_material_expressions(fres, "", orim0, "A")
    orim = ex(mat, unreal.MaterialExpressionAdd, -780, 420)
    orim.set_editor_property("const_b", 0.62)
    MEL.connect_material_expressions(orim0, "", orim, "A")
    op0 = ex(mat, unreal.MaterialExpressionMultiply, -660, 440)
    MEL.connect_material_expressions(p_op, "", op0, "A")
    MEL.connect_material_expressions(orim, "", op0, "B")
    pat0 = ex(mat, unreal.MaterialExpressionMultiply, -660, 540)
    pat0.set_editor_property("const_b", 0.35)
    MEL.connect_material_expressions(pattern, "", pat0, "A")
    pat1 = ex(mat, unreal.MaterialExpressionAdd, -540, 540)
    pat1.set_editor_property("const_b", 0.72)
    MEL.connect_material_expressions(pat0, "", pat1, "A")
    op1 = ex(mat, unreal.MaterialExpressionMultiply, -420, 470)
    MEL.connect_material_expressions(op0, "", op1, "A")
    MEL.connect_material_expressions(pat1, "", op1, "B")
    op2 = ex(mat, unreal.MaterialExpressionAdd, -300, 470)
    MEL.connect_material_expressions(op1, "", op2, "A")
    MEL.connect_material_expressions(fsat, "", op2, "B")
    # dissolve: billow-threshold (Dissolve 0 = intact)
    sD = tsample("T_DissolveBillow", -660, 700)
    uv0 = ex(mat, unreal.MaterialExpressionTextureCoordinate, -840, 700)
    MEL.connect_material_expressions(uv0, "", sD, "UVs")
    dstep = ex(mat, unreal.MaterialExpressionSmoothStep, -480, 700)
    dstep.set_editor_property("const_max", 1.0)
    MEL.connect_material_expressions(p_dis, "", dstep, "Min")
    MEL.connect_material_expressions(sD, "R", dstep, "Value")
    op3 = ex(mat, unreal.MaterialExpressionMultiply, -180, 520)
    MEL.connect_material_expressions(op2, "", op3, "A")
    MEL.connect_material_expressions(dstep, "", op3, "B")
    osat = ex(mat, unreal.MaterialExpressionSaturate, -60, 520)
    MEL.connect_material_expressions(op3, "", osat, "")
    dfade = ex(mat, unreal.MaterialExpressionDepthFade, 60, 520)
    dfade.set_editor_property("fade_distance_default", 40.0)
    MEL.connect_material_expressions(osat, "", dfade, "InOpacity")

    refr0 = ex(mat, unreal.MaterialExpressionMultiply, -300, 640)
    refr0.set_editor_property("const_b", 0.10)
    MEL.connect_material_expressions(pattern, "", refr0, "A")
    refr = ex(mat, unreal.MaterialExpressionAdd, -180, 640)
    refr.set_editor_property("const_b", 1.02)
    MEL.connect_material_expressions(refr0, "", refr, "A")

    # WPO ripple along the flow axis
    tim = ex(mat, unreal.MaterialExpressionTime, -1780, 990)
    tmul = ex(mat, unreal.MaterialExpressionMultiply, -1660, 990)
    tmul.set_editor_property("const_b", 4.0)
    MEL.connect_material_expressions(tim, "", tmul, "A")
    vmask = ex(mat, unreal.MaterialExpressionComponentMask, -1780, 910)
    vmask.set_editor_property("r", False)
    vmask.set_editor_property("g", True)
    vmask.set_editor_property("b", False)
    vmask.set_editor_property("a", False)
    MEL.connect_material_expressions(uvf, "", vmask, "")
    vf = ex(mat, unreal.MaterialExpressionMultiply, -1660, 910)
    vf.set_editor_property("const_b", 12.56)
    MEL.connect_material_expressions(vmask, "", vf, "A")
    ph = ex(mat, unreal.MaterialExpressionSubtract, -1540, 950)
    MEL.connect_material_expressions(vf, "", ph, "A")
    MEL.connect_material_expressions(tmul, "", ph, "B")
    sn = ex(mat, unreal.MaterialExpressionSine, -1420, 950)
    MEL.connect_material_expressions(ph, "", sn, "")
    vn = ex(mat, unreal.MaterialExpressionVertexNormalWS, -1420, 1030)
    wamp = ex(mat, unreal.MaterialExpressionMultiply, -1300, 990)
    MEL.connect_material_expressions(sn, "", wamp, "A")
    MEL.connect_material_expressions(p_wpo, "", wamp, "B")
    wpo = ex(mat, unreal.MaterialExpressionMultiply, -1180, 990)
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
    say("M_AWG_CreatureV2 cree (textures AAA)")

# ---------- 3. creatures V2 ----------
got = {}
for name, v2, expect in (("LeviathanRoyal", "LeviathanRoyalV2", 4.0),
                         ("PantherTempete", "PantherTempeteV2", 3.33)):
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = True
    ui.import_animations = True
    ui.import_materials = False
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    ui.skeletal_mesh_import_data.set_editor_property("import_morph_targets", False)
    ui.skeletal_mesh_import_data.set_editor_property(
        "normal_import_method",
        unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
    t = unreal.AssetImportTask()
    t.automated = True
    t.filename = os.path.join(FBXSRC, name + ".fbx")
    t.destination_path = "/Game/FX/Rigged/" + v2
    t.destination_name = v2
    t.replace_existing = True
    t.save = True
    t.options = ui
    ASSET_TOOLS.import_asset_tasks([t])
    mesh = anim = None
    for ad in reg.get_assets_by_path("/Game/FX/Rigged/" + v2, recursive=True):
        a = ad.get_asset()
        if isinstance(a, unreal.SkeletalMesh) and not mesh:
            mesh = a
        elif isinstance(a, unreal.AnimSequence) and not anim:
            anim = a
    if mesh and anim:
        say("%s: %.2fs (attendu %.2f) %s" % (v2, anim.get_play_length(), expect,
            "OK" if abs(anim.get_play_length() - expect) < 0.3 else "!! STALE"))
        got[name] = (mesh, anim)
    else:
        say(v2 + " INCOMPLET")


def wire(def_name, mapping):
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    if not da:
        return
    fx = da.get_editor_property("fx")
    done = []
    for (mp, ap), key in mapping.items():
        if key in got:
            fx.set_editor_property(mp, got[key][0])
            fx.set_editor_property(ap, got[key][1])
            done.append(mp)
    da.set_editor_property("fx", fx)
    EAL.save_loaded_asset(da)
    say("%s -> %s" % (def_name, ", ".join(done)))


wire("DA_Fighter_Meyo", {
    ("coil_skel", "coil_anim"): "LeviathanRoyal",
    ("apparition_skel", "apparition_anim"): "LeviathanRoyal",
})
wire("DA_Fighter_Panthere", {
    ("apparition_skel", "apparition_anim"): "PantherTempete",
})
say("CREATURE V2 DONE")
