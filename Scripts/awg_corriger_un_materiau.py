# -*- coding: utf-8 -*-
"""Corrige UN SEUL materiau, celui nomme dans AWG_MAT.

Correction appliquee : Blend Mode TRANSLUCENT -> ADDITIVE, et rien d'autre.

Pourquoi c'est la modification minimale qui conserve la fonction :
  - en translucide, la formule est fond*(1-opacite) + emissif*opacite : un
    emissif calibre pour l'exposition par defaut d'Unreal est negligeable face
    a un monde verrouille a EV100 15.8, donc le materiau peint du noir ;
  - en additif, la formule devient fond + emissif : le noir est impossible par
    construction, tandis que la texture, le panner, le masque d'opacite et
    toute la logique du graphe continuent de piloter la forme et l'intensite.
Aucun noeud du graphe n'est touche, aucune texture n'est remplacee.
"""
import os

import unreal

EAL = unreal.EditorAssetLibrary
CHEMIN = os.environ.get("AWG_MAT", "")


def dire(m):
    unreal.log_warning("[AWG-UN] " + m)


if not CHEMIN or not EAL.does_asset_exist(CHEMIN):
    raise RuntimeError("AWG_MAT absent ou introuvable: %r" % CHEMIN)

mat = EAL.load_asset(CHEMIN)
if not isinstance(mat, unreal.Material) or isinstance(mat, unreal.MaterialInstance):
    raise RuntimeError("%s n'est pas un materiau de base" % CHEMIN)

avant = mat.get_editor_property("blend_mode")
if avant != unreal.BlendMode.BLEND_TRANSLUCENT:
    dire("%s: blend deja %s, rien a faire" % (mat.get_name(), avant))
else:
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    dire("%s: blend %s -> %s (seule propriete modifiee)"
         % (mat.get_name(), avant, mat.get_editor_property("blend_mode")))
dire("UN DONE")
