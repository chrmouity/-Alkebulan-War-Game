"""Banc de performance repetable — la meme scene, les memes conditions.

Chris demande 50 FPS stables, soit 20 ms par image. Avant d'optimiser quoi
que ce soit il faut savoir OU passe le temps : fil de jeu, fil de rendu, ou
GPU. Le retrait du stack SM6 n'avait quasiment rien rendu (29,1 -> 29,7),
preuve qu'on tirait au jugé.

Ce banc :
  - rejoue toujours la meme sequence (chaine fatale de BurnPanthera contre
    Meyo dans l'arene), duree fixe, adversaire fige pour la reproductibilite ;
  - enregistre le profil CSV image par image (fil de jeu, fil de rendu, GPU) ;
  - declenche un ProfileGPU au milieu pour la ventilation par passe ;
  - ecrit une ligne dans un tableau cumulatif, etiquetee par AWG_BENCH_NOM.

Rien n'est modifie : ce script mesure.
"""
import unreal, time, json, os, traceback
from pathlib import Path

unreal.EditorPythonScripting.set_keep_python_script_alive(True)
RACINE = Path(unreal.Paths.project_dir()).resolve()
out = RACINE / 'Saved' / 'Perf'
out.mkdir(parents=True, exist_ok=True)

NOM = os.environ.get('AWG_BENCH_NOM', 'sans_nom')
CHAUFFE = 4.0        # on ignore le debut : shaders et streaming se calent
MESURE = 12.0        # fenetre de mesure

r = {'nom': NOM, 'etape': 'debut', 'dt': []}
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
t0 = time.monotonic()
since = t0
combattant = None
adversaire = None
profil_lance = False
gpu_demande = False


def ecrire():
    (out / ('bench_%s.json' % NOM)).write_text(
        json.dumps(r, indent=2), encoding='utf-8')


def fin(motif):
    global since
    r['motif'] = motif
    r['etape'] = 'fin'
    since = time.monotonic()
    ecrire()
    les.editor_request_end_play()


def tick(dt):
    global since, combattant, adversaire, profil_lance, gpu_demande
    try:
        now = time.monotonic()
        if r['etape'] == 'fin':
            if now - since > 3:
                unreal.unregister_slate_post_tick_callback(h)
                unreal.SystemLibrary.quit_editor()
            return
        if now - t0 > 240:
            fin('delai')
            return
        w = unreal.EditorLevelLibrary.get_game_world()
        if not w:
            return
        gm = unreal.GameplayStatics.get_game_mode(w)
        if not gm:
            return

        if r['etape'] == 'debut':
            # Selectionner et valider dans la MEME image ne prend pas : le
            # menu doit voir passer le deplacement avant la validation.
            if not r.get('selection'):
                roster = [str(x) for x in gm.get_editor_property('roster_names')]
                k = next(j for j, n in enumerate(roster) if 'burn' in n.lower())
                gm.move_selection(k - gm.get_editor_property('select_index'))
                r['selection'] = True
                since = now
                ecrire()
                return
            if now - since < 3:
                return
            gm.confirm_selection()
            r['etape'] = 'apparition'
            since = now
            ecrire()
            return

        if r['etape'] == 'apparition':
            cls = unreal.load_class(
                None, '/Script/Alkebulan_War_Game.AWGFighterCharacter')
            for a in unreal.GameplayStatics.get_all_actors_of_class(w, cls):
                d = a.get_editor_property('def')
                if d and d.get_name() == 'DA_Fighter_BurnPanthera':
                    combattant = a
                else:
                    adversaire = a
            if not combattant or not adversaire:
                return
            if now - since < 6:
                return
            # adversaire fige : sans cela la scene differe a chaque passe
            c = adversaire.get_controller()
            if c:
                c.set_actor_tick_enabled(False)
            adversaire.set_actor_location(
                combattant.get_actor_location()
                + combattant.get_actor_forward_vector() * 120.0, False, False)
            r['etape'] = 'chauffe'
            since = now
            ecrire()
            return

        if r['etape'] == 'chauffe':
            combattant.do_fatal_combo()
            if now - since < CHAUFFE:
                return
            unreal.SystemLibrary.execute_console_command(w, 'CsvProfile start')
            profil_lance = True
            r['etape'] = 'mesure'
            since = now
            r['dt'] = []
            ecrire()
            return

        if r['etape'] == 'mesure':
            combattant.do_fatal_combo()
            if dt > 0:
                r['dt'].append(dt)
            if not gpu_demande and now - since > MESURE * 0.5:
                # ventilation GPU par passe, une seule image
                unreal.SystemLibrary.execute_console_command(w, 'ProfileGPU')
                # une image par passe : une optimisation qui degrade le rendu
                # doit se voir, pas seulement se mesurer
                chemin = str(out / ('vue_%s.png' % NOM)).replace(chr(92), '/')
                unreal.SystemLibrary.execute_console_command(
                    w, 'HighResShot 960x540 filename="%s"' % chemin)
                gpu_demande = True
            if now - since < MESURE:
                return
            unreal.SystemLibrary.execute_console_command(w, 'CsvProfile stop')
            d = sorted(r['dt'])
            if d:
                r['images'] = len(d)
                r['fps_moyen'] = round(len(d) / sum(d), 1)
                r['fps_median'] = round(1.0 / d[len(d) // 2], 1)
                r['fps_bas_5pc'] = round(1.0 / d[int(len(d) * 0.95)], 1)
                r['ms_moyen'] = round(sum(d) / len(d) * 1000.0, 2)
                r['ms_median'] = round(d[len(d) // 2] * 1000.0, 2)
                r['ms_pire_5pc'] = round(d[int(len(d) * 0.95)] * 1000.0, 2)
            r['dt'] = []
            fin('ok')
            return
    except Exception:
        r['erreur'] = traceback.format_exc()
        fin('exception')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Arena_Beach')
h = unreal.register_slate_post_tick_callback(tick)
les.editor_request_begin_play()
ecrire()
