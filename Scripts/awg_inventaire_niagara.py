# -*- coding: utf-8 -*-
"""Inventaire FACTUEL des materiaux reellement utilises par les systemes Niagara
des packs que le jeu declenche.

Constat mesure en jeu : les masses noires persistaient APRES le re-parentage de
12 MIs de vent. Or un materiau additif ne peut pas produire du noir. Donc les
materiaux fautifs ne sont pas ceux qui ont ete re-parentes. On liste ici, sans
rien modifier, tous les materiaux atteignables depuis chaque systeme, avec leur
mode de fusion et leur modele d'ombrage.
"""
import unreal

EAL = unreal.EditorAssetLibrary
REG = unreal.AssetRegistryHelpers.get_asset_registry()

SYSTEMES = [
    "/Game/VFX_Wind_Pack/VFX_Niagara/NS_Wind_Slash",
    "/Game/VFX_Wind_Pack/VFX_Niagara/NS_Wind_Whirlwind",
    "/Game/VFX_Wind_Pack/VFX_Niagara/NS_Wind_Burst",
    "/Game/NiagaraExamples/FX_Explosions/NS_Dirt_Explosion_Small",
]


def dependances(chemin, profondeur=3, vues=None):
    """Toutes les dependances atteignables, en profondeur bornee."""
    vues = vues if vues is not None else set()
    if profondeur <= 0 or chemin in vues:
        return vues
    vues.add(chemin)
    opts = unreal.AssetRegistryDependencyOptions(
        include_soft_package_references=True,
        include_hard_package_references=True)
    for d in (REG.get_dependencies(chemin, opts) or []):
        d = str(d)
        if d.startswith("/Game") or d.startswith("/Engine"):
            dependances(d, profondeur - 1, vues)
    return vues


def decrire(chemin_asset):
    a = EAL.load_asset(chemin_asset)
    if a is None:
        return None
    if isinstance(a, unreal.MaterialInstanceConstant):
        parent = a.get_editor_property("parent")
        base = parent
        while isinstance(base, unreal.MaterialInstanceConstant):
            base = base.get_editor_property("parent")
        return ("MI", chemin_asset,
                parent.get_name() if parent else "-",
                str(base.get_editor_property("blend_mode")) if base else "-",
                str(base.get_editor_property("shading_model")) if base else "-")
    if isinstance(a, unreal.Material):
        return ("MAT", chemin_asset, "-",
                str(a.get_editor_property("blend_mode")),
                str(a.get_editor_property("shading_model")))
    return None


for sys_path in SYSTEMES:
    if not EAL.does_asset_exist(sys_path):
        unreal.log_warning("AWG_INV ABSENT %s" % sys_path)
        continue
    unreal.log_warning("AWG_INV === %s ===" % sys_path.split("/")[-1])
    paquets = dependances(sys_path.rsplit("/", 1)[0] + "/" + sys_path.split("/")[-1])
    vus = set()
    for p in sorted(paquets):
        nom = p.split("/")[-1]
        chemin = "%s.%s" % (p, nom)
        if chemin in vus:
            continue
        vus.add(chemin)
        try:
            d = decrire(chemin)
        except Exception:
            d = None
        if d:
            unreal.log_warning("AWG_INV %s | %s | parent=%s | blend=%s | shading=%s"
                               % (d[0], nom, d[2], d[3].split(".")[-1], d[4].split(".")[-1]))
unreal.log_warning("AWG_INV FIN")
