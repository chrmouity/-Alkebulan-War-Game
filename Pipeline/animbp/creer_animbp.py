"""Un Animation Blueprint PROPRE A CHAQUE COMBATTANT.

POURQUOI CE CHANTIER

Le jeu joue ses animations en NOEUD SIMPLE (`PlayAnimation`), donc SANS
AUCUN FONDU. Consequences vecues :
  - la derniere image d'un coup doit etre exactement la premiere du suivant,
    d'ou tout le systeme de poses de liaison L0..L4 / P1..P3 fait main ;
  - aucun melange entre le repos et la course : ca claque ;
  - la vitesse de course est simulee en trichant sur la cadence de lecture.

La directive demande d'eliminer le snapping, le popping et le retour brutal
au repos (section 26). Un graphe d'animation le fait structurellement.

UN GRAPHE PAR PERSONNAGE, PAS UN GRAPHE COMMUN

Section 14 de la directive : meme les actions universelles ont une animation
differente selon le combattant. Un graphe partage ramenerait tout le monde a
la meme locomotion — exactement ce qui est interdit. Chaque combattant a
donc SON graphe, lie a SON squelette, qu'il pourra remplir avec SES clips
et SES durees de fondu.

CE QUE PYTHON PEUT ET NE PEUT PAS

Verifie, pas suppose :
  - `AnimBlueprintFactory` existe   -> on peut CREER l'asset ;
  - `add_member_variable` existe     -> on peut poser ses VARIABLES ;
  - `compile_blueprint` existe       -> on peut le compiler ;
  - `EdGraphPin` est ABSENT et aucune fonction d'ajout de noeud n'existe
    -> on ne peut PAS cabler le graphe.

On prepare donc la coquille complete et correcte ; le cablage du graphe est
une operation a la main, decrite pas a pas dans ProjectDocs/AUDIT_COMBAT.md.

RIEN N'EST BRANCHE SUR LE JEU : tant qu'un graphe est vide, le combattant
continue de jouer ses animations comme avant. Aucune regression possible.
"""
import unreal, json, traceback
from pathlib import Path

DEFS = '/Game/Fighters/Defs/'
FICHES = ['BurnPanthera', 'Meyo', 'Panthere', 'GuerrierBleu', 'LeopardCloak']

# Les variables que le graphe lira. Elles sont ecrites par le C++ ; le
# graphe ne fait que les consommer, ce qui garde toute la logique de combat
# en C++ et n'en met aucune dans le Blueprint.
VARIABLES = [
    ('Vitesse', 'float', "vitesse au sol en cm/s, pilote la course"),
    ('VersAvant', 'float', "produit scalaire vitesse/regard : negatif = recule"),
    ('EnLAir', 'bool', "saut et chute"),
    ('EnGarde', 'bool', "garde tenue"),
    ('Etat', 'int32', "EAWGFighterState, pour la machine a etats"),
]

r = {'graphes': {}, 'erreurs': []}
BEL = unreal.BlueprintEditorLibrary
EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()


def dossier_de(da, nom):
    """Le graphe vit a cote du personnage, pas dans un dossier fourre-tout."""
    m = da.get_editor_property('mesh')
    if m:
        # /Game/Fighters/BP/SK_... -> /Game/Fighters/BP/Anim
        base = '/'.join(m.get_path_name().split('.')[0].split('/')[:-1])
        return base + '/Anim'
    return '/Game/Fighters/' + nom + '/Anim'


try:
    for nom in FICHES:
        da = unreal.load_asset(DEFS + 'DA_Fighter_' + nom)
        if not da:
            r['erreurs'].append('fiche absente : ' + nom)
            continue
        mesh = da.get_editor_property('mesh')
        if not mesh:
            r['graphes'][nom] = {'ignore': 'aucun maillage sur la fiche'}
            continue
        sk = mesh.skeleton
        if not sk:
            r['graphes'][nom] = {'ignore': 'maillage sans squelette'}
            continue

        dossier = dossier_de(da, nom)
        if not EAL.does_directory_exist(dossier):
            EAL.make_directory(dossier)
        court = 'ABP_' + nom
        chemin = dossier + '/' + court
        if EAL.does_asset_exist(chemin):
            EAL.delete_asset(chemin)
            unreal.SystemLibrary.collect_garbage()

        fab = unreal.AnimBlueprintFactory()
        fab.set_editor_property('target_skeleton', sk)
        abp = TOOLS.create_asset(court, dossier, unreal.AnimBlueprint, fab)
        if not abp:
            r['graphes'][nom] = {'erreur': 'creation refusee'}
            continue

        posees = []
        for v, typ, note in VARIABLES:
            try:
                BEL.add_member_variable(abp, v, BEL.get_basic_type_by_name(typ))
                posees.append(v)
            except Exception as e:
                r['erreurs'].append('%s/%s : %s' % (nom, v, repr(e)[:70]))
        try:
            BEL.compile_blueprint(abp)
            compile_ok = True
        except Exception as e:
            compile_ok = False
            r['erreurs'].append('%s compilation : %s' % (nom, repr(e)[:70]))
        EAL.save_loaded_asset(abp)
        r['graphes'][nom] = {'asset': abp.get_path_name(),
                             'squelette': sk.get_name(),
                             'maillage': mesh.get_name(),
                             'variables': posees, 'compile': compile_ok}
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'animbp.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_ANIMBP %d graphes' % len(r['graphes']))
