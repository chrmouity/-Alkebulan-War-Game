# -*- coding: utf-8 -*-
"""Import the procedural combat WAVs -> /Game/FX/Audio (aura loop flagged)."""
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
SRC = r"C:\wamp64\www\3D\_FX_Sources\audio"
NAMES = ["splash_eau", "whoosh_vent", "impact_coup",
         "vapeur_clash", "aura_chakra", "rugissement"]

tasks = []
for n in NAMES:
    t = unreal.AssetImportTask()
    t.set_editor_property("automated", True)
    t.set_editor_property("filename", SRC + "\\" + n + ".wav")
    t.set_editor_property("destination_path", "/Game/FX/Audio")
    t.set_editor_property("destination_name", n)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", True)
    tasks.append(t)
ASSET_TOOLS.import_asset_tasks(tasks)

ok = 0
for n in NAMES:
    p = "/Game/FX/Audio/%s.%s" % (n, n)
    w = EAL.load_asset(p)
    if w:
        ok += 1
        if n == "aura_chakra":
            w.set_editor_property("looping", True)
            EAL.save_loaded_asset(w)
unreal.log_warning("[AWG-AUDIO] %d/%d sounds imported (aura_chakra loops)" % (ok, len(NAMES)))
