"""Choisir sa trainee de membre par la MESURE, pas au jugé.

L'API Python de Niagara ne permet pas d'ecrire un emetteur (NiagaraSystem
n'expose que acquire_editor_element_handle). Sa trainee ne peut donc pas
etre "ecrite" ligne a ligne : elle se construit en choisissant le bon
emetteur SOURCE dans le pack autorise, puis en le dupliquant sous son
dossier avec ses propres materiaux additifs.

Ce banc essaie chaque candidat dans les conditions reelles : attache a son
pied pendant sa chasse frontale, a cadence de lecture NORMALE — le ralenti
fausse tout, car un emetteur de trainee crache a la distance parcourue et
non au temps. Pour chacun : nombre de particules par emetteur (la mesure de
verite) et une capture a l'image d'impact.

Aucune modification d'asset : ce script ne fait qu'observer.
"""
import unreal, time, json, traceback
from pathlib import Path

unreal.EditorPythonScripting.set_keep_python_script_alive(True)
out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'BurnPantheraMagmaAudit'
out.mkdir(exist_ok=True)

CLIP = '/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_FrappeMagma1'
SOCKET = 'RightFoot'
IMPACT = 6.0 / 30.0
ECHELLE_MONDE = 2.0
FACTEUR_OS = 104.69          # mesure du 07/09 : l'effet herite de l'os
CANDIDATS = [
    'NS_AWG_FL_Fire_SwordTrail',      # l'actuel, pour reference
    'NS_AWG_FL_Fire_SkeletalMesh',    # concu pour emettre DEPUIS un corps
    'NS_AWG_FL_Fire_Slash_Large',
    'NS_AWG_FL_Slash_Impact',
    'NS_AWG_FL_Tornado_Lava',
    'NS_AWG_FL_Buff',
    'NS_AWG_FL_Projectile_Sharp',
]

r = {'etape': 'debut', 'candidats': {}}
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
t0 = time.monotonic()
since = t0
selection = False
combattant = None
adversaire = None
maille = None
i = 0
comp = None
pris = False


def ecrire():
    (out / 'candidats.json').write_text(json.dumps(r, indent=2), encoding='utf-8')


def fin(motif):
    global since
    r['motif'] = motif
    r['etape'] = 'fin'
    since = time.monotonic()
    ecrire()
    les.editor_request_end_play()


def tick(dt):
    global since, selection, combattant, adversaire, maille, i, comp, pris
    try:
        now = time.monotonic()
        if r['etape'] == 'fin':
            if now - since > 2:
                unreal.unregister_slate_post_tick_callback(h)
                unreal.SystemLibrary.quit_editor()
            return
        if now - t0 > 300:
            fin('delai')
            return
        w = unreal.EditorLevelLibrary.get_game_world()
        if not w:
            return

        if r['etape'] == 'debut':
            gm = unreal.GameplayStatics.get_game_mode(w)
            if not gm:
                return
            if not selection:
                roster = [str(x) for x in gm.get_editor_property('roster_names')]
                k = next(j for j, n in enumerate(roster) if 'burn' in n.lower())
                gm.move_selection(k - gm.get_editor_property('select_index'))
                selection = True
                since = now
                return
            if now - since > 3:
                gm.confirm_selection()
                r['etape'] = 'apparition'
                since = now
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
            if now - since < 5:
                return
            for a in (combattant, adversaire):
                c = a.get_controller()
                if c and not isinstance(c, unreal.PlayerController):
                    c.set_actor_tick_enabled(False)
                a.set_actor_tick_enabled(False)
            maille = combattant.get_component_by_class(unreal.SkeletalMeshComponent)
            maille.set_editor_property(
                'visibility_based_anim_tick_option',
                unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
            r['etape'] = 'depart'
            return

        if r['etape'] == 'depart':
            if i >= len(CANDIDATS):
                fin('ok')
                return
            nom = CANDIDATS[i]
            sys_ = unreal.load_asset('/Game/AWG/VFX/' + nom)
            if not sys_:
                r['candidats'][nom] = {'erreur': 'systeme absent'}
                i += 1
                return
            comp = unreal.NiagaraFunctionLibrary.spawn_system_attached(
                sys_, maille, SOCKET, unreal.Vector(0, 0, 0),
                unreal.Rotator(0, 0, 0),
                unreal.AttachLocation.SNAP_TO_TARGET, False, True)
            if comp:
                e = ECHELLE_MONDE / FACTEUR_OS
                comp.set_relative_scale3d(unreal.Vector(e, e, e))
            maille.play_animation(unreal.load_asset(CLIP), False)
            maille.set_play_rate(1.0)      # cadence reelle : le membre bouge
            r['etape'] = 'geste'
            r['courant'] = nom
            since = now
            pris = False
            return

        if r['etape'] == 'geste':
            nom = r['courant']
            if not pris and maille.get_position() > IMPACT:
                chemin = str(out / ('cand_%s.png' % nom)).replace(chr(92), '/')
                unreal.SystemLibrary.execute_console_command(
                    w, 'HighResShot 960x540 filename="%s"' % chemin)
                unreal.SystemLibrary.execute_console_command(
                    w, 'fx.Niagara.DumpComponents')
                d = {'echelle': str(comp.get_world_scale()) if comp else None}
                if comp:
                    try:
                        d['rendu'] = bool(comp.was_recently_rendered(0.3))
                    except Exception:
                        pass
                r['candidats'][nom] = d
                pris = True
                ecrire()
                return
            if now - since > 3.5:
                if comp:
                    comp.deactivate()
                    comp.destroy_component(comp)   # l'API veut son propre objet
                    comp = None
                i += 1
                r['etape'] = 'depart'
            return
    except Exception:
        r['erreur'] = traceback.format_exc()
        fin('exception')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Arena_Beach')
h = unreal.register_slate_post_tick_callback(tick)
les.editor_request_begin_play()
ecrire()
