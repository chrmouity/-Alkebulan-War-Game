# -*- coding: utf-8 -*-
"""PHASE 0 - modification 1 (une cause: le ciel noir).
Recree la SkyAtmosphere absente + atmosphere_sun_light ON sur le soleil:
le couple exact qui rendait le ciel bleu sur Arena_Beach. Rien d'autre."""
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/Maps/Arena_Slice")
have = set(a.get_actor_label() for a in eas.get_all_level_actors())
if "P0_Atmosphere" not in have:
    atm = eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    atm.set_actor_label("P0_Atmosphere")
    unreal.log_warning("[AWG-P0] SkyAtmosphere recreee")
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Slice_Lumiere":
        a.light_component.set_editor_property("atmosphere_sun_light", True)
        unreal.log_warning("[AWG-P0] soleil: atmosphere_sun_light ON")
les.save_current_level()
unreal.log_warning("[AWG-P0] MODIF 1 DONE")
