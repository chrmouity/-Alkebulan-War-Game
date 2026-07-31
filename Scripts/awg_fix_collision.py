# -*- coding: utf-8 -*-
"""Verify and force per-triangle collision on the walkable/blocking meshes.
An auto-generated convex hull over the dune terrain is an invisible lid the
fighters walk on IN THE AIR — kill it: complex-as-simple + no simple shapes."""
import unreal

EAL = unreal.EditorAssetLibrary
NAMES = ["SM_Terrain_Plage", "SM_Falaise", "SM_Rocher_A", "SM_Rocher_B", "SM_Rocher_C"]


def say(m):
    unreal.log_warning("[AWG-COLL] " + m)


for n in NAMES:
    p = "/Game/Arena/Beach/Meshes/%s.%s" % (n, n)
    m = EAL.load_asset(p)
    if not m:
        say(n + " INTROUVABLE")
        continue
    bs = m.get_editor_property("body_setup")
    if not bs:
        say(n + ": body_setup ABSENT")
        continue
    before = bs.get_editor_property("collision_trace_flag")
    n_convex = 0
    try:
        ag = bs.get_editor_property("agg_geom")
        n_convex = len(ag.get_editor_property("convex_elems"))
    except Exception:
        pass
    bs.set_editor_property("collision_trace_flag",
                           unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    try:
        unreal.EditorStaticMeshLibrary.remove_collisions(m)
    except Exception:
        pass
    EAL.save_loaded_asset(m)
    say("%s: avant=%s convex=%d -> CTF_USE_COMPLEX_AS_SIMPLE" % (n, str(before), n_convex))
say("COLLISION FIX DONE")
