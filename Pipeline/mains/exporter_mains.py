# -*- coding: utf-8 -*-
"""Sort les maillages squelettiques pour examiner leurs mains.

BurnPanthera (25 os) et la Panthere (41 os) n'ont aucun os de doigt. Avant
d'en poser, il faut savoir si leurs mains ont seulement des doigts MODELISES :
un os ne peut rien plier dans une moufle. Meyo sert de temoin — elle a
30 os de doigts, donc une main de reference a laquelle comparer.
"""
import unreal, json, traceback
from pathlib import Path

SORTIE = r'C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\mains\out'
DEFS = {
    'BurnPanthera': '/Game/Fighters/Defs/DA_Fighter_BurnPanthera',
    'Meyo': '/Game/Fighters/Defs/DA_Fighter_Meyo',
    'Panthere': '/Game/Fighters/Defs/DA_Fighter_Panthere',
}

r = {}
try:
    Path(SORTIE).mkdir(parents=True, exist_ok=True)
    for nom, chemin in DEFS.items():
        da = unreal.load_asset(chemin)
        if not da:
            r[nom] = {'erreur': 'fiche absente'}
            continue
        mesh = da.get_editor_property('mesh')
        if not mesh:
            r[nom] = {'erreur': 'maillage absent'}
            continue

        tache = unreal.AssetExportTask()
        tache.set_editor_property('object', mesh)
        tache.set_editor_property('filename', '%s\\%s.fbx' % (SORTIE, nom))
        tache.set_editor_property('automated', True)
        tache.set_editor_property('prompt', False)
        tache.set_editor_property('replace_identical', True)
        options = unreal.FbxExportOption()
        options.set_editor_property('ascii', False)
        options.set_editor_property('collision', False)
        options.set_editor_property('vertex_color', False)
        options.set_editor_property('level_of_detail', False)
        tache.set_editor_property('options', options)
        tache.set_editor_property('exporter',
                                  unreal.SkeletalMeshExporterFBX())
        ok = unreal.Exporter.run_asset_export_task(tache)
        r[nom] = {
            'exporte': bool(ok),
            'fichier': tache.get_editor_property('filename'),
            'maillage': mesh.get_path_name(),
        }
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'export_mains.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_EXP ' + json.dumps(r))
