# -*- coding: utf-8 -*-
"""Habille l'arene : importe les accessoires, puis pose le semeur.

REPARTITION DES ROLES

Python fait ce qu'il fait bien en headless : importer des FBX, creer deux
materiaux de couleur unie, poser UN acteur. Rien d'autre.

Le semis lui-meme est en C++ (AAWGSemisArene) parce qu'il doit interroger
AWGTerrain — le meme code qui empeche un combattant d'entrer dans le lagon.
Ecrit en Python, il aurait recopie la formule du rivage, et deux copies
d'une regle finissent toujours par diverger. Ici il n'y a qu'une source.

Un graphe PCG aurait le meme defaut, en pire : la regle vivrait dans des
noeuds, loin du code qui l'applique en jeu. Le greffon PCG a tout de meme
ete active dans le .uproject pour que Chris puisse reprendre le semis a la
souris s'il le souhaite.
"""
import unreal, json, traceback
from pathlib import Path

SRC = r'C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\arene\out'
DEST = '/Game/AWG/Arene/Props'
CARTE = '/Game/Maps/Arena_Beach'
PROPS = ['SM_Prop_Oyat', 'SM_Prop_Rocher', 'SM_Prop_BoisFlotte',
         'SM_Prop_Coquillage']

r = {'props': {}, 'erreurs': []}
EAL = unreal.EditorAssetLibrary


def importer(nom):
    tache = unreal.AssetImportTask()
    tache.filename = '%s/%s.fbx' % (SRC, nom)
    tache.destination_path = DEST
    tache.destination_name = nom
    tache.automated = True
    tache.replace_existing = True
    tache.save = True
    ui = unreal.FbxImportUI()
    ui.set_editor_property('import_mesh', True)
    ui.set_editor_property('import_textures', False)
    ui.set_editor_property('import_materials', False)
    ui.set_editor_property('import_as_skeletal', False)
    ui.set_editor_property('mesh_type_to_import',
                           unreal.FBXImportType.FBXIT_STATIC_MESH)
    smd = ui.static_mesh_import_data
    smd.set_editor_property('combine_meshes', True)
    smd.set_editor_property('auto_generate_collision', False)
    smd.set_editor_property('build_nanite', False)
    ui.set_editor_property('static_mesh_import_data', smd)
    tache.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([tache])
    return list(tache.get_editor_property('imported_object_paths') or [])


def materiau_couleur(nom, rvb, rugosite, double_face=False):
    """Couleur unie, sans aucune texture — donc aucun fond opaque possible.
    La regle anti-noir du projet est respectee par construction."""
    chemin = DEST + '/' + nom
    if EAL.does_asset_exist(chemin):
        return EAL.load_asset(chemin)
    fab = unreal.MaterialFactoryNew()
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        nom, DEST, unreal.Material, fab)
    if not mat:
        return None
    MEL = unreal.MaterialEditingLibrary
    coul = MEL.create_material_expression(
        mat, unreal.MaterialExpressionVectorParameter, -420, 0)
    coul.set_editor_property('parameter_name', 'Couleur')
    coul.set_editor_property('default_value',
                             unreal.LinearColor(rvb[0], rvb[1], rvb[2], 1.0))
    MEL.connect_material_property(coul, '',
                                  unreal.MaterialProperty.MP_BASE_COLOR)
    rug = MEL.create_material_expression(
        mat, unreal.MaterialExpressionScalarParameter, -420, 200)
    rug.set_editor_property('parameter_name', 'Rugosite')
    rug.set_editor_property('default_value', rugosite)
    MEL.connect_material_property(rug, '',
                                  unreal.MaterialProperty.MP_ROUGHNESS)
    if double_face:
        # Les brins d'oyat sont des surfaces fines : vues de dos elles
        # disparaitraient et la touffe se trouerait selon l'angle de camera.
        mat.set_editor_property('two_sided', True)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    return mat


try:
    unreal.SystemLibrary.execute_console_command(
        None, 'Interchange.FeatureFlags.Import.FBX 0')
    if not EAL.does_directory_exist(DEST):
        EAL.make_directory(DEST)

    for nom in PROPS:
        chemins = importer(nom)
        sm = EAL.load_asset('%s/%s' % (DEST, nom))
        if sm:
            EAL.save_loaded_asset(sm)
        r['props'][nom] = {
            'importe': bool(chemins),
            'triangles': sm.get_num_triangles(0) if sm else None}
        if not chemins:
            r['erreurs'].append('import sans resultat : ' + nom)
    unreal.SystemLibrary.collect_garbage()

    r['materiaux'] = {
        'oyat': bool(materiau_couleur('M_AWG_Oyat', (0.09, 0.17, 0.06), 0.85, True)),
        'bois': bool(materiau_couleur('M_AWG_BoisFlotte', (0.20, 0.17, 0.14), 0.92)),
    }

    # --- pose du semeur dans la carte ---
    unreal.EditorLoadingAndSavingUtils.load_map(CARTE)
    ELL = unreal.EditorLevelLibrary
    cls = unreal.load_class(None, '/Script/Alkebulan_War_Game.AWGSemisArene')
    if not cls:
        r['erreurs'].append('classe AWGSemisArene introuvable : C++ non compile ?')
    else:
        anciens = [a for a in ELL.get_all_level_actors()
                   if a.get_class().get_name() == 'AWGSemisArene']
        for a in anciens:
            ELL.destroy_actor(a)
        r['anciens_semeurs_retires'] = len(anciens)

        semeur = ELL.spawn_actor_from_class(
            cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        if not semeur:
            r['erreurs'].append('pose du semeur refusee')
        else:
            try:
                semeur.set_actor_label('Semis_Arene')
            except Exception:
                pass
            # OnConstruction a deja seme a la creation : on relit le resultat
            # plutot que de le supposer.
            comptes = semeur.get_editor_property('comptes')
            r['comptes'] = {str(k): int(v) for k, v in dict(comptes).items()}
            total = 0
            for nom, comp in (('SM_Prop_Oyat', 'Oyat'),
                              ('SM_Prop_Rocher', 'Galets'),
                              ('SM_Prop_BoisFlotte', 'BoisFlotte'),
                              ('SM_Prop_Coquillage', 'Coquillages')):
                sm = EAL.load_asset('%s/%s' % (DEST, nom))
                n = r['comptes'].get(comp, 0)
                if sm:
                    total += n * sm.get_num_triangles(0)
            r['triangles_ajoutes'] = total

        ok = unreal.EditorLoadingAndSavingUtils.save_map(
            ELL.get_editor_world(), CARTE)
        r['carte_sauvee'] = bool(ok)
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'habillage.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_HAB ' + json.dumps(r.get('comptes', r.get('error', '?'))))
