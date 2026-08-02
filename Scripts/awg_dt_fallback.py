# -*- coding: utf-8 -*-
"""Kwang parked (crash -game, awaiting Chris's PIE test). The slice must not
wait: point DT_Attacks at each fighter's EXISTING combo anims — proven to load
in -game since day one. The frame-data system is asset-agnostic."""
import unreal

EAL = unreal.EditorAssetLibrary


def say(m):
    unreal.log_warning("[AWG-DTFB] " + m)


def anim_paths_for(def_name):
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    out = []
    if not da:
        return out
    for atk in da.get_editor_property("combo_chain"):
        a = atk.get_editor_property("anim")
        out.append(a.get_path_name() if a else "")
    return out


header = ("Name,Anim,StartupFrames,ActiveFrames,RecoveryFrames,CancelFrame,"
          "Damage,HitstopFrames,HitstunFrames,BlockstunFrames,Knockback,Range,ChakraCost")
FRAMES = [
    ("G1", 10, 4, 12, 14, 8.0, 4, 16, 7, "(X=200,Y=40)", 250.0),
    ("G2", 11, 4, 14, 16, 9.0, 5, 18, 8, "(X=260,Y=60)", 260.0),
    ("G3", 14, 6, 20, 22, 12.0, 7, 24, 10, "(X=520,Y=220)", 280.0),
]
rows = []
for fighter, def_name in (("Meyo", "DA_Fighter_Meyo"), ("Panthere", "DA_Fighter_Panthere")):
    paths = anim_paths_for(def_name)
    say("%s: %d anims de combo existantes" % (fighter, len(paths)))
    for i, (slot, s, a, r, c, dmg, hs, ht, bs, kb, rng) in enumerate(FRAMES):
        if i >= len(paths) or not paths[i]:
            say("!! pas d'anim pour %s_%s" % (fighter, slot))
            continue
        rows.append('%s_%s,"%s",%d,%d,%d,%d,%.1f,%d,%d,%d,"%s",%.0f,0'
                    % (fighter, slot, paths[i], s, a, r, c, dmg, hs, ht, bs, kb, rng))

dt = EAL.load_asset("/Game/Data/DT_Attacks")
csv = header + "\n" + "\n".join(rows)
ok = unreal.DataTableFunctionLibrary.fill_data_table_from_csv_string(dt, csv)
EAL.save_loaded_asset(dt)
say("DT_Attacks -> anims existantes: %d lignes, fill=%s" % (len(rows), ok))
say("DTFB DONE")
