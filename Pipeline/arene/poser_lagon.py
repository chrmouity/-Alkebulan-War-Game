# -*- coding: utf-8 -*-
"""Importe l'arene-lagon et la substitue a la plage, sans rien casser d'autre.

CE QUE CE SCRIPT REMPLACE
  Plage_Sable / Plage_Mer / Plage_Bordure  ->  Lagon_Sol / Lagon_Eau / Lagon_Bordure

CE QU'IL NE TOUCHE PAS
  Les lumieres, la brume, le volume d'exposition (EV 12 verrouille), les
  points de depart. Une arene se change ; l'eclairage reste.

LA COLLISION EST LE POINT CRITIQUE
  Le sol et L'EAU sont tous deux des surfaces sur lesquelles on marche. La
  regle qui interdit le lagon a BurnPanthera n'est PAS une collision : c'est
  AWGTerrain, cote code, qui l'empeche d'y entrer. La surface d'eau, elle,
  doit bel et bien porter Meyo — donc collision active, en complexe-comme-
  simple puisque ce sont des dalles ouvertes sans volume.
"""
import unreal, json, traceback
from pathlib import Path

SRC = r'C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\arene\out'
DEST = '/Game/AWG/Arene'
CARTE = '/Game/Maps/Arena_Beach'

# nouvel acteur : (fbx, label, acteurs dont on herite le materiau — la piece
# de plage d'origine, ou la piece de lagon si le script a deja tourne, pour
# qu'un second passage ne perde pas le sable et l'ocean deja en place)
PLAN = [
    ('SM_Lagon_Sol', 'Lagon_Sol', ('Plage_Sable', 'Lagon_Sol')),
    ('SM_Lagon_Eau', 'Lagon_Eau', ('Plage_Mer', 'Lagon_Eau')),
    ('SM_Lagon_Bordure', 'Lagon_Bordure', ('Plage_Bordure', 'Lagon_Bordure')),
]

r = {'importes': {}, 'acteurs': {}, 'erreurs': []}
EAL = unreal.EditorAssetLibrary

# INTERCHANGE NE SURVIT PAS AU MODE HEADLESS. Il importe correctement puis
# poste une notification d'interface, ce qui reveille Slate — absent avec
# -nullrhi. Le plantage tombe APRES l'import, donc silencieux sur le fond et
# fatal sur la forme : « Assertion failed: CurrentApplication.IsValid() ».
# L'importeur FBX historique fait le meme travail sans toucher a l'interface.
unreal.SystemLibrary.execute_console_command(
    None, 'Interchange.FeatureFlags.Import.FBX 0')


def importer(nom):
    chemin = '%s/%s.fbx' % (SRC, nom)
    tache = unreal.AssetImportTask()
    tache.filename = chemin
    tache.destination_path = DEST
    tache.destination_name = nom
    tache.automated = True
    tache.replace_existing = True
    tache.save = False

    ui = unreal.FbxImportUI()
    ui.set_editor_property('import_mesh', True)
    ui.set_editor_property('import_textures', False)
    ui.set_editor_property('import_materials', False)
    ui.set_editor_property('import_as_skeletal', False)
    ui.set_editor_property('mesh_type_to_import',
                           unreal.FBXImportType.FBXIT_STATIC_MESH)
    smd = ui.static_mesh_import_data
    smd.set_editor_property('combine_meshes', True)
    smd.set_editor_property('generate_lightmap_u_vs', True)
    smd.set_editor_property('auto_generate_collision', False)
    # Nanite reste HORS SUJET sur ce materiel : le GPU n'expose pas SM6,
    # donc le rendu Nanite ne s'executerait jamais et le maillage ne
    # porterait qu'un cout de construction.
    smd.set_editor_property('build_nanite', False)
    ui.set_editor_property('static_mesh_import_data', smd)
    tache.options = ui

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([tache])
    chemins = list(tache.get_editor_property('imported_object_paths') or [])
    return chemins


