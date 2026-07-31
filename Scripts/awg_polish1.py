# -*- coding: utf-8 -*-
"""Polish pass 1 — the world reads, now it must read BEAUTIFULLY.

  M_AWG_OceanV3   smooth tropical water: low-frequency swell, big soft pink
                  patches, sun glints (no more per-pixel speckle).
  Lum_Soleil      rotated so the bright half of the sky sits over the ocean
                  and the fighters catch warm front light.
  Palmiers        a crest line of palms silhouetted on the cliff top.
"""
import math
import random
import unreal

random.seed(23)
EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-POL1] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


OC3 = "/Game/Arena/Beach/Materials/M_AWG_OceanV3"
if not EAL.does_asset_exist(OC3):
    mat = ASSET_TOOLS.create_asset("M_AWG_OceanV3", "/Game/Arena/Beach/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    uv = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1100, 200)
    uv.set_editor_property("u_tiling", 2.0)
    uv.set_editor_property("v_tiling", 2.0)
    pan1 = ex(mat, unreal.MaterialExpressionPanner, -950, 140)
    pan1.set_editor_property("speed_x", 0.006)
    pan1.set_editor_property("speed_y", 0.010)
    MEL.connect_material_expressions(uv, "", pan1, "Coordinate")
    swell = ex(mat, unreal.MaterialExpressionNoise, -800, 140)
    swell.set_editor_property("scale", 1.2)
    swell.set_editor_property("levels", 2)
    swell.set_editor_property("turbulence", False)
    MEL.connect_material_expressions(pan1, "", swell, "Position")
    pan2 = ex(mat, unreal.MaterialExpressionPanner, -950, 420)
    pan2.set_editor_property("speed_x", 0.002)
    pan2.set_editor_property("speed_y", -0.003)
    MEL.connect_material_expressions(uv, "", pan2, "Coordinate")
    patch = ex(mat, unreal.MaterialExpressionNoise, -800, 420)
    patch.set_editor_property("scale", 0.22)
    patch.set_editor_property("levels", 1)
    patch.set_editor_property("turbulence", False)
    MEL.connect_material_expressions(pan2, "", patch, "Position")
    psh = ex(mat, unreal.MaterialExpressionPower, -650, 420)
    psh.set_editor_property("const_exponent", 4.0)
    MEL.connect_material_expressions(patch, "", psh, "Base")
    psat = ex(mat, unreal.MaterialExpressionSaturate, -520, 420)
    MEL.connect_material_expressions(psh, "", psat, "")
    blue = ex(mat, unreal.MaterialExpressionConstant3Vector, -650, -140)
    blue.set_editor_property("constant", unreal.LinearColor(0.013, 0.22, 0.45, 1.0))
    pink = ex(mat, unreal.MaterialExpressionConstant3Vector, -650, -20)
    pink.set_editor_property("constant", unreal.LinearColor(0.72, 0.28, 0.45, 1.0))
    hue = ex(mat, unreal.MaterialExpressionLinearInterpolate, -480, -80)
    MEL.connect_material_expressions(blue, "", hue, "A")
    MEL.connect_material_expressions(pink, "", hue, "B")
    MEL.connect_material_expressions(psat, "", hue, "Alpha")
    # gentle darkening in the swell troughs, never speckle
    sm = ex(mat, unreal.MaterialExpressionMultiply, -480, 120)
    sm.set_editor_property("const_b", 0.25)
    MEL.connect_material_expressions(swell, "", sm, "A")
    sb = ex(mat, unreal.MaterialExpressionAdd, -350, 120)
    sb.set_editor_property("const_b", 0.85)
    MEL.connect_material_expressions(sm, "", sb, "A")
    base = ex(mat, unreal.MaterialExpressionMultiply, -240, -40)
    MEL.connect_material_expressions(hue, "", base, "A")
    MEL.connect_material_expressions(sb, "", base, "B")
    rough = ex(mat, unreal.MaterialExpressionMultiply, -480, 260)
    rough.set_editor_property("const_b", 0.10)
    MEL.connect_material_expressions(swell, "", rough, "A")
    rb = ex(mat, unreal.MaterialExpressionAdd, -350, 260)
    rb.set_editor_property("const_b", 0.10)
    MEL.connect_material_expressions(rough, "", rb, "A")
    spec = ex(mat, unreal.MaterialExpressionConstant, -350, 380)
    spec.set_editor_property("r", 0.45)
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(rb, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say("M_AWG_OceanV3 (houle douce, taches roses larges)")

oc3 = EAL.load_asset(OC3)
palm_a = EAL.load_asset("/Game/Arena/Beach/Meshes/SM_Palmier_A")
palm_b = EAL.load_asset("/Game/Arena/Beach/Meshes/SM_Palmier_B")
trunk = EAL.load_asset("/Game/Arena/Beach/Materials/M_AWG_TroncPalmier")
frond = EAL.load_asset("/Game/Arena/Beach/Materials/M_AWG_Feuille")

les.load_level("/Game/Maps/Arena_Beach")
have = set()
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    have.add(label)
    if label == "Beach_Ocean" and oc3:
        a.static_mesh_component.set_material(0, oc3)
        say("ocean -> V3")
    elif label == "Lum_Soleil":
        # bright sky over the ocean side, warm light on the fighters
        a.set_actor_rotation(unreal.Rotator(-38.0, 0.0, -80.0), False)
        say("soleil tourne vers l'ocean, fin d'apres-midi tropical")

# palms on the cliff crest: silhouettes against the sky
n = 0
for i in range(12):
    label = "Beach_PalmierCrete_%02d" % i
    if label in have:
        continue
    a_deg = 210.0 + 120.0 * i / 11.0 + random.uniform(-3, 3)
    a = math.radians(a_deg)
    r = 15150.0 + random.uniform(-150, 150)
    mesh = palm_a if random.random() < 0.6 else palm_b
    if not mesh:
        continue
    act = eas.spawn_actor_from_object(mesh,
        unreal.Vector(r * math.cos(a), r * math.sin(a), 2950.0),
        unreal.Rotator(0, random.uniform(0, 360), 0))
    act.set_actor_label(label)
    s = 0.01 * random.uniform(0.9, 1.35)     # asset is x100: real palms = 0.01
    act.set_actor_scale3d(unreal.Vector(s, s, s))
    if trunk:
        act.static_mesh_component.set_material(0, trunk)
    if frond and act.static_mesh_component.get_num_materials() > 1:
        act.static_mesh_component.set_material(1, frond)
    act.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    n += 1
say("%d palmiers de crete" % n)
les.save_current_level()
say("POLISH 1 DONE")
