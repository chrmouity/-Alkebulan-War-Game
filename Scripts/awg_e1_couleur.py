# -*- coding: utf-8 -*-
"""PASSE VISUELLE - ETAPE 1 : contraste et couleur.

Mesure de l'etat avant (Remote Control) :
  - aucun ExponentialHeightFog dans la scene ;
  - Bloom deja a 0 ;
  - saturation et contraste a 1 et NON surcharges ;
  - FilmToe = 0.55 -> c'est lui qui releve le bas de la courbe et interdit les
    noirs profonds. C'est la cause principale de l'image delavee.

L'EXPOSITION N'EST PAS TOUCHEE : Min/Max EV100 restent a 15.8, methode
histogramme, camera physique desactivee. On ne modifie que la colorimetrie.
"""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def dire(m):
    unreal.log_warning("[AWG-E1] " + m)


les.load_level("/Game/Maps/Arena_Slice")

ppv = None
skylight = None
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.PostProcessVolume):
        ppv = a
    elif isinstance(a, unreal.SkyLight):
        skylight = a

if ppv is None:
    raise RuntimeError("aucun PostProcessVolume dans la carte")

s = ppv.get_editor_property("settings")

avant = (s.get_editor_property("film_toe"), s.get_editor_property("film_slope"),
         s.get_editor_property("color_saturation").x,
         s.get_editor_property("color_contrast").x)

# --- courbe : de vrais noirs, de vrais blancs -------------------------------
s.set_editor_property("override_film_toe", True)
s.set_editor_property("film_toe", 0.18)          # 0.55 -> 0.18 : le noir redevient noir
s.set_editor_property("override_film_slope", True)
s.set_editor_property("film_slope", 1.05)        # pente plus dure = contraste
s.set_editor_property("override_film_shoulder", True)
s.set_editor_property("film_shoulder", 0.22)     # blancs francs sans ecretage brutal

# --- couleur : palette saturee facon anime ----------------------------------
s.set_editor_property("override_color_saturation", True)
s.set_editor_property("color_saturation", unreal.Vector4(1.28, 1.28, 1.28, 1.0))
s.set_editor_property("override_color_contrast", True)
s.set_editor_property("color_contrast", unreal.Vector4(1.18, 1.18, 1.18, 1.0))

# --- bloom : discret, pas de halo laiteux -----------------------------------
s.set_editor_property("override_bloom_intensity", True)
s.set_editor_property("bloom_intensity", 0.35)

ppv.set_editor_property("settings", s)
dire("PPV: film_toe %.2f->0.18 | film_slope %.2f->1.05 | saturation %.2f->1.28 | contraste %.2f->1.18 | bloom->0.35"
     % avant)

# --- SkyLight : une ambiance trop forte aplatit l'image ---------------------
if skylight:
    c = skylight.light_component
    av = c.get_editor_property("intensity")
    c.set_editor_property("intensity", 0.55)
    dire("SkyLight: intensite %.2f -> 0.55 (ombres recreusees)" % av)
else:
    dire("SkyLight: absent")

les.save_current_level()
dire("E1 DONE")
