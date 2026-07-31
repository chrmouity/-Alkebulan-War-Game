# -*- coding: utf-8 -*-
"""Readability pass — no VFX may overexpose the frame or lose its silhouette.

Caps applied:
  waterfalls  5200 -> 1250 nits (M_AWG_WaterfallV3, fresh asset)
  bloom       default -> 0.35, so stacked emissives cannot wash the screen
  exposure    histogram range pinned so a bright effect cannot crush the scene
"""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-READ] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


# ---- waterfalls at sane brightness (fresh asset; never rebuild in place) ----
WF3 = "/Game/Arena/Beach/Materials/M_AWG_WaterfallV3"
if not EAL.does_asset_exist(WF3):
    mat = ASSET_TOOLS.create_asset("M_AWG_WaterfallV3", "/Game/Arena/Beach/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)

    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1100, 100)
    uv.set_editor_property("v_tiling", 6.0)
    fast = ex(mat, unreal.MaterialExpressionPanner, -950, 40)
    fast.set_editor_property("speed_y", -2.6)
    MEL.connect_material_expressions(uv, "", fast, "Coordinate")
    slow = ex(mat, unreal.MaterialExpressionPanner, -950, 240)
    slow.set_editor_property("speed_y", -1.1)
    MEL.connect_material_expressions(uv, "", slow, "Coordinate")
    n1 = ex(mat, unreal.MaterialExpressionNoise, -800, 40)
    n1.set_editor_property("scale", 14.0)
    n1.set_editor_property("levels", 2)
    MEL.connect_material_expressions(fast, "", n1, "Position")
    n2 = ex(mat, unreal.MaterialExpressionNoise, -800, 240)
    n2.set_editor_property("scale", 5.0)
    n2.set_editor_property("levels", 3)
    MEL.connect_material_expressions(slow, "", n2, "Position")
    st = ex(mat, unreal.MaterialExpressionMultiply, -640, 140)
    MEL.connect_material_expressions(n1, "", st, "A")
    MEL.connect_material_expressions(n2, "", st, "B")
    body = ex(mat, unreal.MaterialExpressionAdd, -500, 140)
    body.set_editor_property("const_b", 0.45)
    MEL.connect_material_expressions(st, "", body, "A")

    tint = ex(mat, unreal.MaterialExpressionConstant3Vector, -500, -120)
    tint.set_editor_property("constant", unreal.LinearColor(0.80, 0.90, 0.97, 1.0))
    em0 = ex(mat, unreal.MaterialExpressionMultiply, -340, -60)
    MEL.connect_material_expressions(tint, "", em0, "A")
    MEL.connect_material_expressions(body, "", em0, "B")
    em = ex(mat, unreal.MaterialExpressionMultiply, -200, -60)
    em.set_editor_property("const_b", 1250.0)   # visible in daylight, never a blob
    MEL.connect_material_expressions(em0, "", em, "A")

    op = ex(mat, unreal.MaterialExpressionMultiply, -200, 260)
    op.set_editor_property("const_b", 0.7)
    MEL.connect_material_expressions(body, "", op, "A")
    ops = ex(mat, unreal.MaterialExpressionSaturate, -60, 260)
    MEL.connect_material_expressions(op, "", ops, "")

    MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(ops, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_WaterfallV3 created (1250 nits)")

wf3 = EAL.load_asset(WF3)
les.load_level("/Game/Maps/Arena_Beach")
n = 0
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    if isinstance(a, unreal.StaticMeshActor) and label.startswith("Beach_Fall"):
        a.static_mesh_component.set_material(0, wf3)
        n += 1
    elif isinstance(a, unreal.PostProcessVolume):
        s = a.get_editor_property("settings")
        # bloom must accent, never wash
        s.set_editor_property("override_bloom_intensity", True)
        s.set_editor_property("bloom_intensity", 0.35)
        # exposure floor/ceiling: one hot effect cannot crush the whole frame
        s.set_editor_property("override_auto_exposure_min_brightness", True)
        s.set_editor_property("auto_exposure_min_brightness", 8.0)
        s.set_editor_property("override_auto_exposure_max_brightness", True)
        s.set_editor_property("auto_exposure_max_brightness", 14.0)
        a.set_editor_property("settings", s)
        say("%s: bloom 0.35, EV clamp [8..14]" % label)
say("%d waterfall surfaces -> V3" % n)
les.save_current_level()
say("READABILITY DONE")
