# -*- coding: utf-8 -*-
"""Lock the exposure (Storm-style): MANUAL EV so nothing — clouds, rounds,
powers — ever shifts the scene brightness again. Clouds retuned to sky level."""
import unreal

MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-EXPO] " + m)


mi = EAL.load_asset("/Game/Arena/Beach/Materials/MI_AWG_Nuage")
if mi:
    MEL.set_material_instance_scalar_parameter_value(mi, "EmissiveNits", 6500.0)
    MEL.set_material_instance_scalar_parameter_value(mi, "Opacity", 0.7)
    EAL.save_loaded_asset(mi)
    say("nuages 6500 nits, opacite 0.7")

les.load_level("/Game/Maps/Arena_Beach")
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.PostProcessVolume):
        s = a.get_editor_property("settings")
        s.set_editor_property("override_auto_exposure_method", True)
        s.set_editor_property("auto_exposure_method",
                              unreal.AutoExposureMethod.AEM_MANUAL)
        s.set_editor_property("override_auto_exposure_bias", True)
        # manual EV100 for a bright tropical day at these physical units
        s.set_editor_property("auto_exposure_bias", -11.6)
        s.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
        s.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
        a.set_editor_property("settings", s)
        say("%s: exposition MANUELLE EV 14.2 verrouillee" % a.get_actor_label())
les.save_current_level()
say("EXPO FIXE DONE")
