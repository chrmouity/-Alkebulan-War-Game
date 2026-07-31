# -*- coding: utf-8 -*-
"""Versioned import of the ORGANIC creatures (never reuse a skeletal asset in
place: the old 9/5-bone skeleton silently keeps the old loop). Fresh folders
LeviathanV2 / PantherOfTheStormV2, then the fighter defs are rewired to them.

Expected durations: Leviathan 4.00 s (120 f), Panther 3.33 s (100 f) — anything
shorter means the stale skeleton won again."""
import os
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC = r"C:\wamp64\www\3D\_FX_Sources\rigged"
JOBS = [("Leviathan", "LeviathanV2", 4.0), ("PantherOfTheStorm", "PantherOfTheStormV2", 3.33)]


def say(m):
    unreal.log_warning("[AWG-ORG2] " + m)


got = {}
for src_name, v2, expect in JOBS:
    path = os.path.join(SRC, src_name + ".fbx")
    dest = "/Game/FX/Rigged/" + v2
    try:
        ui = unreal.FbxImportUI()
        ui.import_mesh = True
        ui.import_as_skeletal = True
        ui.import_animations = True
        ui.import_materials = True
        ui.import_textures = True
        ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
        ui.skeletal_mesh_import_data.set_editor_property("import_morph_targets", False)
        ui.skeletal_mesh_import_data.set_editor_property(
            "normal_import_method",
            unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        task = unreal.AssetImportTask()
        task.filename = path
        task.destination_path = dest
        task.destination_name = v2
        task.automated = True
        task.save = True
        task.replace_existing = True
        task.options = ui
        ASSET_TOOLS.import_asset_tasks([task])

        mesh = anim = None
        for ad in reg.get_assets_by_path(dest, recursive=True):
            a = ad.get_asset()
            if isinstance(a, unreal.SkeletalMesh) and not mesh:
                mesh = a
            elif isinstance(a, unreal.AnimSequence) and not anim:
                anim = a
        if not mesh or not anim:
            say("%s: mesh=%s anim=%s -> INCOMPLET" % (v2, bool(mesh), bool(anim)))
            continue
        dur = anim.get_play_length()
        say("%s: %.2fs (attendu %.2fs) %s"
            % (v2, dur, expect, "OK" if abs(dur - expect) < 0.3 else "!! STALE"))
        got[src_name] = (mesh, anim)
    except Exception:
        say("FAILED %s:\n%s" % (v2, traceback.format_exc()))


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
        fx.set_editor_property(mesh_prop, pair[0])
        fx.set_editor_property(anim_prop, pair[1])
        done.append(mesh_prop)
    da.set_editor_property("fx", fx)
    EAL.save_loaded_asset(da)
    say("%s -> %s" % (def_name, ", ".join(done) if done else "rien"))


wire("DA_Fighter_Meyo", {
    ("coil_skel", "coil_anim"): "Leviathan",
    ("apparition_skel", "apparition_anim"): "Leviathan",
})
wire("DA_Fighter_Panthere", {
    ("apparition_skel", "apparition_anim"): "PantherOfTheStorm",
})
say("ORGANIC V2 DONE")
