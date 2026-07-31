# -*- coding: utf-8 -*-
"""Inspect and repair fighter materials/UVs.

Meyo's FBX ships three embedded textures but the import produced a single
material, so only one map is visible. Report every mesh's material slots, UV
channels and texture bindings, then bind the right base-colour map per slot.
"""
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def say(m):
    unreal.log_warning("[AWG-MAT] " + m)


MESHES = {
    "Meyo": "/Game/Fighters/Meyo/Meyoprompted__1_",
    "Panthere": "/Game/Fighters/Panthere/nebuleusepanthere/SkeletalMeshes/nebuleusepanthere",
}


def find_mesh(hint, key):
    m = EAL.load_asset(hint)
    if m:
        return m
    for ad in reg.get_assets_by_path("/Game/Fighters/" + key, recursive=True):
        a = ad.get_asset()
        if isinstance(a, unreal.SkeletalMesh):
            return a
    return None


def describe(key, hint):
    mesh = find_mesh(hint, key)
    if not mesh:
        say("%s: mesh not found" % key)
        return None
    say("===== %s : %s =====" % (key, mesh.get_name()))
    try:
        say("   UV channels: %d" % mesh.get_num_uv_channels(0))
    except Exception as e:
        say("   UV channel query failed: %r" % e)
    mats = mesh.get_editor_property("materials")
    say("   material slots: %d" % len(mats))
    for i, sm in enumerate(mats):
        mi = sm.get_editor_property("material_interface")
        slot = sm.get_editor_property("material_slot_name")
        say("   [%d] slot=%s material=%s" % (i, slot, mi.get_name() if mi else "NONE"))
        if mi:
            try:
                tex = MEL.get_used_textures(mi) if hasattr(MEL, "get_used_textures") else None
                say("        textures: %s" % ([t.get_name() for t in tex] if tex else "n/a"))
            except Exception:
                pass
    return mesh


for key, hint in MESHES.items():
    try:
        describe(key, hint)
    except Exception:
        say("describe %s failed:\n%s" % (key, traceback.format_exc()))

say("=== textures available next to Meyo ===")
for ad in reg.get_assets_by_path("/Game/Fighters/Meyo", recursive=True):
    a = ad.get_asset()
    if isinstance(a, unreal.Texture2D):
        say("   TEX %-14s %dx%d  srgb=%s"
            % (a.get_name(), a.blueprint_get_size_x(), a.blueprint_get_size_y(),
               a.get_editor_property("srgb")))
    elif isinstance(a, unreal.MaterialInterface):
        say("   MAT %s" % a.get_name())

say("MATERIAL REPORT DONE")
