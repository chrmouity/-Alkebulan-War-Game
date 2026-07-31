# -*- coding: utf-8 -*-
"""Swap the prison-arc cliff for the SM_FalaiseV2 backdrop (import versioned,
Nanite off, per-triangle collision), re-seat 10 falls in its channels on the
150 m circle, remove the extra fall planes."""
import math
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-FAL2] " + m)


# ---- import ----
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
except Exception:
    pass
t = unreal.AssetImportTask()
t.set_editor_property("automated", True)
t.set_editor_property("filename", r"C:\wamp64\www\3D\_Arenes\Plage_Alkebulan\SM_FalaiseV2.fbx")
t.set_editor_property("destination_path", "/Game/Arena/Beach/Meshes")
t.set_editor_property("destination_name", "SM_FalaiseV2")
t.set_editor_property("replace_existing", True)
t.set_editor_property("save", True)
t.set_editor_property("options", ui)
ASSET_TOOLS.import_asset_tasks([t])

mesh = EAL.load_asset("/Game/Arena/Beach/Meshes/SM_FalaiseV2.SM_FalaiseV2")
if not mesh:
    raise RuntimeError("import SM_FalaiseV2 rate")
bs = mesh.get_editor_property("body_setup")
if bs:
    bs.set_editor_property("collision_trace_flag",
                           unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
EAL.save_loaded_asset(mesh)
say("SM_FalaiseV2 importe")

rock = EAL.load_asset("/Game/Arena/Beach/Materials/M_AWG_RocheV2")
wfl = EAL.load_asset("/Game/Arena/Beach/Materials/M_AWG_WaterfallLit")

les.load_level("/Game/Maps/Arena_Beach")
falls = []
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    if label == "Beach_Falaise":
        a.static_mesh_component.set_static_mesh(mesh)
        a.set_actor_scale3d(unreal.Vector(1, 1, 1))
        a.set_actor_location(unreal.Vector(0, 0, 0), False, False)
        if rock:
            a.static_mesh_component.set_material(0, rock)
        say("falaise -> V2 (toile de fond 150 m)")
    elif label.startswith("Beach_Fall_"):
        falls.append(a)

# channels: sin(13a)=1 within [202.5, 337.5]
peaks = []
for i in range(0, 13):
    a_deg = (90.0 + 360.0 * i) / 13.0
    if 205.0 <= a_deg <= 335.0:
        peaks.append(a_deg)
say("%d canaux" % len(peaks))
k = 0
for a_deg in peaks:
    for dz, dh, ddeg in ((1450.0, 29.0, 0.0), (1100.0, 22.0, 3.0)):
        if k >= len(falls):
            break
        a = math.radians(a_deg + ddeg)
        r = 14650.0
        f = falls[k]
        f.set_actor_location(unreal.Vector(r * math.cos(a), r * math.sin(a), dz), False, False)
        f.set_actor_rotation(unreal.Rotator(-90.0, a_deg + ddeg + 180.0, 0.0), False)
        f.set_actor_scale3d(unreal.Vector(8.0, dh, 1.0))
        if wfl:
            f.static_mesh_component.set_material(0, wfl)
        k += 1
for f in falls[k:]:
    eas.destroy_actor(f)
say("%d falls placees, %d retirees" % (k, len(falls) - k))
les.save_current_level()
say("FALAISE V2 DONE")
