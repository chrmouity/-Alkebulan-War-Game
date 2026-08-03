# -*- coding: utf-8 -*-
"""Regle le Translucency Lighting Mode de M_AWG_EnergyLitV2 pour l'essai
comparatif demande (Surface ForwardShading vs Volumetric NonDirectional).

Mode lu dans AWG_TLM : "surface" ou "volumetric".
Aucune autre propriete n'est touchee ; le Blend Mode reste TRANSLUCENT.
"""
import os

import unreal

EAL = unreal.EditorAssetLibrary
P = "/Game/FX/Materials/M_AWG_EnergyLitV2"
MODE = os.environ.get("AWG_TLM", "surface").lower()

CIBLES = {
    "surface": unreal.TranslucencyLightingMode.TLM_SURFACE_FORWARD_SHADING,
    "volumetric": unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL,
}


def dire(m):
    unreal.log_warning("[AWG-TLM] " + m)


mat = EAL.load_asset(P)
if mat is None:
    raise RuntimeError("materiau introuvable: %s" % P)
if MODE not in CIBLES:
    raise RuntimeError("mode inconnu: %s" % MODE)

avant = mat.get_editor_property("translucency_lighting_mode")
mat.set_editor_property("translucency_lighting_mode", CIBLES[MODE])
unreal.MaterialEditingLibrary.recompile_material(mat)
EAL.save_loaded_asset(mat)
dire("M_AWG_EnergyLitV2 | blend=%s | TLM %s -> %s"
     % (mat.get_editor_property("blend_mode"), avant,
        mat.get_editor_property("translucency_lighting_mode")))
dire("TLM DONE")
