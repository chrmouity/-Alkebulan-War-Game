"""Un BlendSpace de locomotion PAR COMBATTANT.

CE QU'IL CORRIGE

Aujourd'hui la locomotion BASCULE : sous un seuil de vitesse on joue le
repos, au-dessus on joue la course, et on triche sur la cadence de lecture
pour simuler l'acceleration. Marcher, s'arreter, ralentir et accelerer ne
sont donc pas relies : ce sont deux clips qui se remplacent.

Un BlendSpace dit au moteur d'INTERPOLER entre les poses selon la vitesse.
Entre le repos et la course pleine, il produit tous les etats intermediaires.
C'est ce qui rend le demarrage et l'arret naturels.

UN PAR PERSONNAGE, avec SES clips : le cadre est commun, la demarche non.

Le BlendSpace est cree ici ; c'est l'instance d'animation C++ qui l'evalue
(voir AWGAnimInstance), donc aucun graphe a cabler.
"""
import unreal, json, traceback
from pathlib import Path

DEFS = '/Game/Fighters/Defs/DA_Fighter_'
# combattant : (nom du BlendSpace, [(clip, vitesse en cm/s), ...])
# Les vitesses viennent de la fiche : 0 = arret, RunSpeed = course pleine.
PLAN = {
    'BurnPanthera': 'BS_BurnPanthera_Locomotion',
    'Meyo': 'BS_Meyo_Locomotion',
    'Panthere': 'BS_Panthere_Locomotion',
}

EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
r = {'blendspaces': {}, 'erreurs': []}


def dossier_de(da):
    m = da.get_editor_property('mesh')
    base = '/'.join(m.get_path_name().split('.')[0].split('/')[:-1])
    return base + '/Anim'


try:
    for nom, court in PLAN.items():
        da = unreal.load_asset(DEFS + nom)
        if not da:
            r['erreurs'].append('fiche absente : ' + nom)
            continue
        mesh = da.get_editor_property('mesh')
        idle = da.get_editor_property('idle_anim')
        course = da.get_editor_property('run_anim')
        if not (mesh and idle and course):
            r['blendspaces'][nom] = {'ignore': 'repos ou course manquant'}
            continue
        vitesse = float(da.get_editor_property('run_speed') or 600.0)
        sk = mesh.skeleton

        dossier = dossier_de(da)
        if not EAL.does_directory_exist(dossier):
            EAL.make_directory(dossier)
        chemin = dossier + '/' + court
        if EAL.does_asset_exist(chemin):
            EAL.delete_asset(chemin)
            unreal.SystemLibrary.collect_garbage()

        fab = unreal.BlendSpaceFactory1D()
        fab.set_editor_property('target_skeleton', sk)
        bs = TOOLS.create_asset(court, dossier, unreal.BlendSpace1D, fab)
        if not bs:
            r['blendspaces'][nom] = {'erreur': 'creation refusee'}
            continue

        # l'axe : la vitesse au sol, de l'arret a la course pleine
        params = list(bs.get_editor_property('blend_parameters'))
        if params:
            p = params[0]
            p.set_editor_property('display_name', 'Vitesse')
            p.set_editor_property('min', 0.0)
            p.set_editor_property('max', vitesse)
            p.set_editor_property('grid_num', 4)
            params[0] = p
            bs.set_editor_property('blend_parameters', params)

        # les echantillons : repos a 0, course a pleine vitesse
        ech = []
        for clip, v in ((idle, 0.0), (course, vitesse)):
            s = unreal.BlendSample()
            s.set_editor_property('animation', clip)
            s.set_editor_property('sample_value', unreal.Vector(v, 0.0, 0.0))
            ech.append(s)
        bs.set_editor_property('sample_data', ech)
        EAL.save_loaded_asset(bs)

        relu = bs.get_editor_property('sample_data')
        r['blendspaces'][nom] = {
            'asset': bs.get_path_name(),
            'axe_max': vitesse,
            'echantillons_ecrits': len(ech),
            'echantillons_relus': len(relu),
            'clips': [idle.get_name(), course.get_name()]}
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'blendspace.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_BS %d blendspaces' % len(r['blendspaces']))
