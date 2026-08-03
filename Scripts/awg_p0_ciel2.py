# -*- coding: utf-8 -*-
"""PHASE 0 - rollback modif 1 (atmosphere physique = scene noire, reproduit 2x)
puis modif 1-bis: ciel TOON deterministe (dome emissif gradient) - conforme a
la cible anime/cel-shading, sans toucher au chemin lumineux qui marche."""
import unreal
EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

def say(m):
    unreal.log_warning("[AWG-P0B] " + m)

def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)

# --- ciel toon (recree si absent, l'ancien asset a ete retire par la restauration) ---
P = "/Game/FX/Materials/M_AWG_CielToon"
if not EAL.does_asset_exist(P):
    mat = ASSET_TOOLS.create_asset("M_AWG_CielToon", "/Game/FX/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    horizon = ex(mat, unreal.MaterialExpressionConstant3Vector, -700, -80)
    horizon.set_editor_property("constant", unreal.LinearColor(0.62, 0.82, 0.97, 1.0))
    zenith = ex(mat, unreal.MaterialExpressionConstant3Vector, -700, 80)
    zenith.set_editor_property("constant", unreal.LinearColor(0.15, 0.42, 0.85, 1.0))
    wp = ex(mat, unreal.MaterialExpressionWorldPosition, -700, 260)
    zmask = ex(mat, unreal.MaterialExpressionComponentMask, -560, 260)
    zmask.set_editor_property("r", False); zmask.set_editor_property("g", False)
    zmask.set_editor_property("b", True); zmask.set_editor_property("a", False)
    MEL.connect_material_expressions(wp, "", zmask, "")
    zdiv = ex(mat, unreal.MaterialExpressionMultiply, -430, 260)
    zdiv.set_editor_property("const_b", 0.000045)
    MEL.connect_material_expressions(zmask, "", zdiv, "A")
    zsat = ex(mat, unreal.MaterialExpressionSaturate, -310, 260)
    MEL.connect_material_expressions(zdiv, "", zsat, "")
    grad = ex(mat, unreal.MaterialExpressionLinearInterpolate, -190, 40)
    MEL.connect_material_expressions(horizon, "", grad, "A")
    MEL.connect_material_expressions(zenith, "", grad, "B")
    MEL.connect_material_expressions(zsat, "", grad, "Alpha")
    em = ex(mat, unreal.MaterialExpressionMultiply, -60, 100)
    em.set_editor_property("const_b", 9500.0)   # calibre pour EV 15.8 (mid ~12300)
    MEL.connect_material_expressions(grad, "", em, "A")
    MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_CielToon recree")

ciel = EAL.load_asset(P)
sphere = EAL.load_asset("/Engine/BasicShapes/Sphere")
les.load_level("/Game/Maps/Arena_Slice")
have = set()
for a in list(eas.get_all_level_actors()):
    label = a.get_actor_label()
    have.add(label)
    if label == "P0_Atmosphere":
        eas.destroy_actor(a)
        say("ROLLBACK: SkyAtmosphere retiree")
    elif label == "Slice_Lumiere":
        a.light_component.set_editor_property("atmosphere_sun_light", False)
        say("ROLLBACK: flag atmosphere OFF (etat clair retabli)")
if "P0_DomeCiel" not in have:
    d = eas.spawn_actor_from_object(sphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    d.set_actor_label("P0_DomeCiel")
    d.set_actor_scale3d(unreal.Vector(900.0, 900.0, 900.0))
    d.static_mesh_component.set_material(0, ciel)
    d.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    d.static_mesh_component.set_cast_shadow(False)
    say("MODIF 1-bis: dome ciel toon pose")
les.save_current_level()
say("P0B DONE")
