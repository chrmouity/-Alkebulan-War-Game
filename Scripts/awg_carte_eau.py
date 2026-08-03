# -*- coding: utf-8 -*-
"""Cree une carte de test dediee au Water System d'Unreal.

Volontairement SEPAREE de Arena_Slice : le diagnostic de la phase 0 est en
cours, on ne melange pas les variables. La carte contient le minimum pour que
l'eau s'affiche : une lumiere, un ciel, une WaterZone (obligatoire depuis
UE 5.1 pour que les corps d'eau se rendent) et un lac.
"""
import unreal

EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
CARTE = "/Game/Maps/Test_Eau"


def dire(m):
    unreal.log_warning("[AWG-EAU] " + m)


# --- classes du plugin Water : on verifie leur presence avant tout -----------
manquantes = []
for nom in ("WaterZone", "WaterBodyLake", "WaterBodyOcean"):
    if not hasattr(unreal, nom):
        manquantes.append(nom)
if manquantes:
    raise RuntimeError("plugin Water non charge, classes absentes: %s" % manquantes)
dire("plugin Water charge, classes disponibles")

les.new_level(CARTE)

soleil = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1200))
soleil.set_actor_label("Eau_Soleil")
soleil.set_actor_rotation(unreal.Rotator(0.0, -45.0, -30.0), False)  # (roll, pitch, yaw)
soleil.light_component.set_editor_property("intensity", 75000.0)
soleil.light_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)

ciel = eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
ciel.set_actor_label("Eau_Atmosphere")
soleil.light_component.set_editor_property("atmosphere_sun_light", True)

skylight = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 800))
skylight.set_actor_label("Eau_SkyLight")
skylight.light_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
skylight.light_component.set_editor_property("real_time_capture", True)

# --- la WaterZone est OBLIGATOIRE, sinon aucun corps d'eau ne se rend --------
zone = eas.spawn_actor_from_class(unreal.WaterZone, unreal.Vector(0, 0, 0))
zone.set_actor_label("Eau_Zone")
dire("WaterZone posee")

lac = eas.spawn_actor_from_class(unreal.WaterBodyLake, unreal.Vector(0, 0, 0))
lac.set_actor_label("Eau_Lac")
lac.set_actor_scale3d(unreal.Vector(30.0, 30.0, 1.0))
dire("WaterBodyLake pose (echelle 30)")

les.save_current_level()
dire("carte sauvegardee: %s" % CARTE)
dire("EAU DONE")
