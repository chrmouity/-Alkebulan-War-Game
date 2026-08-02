# -*- coding: utf-8 -*-
"""ETAPE 0 — Arena_Slice: minimal test map for the vertical slice.

Contents (nothing else):
  - flat floor (engine plane 60x60 m, engine grey material)
  - ONE DirectionalLight, 1500 lux, never rotated at runtime
  - ONE clean PostProcessVolume: Unbound, Priority 1,
    Histogram metering with Min EV100 = Max EV100 = 10 (no adaptation),
    Exposure Compensation 0, Physical Camera Exposure OFF,
    Local Exposure 1/1/1, Bloom 0
  - two PlayerStarts facing each other at +/-350
Arena_Beach is NEVER loaded or touched by this script.
"""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary


def say(m):
    unreal.log_warning("[AWG-SLICE] " + m)


les.new_level("/Game/Maps/Arena_Slice")

# ---- floor ----
plane = EAL.load_asset("/Engine/BasicShapes/Plane")
floor = eas.spawn_actor_from_object(plane, unreal.Vector(0, 0, 0),
                                    unreal.Rotator(0, 0, 0))
floor.set_actor_label("Slice_Sol")
floor.set_actor_scale3d(unreal.Vector(60.0, 60.0, 1.0))
floor.static_mesh_component.set_collision_profile_name("BlockAll")
grey = EAL.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
if grey:
    floor.static_mesh_component.set_material(0, grey)
say("sol 60x60 m")

# ---- one fixed light (Movable mobility: no Lightmass bake on this GPU,
#      but its transform is never changed at runtime) ----
sun = eas.spawn_actor_from_class(unreal.DirectionalLight,
                                 unreal.Vector(0, 0, 500),
                                 unreal.Rotator(0.0, -50.0, -30.0))  # (roll,pitch,yaw)
sun.set_actor_label("Slice_Lumiere")
c = sun.light_component
c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
c.set_editor_property("intensity", 1500.0)
r = sun.get_actor_rotation()
say("lumiere pitch=%.0f yaw=%.0f roll=%.0f lux=1500" % (r.pitch, r.yaw, r.roll))

# ---- one clean PPV (methode B, sans melange) ----
ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
ppv.set_actor_label("Slice_Expo")
ppv.set_editor_property("unbound", True)
ppv.set_editor_property("priority", 1.0)
s = ppv.get_editor_property("settings")
s.set_editor_property("override_auto_exposure_method", True)
s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
s.set_editor_property("override_auto_exposure_min_brightness", True)
s.set_editor_property("auto_exposure_min_brightness", 10.0)
s.set_editor_property("override_auto_exposure_max_brightness", True)
s.set_editor_property("auto_exposure_max_brightness", 10.0)
s.set_editor_property("override_auto_exposure_bias", True)
s.set_editor_property("auto_exposure_bias", 0.0)
s.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
s.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
s.set_editor_property("override_local_exposure_highlight_contrast_scale", True)
s.set_editor_property("local_exposure_highlight_contrast_scale", 1.0)
s.set_editor_property("override_local_exposure_shadow_contrast_scale", True)
s.set_editor_property("local_exposure_shadow_contrast_scale", 1.0)
s.set_editor_property("override_local_exposure_detail_strength", True)
s.set_editor_property("local_exposure_detail_strength", 1.0)
s.set_editor_property("override_bloom_intensity", True)
s.set_editor_property("bloom_intensity", 0.0)
ppv.set_editor_property("settings", s)
say("PPV: unbound, prio 1, Histogram EV100 10/10, comp 0, physcam OFF, "
    "local expo 1/1/1, bloom 0")

# ---- two spawns facing each other ----
s1 = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-350, 0, 120),
                                unreal.Rotator(0.0, 0.0, 0.0))
s1.set_actor_label("Slice_Spawn_1")
s2 = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(350, 0, 120),
                                unreal.Rotator(0.0, 0.0, 180.0))
s2.set_actor_label("Slice_Spawn_2")
say("2 spawns +/-350")

les.save_current_level()

# ---- inventory proof ----
for a in eas.get_all_level_actors():
    loc = a.get_actor_location()
    say("ACTEUR %-18s %-20s (%.0f %.0f %.0f)"
        % (a.get_actor_label()[:18], type(a).__name__[:20], loc.x, loc.y, loc.z))
say("ETAPE 0 DONE")
