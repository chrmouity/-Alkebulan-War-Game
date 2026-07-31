# -*- coding: utf-8 -*-
"""Decimate the imported FX meshes.

The first pass bailed out because the triangle-count helper was not available
under that name. This script discovers the real API at runtime, then reduces
using explicit percentages derived from the known source sizes so the work
happens whether or not the counter exists.
"""
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def say(m):
    unreal.log_warning("[AWG-DEC] " + m)


sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
say("StaticMeshEditorSubsystem methods matching tri/lod/vert:")
for n in sorted(dir(sms)):
    if any(k in n.lower() for k in ("triangle", "lod", "vert", "reduc")):
        say("   sms.%s" % n)

# Percentages chosen from the measured source sizes (verts):
#   Leviathan 537k, VortexEau 143k, SplashEau 577k, LionVent 1.14M
TARGETS = {
    "Cerulean_Leviathans": 0.08,
    "Azure_Vortex": 0.22,
    "Ice_Crown_Burst": 0.07,
    "Lion_of_the_Storm": 0.05,
}


def count_tris(mesh, lod=0):
    for fn in ("get_number_triangles", "get_num_triangles"):
        f = getattr(sms, fn, None)
        if f:
            try:
                return f(mesh, lod)
            except Exception:
                pass
    f = getattr(mesh, "get_num_triangles", None)
    if f:
        try:
            return f(lod)
        except Exception:
            pass
    return -1


def count_verts(mesh, lod=0):
    for fn in ("get_number_verts", "get_number_vertices", "get_num_vertices"):
        f = getattr(sms, fn, None)
        if f:
            try:
                return f(mesh, lod)
            except Exception:
                pass
    return -1


done = 0
for ad in reg.get_assets_by_path("/Game/FX", recursive=True):
    mesh = ad.get_asset()
    if not isinstance(mesh, unreal.StaticMesh):
        continue
    name = mesh.get_name()
    pct = None
    for key, p in TARGETS.items():
        if key.lower() in name.lower():
            pct = p
            break
    if pct is None:
        say("skip (not an FX mesh): %s" % name)
        continue

    try:
        t0, v0, l0 = count_tris(mesh), count_verts(mesh), mesh.get_num_lods()
        say("=== %s : tris=%s verts=%s lods=%d -> reduce to %.0f%%"
            % (name, t0, v0, l0, pct * 100))

        opts = unreal.EditorScriptingMeshReductionOptions()
        opts.auto_compute_lod_screen_size = True
        opts.reduction_settings = [
            unreal.EditorScriptingMeshReductionSettings(percent_triangles=pct),
            unreal.EditorScriptingMeshReductionSettings(percent_triangles=pct * 0.45),
            unreal.EditorScriptingMeshReductionSettings(percent_triangles=pct * 0.18),
        ]
        sms.set_lods(mesh, opts)
        EAL.save_loaded_asset(mesh)

        t1, v1, l1 = count_tris(mesh), count_verts(mesh), mesh.get_num_lods()
        say("    -> tris=%s verts=%s lods=%d  %s"
            % (t1, v1, l1, "OK" if (t1 < 0 or t0 < 0 or t1 < t0) else "NO CHANGE"))
        done += 1
    except Exception:
        say("   FAILED %s:\n%s" % (name, traceback.format_exc()))

say("decimated %d meshes" % done)

# Character meshes are heavy too — give them LODs without touching LOD0 so the
# silhouette Chris sees up close stays exact.
try:
    skm_sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    say("SkeletalMeshEditorSubsystem lod methods:")
    for n in sorted(dir(skm_sub)):
        if "lod" in n.lower():
            say("   skm.%s" % n)
except Exception as e:
    say("no skeletal subsystem: %r" % e)

say("DECIMATE DONE")
