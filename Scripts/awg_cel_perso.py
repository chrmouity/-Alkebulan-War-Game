# -*- coding: utf-8 -*-
"""M_AWG_CelPerso — Storm-style character shading (family 4, definitive):
unlit; the character's own BaseTex displayed at readable brightness with a
two-tone stepped shadow from the sun direction. Characters can NEVER be murky
again, whatever the exposure. Fill light removed (engine warning + useless now).
Params: BaseTex, Nits (11000), ShadowTint (0.55,0.6,0.75), SunDir (vector).
"""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-CEL] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


P = "/Game/FX/Materials/M_AWG_CelPerso"
if not EAL.does_asset_exist(P):
    mat = ASSET_TOOLS.create_asset("M_AWG_CelPerso", "/Game/FX/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mat.set_editor_property("used_with_morph_targets", True)

    p_tex = ex(mat, unreal.MaterialExpressionTextureSampleParameter2D, -900, -120)
    p_tex.set_editor_property("parameter_name", "BaseTex")
    p_nits = ex(mat, unreal.MaterialExpressionScalarParameter, -900, 120)
    p_nits.set_editor_property("parameter_name", "Nits")
    p_nits.set_editor_property("default_value", 11000.0)
    p_shadow = ex(mat, unreal.MaterialExpressionVectorParameter, -900, 220)
    p_shadow.set_editor_property("parameter_name", "ShadowTint")
    p_shadow.set_editor_property("default_value", unreal.LinearColor(0.50, 0.55, 0.75, 1.0))
    p_sun = ex(mat, unreal.MaterialExpressionVectorParameter, -900, 360)
    p_sun.set_editor_property("parameter_name", "SunDir")
    p_sun.set_editor_property("default_value", unreal.LinearColor(0.5, 0.29, 0.82, 0.0))

    vn = ex(mat, unreal.MaterialExpressionVertexNormalWS, -700, 420)
    dp = ex(mat, unreal.MaterialExpressionDotProduct, -560, 420)
    MEL.connect_material_expressions(vn, "", dp, "A")
    MEL.connect_material_expressions(p_sun, "", dp, "B")
    # two-tone step: lit above 0.05, shadow below -- crisp anime terminator
    step = ex(mat, unreal.MaterialExpressionSmoothStep, -430, 420)
    step.set_editor_property("const_min", -0.05)
    step.set_editor_property("const_max", 0.15)
    MEL.connect_material_expressions(dp, "", step, "Value")
    tone = ex(mat, unreal.MaterialExpressionLinearInterpolate, -300, 300)
    MEL.connect_material_expressions(p_shadow, "", tone, "A")
    one = ex(mat, unreal.MaterialExpressionConstant3Vector, -430, 240)
    one.set_editor_property("constant", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    MEL.connect_material_expressions(one, "", tone, "B")
    MEL.connect_material_expressions(step, "", tone, "Alpha")

    shaded = ex(mat, unreal.MaterialExpressionMultiply, -170, 40)
    MEL.connect_material_expressions(p_tex, "RGB", shaded, "A")
    MEL.connect_material_expressions(tone, "", shaded, "B")
    em = ex(mat, unreal.MaterialExpressionMultiply, -40, 100)
    MEL.connect_material_expressions(shaded, "", em, "A")
    MEL.connect_material_expressions(p_nits, "", em, "B")
    MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_CelPerso cree")

les.load_level("/Game/Maps/Arena_Slice")
for a in list(eas.get_all_level_actors()):
    if a.get_actor_label() == "Slice_Fill":
        eas.destroy_actor(a)
        say("fill light retiree (warning moteur)")
les.save_current_level()
say("CEL DONE")
