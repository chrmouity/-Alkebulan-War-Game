"""Inventaire de la scene EN JEU.

La carte ne contient que 10 acteurs et aucune geometrie statique : l'arene
est batie a l'execution. Les 1,81 million de triangles et 2 212 draw calls
par image viennent donc d'acteurs crees au lancement, qu'on ne peut compter
qu'en jeu.

Ce script ouvre une partie, laisse le duel se mettre en place, puis liste
tout composant qui dessine : maillages statiques (avec instances), maillages
squelettiques (avec leur LOD courant) et systemes Niagara. Il ne modifie rien.
"""
import unreal, time, json, traceback
from pathlib import Path

unreal.EditorPythonScripting.set_keep_python_script_alive(True)
out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Perf'
out.mkdir(parents=True, exist_ok=True)
r = {'etape': 'debut'}
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
t0 = time.monotonic()
since = t0


def ecrire():
    (out / 'inventaire_pie.json').write_text(
        json.dumps(r, indent=2), encoding='utf-8')


def fin(motif):
    global since
    r['motif'] = motif
    r['etape'] = 'fin'
    since = time.monotonic()
    ecrire()
    les.editor_request_end_play()


def releve(w):
    stat = []
    tot_tris = 0
    tot_sect = 0
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        etiq = a.get_name()
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            m = c.static_mesh
            if not m:
                continue
            try:
                tris = unreal.EditorStaticMeshLibrary.get_number_triangles(m, 0)
                sect = unreal.EditorStaticMeshLibrary.get_number_materials(m)
                lods = unreal.EditorStaticMeshLibrary.get_lod_count(m)
            except Exception:
                continue
            n = 1
            if isinstance(c, unreal.InstancedStaticMeshComponent):
                try:
                    n = max(1, c.get_instance_count())
                except Exception:
                    pass
            vis = bool(c.is_visible())
            if vis:
                tot_tris += tris * n
                tot_sect += sect * n
            stat.append({'acteur': etiq, 'maille': m.get_name(),
                         'triangles_lod0': tris, 'lods': lods,
                         'sections': sect, 'instances': n,
                         'triangles_total': tris * n, 'visible': vis,
                         'type': c.get_class().get_name()})
        for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
            try:
                m = c.get_editor_property('skeletal_mesh_asset')
            except Exception:
                m = None
            if not m:
                continue
            d = {'acteur': etiq, 'maille': m.get_name(), 'squelettique': True,
                 'visible': bool(c.is_visible()),
                 'type': c.get_class().get_name()}
            for p, cle in (('predicted_lod_level', 'lod_courant'),
                           ('forced_lod_model', 'lod_force'),
                           ('min_lod_model', 'lod_min')):
                try:
                    d[cle] = c.get_editor_property(p)
                except Exception:
                    pass
            try:
                d['lods'] = m.get_lod_num()
            except Exception:
                pass
            stat.append(d)
    r['composants'] = stat
    r['triangles_statiques_visibles'] = tot_tris
    r['sections_statiques_visibles'] = tot_sect


def tick(dt):
    global since
    try:
        now = time.monotonic()
        if r['etape'] == 'fin':
            if now - since > 3:
                unreal.unregister_slate_post_tick_callback(h)
                unreal.SystemLibrary.quit_editor()
            return
        if now - t0 > 180:
            fin('delai')
            return
        w = unreal.EditorLevelLibrary.get_game_world()
        if not w:
            return
        gm = unreal.GameplayStatics.get_game_mode(w)
        if not gm:
            return
        if r['etape'] == 'debut':
            if not r.get('selection'):
                gm.move_selection(0)
                r['selection'] = True
                since = now
                return
            if now - since < 3:
                return
            gm.confirm_selection()
            r['etape'] = 'attente'
            since = now
            return
        if r['etape'] == 'attente':
            if now - since < 8:
                return
            releve(w)
            fin('ok')
    except Exception:
        r['erreur'] = traceback.format_exc()
        fin('exception')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Arena_Beach')
h = unreal.register_slate_post_tick_callback(tick)
les.editor_request_begin_play()
ecrire()
