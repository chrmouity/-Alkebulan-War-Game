# -*- coding: utf-8 -*-
"""Import the Blender-rigged powers (skeleton + baked loop) and wire them in.

These replace the static props: each one now deforms on its own — the sea-dragon
undulates, the vortex screws around its axis, the beast breathes and lunges.
The static meshes stay assigned as a fallback, so nothing breaks if an import
misses.
"""
import os
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC = r"C:\wamp64\www\3D\_FX_Sources\rigged"
DEST = "/Game/FX/Rigged"
NAMES = ["Leviathan", "VortexEau", "SplashEau", "PantherOfTheStorm"]


def say(m):
    unreal.log_warning("[AWG-RIGFX] " + m)


def import_rigged(path, dest):
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = True
    ui.import_animations = True          # the baked loop from Blender
    # Import the artwork: the energy shader blends the mesh's own base colour
    # in, so a dragon still looks scaled and a beast still looks furred.
    ui.import_materials = True
    ui.import_textures = True
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    ui.skeletal_mesh_import_data.set_editor_property("import_morph_targets", False)
    ui.skeletal_mesh_import_data.set_editor_property(
        "normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)

    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    task.options = ui
    ASSET_TOOLS.import_asset_tasks([task])

    mesh = anim = None
    for p in list(task.imported_object_paths):
        a = unreal.load_asset(p)
        if isinstance(a, unreal.SkeletalMesh) and not mesh:
            mesh = a
        elif isinstance(a, unreal.AnimSequence) and not anim:
            anim = a
    if not mesh or not anim:
        for ad in reg.get_assets_by_path(dest, recursive=True):
            a = ad.get_asset()
            if isinstance(a, unreal.SkeletalMesh) and not mesh:
                mesh = a
            elif isinstance(a, unreal.AnimSequence) and not anim:
                anim = a
    return mesh, anim


got = {}
for name in NAMES:
    path = os.path.join(SRC, name + ".fbx")
    if not os.path.isfile(path):
        say("MISSING %s.fbx" % name)
        continue
    try:
        mesh, anim = import_rigged(path, DEST + "/" + name)
        if not mesh:
            say("%s: no skeletal mesh produced" % name)
            continue
        say("%-18s mesh=%-34s anim=%-30s dur=%s"
            % (name, mesh.get_name()[:34],
               anim.get_name()[:30] if anim else "NONE",
               ("%.2fs" % anim.get_play_length()) if anim else "-"))
        if not anim:
            say("   !! no animation imported — the power will not deform")
        got[name] = (mesh, anim)
    except Exception:
        say("FAILED %s:\n%s" % (name, traceback.format_exc()))


def wire(def_name, mapping):
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    if not da:
        say("%s missing" % def_name)
        return
    fx = da.get_editor_property("fx")
    done = []
    for (mesh_prop, anim_prop), key in mapping.items():
        pair = got.get(key)
        if not pair:
            continue
        mesh, anim = pair
        fx.set_editor_property(mesh_prop, mesh)
        if anim:
            fx.set_editor_property(anim_prop, anim)
        done.append("%s=%s" % (mesh_prop, key))
    da.set_editor_property("fx", fx)
    EAL.save_loaded_asset(da)
    say("%s wired: %s" % (def_name, ", ".join(done) if done else "nothing"))


wire("DA_Fighter_Meyo", {
    ("projectile_skel", "projectile_anim"): "VortexEau",
    ("coil_skel", "coil_anim"): "Leviathan",
    ("apparition_skel", "apparition_anim"): "Leviathan",
})
wire("DA_Fighter_Panthere", {
    ("apparition_skel", "apparition_anim"): "PantherOfTheStorm",
})

say("RIGGED FX DONE")
