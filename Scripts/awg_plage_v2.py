# -*- coding: utf-8 -*-
"""Pose l'arene de plage construite a la main dans Arena_Beach.

Le sable jouable est un disque PLAT de 34 m a Z=0 : les combattants ne
peuvent plus tomber sous le decor comme avec l'arene Tripo. La mer et la
bordure sont du decor pur, sans collision, pour ne rien coincer.

Aucun pack n'est touche : les meshes viennent de /Game/AWG/Arene/.
"""
import unreal

EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ACT = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LEV = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
FBX = "C:/Dev/Unreal Projects/Alkebulan_War_Game/Pipeline/arene/fbx"


def dire(m):
    unreal.log_warning("[PLAGE] " + m)


def importer(nom, collision):
    o = unreal.FbxImportUI()
    o.set_editor_property("import_mesh", True)
    o.set_editor_property("import_as_skeletal", False)
    o.set_editor_property("import_animations", False)
    o.set_editor_property("import_materials", False)
    o.set_editor_property("import_textures", False)
    o.set_editor_property("mesh_type_to_import",
                          unreal.FBXImportType.FBXIT_STATIC_MESH)
    sm = o.static_mesh_import_data
    sm.set_editor_property("import_uniform_scale", 1.0)  # Blender exporte deja en cm
    sm.set_editor_property("convert_scene", True)
    sm.set_editor_property("combine_meshes", True)
    sm.set_editor_property("generate_lightmap_u_vs", True)
    sm.set_editor_property("auto_generate_collision", collision)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", "%s/SM_%s.fbx" % (FBX, nom))
    t.set_editor_property("destination_path", "/Game/AWG/Arene")
    t.set_editor_property("destination_name", "SM_" + nom)
    t.set_editor_property("automated", True)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", True)
    t.set_editor_property("options", o)
    TOOLS.import_asset_tasks([t])
    a = EAL.load_asset("/Game/AWG/Arene/SM_" + nom)
    if not a:
        dire("ECHEC import %s" % nom)
        return None
    b = a.get_bounds()
    dire("%-16s rayon=%7.0f cm  extents=(%.0f, %.0f, %.0f)"
         % (nom, b.sphere_radius, b.box_extent.x, b.box_extent.y, b.box_extent.z))
    return a


LEV.load_level("/Game/Maps/Arena_Beach")

sol = importer("Plage_Sol", True)
mer = importer("Plage_Mer", False)
bordure = importer("Plage_Bordure", False)

# --- le sol jouable doit porter une collision qui suit le relief -----------
if sol:
    try:
        bs = sol.get_editor_property("body_setup")
        if bs:
            bs.set_editor_property(
                "collision_trace_flag",
                unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            EAL.save_loaded_asset(sol)
            dire("collision du sable : complexe (suit le relief)")
    except Exception as e:
        dire("collision: %s" % str(e)[:80])

# --- purge des anciens decors d'arene --------------------------------------
GARDE = ("Light", "Sky", "Fog", "Player", "Fighter", "Camera", "PostProcess",
         "Volume", "Reflection", "Meyo", "Panthere")
vires = 0
for a in ACT.get_all_level_actors():
    n = a.get_actor_label()
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    if any(g.lower() in n.lower() for g in GARDE):
        continue
    ACT.destroy_actor(a)
    vires += 1
dire("anciens decors retires : %d acteurs" % vires)

# --- pose des trois pieces --------------------------------------------------
# materiaux : ceux deja peints pour la plage du projet
MAT_SABLE = "/Game/Arena/Beach/Materials/M_AWG_SandV3"
MAT_MER = "/Game/Arena/Beach/Materials/M_AWG_OceanV4"
MAT_ROC = "/Game/Arena/Beach/Materials/M_AWG_RocheV2"
for etiq, chemin in (("sable", MAT_SABLE), ("mer", MAT_MER), ("rocher", MAT_ROC)):
    dire("materiau %-7s : %s" % (etiq, "trouve" if EAL.does_asset_exist(chemin)
                                 else "ABSENT " + chemin))

for mesh, etiquette, mat in ((sol, "Plage_Sable", MAT_SABLE),
                             (mer, "Plage_Mer", MAT_MER),
                             (bordure, "Plage_Bordure", MAT_ROC)):
    if not mesh:
        continue
    act = ACT.spawn_actor_from_object(mesh, unreal.Vector(0, 0, 0))
    act.set_actor_label(etiquette)
    smc = act.static_mesh_component
    smc.set_editor_property("cast_shadow", etiquette != "Plage_Sable")
    if etiquette != "Plage_Sable":
        smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if mat:
        m = EAL.load_asset(mat)
        if m:
            for i in range(max(smc.get_num_materials(), 1)):
                smc.set_material(i, m)
    dire("pose %-16s collision=%s  materiau=%s"
         % (etiquette, "oui" if etiquette == "Plage_Sable" else "non",
            mat.split("/")[-1] if mat else "-"))

# --- controle : hauteur du sol sous le centre de l'arene --------------------
monde = unreal.EditorLevelLibrary.get_editor_world()
for x, y in ((0, 0), (600, 0), (-600, 0), (0, 600), (0, -600)):
    depart = unreal.Vector(x, y, 3000)
    arrivee = unreal.Vector(x, y, -3000)
    hit = unreal.SystemLibrary.line_trace_single(
        monde, depart, arrivee, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
        False, [], unreal.DrawDebugTrace.NONE, True,
        unreal.LinearColor.RED, unreal.LinearColor.GREEN, 0.0)
    if hit:
        dire("  sol sous (%5d,%5d) : Z=%.1f cm" % (x, y, hit.to_tuple()[4].z))
    else:
        dire("  sol sous (%5d,%5d) : AUCUN CONTACT" % (x, y))

LEV.save_current_level()
dire("PLAGE FIN")
