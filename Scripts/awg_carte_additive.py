# -*- coding: utf-8 -*-
"""Phase 0 - carte VFX additive.

Diagnostic mesure en jeu (Remote Control, 2026-08-03) : les cartes utilisaient
M_AWG_EnergyLitV2 (translucide LIT, parametre Opacity force a 1). Le fond noir
des textures devenait donc une plaque noire OPAQUE qui masquait toute l'arene.

Un materiau ADDITIF ne peut mathematiquement pas produire du noir : un texel
noir n'ajoute rien, donc il disparait. C'est aussi la grammaire visuelle des
cartes d'impact de Storm 4.
"""
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
P = "/Game/FX/Materials/M_AWG_CarteAdditive"

if EAL.does_asset_exist(P):
    EAL.delete_asset(P)

mat = TOOLS.create_asset("M_AWG_CarteAdditive", "/Game/FX/Materials",
                         unreal.Material, unreal.MaterialFactoryNew())
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property("two_sided", True)

def ex(cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)

# Texture de motif (le meme parametre que celui deja pilote par le C++)
tex = ex(unreal.MaterialExpressionTextureSampleParameter2D, -900, 0)
tex.set_editor_property("parameter_name", "PatternTex")
tex.set_editor_property("texture", EAL.load_asset("/Engine/EngineResources/WhiteSquareTexture"))

uv = ex(unreal.MaterialExpressionTextureCoordinate, -1120, 120)
tile = ex(unreal.MaterialExpressionScalarParameter, -1120, 220)
tile.set_editor_property("parameter_name", "UVTile")
tile.set_editor_property("default_value", 1.0)
uvmul = ex(unreal.MaterialExpressionMultiply, -1010, 160)
MEL.connect_material_expressions(uv, "", uvmul, "A")
MEL.connect_material_expressions(tile, "", uvmul, "B")
MEL.connect_material_expressions(uvmul, "", tex, "UVs")

col = ex(unreal.MaterialExpressionVectorParameter, -900, 220)
col.set_editor_property("parameter_name", "Color")
col.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

nits = ex(unreal.MaterialExpressionScalarParameter, -900, 340)
nits.set_editor_property("parameter_name", "EmissiveNits")
nits.set_editor_property("default_value", 9500.0)

# emissive = texture * couleur * nits  -> un texel noir n'ajoute rien
m1 = ex(unreal.MaterialExpressionMultiply, -640, 60)
MEL.connect_material_expressions(tex, "RGB", m1, "A")
MEL.connect_material_expressions(col, "", m1, "B")
m2 = ex(unreal.MaterialExpressionMultiply, -460, 120)
MEL.connect_material_expressions(m1, "", m2, "A")
MEL.connect_material_expressions(nits, "", m2, "B")
MEL.connect_material_property(m2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

# En additif l'opacite ne sert qu'a doser l'apport global.
op = ex(unreal.MaterialExpressionScalarParameter, -640, 300)
op.set_editor_property("parameter_name", "Opacity")
op.set_editor_property("default_value", 1.0)
MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)

MEL.recompile_material(mat)
EAL.save_loaded_asset(mat)
print("AWG_CARTE cree: blend=%s shading=%s" % (mat.get_editor_property("blend_mode"),
                                              mat.get_editor_property("shading_model")))
