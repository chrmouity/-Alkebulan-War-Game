# -*- coding: utf-8 -*-
"""Build the Arena_Sailspire map. Run WITH rendering (no -nullrhi): sky captures
crash under the null RHI. Every stage saves so a late crash loses nothing."""
import unreal

EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-ARENA] " + m)


MAP = "/Game/Maps/Arena_Sailspire"
if EAL.does_asset_exist(MAP):
    les.load_level(MAP)
else:
    les.new_level(MAP)

existing = {}
for a in eas.get_all_level_actors():
    existing[a.get_actor_label()] = a


def spawn_once(label, cls, loc, rot=unreal.Rotator(0, 0, 0)):
    if label in existing:
        say("exists: " + label)
        return existing[label]
    a = eas.spawn_actor_from_class(cls, loc, rot)
    a.set_actor_label(label)
    say("spawned: " + label)
    return a


def checkpoint():
    les.save_current_level()


# --- Gameplay-critical first: platform, spawns, island ---
cube = EAL.load_asset("/Game/LevelPrototyping/Meshes/SM_Cube")
if not cube:
    cube = EAL.load_asset("/Engine/BasicShapes/Cube")
plat = spawn_once("AWG_Platform", unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
plat.static_mesh_component.set_static_mesh(cube)
plat.set_actor_scale3d(unreal.Vector(30.0, 30.0, 1.0))

spawn_once("AWG_Start_P1", unreal.PlayerStart, unreal.Vector(-450, 0, 200))
spawn_once("AWG_Start_P2", unreal.PlayerStart, unreal.Vector(450, 0, 200),
           unreal.Rotator(0, 180, 0))
checkpoint()
say("checkpoint 1: platform + starts saved")

island = EAL.load_asset("/Game/Arena/Sailspire/Meshy_AI_Sailspire_Island_0525080709_texture")
if island:
    isl = spawn_once("AWG_Island", unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    isl.static_mesh_component.set_static_mesh(island)
    try:
        b = island.get_bounds()
        h = b.box_extent.z * 2.0
        if h > 1:
            s = 12000.0 / h
            isl.set_actor_scale3d(unreal.Vector(s, s, s))
            say("island scaled x%.2f (h=%.0f)" % (s, h))
    except Exception as e:
        say("island scale skipped: %r" % e)
    isl.set_actor_location(unreal.Vector(0, 0, -60), False, False)
    checkpoint()
    say("checkpoint 2: island saved")
else:
    say("island asset missing!")

# --- Lighting (risky under headless; each in its own try) ---
try:
    sun = spawn_once("AWG_Sun", unreal.DirectionalLight, unreal.Vector(0, 0, 3000),
                     unreal.Rotator(-42, 35, 0))
    sun.light_component.set_intensity(8.0)
    sun.light_component.set_editor_property("atmosphere_sun_light", True)
    checkpoint()
    say("checkpoint 3: sun saved")
except Exception as e:
    say("sun failed: %r" % e)

try:
    spawn_once("AWG_SkyAtmosphere", unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    checkpoint()
    say("checkpoint 4: atmosphere saved")
except Exception as e:
    say("atmosphere failed: %r" % e)

try:
    sky = spawn_once("AWG_SkyLight", unreal.SkyLight, unreal.Vector(0, 0, 500))
    sky.light_component.set_editor_property("real_time_capture", True)
    checkpoint()
    say("checkpoint 5: skylight saved")
except Exception as e:
    say("skylight failed: %r" % e)

try:
    fog = spawn_once("AWG_Fog", unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    fog.component.set_editor_property("fog_density", 0.015)
    checkpoint()
    say("checkpoint 6: fog saved")
except Exception as e:
    say("fog failed: %r" % e)

labels = sorted(a.get_actor_label() for a in eas.get_all_level_actors())
say("FINAL actors: " + ", ".join(labels))
say("ARENA DONE")
