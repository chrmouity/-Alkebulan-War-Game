# -*- coding: utf-8 -*-
"""Inspection du materiau de fumee, puis duplication en copie de diagnostic.

Objectif du point 2 : comprendre pourquoi aucune entree principale n'apparait
branchee. Pistes verifiees ici : Material Attributes, Material Functions,
parametres statiques des instances, et ce que le materiau attend du renderer
(ParticleColor, Dynamic Parameters, SubUV).
"""
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
SRC = "/Game/NiagaraExamples/Materials/M_SmokeAndFire_Sprites"
DST = "/Game/AWG/Duplicated/M_SmokeAndFire_Sprites_DIAGNOSTIC"
MP = unreal.MaterialProperty


def dire(m):
    unreal.log_warning("[FUMEE] " + m)


# localiser le materiau ou qu'il soit
chemin = SRC
if not EAL.does_asset_exist(chemin):
    trouve = None
    for p in EAL.list_assets("/Game/NiagaraExamples", recursive=True):
        if p.split("/")[-1].split(".")[0] == "M_SmokeAndFire_Sprites":
            trouve = p.split(".")[0]
            break
    if not trouve:
        raise RuntimeError("M_SmokeAndFire_Sprites introuvable")
    chemin = trouve
dire("materiau trouve: %s" % chemin)

mat = EAL.load_asset(chemin)

dire("--- proprietes principales ---")
for p in ("blend_mode", "shading_model", "translucency_lighting_mode",
          "two_sided", "use_material_attributes", "num_customized_u_vs"):
    try:
        dire("  %-28s = %s" % (p, mat.get_editor_property(p)))
    except Exception as e:
        dire("  %-28s = (illisible: %s)" % (p, e))

dire("--- entrees du noeud racine ---")
for nom, prop in (("BaseColor", MP.MP_BASE_COLOR), ("Emissive", MP.MP_EMISSIVE_COLOR),
                  ("Opacity", MP.MP_OPACITY), ("OpacityMask", MP.MP_OPACITY_MASK),
                  ("Normal", MP.MP_NORMAL), ("Metallic", MP.MP_METALLIC),
                  ("Roughness", MP.MP_ROUGHNESS)):
    try:
        n = MEL.get_material_property_input_node(mat, prop)
        dire("  %-12s branchee=%s" % (nom, "OUI" if n else "non"))
    except Exception:
        dire("  %-12s (non interrogeable)" % nom)

dire("--- noeuds du graphe (types, comptage) ---")
try:
    exprs = MEL.get_material_expressions(mat)
    compte = {}
    for e in exprs:
        c = e.get_class().get_name()
        compte[c] = compte.get(c, 0) + 1
    for c in sorted(compte, key=lambda k: -compte[k]):
        dire("  %-46s x%d" % (c, compte[c]))
    dire("  total noeuds = %d" % len(exprs))
except Exception as e:
    dire("  lecture du graphe impossible: %s" % e)

dire("--- parametres exposes ---")
try:
    for n in MEL.get_static_switch_parameter_names(mat):
        dire("  switch statique: %s" % n)
except Exception:
    pass
try:
    for n in MEL.get_scalar_parameter_names(mat):
        dire("  scalaire: %s" % n)
    for n in MEL.get_vector_parameter_names(mat):
        dire("  vecteur: %s" % n)
    for n in MEL.get_texture_parameter_names(mat):
        dire("  texture: %s" % n)
except Exception:
    pass

# --- copie de diagnostic ----------------------------------------------------
if not EAL.does_asset_exist(DST):
    if EAL.duplicate_asset(chemin, DST):
        dire("copie de diagnostic creee: %s" % DST)
    else:
        dire("ECHEC de la duplication")
else:
    dire("copie de diagnostic deja presente")
dire("FUMEE FIN")
