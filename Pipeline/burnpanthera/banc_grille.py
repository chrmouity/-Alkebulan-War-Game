"""Voir enfin les systemes EN FACE, cote a cote, dans l'arene.

Etat de la traque au 07/09 : la trainee crache bien (18 a 36 particules
mesurees pendant le coup), le composant est actif, visible et rendu, ses
materiaux sont additifs avec un emissif constant tres lumineux, et pourtant
rien n'apparait a l'ecran — meme a l'echelle 9.

Il ne reste qu'une explication : les particules ne sont pas la ou on croit.
Une trainee d'epee emet LE LONG D'UNE LAME, donc a distance de son origine.
Multipliee par l'echelle, cette distance envoie les particules hors cadre.

Ce banc pose plusieurs systemes candidats en ligne devant les combattants,
a echelle 1, et les photographie. Une image repond a la fois a « quelle
forme » et « ou par rapport a l'origine ».

Aucune modification d'asset.
"""
import unreal, time, json, traceback
from pathlib import Path

unreal.EditorPythonScripting.set_keep_python_script_alive(True)
out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'BurnPantheraMagmaAudit'
CANDIDATS = [
    '/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail',
    '/Game/AWG/VFX/NS_AWG_FL_Buff',
    '/Game/AWG/VFX/NS_AWG_FL_Tornado_Lava',
    '/Game/AWG/VFX/NS_AWG_FL_Slash_Impact',
    '/Game/AWG/VFX/NS_AWG_FL_Fire_SkeletalMesh',
]
ECART = 160.0
r = {'etape': 'debut', 'poses': {}}
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
t0 = time.monotonic()
since = t0
comps = []
pris = False


def ecrire():
    (out / 'grille.json').write_text(json.dumps(r, indent=2), encoding='utf-8')


def fin(motif):
    global since
    r['motif'] = motif
    r['etape'] = 'fin'
    since = time.monotonic()
    ecrire()
    les.editor_request_end_play()


def tick(dt):
    global since, comps, pris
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

        if r['etape'] == 'debut':
            if now - t0 < 6:
                return
            gm.confirm_selection()
            r['etape'] = 'attente'
            since = now
            return

        if r['etape'] == 'attente':
            if now - since < 8:
                return
            cls = unreal.load_class(
                None, '/Script/Alkebulan_War_Game.AWGFighterCharacter')
            acteurs = unreal.GameplayStatics.get_all_actors_of_class(w, cls)
            if not acteurs:
                return
            base = acteurs[0].get_actor_location()
            droite = acteurs[0].get_actor_right_vector()
            for k, chemin in enumerate(CANDIDATS):
                sys_ = unreal.load_asset(chemin)
                if not sys_:
                    r['poses'][chemin] = 'absent'
                    continue
                pos = base + droite * ((k - 2) * ECART) + unreal.Vector(0, 0, 110)
                c = unreal.NiagaraFunctionLibrary.spawn_system_at_location(
                    w, sys_, pos, unreal.Rotator(0, 0, 0),
                    unreal.Vector(1, 1, 1), False, True)
                comps.append(c)
                r['poses'][chemin.split('/')[-1]] = str(pos)
            r['etape'] = 'photo'
            since = now
            return

        if r['etape'] == 'photo':
            if not pris and now - since > 1.2:
                chemin = str(out / 'grille_magma.png').replace(chr(92), '/')
                unreal.SystemLibrary.execute_console_command(
                    w, 'HighResShot 1280x720 filename="%s"' % chemin)
                unreal.SystemLibrary.execute_console_command(
                    w, 'fx.Niagara.DumpComponents')
                pris = True
                ecrire()
                return
            if pris and now - since > 4:
                fin('ok')
            return
    except Exception:
        r['erreur'] = traceback.format_exc()
        fin('exception')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Arena_Beach')
h = unreal.register_slate_post_tick_callback(tick)
les.editor_request_begin_play()
ecrire()
