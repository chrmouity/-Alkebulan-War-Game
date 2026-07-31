# -*- coding: utf-8 -*-
"""Import the elemental FX meshes, author the energy material, and wire both
into the fighter definitions.

Every mesh is decimated on the way in (Chris runs an Intel Iris Xe: SM5, no
Nanite), targeting a triangle budget rather than a fixed percentage so heavy
Meshy exports come down hard while light ones are left alone. Textures are
capped at 1024 since these are translucent overlays.
"""
import os
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()
DL = r"C:\Users\chris\Downloads"

# name -> (file, destination, triangle budget, texture cap)
FX_MESHES = {
    "Leviathan":  ("Meshy_AI_Cerulean_Leviathans_0730173530_texture.glb", "/Game/FX/Water", 40000, 1024),
    "VortexEau":  ("Meshy_AI_Azure_Vortex_0730173755_texture.glb",        "/Game/FX/Water", 25000, 1024),
    "SplashEau":  ("Meshy_AI_Ice_Crown_Burst_0730173451_texture.glb",     "/Game/FX/Water", 30000, 1024),
    "LionVent":   ("Meshy_AI_Lion_of_the_Storm_0730175401_texture.glb",   "/Game/FX/Wind",  60000, 1024),
}


def say(m):
    unreal.log_warning("[AWG-FX] " + m)


def import_glb(path, dest):
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    ASSET_TOOLS.import_asset_tasks([task])
    found = []
    for p in list(task.imported_object_paths):
        a = unreal.load_asset(p)
        if a:
            found.append(a)
    if not found:
        for ad in reg.get_assets_by_path(dest, recursive=True):
            a = ad.get_asset()
            if a:
                found.append(a)
    return found


def tri_count(mesh):
    try:
        return unreal.get_editor_subsystem(
            unreal.StaticMeshEditorSubsystem).get_number_triangles(mesh, 0)
    except Exception:
        return -1


def decimate(mesh, budget):
    """Bring LOD0 down to the triangle budget and add cheaper LODs below it."""
    try:
        sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        before = tri_count(mesh)
        if before <= 0:
            say("   %s: triangle count unavailable, skipping decimation" % mesh.get_name())
            return
        if before <= budget:
            say("   %s: %d tris, already under budget" % (mesh.get_name(), before))
            return
        pct = max(0.02, float(budget) / float(before))
        opts = unreal.EditorScriptingMeshReductionOptions()
        opts.auto_compute_lod_screen_size = True
        opts.reduction_settings = [
            unreal.EditorScriptingMeshReductionSettings(percent_triangles=pct),
            unreal.EditorScriptingMeshReductionSettings(percent_triangles=pct * 0.45),
            unreal.EditorScriptingMeshReductionSettings(percent_triangles=pct * 0.18),
        ]
        sms.set_lods(mesh, opts)
        after = tri_count(mesh)
        say("   %s: %d -> %d tris (%.0f%%), 3 LODs" % (mesh.get_name(), before, after, pct * 100))
    except Exception:
        say("   decimation failed for %s:\n%s" % (mesh.get_name(), traceback.format_exc()))


def shrink_texture(tex, cap):
    try:
        tex.set_editor_property("max_texture_size", cap)
        # These maps only ever feed a translucent overlay.
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_EFFECTS)
        EAL.save_loaded_asset(tex)
        return True
    except Exception:
        return False


def disable_nanite(mesh):
    try:
        ns = mesh.get_editor_property("nanite_settings")
        if ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", False)
            mesh.set_editor_property("nanite_settings", ns)
    except Exception:
        pass


# ---------------------------------------------------------------- 1. meshes
imported = {}
for key, (fname, dest, budget, texcap) in FX_MESHES.items():
    path = os.path.join(DL, fname)
    if not os.path.isfile(path):
        say("MISSING source: %s" % fname)
        continue
    say("=== %s ===" % key)
    try:
        assets = import_glb(path, dest + "/" + key)
        mesh = next((a for a in assets if isinstance(a, unreal.StaticMesh)), None)
        if not mesh:
            # Interchange may have produced a skeletal mesh; fall back to a scan.
            for ad in reg.get_assets_by_path(dest + "/" + key, recursive=True):
                a = ad.get_asset()
                if isinstance(a, unreal.StaticMesh):
                    mesh = a
                    break
        if not mesh:
            say("   no static mesh produced")
            continue
        disable_nanite(mesh)
        decimate(mesh, budget)
        EAL.save_loaded_asset(mesh)
        imported[key] = mesh

        n = 0
        for ad in reg.get_assets_by_path(dest + "/" + key, recursive=True):
            a = ad.get_asset()
            if isinstance(a, unreal.Texture2D) and shrink_texture(a, texcap):
                n += 1
        say("   %d textures capped at %d" % (n, texcap))
    except Exception:
        say("   FAILED %s:\n%s" % (key, traceback.format_exc()))

