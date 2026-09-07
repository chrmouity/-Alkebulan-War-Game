"""Non-regression de la touche C apres modification de StartAttack.

Regle verrouillee du projet : l'esquive arme des i-frames qui DOIVENT
s'eteindre toutes seules. Le bug historique rendait le combattant
definitivement intouchable. Verdict attendu dans le journal : TESTC 4/4.
"""
import unreal, time, json, traceback
from pathlib import Path

unreal.EditorPythonScripting.set_keep_python_script_alive(True)
out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'BurnPantheraMagmaAudit'
r = {'etape': 'debut'}
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
t0 = time.monotonic()
since = t0
lance = False


def fin(motif):
    global since
    r['motif'] = motif
    r['etape'] = 'fin'
    since = time.monotonic()
    (out / 'testc.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
    les.editor_request_end_play()


def tick(dt):
    global since, lance
    try:
        now = time.monotonic()
        if r['etape'] == 'fin':
            if now - since > 2:
                unreal.unregister_slate_post_tick_callback(h)
                unreal.SystemLibrary.quit_editor()
            return
        if now - t0 > 150:
            fin('delai')
            return
        w = unreal.EditorLevelLibrary.get_game_world()
        if not w:
            return
        gm = unreal.GameplayStatics.get_game_mode(w)
        if not gm:
            return
        if not r.get('valide'):
            if now - t0 < 6:
                return
            gm.confirm_selection()
            r['valide'] = True
            since = now
            return
        if not lance:
            # L'intro de round desactive les actions. Envoyer awg.TestC juste
            # apres la validation faisait refuser l'esquive : l'etat etait
            # bien Neutral, mais bActionsEnabled encore faux (mesure du 07/09,
            # d'ou le "etat avant l'esquive = 0" du journal). On laisse le
            # round demarrer pour de bon.
            if now - since < 10:
                return
            # L'IA adverse frappait PENDANT le scenario : sa vie etait deja
            # tombee a 23,5 et un coup non prevu tombait dans la fenetre
            # d'i-frames, faisant echouer l'etape 3 pour une mauvaise raison.
            # Le test s'inflige lui-meme ses coups, l'adversaire doit se taire.
            for a in unreal.GameplayStatics.get_all_actors_of_class(
                    w, unreal.load_class(
                        None, '/Script/Alkebulan_War_Game.AWGFighterCharacter')):
                c = a.get_controller()
                if c and not isinstance(c, unreal.PlayerController):
                    c.set_actor_tick_enabled(False)
                    a.set_actor_tick_enabled(False)
                    r.setdefault('ia_neutralisee', []).append(a.get_name())
            unreal.SystemLibrary.execute_console_command(w, 'awg.TestC')
            r['commande'] = 'awg.TestC envoyee'
            lance = True
            since = now
            return
        if now - since > 12:
            fin('ok')
    except Exception:
        r['erreur'] = traceback.format_exc()
        fin('exception')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Arena_Beach')
h = unreal.register_slate_post_tick_callback(tick)
les.editor_request_begin_play()
