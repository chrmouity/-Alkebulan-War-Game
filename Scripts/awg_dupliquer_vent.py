# -*- coding: utf-8 -*-
"""Duplique la chaine de materiaux fautive du pack de vent DANS NOTRE DOSSIER.

Regle absolue : aucun fichier du pack n'est touche. On copie, on corrige la
copie, et le C++ substitue la copie sur le composant Niagara a l'execution
(UNiagaraComponent herite de SetMaterial, donc le systeme du pack n'est pas
modifie non plus).

Essai pilote par la variable AWG_TLM : "surface" (essai A) ou "volumetric" (B).
"""
import os

import unreal

EAL = unreal.EditorAssetLibrary
DOSSIER = "/Game/AWG/Duplicated"
SRC_BASE = "/Game/VFX_Wind_Pack/Materials/M_Wind_Slash"
SRC_MI = "/Game/VFX_Wind_Pack/Materials/MI_Wind_Slash_Refraction_Trail"
DST_BASE = "%s/M_AWG_Wind_Slash_fromPack" % DOSSIER
DST_MI = "%s/MI_AWG_Wind_Slash_Refraction_fromPack" % DOSSIER

MODE = os.environ.get("AWG_TLM", "surface").lower()
CIBLES = {
    "surface": unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING,
    "volumetric": unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL,
}
if MODE not in CIBLES:
    raise RuntimeError("AWG_TLM inconnu: %s" % MODE)


def dire(m):
    unreal.log_warning("[AWG-DUP] " + m)


# --- 1. copie du materiau de base -------------------------------------------
if not EAL.does_asset_exist(DST_BASE):
    if not EAL.duplicate_asset(SRC_BASE, DST_BASE):
        raise RuntimeError("echec duplication %s" % SRC_BASE)
    dire("copie creee: %s -> %s" % (SRC_BASE.split("/")[-1], DST_BASE.split("/")[-1]))
base = EAL.load_asset(DST_BASE)

# --- 2. copie de l'instance, re-parentee sur NOTRE base ---------------------
if not EAL.does_asset_exist(DST_MI):
    if not EAL.duplicate_asset(SRC_MI, DST_MI):
        raise RuntimeError("echec duplication %s" % SRC_MI)
    dire("copie creee: %s -> %s" % (SRC_MI.split("/")[-1], DST_MI.split("/")[-1]))
mi = EAL.load_asset(DST_MI)
mi.set_editor_property("parent", base)
EAL.save_loaded_asset(mi)

# --- 3. l'essai demande, sur la COPIE uniquement ----------------------------
avant = base.get_editor_property("translucency_lighting_mode")
base.set_editor_property("translucency_lighting_mode", CIBLES[MODE])
unreal.MaterialEditingLibrary.recompile_material(base)
EAL.save_loaded_asset(base)
dire("ESSAI %s | copie: blend=%s | TLM %s -> %s"
     % (MODE.upper(), base.get_editor_property("blend_mode"), avant,
        base.get_editor_property("translucency_lighting_mode")))
dire("DUP DONE")
