# -*- coding: utf-8 -*-
"""WIND family fix, per spec: additive master (cannot be black by construction),
white progressive wisps driven by the pack's own particle-color curves.

  M_AWG_VentAdditif: BLEND_ADDITIVE unlit,
    emissive = Texture.r^AlphaPow x Color x ParticleColor.rgb x ParticleColor.a x Nits
  Re-parent the wind MIs onto it; assign textures by name where the old parent
  hard-wired them. Refraction MIs stay untouched (subtle distortion is fine).
"""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def say(m):
    unreal.log_warning("[AWG-VENT] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


P = "/Game/FX/Materials/M_AWG_VentAdditif"
if not EAL.does_asset_exist(P):
    mat = ASSET_TOOLS.create_asset("M_AWG_VentAdditif", "/Game/FX/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_niagara_sprites", True)
    mat.set_editor_property("used_with_niagara_ribbons", True)
    mat.set_editor_property("used_with_niagara_mesh_particles", True)

    p_tex = ex(mat, unreal.MaterialExpressionTextureSampleParameter2D, -900, -100)
    p_tex.set_editor_property("parameter_name", "Texture")
    p_col = ex(mat, unreal.MaterialExpressionVectorParameter, -900, 140)
    p_col.set_editor_property("parameter_name", "Color")
    p_col.set_editor_property("default_value", unreal.LinearColor(0.95, 0.97, 1.0, 1.0))
    p_nits = ex(mat, unreal.MaterialExpressionScalarParameter, -900, 280)
    p_nits.set_editor_property("parameter_name", "Nits")
    p_nits.set_editor_property("default_value", 6000.0)
    p_pow = ex(mat, unreal.MaterialExpressionScalarParameter, -900, 360)
    p_pow.set_editor_property("parameter_name", "AlphaPow")
    p_pow.set_editor_property("default_value", 1.2)

    pc = ex(mat, unreal.MaterialExpressionParticleColor, -900, 480)

    shaped = ex(mat, unreal.MaterialExpressionPower, -650, -40)
    MEL.connect_material_expressions(p_tex, "R", shaped, "Base")
    MEL.connect_material_expressions(p_pow, "", shaped, "Exp")
    c1 = ex(mat, unreal.MaterialExpressionMultiply, -520, 60)
    MEL.connect_material_expressions(shaped, "", c1, "A")
    MEL.connect_material_expressions(p_col, "", c1, "B")
    c2 = ex(mat, unreal.MaterialExpressionMultiply, -400, 120)
    MEL.connect_material_expressions(c1, "", c2, "A")
    MEL.connect_material_expressions(pc, "", c2, "B")
    ca = ex(mat, unreal.MaterialExpressionMultiply, -280, 200)
    MEL.connect_material_expressions(c2, "", ca, "A")
    MEL.connect_material_expressions(pc, "A", ca, "B")
    em = ex(mat, unreal.MaterialExpressionMultiply, -160, 140)
    MEL.connect_material_expressions(ca, "", em, "A")
    MEL.connect_material_expressions(p_nits, "", em, "B")
    MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_VentAdditif cree")

master = EAL.load_asset(P)

# pack textures inventory for name-matched assignment
textures = {}
for ad in reg.get_assets_by_path("/Game/VFX_Wind_Pack", recursive=True):
    a = ad.get_asset()
    if isinstance(a, unreal.Texture2D):
        textures[a.get_name().lower()] = a
say("textures pack: %s" % ", ".join(sorted(textures.keys())))


def find_tex(*needles):
    for n in needles:
        for k, v in textures.items():
            if n in k:
                return v
    return None


REPARENT = {
    # MIs whose old parent exposed "Texture": value carries over automatically
    "MI_Disk": None,
    "MI_Impact": None,
    "MI_Wind_DefaultSphereMask": None,
    "MI_Tornado_impact": None,
    "MI_WindImpulse_1": None,
    "MI_WindImpulse_2": None,
    "MI_Wind_ExplosionSlash": None,
    # hard-wired parents: assign a matching pack texture by name
    "MI_Wind_Slash_Aura": find_tex("slash", "trail"),
    "MI_Wind_whirlwind": find_tex("spiral", "whirl", "pulse"),
    "MI_Wind_whirlwind_2": find_tex("spiral", "whirl", "pulse"),
    "MI_Wind_Panner": find_tex("airflow", "panner", "wind_1"),
    "MI_WindSpiral": find_tex("spiral"),
}
n = 0
for ad in reg.get_assets_by_path("/Game/VFX_Wind_Pack", recursive=True):
    name = str(ad.asset_name)
    if name not in REPARENT:
        continue
    mi = ad.get_asset()
    old_tex = None
    for tpv in mi.get_editor_property("texture_parameter_values"):
        if str(tpv.get_editor_property("parameter_info").get_editor_property("name")) == "Texture":
            old_tex = tpv.get_editor_property("parameter_value")
    mi.set_editor_property("parent", master)
    tex = old_tex or REPARENT[name]
    if tex:
        MEL.set_material_instance_texture_parameter_value(mi, "Texture", tex)
    EAL.save_loaded_asset(mi)
    say("re-parente %s (tex=%s)" % (name, tex.get_name() if tex else "defaut"))
    n += 1
say("%d MIs vent -> additif blanc" % n)
say("VENT DONE")
