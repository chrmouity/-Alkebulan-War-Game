# -*- coding: utf-8 -*-
"""Les materiaux de BASE du pack de vent qui restent translucides sans emission
rendent en disques et nappes noirs (constate en jeu apres l'ajout du SkyLight).

On ne peut pas les re-parenter : ce sont des Materials, pas des instances. On
bascule donc leur mode de fusion en ADDITIF, qui ne peut pas produire de noir,
en gardant tout le reste de leur graphe intact.
"""
import unreal

EAL = unreal.EditorAssetLibrary
REG = unreal.AssetRegistryHelpers.get_asset_registry()
DOSSIERS = ["/Game/VFX_Wind_Pack"]


def dire(m):
    unreal.log_warning("[AWG-VBASE] " + m)


convertis, laisses = [], []
for dossier in DOSSIERS:
    for chemin in EAL.list_assets(dossier, recursive=True):
        a = EAL.load_asset(chemin)
        if not isinstance(a, unreal.Material) or isinstance(a, unreal.MaterialInstance):
            continue
        blend = a.get_editor_property("blend_mode")
        nom = a.get_name()
        if blend == unreal.BlendMode.BLEND_TRANSLUCENT:
            a.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
            a.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
            unreal.MaterialEditingLibrary.recompile_material(a)
            EAL.save_loaded_asset(a)
            convertis.append(nom)
        else:
            laisses.append("%s(%s)" % (nom, str(blend).split(".")[-1]))

for n in convertis:
    dire("converti en additif: %s" % n)
dire("laisses tels quels: %s" % ", ".join(laisses) if laisses else "laisses: aucun")
dire("VBASE DONE: %d convertis" % len(convertis))
