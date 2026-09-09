# -*- coding: utf-8 -*-
"""Importe SK_BurnPantheraV5_mains dans le squelette EXISTANT.

LE CHOIX, ET SON RISQUE

Deux voies possibles :

  A. un squelette NEUF. Aucun risque pour l'existant, mais les 46 clips lies
     a l'ancien squelette ne s'y appliquent plus : il faudrait tous les
     reimporter ou les recibler, et comparer serait alors compare deux
     chaines de traitement, pas deux etats du meme asset.

  B. fusionner les 30 os dans le squelette EXISTANT. Les clips restent
     attaches, on peut donc mesurer exactement ce que l'ajout change. Le
     risque est reel — on modifie un asset partage — mais il est borne :
     l'ajout est purement additif (des enfants de LeftHand/RightHand), aucun
     os existant n'est renomme, reparente ni deplace, et le Content est
     suivi par git.

On prend B, parce que c'est la seule qui permette de VERIFIER au lieu de
supposer. Le maillage, lui, va dans un asset CANDIDAT separe : le maillage
joue n'est pas remplace tant que la verification n'a pas conclu.
"""
import unreal, json, traceback
from pathlib import Path

SRC = r'C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\mains\out\SK_BurnPantheraV6_corps.fbx'
DEST = '/Game/Fighters/BP/Candidat'
NOM = 'SK_BurnPantheraV6_corps'
SQUELETTE = '/Game/Fighters/BP/SK_BurnPantheraV4_Skeleton'

r = {}
EAL = unreal.EditorAssetLibrary
try:
    unreal.SystemLibrary.execute_console_command(
        None, 'Interchange.FeatureFlags.Import.FBX 0')

    sk = EAL.load_asset(SQUELETTE)
    assert sk, 'squelette introuvable'
    avant = [str(b) for b in sk.get_editor_property('bone_tree')]
    r['os_avant'] = len(avant)

    if not EAL.does_directory_exist(DEST):
        EAL.make_directory(DEST)

    tache = unreal.AssetImportTask()
    tache.filename = SRC
    tache.destination_path = DEST
    tache.destination_name = NOM
    tache.automated = True
    tache.replace_existing = True
    tache.save = True

    ui = unreal.FbxImportUI()
    ui.set_editor_property('import_mesh', True)
    ui.set_editor_property('import_as_skeletal', True)
    ui.set_editor_property('import_animations', False)
    ui.set_editor_property('import_textures', False)
    ui.set_editor_property('import_materials', False)
    ui.set_editor_property('mesh_type_to_import',
                           unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    # LE POINT CRITIQUE : on designe le squelette existant. Unreal fusionne
    # alors les os nouveaux au lieu d'en creer un second.
    ui.set_editor_property('skeleton', sk)
    smd = ui.skeletal_mesh_import_data
    smd.set_editor_property('import_morph_targets', False)
    smd.set_editor_property('update_skeleton_reference_pose', False)
    smd.set_editor_property('use_t0_as_ref_pose', False)
    smd.set_editor_property('preserve_smoothing_groups', True)
    smd.set_editor_property('import_meshes_in_bone_hierarchy', False)
    smd.set_editor_property('convert_scene', True)
    smd.set_editor_property('force_front_x_axis', False)
    ui.set_editor_property('skeletal_mesh_import_data', smd)
    tache.options = ui

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([tache])
    chemins = list(tache.get_editor_property('imported_object_paths') or [])
    r['importe'] = chemins
    unreal.SystemLibrary.collect_garbage()

    mesh = EAL.load_asset('%s/%s' % (DEST, NOM))
    r['maillage_cree'] = bool(mesh)
    if mesh:
        r['squelette_du_maillage'] = mesh.skeleton.get_path_name()
        r['meme_squelette'] = (mesh.skeleton == sk)

    sk2 = EAL.load_asset(SQUELETTE)
    apres = [str(b) for b in sk2.get_editor_property('bone_tree')]
    r['os_apres'] = len(apres)
    r['os_ajoutes'] = sorted(set(apres) - set(avant))
    r['os_disparus'] = sorted(set(avant) - set(apres))
    # L'ORDRE DES OS D'ORIGINE DOIT ETRE INTACT : les pistes d'animation sont
    # indexees dessus. Un simple reordonnancement suffirait a tout casser.
    r['ordre_origine_intact'] = (apres[:len(avant)] == avant)
    EAL.save_loaded_asset(sk2)
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'import_v5.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
unreal.log_warning('AWG_IMPV5 ' + json.dumps(
    {k: v for k, v in r.items() if k != 'os_ajoutes'}))
