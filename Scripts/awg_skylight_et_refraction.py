# -*- coding: utf-8 -*-
"""Faire rendre les packs correctement, au lieu de les eteindre.

Inventaire mesure (awg_inventaire_niagara.py) :
  - les grandes plaques sombres du pack de vent viennent des materiaux de
    REFRACTION (M_Wind_Slash, M_Wind_Pulse, M_Wind_Refraction, M_Wind_RGBTexture,
    M_Wind_whirlwind_trail) : translucides sans emission, donc sombres ;
  - le nuage de poussiere vient de M_SmokeAndFire_Sprites, qui est ECLAIRE.
    La scene n'a aucune lumiere ambiante (pas de SkyLight), donc toute matiere
    eclairee non touchee par le soleil tombe au noir.

Deux corrections :
  1. SkyLight -> l'ambiance que les materiaux eclaires des packs attendent ;
  2. les MIs de refraction passent sur le master additif, comme leurs voisins.
"""
import unreal

EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ADDITIF = "/Game/FX/Materials/M_AWG_VentAdditif"

REFRACTION = [
    "/Game/VFX_Wind_Pack/Materials/MI_Wind_Slash_Refraction_Trail",
    "/Game/VFX_Wind_Pack/Materials/MI_Wind_whirlwind_Refraction",
    "/Game/VFX_Wind_Pack/Materials/MI_Refraction",
    "/Game/VFX_Wind_Pack/Materials/MI_Wind_Rock",
]


def dire(m):
    unreal.log_warning("[AWG-SKY] " + m)


# ---------------------------------------------------------------- 1. SkyLight
les.load_level("/Game/Maps/Arena_Slice")
existant = None
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "AWG_SkyLight":
        existant = a
        break

if existant is None:
    sl = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 600))
    sl.set_actor_label("AWG_SkyLight")
else:
    sl = existant

c = sl.light_component
c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
c.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_CAPTURED_SCENE)
c.set_editor_property("intensity", 1.0)
c.set_editor_property("light_color", unreal.Color(255, 255, 255, 255))
c.set_editor_property("real_time_capture", True)
c.set_editor_property("affects_world", True)
c.set_editor_property("lower_hemisphere_is_black", False)
dire("SkyLight: mobility=%s source=%s intensite=%s capture_temps_reel=%s"
     % (c.get_editor_property("mobility"), c.get_editor_property("source_type"),
        c.get_editor_property("intensity"), c.get_editor_property("real_time_capture")))
les.save_current_level()
dire("niveau sauvegarde")

# ------------------------------------------------- 2. refraction -> additif
maitre = EAL.load_asset(ADDITIF)
if maitre is None:
    raise RuntimeError("master additif introuvable: %s" % ADDITIF)

faits = []
for p in REFRACTION:
    if not EAL.does_asset_exist(p):
        dire("ABSENT %s" % p)
        continue
    mi = EAL.load_asset(p)
    ancien = mi.get_editor_property("parent")
    mi.set_editor_property("parent", maitre)
    EAL.save_loaded_asset(mi)
    faits.append("%s (%s -> additif)" % (p.split("/")[-1],
                                         ancien.get_name() if ancien else "-"))
for f in faits:
    dire("re-parente %s" % f)
dire("SKY DONE: %d refractions converties" % len(faits))
