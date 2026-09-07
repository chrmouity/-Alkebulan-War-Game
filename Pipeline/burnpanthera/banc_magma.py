"""Banc d'essai du systeme magma, hors de tout contexte de combat.

Le systeme etait declare actif, visible ET rendu pendant les tests PIE, sans
que rien n'apparaisse a l'ecran. Attache a un os, trop de choses varient a la
fois : echelle heritee, fenetre de notify, cadence de lecture, occlusion par
le personnage.

Ce banc pose le systeme SEUL, a l'echelle 1, a quatre metres devant la
camera, et le photographie. Il repond a une seule question : ce systeme
dessine-t-il quelque chose ?
"""
import unreal, time, json, traceback
from pathlib import Path

unreal.EditorPythonScripting.set_keep_python_script_alive(True)
out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'BurnPantheraMagmaAudit'
SYS = '/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail'
r = {'etape': 'debut', 'systeme': SYS}
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
t0 = time.monotonic()
since = t0
comp = None
pris = False


def ecrire():
    (out / 'banc.json').write_text(json.dumps(r, indent=2), encoding='utf-8')


def fin(motif):
    global since
    r['motif'] = motif
    r['etape'] = 'fin'
    since = time.monotonic()
    ecrire()
    les.editor_request_end_play()


def tick(dt):
    global since, comp, pris
    try:
        now = time.monotonic()
        if r['etape'] == 'fin':
            if now - since > 2:
                unreal.unregister_slate_post_tick_callback(h)
                unreal.SystemLibrary.quit_editor()
            return
        if now - t0 > 120:
            fin('delai')
            return
        w = unreal.EditorLevelLibrary.get_game_world()
        if not w:
            return
        if comp is None:
            if now - t0 < 4:
                return
            pc = unreal.GameplayStatics.get_player_controller(w, 0)
            if not pc:
                return
            cam = pc.player_camera_manager
            loc = cam.get_camera_location() + cam.get_actor_forward_vector() * 400.0
            comp = unreal.NiagaraFunctionLibrary.spawn_system_at_location(
                w, unreal.load_asset(SYS), loc, unreal.Rotator(0, 0, 0),
                unreal.Vector(1, 1, 1), False, True)
            r['pose'] = str(loc)
            since = now
            return
        if not pris and now - since > 1.5:
            chemin = str(out / 'banc_magma.png').replace(chr(92), '/')
            unreal.SystemLibrary.execute_console_command(
                w, 'HighResShot 960x540 filename="%s"' % chemin)
            r['composant'] = {'actif': comp.is_active(),
                              'visible': comp.is_visible(),
                              'rendu': comp.was_recently_rendered(0.5),
                              'echelle': str(comp.get_world_scale())}
            pris = True
            since = now
            ecrire()
            return
        if pris and now - since > 2:
            fin('ok')
    except Exception:
        r['erreur'] = traceback.format_exc()
        fin('exception')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Arena_Beach')
h = unreal.register_slate_post_tick_callback(tick)
les.editor_request_begin_play()
ecrire()
