# -*- coding: utf-8 -*-
"""Cree les deux variantes comparatives de l'instance de fumee.

Les deux sont des instances DERIVEES de l'instance du pack : tous les autres
parametres sont donc herites a l'identique, seuls les trois switches statiques
demandes different. Ni le master ni l'instance du pack ne sont modifies.

Variante A : faux eclairage interne du pack   (ambiant + directionnel = True)
Variante B : eclairage reel de la scene       (les deux = False)
Les deux mettent Use Atmosphere Light Direction = False.
"""
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()

PARENT = "/Game/NiagaraExamples/Materials/MI_ExplosionRoil_8x8"
DOSSIER = "/Game/AWG/Materials/VFX"
VARIANTES = {
    "MI_AWG_ExplosionRoil_VarianteA": {
        "Use Fake Ambient Light": True,
        "Use Fake Directional Light": True,
        "Use Atmosphere Light Direction": False,
    },
    "MI_AWG_ExplosionRoil_VarianteB": {
        "Use Fake Ambient Light": False,
        "Use Fake Directional Light": False,
        "Use Atmosphere Light Direction": False,
    },
}
# Couleurs du faux eclairage : gris neutres, volontairement sobres. On cherche
# une configuration SANS NOIR, pas encore l'apparence finale.
COULEURS_A = {
    "Fake Ambient Light Color": unreal.LinearColor(0.42, 0.45, 0.50, 1.0),
    "Fake Directional Light Color": unreal.LinearColor(1.00, 0.96, 0.88, 1.0),
}


def dire(m):
    unreal.log_warning("[VAR] " + m)


parent = EAL.load_asset(PARENT)
if parent is None:
    raise RuntimeError("instance du pack introuvable: %s" % PARENT)

for nom, switches in VARIANTES.items():
    chemin = "%s/%s" % (DOSSIER, nom)
    if EAL.does_asset_exist(chemin):
        EAL.delete_asset(chemin)
    mi = TOOLS.create_asset(nom, DOSSIER, unreal.MaterialInstanceConstant,
                            unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", parent)
    for cle, val in switches.items():
        MEL.set_material_instance_static_switch_parameter_value(mi, cle, val)
    if nom.endswith("VarianteA"):
        for cle, col in COULEURS_A.items():
            try:
                MEL.set_material_instance_vector_parameter_value(mi, cle, col)
                dire("  %s: %s = %s" % (nom, cle, col))
            except Exception:
                dire("  %s: parametre couleur %s absent" % (nom, cle))
    EAL.save_loaded_asset(mi)
    dire("%s cree (parent=%s) | %s" % (nom, parent.get_name(),
                                       ", ".join("%s=%s" % kv for kv in switches.items())))

dire("VAR FIN")
