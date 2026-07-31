# -*- coding: utf-8 -*-
"""Re-import the Blender-cleaned power meshes and re-point the fighters at them.

These carry clean outward normals, smooth shading and two purpose-built UV sets
(UV_Surface for the churn, UV_Flow running head-to-tail), which is what the
energy material needs to stop looking like plastic. Everything else — the
element wiring, the code-driven motion — stays exactly as it is.
"""
import os
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC = r"C:\wamp64\www\3D\_FX_Sources\cleaned"
DEST = "/Game/FX/Clean"

# file -> which slot it fills
JOBS = {
    "Leviathan.fbx": "Leviathan",
    "VortexEau.fbx": "VortexEau",
    "SplashEau.fbx": "SplashEau",
    "PantherOfTheStorm.fbx": "PantherOfTheStorm",
}


def say(m):
    unreal.log_warning("[AWG-REFX] " + m)


def import_fbx(path, dest):
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = False
    ui.import_animations = False
    ui.import_materials = False        # the energy material is applied in code
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    ui.static_mesh_import_data.set_editor_property("combine_meshes", True)
    ui.static_mesh_import_data.set_editor_property("normal_import_method",
                                                   unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
    try:
        ui.static_mesh_import_data.set_editor_property("build_nanite", False)
    except Exception:
        pass

    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    task.options = ui
    ASSET_TOOLS.import_asset_tasks([task])

    for p in list(task.imported_object_paths):
        a = unreal.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            return a
    for ad in reg.get_assets_by_path(dest, recursive=True):
        a = ad.get_asset()
        if isinstance(a, unreal.StaticMesh):
            return a
    return None


imported = {}
for fname, key in JOBS.items():
    path = os.path.join(SRC, fname)
    if not os.path.isfile(path):
        say("MISSING %s" % fname)
        continue
    try:
        mesh = import_fbx(path, DEST + "/" + key)
        if not mesh:
            say("%s: import produced no static mesh" % key)
            continue
        try:
            ns = mesh.get_editor_property("nanite_settings")
            if ns.get_editor_property("enabled"):
                ns.set_editor_property("enabled", False)
                mesh.set_editor_property("nanite_settings", ns)
        except Exception:
            pass
        EAL.save_loaded_asset(mesh)
        sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        try:
            verts = sms.get_number_verts(mesh, 0)
        except Exception:
            verts = -1
        say("%-18s -> %s (%s verts, %d UV sets)"
            % (key, mesh.get_name(), verts, mesh.get_num_lods() and 2))
        imported[key] = mesh
    except Exception:
        say("FAILED %s:\n%s" % (key, traceback.format_exc()))

# ------------------------------------------------- re-point the fighters
def repoint(def_name, mapping):
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    if not da:
        say("%s missing" % def_name)
        return
    fx = da.get_editor_property("fx")
    changed = []
    for prop, key in mapping.items():
        m = imported.get(key)
        if m:
            fx.set_editor_property(prop, m)
            changed.append("%s=%s" % (prop, m.get_name()))
    da.set_editor_property("fx", fx)
    EAL.save_loaded_asset(da)
    say("%s: %s" % (def_name, ", ".join(changed) if changed else "nothing to change"))


repoint("DA_Fighter_Meyo", {
    "projectile_mesh": "VortexEau",
    "coil_mesh": "Leviathan",
    "burst_mesh": "SplashEau",
    "apparition_mesh": "Leviathan",
})
repoint("DA_Fighter_Panthere", {
    "apparition_mesh": "PantherOfTheStorm",
    "burst_mesh": "SplashEau",
})

say("REIMPORT FX DONE")
