# -*- coding: utf-8 -*-
"""Phase 0 - la creature d'apparition doit etre LISIBLE, jamais une masse noire.

Diagnostic mesure en jeu (Remote Control, 2026-08-03) : en masquant le sol on
voit que la "nappe noire" qui couvrait l'arene etait la creature (panthere /
leviathan) rendue en noir integral a l'echelle d'attaque.

M_AWG_CreatureToon : additif unlit, 2 tons (corps / crete) pilotes par le
parametre Color, avec les memes noms de parametres que l'ancien materiau
(Color, EmissiveNits, FlowSpeed, TexAmount, Opacity) pour que le C++ existant
continue de le piloter sans modification.
"""
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
P = "/Game/FX/Materials/M_AWG_CreatureToon"

if EAL.does_asset_exist(P):
    EAL.delete_asset(P)

mat = TOOLS.create_asset("M_AWG_CreatureToon", "/Game/FX/Materials",
                         unreal.Material, unreal.MaterialFactoryNew())
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property("two_sided", True)
mat.set_editor_property("used_with_skeletal_mesh", True)

def ex(cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)

col = ex(unreal.MaterialExpressionVectorParameter, -900, 0)
col.set_editor_property("parameter_name", "Color")
col.set_editor_property("default_value", unreal.LinearColor(0.30, 0.62, 1.0, 1.0))

nits = ex(unreal.MaterialExpressionScalarParameter, -900, 160)
nits.set_editor_property("parameter_name", "EmissiveNits")
nits.set_editor_property("default_value", 7200.0)

# Banding cel : la normale face camera eclaircit la crete, les flancs restent
# dans le ton de base -> volume lisible sans dependre de l'eclairage du monde.
fres = ex(unreal.MaterialExpressionFresnel, -900, 320)
fres.set_editor_property("exponent", 2.0)
fres.set_editor_property("base_reflect_fraction", 0.30)
band = ex(unreal.MaterialExpressionCeil, -720, 320)
mulb = ex(unreal.MaterialExpressionMultiply, -800, 400)
mulb.set_editor_property("const_b", 2.0)
MEL.connect_material_expressions(fres, "", mulb, "A")
MEL.connect_material_expressions(mulb, "", band, "")
divb = ex(unreal.MaterialExpressionDivide, -600, 320)
divb.set_editor_property("const_b", 2.0)
MEL.connect_material_expressions(band, "", divb, "A")
# plancher a 0.55 pour que le corps ne descende jamais vers le noir
lerp = ex(unreal.MaterialExpressionLinearInterpolate, -440, 260)
floor_c = ex(unreal.MaterialExpressionConstant, -600, 200)
floor_c.set_editor_property("r", 0.55)
one_c = ex(unreal.MaterialExpressionConstant, -600, 420)
one_c.set_editor_property("r", 1.0)
MEL.connect_material_expressions(floor_c, "", lerp, "A")
MEL.connect_material_expressions(one_c, "", lerp, "B")
MEL.connect_material_expressions(divb, "", lerp, "Alpha")

m1 = ex(unreal.MaterialExpressionMultiply, -280, 80)
MEL.connect_material_expressions(col, "", m1, "A")
MEL.connect_material_expressions(lerp, "", m1, "B")
m2 = ex(unreal.MaterialExpressionMultiply, -120, 140)
MEL.connect_material_expressions(m1, "", m2, "A")
MEL.connect_material_expressions(nits, "", m2, "B")
MEL.connect_material_property(m2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

op = ex(unreal.MaterialExpressionScalarParameter, -280, 380)
op.set_editor_property("parameter_name", "Opacity")
op.set_editor_property("default_value", 1.0)
MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)

# parametres conserves pour compatibilite avec le C++ existant
for n, v in (("FlowSpeed", 1.0), ("TexAmount", 0.28), ("Foam", 0.5), ("Refract", 0.1)):
    s = ex(unreal.MaterialExpressionScalarParameter, -1100, 560 + 60 * list(
        ("FlowSpeed", "TexAmount", "Foam", "Refract")).index(n))
    s.set_editor_property("parameter_name", n)
    s.set_editor_property("default_value", v)

MEL.recompile_material(mat)
EAL.save_loaded_asset(mat)
print("AWG_CREATURE cree: blend=%s shading=%s"
      % (mat.get_editor_property("blend_mode"), mat.get_editor_property("shading_model")))
