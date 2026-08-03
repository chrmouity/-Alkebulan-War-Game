# -*- coding: utf-8 -*-
"""Le moteur affiche a l'ecran :
   "A sky light with real-time capture enable is in the scene. It requires at
    least a SkyAtmosphere component, a VolumetricCloud component or a mesh with
    a material tagged as IsSky. Otherwise it will be black"

Notre ciel est un dome emissif (M_AWG_CielToon), pas une SkyAtmosphere. Il faut
donc le declarer comme ciel via l'indicateur IsSky du materiau, sinon la capture
temps reel du SkyLight ne voit rien et eclaire toute la scene avec du NOIR.

Une seule propriete est modifiee : is_sky sur M_AWG_CielToon.
"""
import unreal

EAL = unreal.EditorAssetLibrary
P = "/Game/FX/Materials/M_AWG_CielToon"


def dire(m):
    unreal.log_warning("[AWG-ISSKY] " + m)


mat = EAL.load_asset(P)
if mat is None:
    raise RuntimeError("ciel introuvable: %s" % P)

avant = mat.get_editor_property("is_sky")
mat.set_editor_property("is_sky", True)
unreal.MaterialEditingLibrary.recompile_material(mat)
EAL.save_loaded_asset(mat)
dire("M_AWG_CielToon: is_sky %s -> %s (seule propriete modifiee)"
     % (avant, mat.get_editor_property("is_sky")))
dire("ISSKY DONE")
