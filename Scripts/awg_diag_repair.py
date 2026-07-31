# -*- coding: utf-8 -*-
"""Diagnose why arena meshes don't render; disable Nanite (SM5 GPU); repair."""
import unreal

EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-DIAG] " + m)


# ---------- 1. Disable Nanite on the island mesh (system has no SM6) ----------
ISLAND = "/Game/Arena/Sailspire/Meshy_AI_Sailspire_Island_0525080709_texture"
island_mesh = EAL.load_asset(ISLAND)
if island_mesh:
    try:
        ns = island_mesh.get_editor_property("nanite_settings")
        say("island nanite enabled=%s" % ns.get_editor_property("enabled"))
        if ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", False)
            island_mesh.set_editor_property("nanite_settings", ns)
            unreal.StaticMeshEditorSubsystem = None  # not needed; property edit triggers rebuild
            EAL.save_loaded_asset(island_mesh)
            say("island nanite DISABLED and saved")
    except Exception as e:
        say("island nanite handling failed: %r" % e)
    say("island materials: %d" % len(island_mesh.static_materials))
else:
    say("island mesh asset MISSING")

# ---------- 2. Inspect and repair the map ----------
les.load_level("/Game/Maps/Arena_Sailspire")
actors = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
say("actors in map: " + ", ".join(sorted(actors.keys())))

for label, a in sorted(actors.items()):
    info = [label, type(a).__name__]
    if isinstance(a, unreal.StaticMeshActor):
        comp = a.static_mesh_component
        mesh = comp.static_mesh
        info.append("mesh=%s" % (mesh.get_name() if mesh else "NONE!"))
        info.append("visible=%s" % comp.is_visible())
        info.append("hidden_in_game=%s" % a.get_editor_property("actors_hidden_in_game") if False else "")
        o, e = a.get_actor_bounds(False)
        info.append("boundsZ=[%.0f..%.0f]" % (o.z - e.z, o.z + e.z))
    say(" | ".join(str(i) for i in info))

# Repair platform if mesh missing
plat = actors.get("AWG_Platform")
if plat:
    if not plat.static_mesh_component.static_mesh:
        cube = EAL.load_asset("/Game/LevelPrototyping/Meshes/SM_Cube")
        if not cube:
            cube = EAL.load_asset("/Engine/BasicShapes/Cube")
        plat.static_mesh_component.set_static_mesh(cube)
        say("platform mesh REPAIRED -> %s" % cube.get_name())
    # Make sure it has a visible material
    comp = plat.static_mesh_component
    if comp.static_mesh and comp.get_num_materials() > 0 and not comp.get_material(0):
        say("platform material slot empty!")

# ---------- 3. Boost sun so SM5 non-Lumen render is clearly lit ----------
sun = actors.get("AWG_Sun")
if sun:
    sun.light_component.set_intensity(10.0)
    say("sun intensity -> 10 lux")

les.save_current_level()
say("MAP SAVED")

# ---------- 4. Check fighter meshes for Nanite too (GLB imports) ----------
for p in ("/Game/Characters/Meshy_Characters/Meshy_AI_biped_Character_output",
          "/Game/Fighters/Meyo/Meyoprompted__1_",
          "/Game/Fighters/Panthere/nebuleusepanthere/SkeletalMeshes/nebuleusepanthere"):
    m = EAL.load_asset(p)
    say("%s: %s" % (p.rsplit("/", 1)[-1], "loaded OK" if m else "MISSING"))

say("DIAG DONE")
