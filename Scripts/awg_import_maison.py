# -*- coding: utf-8 -*-
"""Import the HAND-BUILT creatures (LeviathanRoyal / PantherTempete) and wire
them as the fighters' powers. Also: remove the misaligned floating waterfall
planes, and raise the sun to tropical noon so the whole sky reads blue."""
import os
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

SRC = r"C:\wamp64\www\3D\_FX_Sources\rigged"
JOBS = [("LeviathanRoyal", 4.0), ("PantherTempeteV2", 3.33)]


def say(m):
    unreal.log_warning("[AWG-MAISON] " + m)


got = {}
for name, expect in JOBS:
    path = os.path.join(SRC, name + ".fbx")
    dest = "/Game/FX/Rigged/" + name
    try:
        ui = unreal.FbxImportUI()
        ui.import_mesh = True
        ui.import_as_skeletal = True
        ui.import_animations = True
        ui.import_materials = False
        ui.import_textures = False
        ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
        ui.skeletal_mesh_import_data.set_editor_property("import_morph_targets", False)
        ui.skeletal_mesh_import_data.set_editor_property(
            "normal_import_method",
            unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        t = unreal.AssetImportTask()
        t.filename = path
        t.destination_path = dest
        t.destination_name = name
        t.automated = True
        t.save = True
        t.replace_existing = True
        t.options = ui
        ASSET_TOOLS.import_asset_tasks([t])

        mesh = anim = None
        for ad in reg.get_assets_by_path(dest, recursive=True):
            a = ad.get_asset()
            if isinstance(a, unreal.SkeletalMesh) and not mesh:
                mesh = a
            elif isinstance(a, unreal.AnimSequence) and not anim:
                anim = a
        if not mesh or not anim:
            say("%s INCOMPLET mesh=%s anim=%s" % (name, bool(mesh), bool(anim)))
            continue
        dur = anim.get_play_length()
        say("%s: %.2fs (attendu %.2f) %s" % (name, dur, expect,
            "OK" if abs(dur - expect) < 0.3 else "!! STALE"))
        got[name] = (mesh, anim)
    except Exception:
        say("FAILED %s:\n%s" % (name, traceback.format_exc()))


def wire(def_name, mapping):
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    if not da:
        say(def_name + " manquant")
        return
    fx = da.get_editor_property("fx")
    done = []
    for (mp, ap), key in mapping.items():
        if key in got:
            fx.set_editor_property(mp, got[key][0])
            fx.set_editor_property(ap, got[key][1])
            done.append(mp)
    da.set_editor_property("fx", fx)
    EAL.save_loaded_asset(da)
    say("%s -> %s" % (def_name, ", ".join(done)))


wire("DA_Fighter_Meyo", {
    ("coil_skel", "coil_anim"): "LeviathanRoyal",
    ("apparition_skel", "apparition_anim"): "LeviathanRoyal",
})
wire("DA_Fighter_Panthere", {
    ("apparition_skel", "apparition_anim"): "PantherTempeteV2",
})

# ---- level: drop the floating fall planes, raise the sun to noon ----
les.load_level("/Game/Maps/Arena_Beach")
n = 0
for a in list(eas.get_all_level_actors()):
    label = a.get_actor_label()
    if label.startswith("Beach_Fall_"):
        eas.destroy_actor(a)
        n += 1
    elif label == "Lum_Soleil":
        a.set_actor_rotation(unreal.Rotator(-65.0, 0.0, -60.0), False)
        say("soleil au zenith tropical")
say("%d plans de cascade retires (re-poses plus tard, alignes)" % n)
les.save_current_level()
say("MAISON DONE")
