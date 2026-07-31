# -*- coding: utf-8 -*-
"""Build the fight arena by duplicating the template map (whose rendering is
known-good), clearing its GameMode override so AWGFightingGameMode runs, and
adding duel spawn points + the Sailspire island as scenery."""
import unreal

EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-ARENA2] " + m)


DST = "/Game/Maps/Arena_Battle"

# The duplicate is created by awg_dup_map.py in a separate editor session:
# duplicating and loading a map in the same session trips the editor's
# world-leak check and crashes.
if not EAL.does_asset_exist(DST):
    say("Arena_Battle missing - run awg_dup_map.py first")
    raise SystemExit

les.load_level(DST)

# --- Clear the per-map GameMode override so the project default (ours) is used ---
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
ws = world.get_world_settings()
try:
    ws.set_editor_property("default_game_mode", None)
    say("GameMode override cleared")
except Exception as e:
    say("clear override failed: %r" % e)

actors = {a.get_actor_label(): a for a in eas.get_all_level_actors()}

# --- Remove template text renders (tutorial labels) if any ---
removed = 0
for label, a in list(actors.items()):
    if isinstance(a, unreal.TextRenderActor):
        eas.destroy_actor(a)
        removed += 1
if removed:
    say("removed %d text actors" % removed)

# --- Duel player starts, well apart on the main floor ---
starts = [a for a in actors.values() if isinstance(a, unreal.PlayerStart)]
say("existing PlayerStarts: %d" % len(starts))
if starts:
    base = starts[0].get_actor_location()
else:
    base = unreal.Vector(0, 0, 100)

p1 = eas.spawn_actor_from_class(unreal.PlayerStart,
                                unreal.Vector(base.x - 400, base.y, base.z + 20))
p1.set_actor_label("AWG_Start_P1")
p2 = eas.spawn_actor_from_class(unreal.PlayerStart,
                                unreal.Vector(base.x + 400, base.y, base.z + 20),
                                unreal.Rotator(0, 180, 0))
p2.set_actor_label("AWG_Start_P2")
# Remove the template start so ours are picked deterministically
for s in starts:
    eas.destroy_actor(s)
say("duel PlayerStarts placed at ±400 around (%.0f, %.0f, %.0f)" % (base.x, base.y, base.z))

# --- Sailspire island as distant scenery (Nanite already disabled) ---
island = EAL.load_asset("/Game/Arena/Sailspire/Meshy_AI_Sailspire_Island_0525080709_texture")
if island and "AWG_Island" not in actors:
    isl = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    isl.set_actor_label("AWG_Island")
    isl.static_mesh_component.set_static_mesh(island)
    o, e = isl.get_actor_bounds(False)
    s = 6000.0 / max(1.0, e.z * 2.0)  # 60m tall backdrop
    isl.set_actor_scale3d(unreal.Vector(s, s, s))
    # Push it far away and low so it reads as a distant island on the horizon
    o2, e2 = isl.get_actor_bounds(False)
    top = o2.z + e2.z
    isl.set_actor_location(unreal.Vector(base.x, base.y + 9000, base.z - top - 500), False, False)
    say("island backdrop placed (scale %.2f)" % s)

les.save_current_level()
say("SAVED " + DST)
