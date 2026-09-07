"""Preparer l'Animation Blueprint de BurnPanthera — la part scriptable.

POURQUOI CE CHANTIER

Le jeu joue ses animations en NOEUD SIMPLE (`PlayAnimation`), donc SANS
AUCUN FONDU. Consequences vecues :
  - la derniere image d'un coup doit etre exactement la premiere du suivant,
    d'ou tout le systeme de poses de liaison L0..L4 / P1..P3 fait main ;
  - aucun melange entre le repos et la course : ca claque ;
  - la vitesse de course est simulee en trichant sur la cadence de lecture.

La directive demande explicitement d'eliminer le snapping, le popping et le
retour brutal au repos (section 26). Un graphe d'animation avec machine a
etats et fondus le fait structurellement.

CE QUE PYTHON PEUT ET NE PEUT PAS

Verifie, pas suppose :
  - `AnimBlueprintFactory` existe   -> on peut CREER l'asset ;
  - `add_member_variable` existe     -> on peut poser ses VARIABLES ;
  - `compile_blueprint` existe       -> on peut le compiler ;
  - `EdGraphPin` est ABSENT et aucune fonction d'ajout de noeud n'existe
    -> on ne peut PAS cabler le graphe.

On prepare donc la coquille complete et correcte, et le cablage du graphe
reste une operation a la main, decrite pas a pas dans le rapport.

RIEN N'EST BRANCHE SUR LE JEU : tant que le graphe est vide, le combattant
continue de jouer ses animations comme avant. Aucune regression possible.
"""
import unreal, json, traceback
from pathlib import Path

DOSSIER = '/Game/Fighters/BurnPanthera/Anim'
NOM = 'ABP_BurnPanthera'
SQUELETTE = '/Game/Fighters/BP/SK_BurnPantheraV4_Skeleton'

# Les variables que le graphe lira. Elles sont ecrites par le C++ ; le
# graphe ne fait que les consommer, ce qui garde la logique de combat en
# C++ et n'en met aucune dans le Blueprint.
VARIABLES = [
    ('Vitesse', 'float', "vitesse au sol en cm/s, pilote la course"),
    ('VersAvant', 'float', "produit scalaire vitesse/regard : negatif = recule"),
    ('EnLAir', 'bool', "saut et chute"),
    ('EnGarde', 'bool', "garde tenue"),
    ('Etat', 'int32', "EAWGFighterState, pour la machine a etats"),
]

r = {'variables': [], 'erreurs': []}
BEL = unreal.BlueprintEditorLibrary
EAL = unreal.EditorAssetLibrary

try:
    if not EAL.does_directory_exist(DOSSIER):
        EAL.make_directory(DOSSIER)
    sk = unreal.load_asset(SQUELETTE)
    assert sk, 'squelette introuvable : ' + SQUELETTE

    chemin = DOSSIER + '/' + NOM
    if EAL.does_asset_exist(chemin):
        EAL.delete_asset(chemin)
        unreal.SystemLibrary.collect_garbage()

    fab = unreal.AnimBlueprintFactory()
    fab.set_editor_property('target_skeleton', sk)
    abp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        NOM, DOSSIER, unreal.AnimBlueprint, fab)
    assert abp, 'creation de l Animation Blueprint refusee'
    r['asset'] = abp.get_path_name()
    r['squelette'] = sk.get_path_name()

    for nom, typ, note in VARIABLES:
        try:
            t = BEL.get_basic_type_by_name(typ)
            BEL.add_member_variable(abp, nom, t)
            r['variables'].append({'nom': nom, 'type': typ, 'role': note})
        except Exception as e:
            r['erreurs'].append('%s : %s' % (nom, repr(e)[:90]))

    try:
        BEL.compile_blueprint(abp)
        r['compile'] = True
    except Exception as e:
        r['erreurs'].append('compilation : ' + repr(e)[:90])

    assert EAL.save_loaded_asset(abp)
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'animbp.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_ANIMBP ' + str(r.get('saved', r.get('error'))))