# ------------------------------------------------------------- 2. material
MAT_PATH = "/Game/FX/Materials/M_AWG_Energy"
mat = EAL.load_asset(MAT_PATH)
if not mat:
    try:
        mat = ASSET_TOOLS.create_asset("M_AWG_Energy", "/Game/FX/Materials",
                                       unreal.Material, unreal.MaterialFactoryNew())
        MEL = unreal.MaterialEditingLibrary

        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property("two_sided", True)

        color = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -800, -200)
        color.set_editor_property("parameter_name", "Color")
        color.set_editor_property("default_value", unreal.LinearColor(0.08, 0.45, 1.0, 1.0))

        opacity = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -800, 120)
        opacity.set_editor_property("parameter_name", "Opacity")
        opacity.set_editor_property("default_value", 1.0)

        boost = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -500, -200)
        boost.set_editor_property("const_b", 4.0)
        MEL.connect_material_expressions(color, "", boost, "A")

        # Rim light: energy reads brightest at grazing angles.
        fres = MEL.create_material_expression(mat, unreal.MaterialExpressionFresnel, -800, 320)
        fres.set_editor_property("exponent", 2.0)
        fres.set_editor_property("base_reflect_fraction", 0.35)

        opmul = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -450, 200)
        MEL.connect_material_expressions(fres, "", opmul, "A")
        MEL.connect_material_expressions(opacity, "", opmul, "B")

        MEL.connect_material_property(boost, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.connect_material_property(opmul, "", unreal.MaterialProperty.MP_OPACITY)

        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat)
        say("material M_AWG_Energy created (translucent unlit, Color + Opacity params)")
    except Exception:
        say("material creation failed:\n%s" % traceback.format_exc())
else:
    say("material already exists")

# ------------------------------------------------------------ 3. fighter FX
def set_fx(def_name, element, color, projectile, coil, burst, apparition, scale, clones):
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    if not da:
        say("def missing: %s" % def_name)
        return
    fx = da.get_editor_property("fx")
    fx.set_editor_property("element", element)
    fx.set_editor_property("color", color)
    for prop, mesh in (("projectile_mesh", projectile), ("coil_mesh", coil),
                       ("burst_mesh", burst), ("apparition_mesh", apparition)):
        if mesh:
            fx.set_editor_property(prop, mesh)
    fx.set_editor_property("apparition_scale", scale)
    fx.set_editor_property("speed_clones", clones)
    da.set_editor_property("fx", fx)
    EAL.save_loaded_asset(da)
    say("%s -> element=%s proj=%s coil=%s burst=%s apparition=%s" % (
        def_name, element,
        projectile.get_name() if projectile else "-",
        coil.get_name() if coil else "-",
        burst.get_name() if burst else "-",
        apparition.get_name() if apparition else "-"))


set_fx("DA_Fighter_Meyo", unreal.AWGElement.WATER,
       unreal.LinearColor(0.06, 0.42, 1.0, 1.0),
       imported.get("VortexEau"), imported.get("Leviathan"),
       imported.get("SplashEau"), imported.get("Leviathan"), 3.5, False)

set_fx("DA_Fighter_Panthere", unreal.AWGElement.WIND,
       unreal.LinearColor(0.75, 0.92, 1.0, 1.0),
       None, None, None, imported.get("LionVent"), 4.5, True)

for other in ("DA_Fighter_LeopardCloak", "DA_Fighter_GuerrierBleu"):
    set_fx(other, unreal.AWGElement.WIND,
           unreal.LinearColor(0.8, 0.85, 1.0, 1.0),
           None, None, None, None, 4.0, True)

say("FX ASSETS DONE")
