"""Ses trois chaines ne doivent plus jouer les memes gestes.

CONSTAT DE L'AUDIT : son power_combo rejouait EXACTEMENT les quatre
animations de son combo_chain. Les touches J et L donnaient le meme geste,
seuls le nom et les degats changeaient. C'est precisement le
« Punch01 + VFX d'une autre couleur » que la directive interdit — ici entre
deux chaines d'un meme personnage.

CE QU'ON FAIT AVEC LES ONZE CLIPS DISPONIBLES

  J  combo_chain   chasse - fouette - retourne - descendant
                   ses quatre coups de pied, sa signature kunoichi
  L  power_combo   BOND - balayage - fouette - descendant
                   une autre FORME : elle entre en bondissant, rase le sol,
                   puis fend. C'est le nouveau clip felin qui ouvre.
  Y  fatal_combo   direct - crochet - balayage - uppercut
                   ses poings, deja distincts

HONNETE SUR LA LIMITE : neuf clips de combat pour douze creneaux, donc trois
gestes restent partages entre L et les autres chaines. La forme d'ensemble
differe, mais une differenciation complete demande quatre clips de plus,
ecrits pour la chaine chargee. Ce n'est pas fait.

Les degats et les cadences ne sont pas touches : ils sont regles et valides.
Sauvegarde de la fiche avant modification.
"""
import unreal, json, shutil, traceback
from pathlib import Path

P = Path(unreal.Paths.project_dir()).resolve()
out = P / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
CLIPS = '/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_'
FICHE = '/Game/Fighters/Defs/DA_Fighter_BurnPanthera'

# chaine chargee : une FORME differente, pas les memes gestes renommes
POWER = ['BondAvant', 'Balayage', 'FrappeMagma2', 'EruptionFinale']
r = {'avant': {}, 'apres': {}}

try:
    src = P / 'Content' / 'Fighters' / 'Defs' / 'DA_Fighter_BurnPanthera.uasset'
    dst = out / 'DA_Fighter_BurnPanthera.avant_chaines.uasset'
    if src.exists() and not dst.exists():
        shutil.copy2(src, dst)
        r['sauvegarde'] = str(dst)

    da = unreal.load_asset(FICHE)
    assert da, 'fiche introuvable'
    arr = list(da.get_editor_property('power_combo'))
    r['avant']['power_combo'] = [
        (str(a.get_editor_property('name')),
         a.get_editor_property('anim').get_name()
         if a.get_editor_property('anim') else None) for a in arr]

    for i, atk in enumerate(arr):
        if i >= len(POWER):
            break
        a = unreal.load_asset(CLIPS + POWER[i])
        assert a, 'clip absent : ' + POWER[i]
        atk.set_editor_property('anim', a)
    da.set_editor_property('power_combo', arr)
    assert unreal.EditorAssetLibrary.save_loaded_asset(da)

    for c in ('combo_chain', 'power_combo', 'fatal_combo'):
        r['apres'][c] = [
            (str(a.get_editor_property('name')),
             a.get_editor_property('anim').get_name()
             if a.get_editor_property('anim') else None)
            for a in da.get_editor_property(c)]

    # combien de gestes restent partages entre chaines ?
    usages = {}
    for c, lst in r['apres'].items():
        for _, anim in lst:
            if anim:
                usages.setdefault(anim, set()).add(c)
    r['gestes_partages'] = {a: sorted(cs) for a, cs in usages.items() if len(cs) > 1}
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

(out / 'chaines.json').write_text(json.dumps(r, indent=2, default=str),
                                 encoding='utf-8')
unreal.log_warning('AWG_CHAINES ' + str(r.get('saved', r.get('error'))))
