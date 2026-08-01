# -*- coding: utf-8 -*-
"""Import the Storm card meshes (crescent / arc sheet / impact star) as static
meshes -> /Game/FX/Cards, and saturate the fighters' element colours to the
reference values (rich Suiton blue, near-white gale)."""
import os
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
SRC = r"C:\wamp64\www\3D\_FX_Sources\rigged"
CARDS = ["SM_Croissant", "SM_ArcSheet", "SM_Etoile"]


def say(m):
    unreal.log_warning("[AWG-CARDS] " + m)


tasks = []
for n in CARDS:
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    smd = ui.static_mesh_import_data
    smd.set_editor_property("combine_meshes", True)
    try:
        smd.set_editor_property("build_nanite", False)
        smd.set_editor_property("auto_generate_collision", False)
    except Exception:
        pass
    t = unreal.AssetImportTask()
    t.automated = True
    t.filename = os.path.join(SRC, n + ".fbx")
    t.destination_path = "/Game/FX/Cards"
    t.destination_name = n
    t.replace_existing = True
    t.save = True
    t.options = ui
    tasks.append(t)
ASSET_TOOLS.import_asset_tasks(tasks)
ok = sum(1 for n in CARDS if EAL.does_asset_exist("/Game/FX/Cards/%s.%s" % (n, n)))
say("%d/3 cartes importees" % ok)

# reference colours: saturated Suiton blue / near-white gale
for def_name, col in (("DA_Fighter_Meyo", (0.08, 0.42, 0.98, 1.0)),
                      ("DA_Fighter_Panthere", (0.93, 0.96, 1.0, 1.0))):
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    if not da:
        continue
    fx = da.get_editor_property("fx")
    fx.set_editor_property("color", unreal.LinearColor(*col))
    da.set_editor_property("fx", fx)
    EAL.save_loaded_asset(da)
    say("%s couleur saturee" % def_name)
say("CARDS DONE")
