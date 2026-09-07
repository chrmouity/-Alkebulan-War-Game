"""La trainee crache-t-elle a la DISTANCE PARCOURUE ?

Constat du banc precedent : attachee au socket du pied, la trainee du pack
ne garde qu'UNE particule, meme a cadence de lecture normale. Hypothese : ces
emetteurs de lame sont autores en "spawn per unit", c'est-a-dire qu'ils
crachent proportionnellement au CHEMIN PARCOURU. Attachee a un os, la trainee
ne bouge pas dans son propre repere : le chemin parcouru vaut zero, donc
presque aucune particule.

Ce banc tranche : le systeme est pose SANS attache, et sa position monde est
deplacee a la main sur un arc rapide, comme le ferait un pied. Si le nombre
de particules grimpe, l'hypothese est confirmee et la correction est connue —
piloter la position monde au lieu d'attacher.

Aucune modification d'asset : ce script observe.
"""
import unreal, time, math, json, traceback
from pathlib import Path

unreal.EditorPythonScripting.set_keep_python_script_alive(True)
out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'BurnPantheraMagmaAudit'
SYSTEMES = ['/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail',
            '/Game/AWG/VFX/NS_AWG_FL_Fire_SwordTrail']
RAYON = 90.0          # un pied decrit un arc d'environ 90 cm
TOURS_PAR_S = 1.4     # vitesse d'un coup de pied
DUREE = 2.2

r = {'etape': 'debut', 'essais': {}}
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
t0 = time.monotonic()
since = t0
i = 0
comp = None
centre = None
pris = False


def ecrire():
    (out / 'mouvement.json').write_text(json.dumps(r, indent=2), encoding='utf-8')


def fin(motif):
    global since
    r['motif'] = motif
    r['etape'] = 'fin'
    since = time.monotonic()
    ecrire()
    les.editor_request_end_play()


def tick(dt):
    global since, i, comp, centre, pris
    try:
        now = time.monotonic()
        if r['etape'] == 'fin':
            if now - since > 2:
                unreal.unregister_slate_post_tick_callback(h)
                unreal.SystemLibrary.quit_editor()
            return
        if now - t0 > 180:
            fin('delai')
            return
        w = unreal.EditorLevelLibrary.get_game_world()
        if not w:
            return
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        if not pc or not pc.player_camera_manager:
            return
        if now - t0 < 5:
            return

        if r['etape'] == 'debut':
            if i >= len(SYSTEMES):
                fin('ok')
                return
            cam = pc.player_camera_manager
            centre = (cam.get_camera_location()
                      + cam.get_actor_forward_vector() * 450.0)
            comp = unreal.NiagaraFunctionLibrary.spawn_system_at_location(
                w, unreal.load_asset(SYSTEMES[i]), centre,
                unreal.Rotator(0, 0, 0), unreal.Vector(2, 2, 2), False, True)
            r['etape'] = 'arc'
            r['courant'] = SYSTEMES[i].split('/')[-1]
            since = now
            pris = False
            return

        if r['etape'] == 'arc':
            u = now - since
            if comp:
                # l'effet VOYAGE : c'est tout l'objet de l'essai
                a = u * TOURS_PAR_S * 2.0 * math.pi
                comp.set_world_location(
                    unreal.Vector(centre.x + math.cos(a) * RAYON,
                                  centre.y + math.sin(a) * RAYON,
                                  centre.z + math.sin(a * 0.5) * 30.0),
                    False, False)
            if not pris and u > 1.0:
                chemin = str(out / ('mvt_%s.png' % r['courant'])).replace(chr(92), '/')
                unreal.SystemLibrary.execute_console_command(
                    w, 'HighResShot 960x540 filename="%s"' % chemin)
                unreal.SystemLibrary.execute_console_command(
                    w, 'fx.Niagara.DumpComponents')
                pris = True
                return
            if u > DUREE:
                if comp:
                    comp.deactivate()
                    comp.destroy_component(comp)
                    comp = None
                i += 1
                r['etape'] = 'debut'
            return
    except Exception:
        r['erreur'] = traceback.format_exc()
        fin('exception')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Arena_Beach')
h = unreal.register_slate_post_tick_callback(tick)
les.editor_request_begin_play()
ecrire()
