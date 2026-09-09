# -*- coding: utf-8 -*-
"""Pourquoi BurnPanthera n'attaque jamais : on mesure au lieu de deviner.

La trace `PORTEE`, posee dans UpdateAttack a l'endroit exact du test de
contact, donne 37 passages sur une partie complete : 37 pour Meyo, ZERO
pour BurnPanthera. Elle n'echoue donc pas a toucher — le code du contact
n'est jamais atteint pour elle.

Trois portes peuvent l'arreter avant, toutes SILENCIEUSES dans le journal :

  1. StartChain sort si `ComboChain` (ou `PowerCombo`) est vide.
  2. StartAttack sort si `Attack.Anim` est nul — aucun etat ne change,
     aucun message.
  3. la fenetre de contact est ignoree si `ProjectileSpawnTime >= 0` :
     l'attaque est alors un projectile, jamais un coup au corps a corps.

Ce script ouvre les deux fiches et les compare poste par poste. Meyo
fonctionne : elle sert de temoin. Ce qui differe entre les deux colonnes
est la cause.
"""
import unreal, json, traceback
from pathlib import Path

FICHES = {
    'BurnPanthera': '/Game/Fighters/Defs/DA_Fighter_BurnPanthera',
    'Meyo': '/Game/Fighters/Defs/DA_Fighter_Meyo',
}
# Les proprietes s'interrogent en minuscules soulignees cote Python
# (`combo_chain`), pas en casse Unreal (`ComboChain`).
CHAINES = ['combo_chain', 'power_combo', 'fatal_combo']
# RowNameFor retire le prefixe "DA_Fighter_" : la ligne attendue pour le
# premier coup du combo de base est donc "BurnPanthera_G1".
LETTRE = {'combo_chain': 'G', 'power_combo': 'L', 'fatal_combo': 'Y'}

r = {'fiches': {}, 'table': {}, 'erreurs': [], 'verdict': []}
EAL = unreal.EditorAssetLibrary
try:
    table = EAL.load_asset('/Game/Data/DT_Attacks')
    lignes = set()
    if table:
        lignes = {str(n) for n in
                  unreal.DataTableFunctionLibrary.get_data_table_row_names(table)}
    r['table']['total_lignes'] = len(lignes)

    for perso, chemin in FICHES.items():
        fiche = EAL.load_asset(chemin)
        if not fiche:
            r['erreurs'].append('fiche introuvable : ' + chemin)
            continue
        bloc = {'element': None, 'chaines': {}}
        try:
            fx = fiche.get_editor_property('fx')
            bloc['element'] = str(fx.get_editor_property('element'))
        except Exception as ex:
            bloc['element'] = 'illisible : ' + str(ex)[:80]

        for nom_chaine in CHAINES:
            try:
                coups = fiche.get_editor_property(nom_chaine)
            except Exception as ex:
                r['erreurs'].append('%s.%s : %s' % (perso, nom_chaine, str(ex)[:100]))
                continue
            liste = []
            for i, coup in enumerate(coups or []):
                anim = coup.get_editor_property('anim')
                ligne = '%s_%s%d' % (perso, LETTRE[nom_chaine], i + 1)
                liste.append({
                    'index': i,
                    'nom': str(coup.get_editor_property('name')),
                    # LA PORTE 2 : une attaque sans clip ne demarre pas.
                    'anim': anim.get_name() if anim else None,
                    'portee': round(float(coup.get_editor_property('range')), 1),
                    'degats': round(float(coup.get_editor_property('damage')), 1),
                    # LA PORTE 3 : >= 0 signifie projectile, donc pas de melee.
                    'projectile_t': round(
                        float(coup.get_editor_property('projectile_spawn_time')), 3),
                    'fenetre': [
                        round(float(coup.get_editor_property('hit_window_start')), 3),
                        round(float(coup.get_editor_property('hit_window_end')), 3)],
                    # La ligne de table qui reecrirait ces valeurs — si elle existe.
                    'ligne_table': ligne,
                    'ligne_presente': ligne in lignes,
                })
            bloc['chaines'][nom_chaine] = liste
        r['fiches'][perso] = bloc

    # --- verdict : on nomme la porte qui ferme, pour chaque chaine ---
    for perso, bloc in r['fiches'].items():
        for nom_chaine, coups in bloc['chaines'].items():
            if not coups:
                r['verdict'].append(
                    '%s / %s : VIDE -> StartChain sort immediatement, '
                    'aucune attaque ne part.' % (perso, nom_chaine))
                continue
            sans_anim = [c['index'] for c in coups if not c['anim']]
            if sans_anim:
                r['verdict'].append(
                    '%s / %s : coups sans clip %s -> StartAttack sort en '
                    'silence.' % (perso, nom_chaine, sans_anim))
            melee = [c for c in coups if c['projectile_t'] < 0]
            if not melee:
                r['verdict'].append(
                    '%s / %s : %d coups, TOUS projectiles -> la fenetre de '
                    'contact au corps a corps n\'est jamais evaluee.'
                    % (perso, nom_chaine, len(coups)))
            manquantes = [c['ligne_table'] for c in coups if not c['ligne_presente']]
            if manquantes:
                r['verdict'].append(
                    '%s / %s : lignes absentes de DT_Attacks %s -> valeurs '
                    'de la fiche conservees (pas bloquant en soi).'
                    % (perso, nom_chaine, manquantes))

    for v in r['verdict']:
        unreal.log_warning('AWG_ATK ' + v)
    if not r['verdict']:
        unreal.log_warning('AWG_ATK aucune des trois portes ne ferme : '
                           'la cause est ailleurs (etat, chakra, minuterie).')
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'attaques_burnpanthera.json').write_text(json.dumps(r, indent=1),
                                                encoding='utf-8')
unreal.log_warning('AWG_ATK ecrit -> Saved/Audit/attaques_burnpanthera.json')
