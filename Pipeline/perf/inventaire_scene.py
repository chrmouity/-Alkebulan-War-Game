"""De quoi l'arene est-elle faite ?

Le profil dit 1,81 million de triangles et 2 212 draw calls par image, pour
seulement 22 instances de GPUScene. Ces chiffres ne peuvent pas venir de deux
combattants : il faut savoir quels maillages les portent avant de toucher
quoi que ce soit.

Ce script ouvre la carte et liste, par acteur, le nombre de triangles du LOD 0,
le nombre de sections (une section = au moins un draw call) et les LOD
disponibles. Il ne modifie rien.
"""
import unreal, json, traceback
from pathlib import Path

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Perf'
out.mkdir(parents=True, exist_ok=True)
r = {'acteurs': [], 'totaux': {}}

try:
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Arena_Beach')
    acteurs = unreal.EditorLevelLibrary.get_all_level_actors()
    r['nb_acteurs'] = len(acteurs)
    total_tris = 0
    total_sections = 0
    for a in acteurs:
        for comp in a.get_components_by_class(unreal.StaticMeshComponent):
            m = comp.static_mesh
            if not m:
                continue
            try:
                tris = unreal.EditorStaticMeshLibrary.get_number_triangles(m, 0)
                lods = unreal.EditorStaticMeshLibrary.get_lod_count(m)
                sections = unreal.EditorStaticMeshLibrary.get_number_materials(m)
            except Exception:
                continue
            n = 1
            if isinstance(comp, unreal.InstancedStaticMeshComponent):
                try:
                    n = max(1, comp.get_instance_count())
                except Exception:
                    n = 1
            total_tris += tris * n
            total_sections += sections * n
            r['acteurs'].append({
                'acteur': a.get_actor_label(), 'maille': m.get_name(),
                'triangles_lod0': tris, 'lods': lods, 'sections': sections,
                'instances': n, 'triangles_total': tris * n,
                'visible': bool(comp.is_visible()),
                'type': comp.get_class().get_name()})
    for a in acteurs:
        for comp in a.get_components_by_class(unreal.SkeletalMeshComponent):
            m = comp.skeletal_mesh_asset if hasattr(comp, 'skeletal_mesh_asset') \
                else comp.get_editor_property('skeletal_mesh_asset')
            if not m:
                continue
            try:
                lods = m.get_lod_num()
            except Exception:
                lods = None
            r['acteurs'].append({
                'acteur': a.get_actor_label(), 'maille': m.get_name(),
                'squelettique': True, 'lods': lods,
                'visible': bool(comp.is_visible()),
                'type': comp.get_class().get_name()})
    r['totaux'] = {'triangles_statiques': total_tris,
                   'sections_statiques': total_sections}
except Exception:
    r['erreur'] = traceback.format_exc()
    unreal.log_error(r['erreur'])

(out / 'inventaire.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_INVENTAIRE %s acteurs, %s triangles statiques'
                   % (r.get('nb_acteurs'), r['totaux'].get('triangles_statiques')))
