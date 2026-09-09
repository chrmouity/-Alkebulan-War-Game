# -*- coding: utf-8 -*-
"""Importe la sequence feline dans le squelette de BurnPanthera.

L'animation est authoree sur le V6 (90 os) et vise le squelette partage
SK_BurnPantheraV4_Skeleton, celui des 46 clips existants. On l'importe donc
comme une animation, pas comme un maillage, et on RELIT ce qui en sort :
duree, nombre de pistes, et surtout les os presents. Une piste manquante
sur la colonne ou la jambe rendrait la sequence plate sans qu'aucune erreur
ne le signale.
"""
import unreal, json, traceback
from pathlib import Path

SRC = (r'C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\burnpanthera'
       r'\sortie\BPANIM_SequenceFeline.fbx')
DEST = '/Game/Fighters/BP/Anim'
NOM = 'BPANIM_SequenceFeline'
SQUELETTE = '/Game/Fighters/BP/SK_BurnPantheraV4_Skeleton'

r = {}
EAL = unreal.EditorAssetLibrary
try:
    unreal.SystemLibrary.execute_console_command(
        None, 'Interchange.FeatureFlags.Import.FBX 0')
    sk = EAL.load_asset(SQUELETTE)
    assert sk, 'squelette introuvable'

    tache = unreal.AssetImportTask()
    tache.filename = SRC
    tache.destination_path = DEST
    tache.destination_name = NOM
    tache.automated = True
    tache.replace_existing = True
    tache.save = True

    ui = unreal.FbxImportUI()
    ui.set_editor_property('import_mesh', False)
    ui.set_editor_property('import_as_skeletal', True)
    ui.set_editor_property('import_animations', True)
    ui.set_editor_property('import_materials', False)
    ui.set_editor_property('import_textures', False)
    ui.set_editor_property('skeleton', sk)
    ui.set_editor_property('mesh_type_to_import',
                           unreal.FBXImportType.FBXIT_ANIMATION)
    aid = ui.anim_sequence_import_data
    aid.set_editor_property('import_bone_tracks', True)
    aid.set_editor_property('remove_redundant_keys', False)
    aid.set_editor_property('convert_scene', True)
    aid.set_editor_property('animation_length',
                            unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    ui.set_editor_property('anim_sequence_import_data', aid)
    tache.options = ui

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([tache])
    r['importe'] = list(tache.get_editor_property('imported_object_paths') or [])
    unreal.SystemLibrary.collect_garbage()

    clip = EAL.load_asset('%s/%s' % (DEST, NOM))
    r['clip_cree'] = bool(clip)
    if clip:
        pistes = [str(n) for n in
                  unreal.AnimationLibrary.get_animation_track_names(clip)]
        r['duree'] = round(clip.get_play_length(), 4)
        r['nb_pistes'] = len(pistes)
        r['squelette'] = clip.get_editor_property('skeleton').get_path_name()
        # Les os qui PORTENT le mouvement : sans eux la sequence est plate.
        attendus = ['Hips', 'Spine02', 'Spine01', 'Spine', 'LeftUpLeg',
                    'LeftLeg', 'LeftFoot', 'RightUpLeg', 'RightLeg',
                    'RightFoot', 'LeftHandIndex1', 'LeftToeBig1']
        bas = {p.lower() for p in pistes}
        r['os_manquants'] = [a for a in attendus if a.lower() not in bas]
        r['torsions_dans_les_pistes'] = sorted(
            p for p in pistes if 'twist' in p.lower())
        r['ok'] = (not r['os_manquants']) and r['duree'] > 3.0
    unreal.log_warning('AWG_IMPSEQ duree %s, %s pistes, manquants %s'
                       % (r.get('duree'), r.get('nb_pistes'),
                          r.get('os_manquants')))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'import_sequence.json').write_text(json.dumps(r, indent=1),
                                          encoding='utf-8')
