"""Cartographie du combat : qu'est-ce qui est COMMUN, qu'est-ce qui est PROPRE ?

C'est la question centrale de la directive de Chris : le cadre peut etre
partage, les mouvements non. On ne repond pas de memoire — on lit les fiches
des cinq combattants et on compare, animation par animation.

Ce script ne modifie rien.
"""
import unreal, json, traceback
from pathlib import Path

DEFS = '/Game/Fighters/Defs/'
FICHES = ['DA_Fighter_BurnPanthera', 'DA_Fighter_Meyo', 'DA_Fighter_Panthere',
          'DA_Fighter_GuerrierBleu', 'DA_Fighter_LeopardCloak']
SLOTS = ['idle_anim', 'run_anim', 'jump_anim', 'dash_anim', 'block_anim',
         'hit_react_anim', 'death_anim', 'aura_anim', 'projectile_anim',
         'coil_anim', 'apparition_anim']
CHAINES = ['combo_chain', 'power_combo', 'fatal_combo']
NOMBRES = ['max_health', 'max_chakra', 'chakra_regen', 'run_speed',
           'run_play_rate', 'dodge_speed_mult', 'mesh_scale']

r = {'fiches': {}, 'partage': {}, 'erreurs': []}

try:
    for nom in FICHES:
        da = unreal.load_asset(DEFS + nom)
        if not da:
            r['erreurs'].append('fiche absente : ' + nom)
            continue
        d = {'anims': {}, 'chaines': {}, 'nombres': {}}
        try:
            d['element'] = str(da.get_editor_property('fx').get_editor_property('element'))
        except Exception:
            d['element'] = '?'
        for s in SLOTS:
            try:
                a = da.get_editor_property(s)
                d['anims'][s] = a.get_name() if a else None
            except Exception:
                d['anims'][s] = 'non lu'
        for c in CHAINES:
            try:
                d['chaines'][c] = [
                    {'nom': str(x.get_editor_property('name')),
                     'anim': (x.get_editor_property('anim').get_name()
                              if x.get_editor_property('anim') else None),
                     'degats': x.get_editor_property('damage'),
                     'cadence': round(x.get_editor_property('play_rate'), 2),
                     'portee': x.get_editor_property('range')}
                    for x in da.get_editor_property(c)]
            except Exception as e:
                d['chaines'][c] = 'non lu : ' + repr(e)[:60]
        for n in NOMBRES:
            try:
                d['nombres'][n] = round(float(da.get_editor_property(n)), 2)
            except Exception:
                pass
        r['fiches'][nom] = d

    # une animation utilisee par PLUSIEURS combattants = moveset partage
    usages = {}
    for nom, d in r['fiches'].items():
        vus = set(v for v in d['anims'].values() if v)
        for c in d['chaines'].values():
            if isinstance(c, list):
                vus |= set(x['anim'] for x in c if x['anim'])
        for a in vus:
            usages.setdefault(a, []).append(nom.replace('DA_Fighter_', ''))
    r['partage'] = {a: p for a, p in usages.items() if len(p) > 1}
    r['propres'] = {a: p[0] for a, p in usages.items() if len(p) == 1}
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'combattants.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_AUDIT %d fiches, %d anims partagees'
                   % (len(r['fiches']), len(r['partage'])))
