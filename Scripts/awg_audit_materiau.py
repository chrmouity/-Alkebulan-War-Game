# -*- coding: utf-8 -*-
"""Audit detaille d'UN materiau du pack, pour justifier une correction ciblee.

    UnrealEditor-Cmd ... -ExecutePythonScript=awg_audit_materiau.py
    (le chemin est lu dans la variable d'environnement AWG_MAT)

N'ecrit rien. Rapporte tout ce qui peut faire tomber un materiau au noir :
mode de fusion, modele d'ombrage, mode d'eclairage translucide, refraction,
et surtout si les entrees Emissive / Opacity / BaseColor sont branchees.
"""
import os

import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
CHEMIN = os.environ.get("AWG_MAT", "")


def dire(m):
    unreal.log_warning("[AWG-AUDIT] " + m)


def branche(mat, prop):
    try:
        return MEL.get_material_property_input_node(mat, prop) is not None
    except Exception:
        return "?"


if not CHEMIN or not EAL.does_asset_exist(CHEMIN):
    dire("ABSENT: %s" % CHEMIN)
else:
    a = EAL.load_asset(CHEMIN)
    nom = a.get_name()
    if isinstance(a, unreal.MaterialInstance):
        parent = a.get_editor_property("parent")
        dire("%s est une INSTANCE, parent = %s" % (nom, parent.get_name() if parent else "-"))
        base = parent
        while isinstance(base, unreal.MaterialInstance):
            base = base.get_editor_property("parent")
        a = base
        nom = a.get_name() if a else nom

    if a is None:
        dire("pas de materiau de base resolvable")
    else:
        dire("materiau      : %s" % nom)
        dire("blend_mode    : %s" % a.get_editor_property("blend_mode"))
        dire("shading_model : %s" % a.get_editor_property("shading_model"))
        for p in ("translucency_lighting_mode", "two_sided",
                  "refraction_method", "refraction_depth_bias",
                  "used_with_niagara_sprites", "used_with_niagara_ribbons",
                  "used_with_niagara_mesh_particles"):
            try:
                dire("%-22s: %s" % (p, a.get_editor_property(p)))
            except Exception:
                pass
        dire("entree EMISSIVE branchee : %s" % branche(a, unreal.MaterialProperty.MP_EMISSIVE_COLOR))
        dire("entree OPACITY branchee  : %s" % branche(a, unreal.MaterialProperty.MP_OPACITY))
        dire("entree BASECOLOR branchee: %s" % branche(a, unreal.MaterialProperty.MP_BASE_COLOR))
        dire("entree REFRACTION branchee: %s" % branche(a, unreal.MaterialProperty.MP_REFRACTION))
dire("AUDIT FIN")