try:
    unreal.EditorLoadingAndSavingUtils.load_map(CARTE)
    ELL = unreal.EditorLevelLibrary
    EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    # 1. releve des materiaux en place, AVANT de detruire quoi que ce soit
    materiaux = {}
    anciens = {}
    for a in ELL.get_all_level_actors():
        lbl = a.get_actor_label()
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        if comp and (lbl.startswith('Plage_') or lbl.startswith('Lagon_')):
            anciens[lbl] = a
            materiaux[lbl] = list(comp.get_materials())
    r['materiaux_recuperes'] = {k: [m.get_name() if m else None for m in v]
                                for k, v in materiaux.items()}

    # 2. import
    for fbx, label, source in PLAN:
        chemins = importer(fbx)
        r['importes'][fbx] = chemins
        if not chemins:
            r['erreurs'].append('import sans resultat : ' + fbx)

    unreal.SystemLibrary.collect_garbage()

    # 3. collision : dalles ouvertes -> complexe comme simple
    for fbx, label, source in PLAN:
        sm = EAL.load_asset('%s/%s' % (DEST, fbx))
        if not sm:
            r['erreurs'].append('maillage introuvable apres import : ' + fbx)
            continue
        bs = sm.get_editor_property('body_setup')
        if bs:
            bs.set_editor_property('collision_trace_flag',
                unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_loaded_asset(sm)

    # 4. substitution des acteurs
    # On passe par spawn_actor_from_CLASS et non from_OBJECT : la seconde
    # traverse EditorActorSubsystem, qui touche la selection et le viewport
    # et se fracasse en headless (violation d'acces dans EditorFramework).
    # La premiere est celle qui a deja servi a poser le volume de navigation.
    for fbx, label, source in PLAN:
        sm = EAL.load_asset('%s/%s' % (DEST, fbx))
        if not sm:
            continue
        acteur = ELL.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        if not acteur:
            r['erreurs'].append('spawn refuse : ' + label)
            continue
        comp = acteur.get_component_by_class(unreal.StaticMeshComponent)
        if comp:
            comp.set_editor_property('mobility', unreal.ComponentMobility.STATIC)
            comp.set_static_mesh(sm)
        try:
            acteur.set_actor_label(label)
        except Exception:
            pass
        # le materiau de la piece equivalente : meme sable, meme ocean
        herites = []
        for candidat in source:
            if materiaux.get(candidat):
                herites = materiaux[candidat]
                break
        for i, mat in enumerate(herites):
            if mat:
                comp.set_material(i, mat)
        # La bordure garde sa collision par defaut, et c'est VOULU. Les
        # rochers sont a 20 m au moins du centre, donc hors du disque
        # jouable de 17 m : aucun combattant ne peut les atteindre, le
        # confinement de terrain s'en charge. En revanche la camera, elle,
        # va jusque-la — et son nouveau balayage de sphere a besoin qu'ils
        # bloquent pour ne plus les traverser.
        r['acteurs'][label] = {
            'mesh': sm.get_path_name(),
            'materiaux': [m.get_name() if m else None for m in herites]}

    # 5. retrait des anciennes pieces, une fois les nouvelles en place
    for lbl, a in anciens.items():
        ELL.destroy_actor(a)
    r['anciens_detruits'] = list(anciens.keys())

    # 6. verification GEOMETRIQUE, pas physique : en headless il n'y a pas de
    # monde simule, donc pas de lancer de rayon possible. On mesure ce qui
    # est mesurable — la boite englobante de chaque piece — et on verifie
    # qu'elle couvre bien l'aire de jeu de 1700 cm de rayon.
    monde = ELL.get_editor_world()
    mesures = {}
    for a in ELL.get_all_level_actors():
        lbl = a.get_actor_label()
        if not lbl.startswith('Lagon_'):
            continue
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        if not comp or not comp.static_mesh:
            continue
        b = comp.static_mesh.get_bounds()
        o, e = b.origin, b.box_extent
        mesures[lbl] = {
            'etendue_cm': [round(e.x * 2, 0), round(e.y * 2, 0), round(e.z * 2, 0)],
            'centre_cm': [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
            'couvre_aire_de_jeu': bool(e.x >= 1700.0 and e.y >= 1700.0),
            'triangles': comp.static_mesh.get_num_triangles(0)}
    r['mesures'] = mesures

    # LE CONTROLE QUI COMPTE : le lagon est-il du cote que le code croit ?
    # L'export FBX inverse Y ; une erreur de signe mettrait l'eau la ou le
    # jeu voit du sable, et le combattant marcherait sur les vagues sans
    # que rien ne le signale. On mesure le centre du maillage d'eau : il
    # doit tomber du cote NEGATIF, celui que AWGTerrain::RivageY designe.
    eau = mesures.get('Lagon_Eau')
    if eau:
        r['lagon_du_bon_cote'] = bool(eau['centre_cm'][1] < -450.0)
        if not r['lagon_du_bon_cote']:
            r['erreurs'].append(
                "L'EAU EST DU MAUVAIS COTE : centre Y = %.0f cm, attendu < -450"
                % eau['centre_cm'][1])

    ok = unreal.EditorLoadingAndSavingUtils.save_map(monde, CARTE)
    r['carte_sauvee'] = bool(ok)
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'lagon.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_LAGON ' + json.dumps(r.get('mesures',
                                                   r.get('error', '?'))))
