# -*- coding: utf-8 -*-
"""Report Meyo's material-instance parameter bindings and export its textures
to PNG so the real albedo can be identified by eye."""
import os
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
OUT = r"C:\Users\chris\AppData\Local\Temp\claude\C--Users-chris-Downloads-cecado-drive\2e88ba6b-92bf-4dc7-aa3b-e009c81d4691\scratchpad\tex"


def say(m):
    unreal.log_warning("[AWG-GRAPH] " + m)


mat = EAL.load_asset("/Game/Fighters/Meyo/Material_001")
if not mat:
    say("Material_001 MISSING")
else:
    say("=== Material_001 (%s) ===" % type(mat).__name__)
    try:
        parent = mat.get_editor_property("parent")
        say("   parent = %s" % (parent.get_path_name() if parent else "NONE"))
    except Exception as e:
        say("   parent query failed: %r" % e)

    for prop, label in (("texture_parameter_values", "TEXTURE"),
                        ("scalar_parameter_values", "SCALAR"),
                        ("vector_parameter_values", "VECTOR")):
        try:
            vals = mat.get_editor_property(prop)
            say("   %s params: %d" % (label, len(vals)))
            for v in vals:
                info = v.get_editor_property("parameter_info")
                name = info.get_editor_property("name")
                val = v.get_editor_property("parameter_value")
                if hasattr(val, "get_name"):
                    val = val.get_name()
                say("      %-22s = %s" % (name, val))
        except Exception as e:
            say("   %s query failed: %r" % (label, e))

# Export textures so their content can be inspected visually.
if not os.path.isdir(OUT):
    os.makedirs(OUT)
for n in ("Image_0", "Image_2", "Image_3"):
    t = EAL.load_asset("/Game/Fighters/Meyo/" + n)
    if not t:
        continue
    try:
        task = unreal.AssetExportTask()
        task.object = t
        task.filename = os.path.join(OUT, n + ".png")
        task.automated = True
        task.prompt = False
        task.exporter = unreal.TextureExporterPNG()
        ok = unreal.Exporter.run_asset_export_task(task)
        say("export %-8s -> %s (%s)" % (n, task.filename, ok))
    except Exception:
        say("export %s failed:\n%s" % (n, traceback.format_exc()))

say("GRAPH DONE")
