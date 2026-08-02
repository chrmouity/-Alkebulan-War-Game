# -*- coding: utf-8 -*-
"""M_AWG_OceanV4: tropical turquoise with broad soft PINK patches (Chris's
signature), gentle swell, sun glints. Fresh asset, applied to Beach_Ocean."""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-OC4] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


P = "/Game/Arena/Beach/Materials/M_AWG_OceanV4"
if not EAL.does_asset_exist(P):
    mat = ASSET_TOOLS.create_asset("M_AWG_OceanV4", "/Game/Arena/Beach/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1100, 200)
    uv.set_editor_property("u_tiling", 1.5)
    uv.set_editor_property("v_tiling", 1.5)
    pan1 = ex(mat, unreal.MaterialExpressionPanner, -950, 140)
    pan1.set_editor_property("speed_x", 0.004)
    pan1.set_editor_property("speed_y", 0.007)
    MEL.connect_material_expressions(uv, "", pan1, "Coordinate")
    swell = ex(mat, unreal.MaterialExpressionNoise, -800, 140)
    swell.set_editor_property("scale", 0.9)
    swell.set_editor_property("levels", 2)
    swell.set_editor_property("turbulence", False)
    MEL.connect_material_expressions(pan1, "", swell, "Position")
    pan2 = ex(mat, unreal.MaterialExpressionPanner, -950, 420)
    pan2.set_editor_property("speed_x", 0.0015)
    pan2.set_editor_property("speed_y", -0.002)
    MEL.connect_material_expressions(uv, "", pan2, "Coordinate")
    patch = ex(mat, unreal.MaterialExpressionNoise, -800, 420)
    patch.set_editor_property("scale", 0.15)
    patch.set_editor_property("levels", 1)
    patch.set_editor_property("turbulence", False)
    MEL.connect_material_expressions(pan2, "", patch, "Position")
    psh = ex(mat, unreal.MaterialExpressionPower, -650, 420)
    psh.set_editor_property("const_exponent", 3.2)
    MEL.connect_material_expressions(patch, "", psh, "Base")
    psat = ex(mat, unreal.MaterialExpressionSaturate, -520, 420)
    MEL.connect_material_expressions(psh, "", psat, "")
    turq = ex(mat, unreal.MaterialExpressionConstant3Vector, -650, -140)
    turq.set_editor_property("constant", unreal.LinearColor(0.02, 0.38, 0.42, 1.0))
    pink = ex(mat, unreal.MaterialExpressionConstant3Vector, -650, -20)
    pink.set_editor_property("constant", unreal.LinearColor(0.78, 0.30, 0.48, 1.0))
    hue = ex(mat, unreal.MaterialExpressionLinearInterpolate, -480, -80)
    MEL.connect_material_expressions(turq, "", hue, "A")
    MEL.connect_material_expressions(pink, "", hue, "B")
    MEL.connect_material_expressions(psat, "", hue, "Alpha")
    sm = ex(mat, unreal.MaterialExpressionMultiply, -480, 140)
    sm.set_editor_property("const_b", 0.18)
    MEL.connect_material_expressions(swell, "", sm, "A")
    sb = ex(mat, unreal.MaterialExpressionAdd, -350, 140)
    sb.set_editor_property("const_b", 0.90)
    MEL.connect_material_expressions(sm, "", sb, "A")
    base = ex(mat, unreal.MaterialExpressionMultiply, -240, -40)
    MEL.connect_material_expressions(hue, "", base, "A")
    MEL.connect_material_expressions(sb, "", base, "B")
    rough = ex(mat, unreal.MaterialExpressionMultiply, -480, 260)
    rough.set_editor_property("const_b", 0.15)
    MEL.connect_material_expressions(swell, "", rough, "A")
    rb = ex(mat, unreal.MaterialExpressionAdd, -350, 260)
    rb.set_editor_property("const_b", 0.10)
    MEL.connect_material_expressions(rough, "", rb, "A")
    spec = ex(mat, unreal.MaterialExpressionConstant, -350, 380)
    spec.set_editor_property("r", 0.5)
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(rb, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_OceanV4 (turquoise, taches roses larges)")

oc = EAL.load_asset(P)
les.load_level("/Game/Maps/Arena_Beach")
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Beach_Ocean" and oc:
        a.static_mesh_component.set_material(0, oc)
        say("Beach_Ocean -> V4")
les.save_current_level()
say("OCEAN V4 DONE")
