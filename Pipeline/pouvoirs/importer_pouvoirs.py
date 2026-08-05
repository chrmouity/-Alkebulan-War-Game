# -*- coding: utf-8 -*-
"""Importe le Leviathan, le souffle de vent et l'arene, puis les cable.

Pouvoirs -> /Game/AWG/Pouvoirs/    Arene -> /Game/AWG/Arene/
Le Leviathan est branche sur le champ ApparitionMesh de Meyo (touche G),
le souffle sur celui de la Panthere. Le C++ existant s'occupe du reste :
trajectoire, orientation vers l'adversaire, materiau de creature, Niagara.
"""
import unreal

EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
BP = "C:/Dev/Unreal Projects/Alkebulan_War_Game/Pipeline/pouvoirs/fbx"
BA = "C:/Dev/Unreal Projects/Alkebulan_War_Game/Pipeline/arene/fbx"


def dire(m):
    unreal.log_warning("[POW] " + m)


def importer_statique(fichier, dest, nom, nanite):
    o = unreal.FbxImportUI()
    o.set_editor_property("import_mesh", True)
    o.set_editor_property("import_as_skeletal", False)
    o.set_editor_property("import_animations", False)
    o.set_editor_property("import_materials", True)
    o.set_editor_property("import_textures", True)
    o.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    sm = o.static_mesh_import_data
    sm.set_editor_property("import_uniform_scale", 1.0)
    sm.set_editor_property("convert_scene", True)
    sm.set_editor_property("combine_meshes", True)
    sm.set_editor_property("generate_lightmap_u_vs", True)
    sm.set_editor_property("auto_generate_collision", True)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fichier)
    t.set_editor_property("destination_path", dest)
    t.set_editor_property("destination_name", nom)
    t.set_editor_property("automated", True)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", True)
    t.set_editor_property("options", o)
    TOOLS.import_asset_tasks([t])
    a = EAL.load_asset("%s/%s" % (dest, nom))
    if a is None:
        dire("ECHEC import %s" % nom)
        return None
    if nanite:
        ns = a.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        a.set_editor_property("nanite_settings", ns)
    b = a.get_bounds()
    dire("%-18s rayon=%7.1f  extents=(%.0f, %.0f, %.0f)  nanite=%s"
         % (nom, b.sphere_radius, b.box_extent.x, b.box_extent.y,
            b.box_extent.z, "oui" if nanite else "non"))
    EAL.save_loaded_asset(a)
    return a


dire("======== POUVOIRS ========")
lev = importer_statique(BP + "/SM_Leviathan.fbx", "/Game/AWG/Pouvoirs", "SM_Leviathan", False)
vent = importer_statique(BP + "/SM_SouffleVent.fbx", "/Game/AWG/Pouvoirs", "SM_SouffleVent", False)

dire("======== ARENE ========")
sol = importer_statique(BA + "/SM_AR_SolCombat.fbx", "/Game/AWG/Arene", "SM_AR_SolCombat", True)
dec = importer_statique(BA + "/SM_AR_Decor.fbx", "/Game/AWG/Arene", "SM_AR_Decor", True)

# collision : sol = boite simple et precise, decor = enveloppe convexe
for a, mode in ((sol, "boite"), (dec, "convexe")):
    if not a:
        continue
    try:
        bs = a.get_editor_property("body_setup")
        if bs:
            bs.set_editor_property("collision_trace_flag",
                unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if mode == "boite"
                else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
            EAL.save_loaded_asset(a)
            dire("collision %s -> %s" % (a.get_name(), mode))
    except Exception as e:
        dire("collision %s: %s" % (a.get_name(), str(e)[:60]))

dire("======== CABLAGE DES POUVOIRS ========")
for def_nom, mesh, etiquette in (("DA_Fighter_Meyo", lev, "Leviathan"),
                                 ("DA_Fighter_Panthere", vent, "Souffle de vent")):
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_nom)
    if not da or not mesh:
        continue
    fx = da.get_editor_property("fx")
    av = fx.get_editor_property("apparition_mesh")
    fx.set_editor_property("apparition_mesh", mesh)
    # le skeletal prend le pas sur le statique : on le vide pour que notre
    # creature soit bien celle qui s'affiche
    for champ in ("apparition_skel", "apparition_anim"):
        try:
            if fx.get_editor_property(champ):
                fx.set_editor_property(champ, None)
                dire("%s FX.%s vide" % (def_nom, champ))
        except Exception:
            pass
    da.set_editor_property("fx", fx)
    EAL.save_loaded_asset(da)
    dire("%s : FX.apparition_mesh %s -> %s (%s)"
         % (def_nom, av.get_name() if av else "vide", mesh.get_name(), etiquette))
dire("POW FIN")
