"""Ses quatre coups de pied : import, normalisation des unites, cablage.

Les clips sont poses en ROTATIONS seules dans Blender, donc leur mouvement
est correct par construction. Pour garantir les unites quoi qu'il arrive a
l'import, on les reconstruit comme les reactions : rotations du clip importe,
translations et echelles de la pose de reference (le clip de marche valide).
Le bassin reste a sa position de reference : le deplacement du combattant est
gere par le moteur, pas par la racine du clip.

Controles bloquants : ecart tete-bassin dans 30-60 cm, bassin dans 20-200 cm.
Sauvegarde de la fiche avant affectation.
"""
import unreal, json
from pathlib import Path

out = Path(r'C:\Dev\Unreal Projects\Diagnostics\BurnPanthera_2026-09-07_Kicks')
out.mkdir(parents=True, exist_ok=True)
SRC_DIR = r'C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\burnpanthera\officiel'
BRUT = '/Game/AWG/Diagnostics/BurnPanthera_KicksBruts_20260907'
DEST = '/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907'
REF = '/Game/AWG/Diagnostics/BurnPanthera_Marche_20260907/BPANIM_Marche_UnitesV4'
# Tous les clips ont ete REEXPORTES avec la nouvelle garde felinne (bassin
# 101 -> 84 cm, pied enfin pose au sol) : on les reprend tous, pas
# seulement les deux nouveaux, sinon la garde ne raccorderait plus.
CLIPS = ['FrappeMagma1', 'FrappeMagma2', 'FrappeMagma3', 'EruptionFinale', 'Repos',
         'Poing1', 'Poing2', 'Balayage', 'CoupDeGrace',
         'BondAvant', 'EsquiveFeline']
# la chaine fatale tournait encore sur les clips retargetes de Meyo
POINGS = ['Poing1', 'Poing2', 'Balayage', 'CoupDeGrace']

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.SyncToBrowser 0')
r = {'clips': {}}

try:
    mesh = unreal.load_asset('/Game/Fighters/BP/SK_BurnPantheraV4')
    sk = mesh.skeleton
    ref = unreal.load_asset(REF)
    assert ref and ref.get_editor_property('skeleton') == sk
    noms_os = [str(n) for n in AL.get_animation_track_names(ref)]
    ref_local, ref_scale = {}, {}
    for os_ in noms_os:
        t = AL.get_bone_pose_for_frame(ref, os_, 0, False)
        ref_local[os_] = t.translation
        ref_scale[os_] = t.scale3d

    opts = unreal.AnimPoseEvaluationOptions()
    opts.set_editor_property('optional_skeletal_mesh', mesh)
    faits = {}

    for nom in CLIPS:
        # --- import brut -----------------------------------------------------
        brut_path = BRUT + '/BP_' + nom
        if EAL.does_asset_exist(brut_path):
            EAL.delete_asset(brut_path)
        o = unreal.FbxImportUI()
        o.automated_import_should_detect_type = False
        o.import_mesh = False; o.import_as_skeletal = True; o.import_animations = True
        o.import_materials = False; o.import_textures = False; o.create_physics_asset = False
        o.skeleton = sk; o.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
        o.anim_sequence_import_data.set_editor_property('use_default_sample_rate', True)
        t = unreal.AssetImportTask()
        t.filename = SRC_DIR + '\\BPKICK_' + nom + '.fbx'
        t.destination_path = BRUT; t.destination_name = 'BP_' + nom
        t.automated = True; t.save = False; t.replace_existing = True; t.options = o
        TOOLS.import_asset_tasks([t])
        brut = unreal.load_asset(brut_path)
        assert brut, 'import rate : %s' % nom

        # --- normalisation des unites ---------------------------------------
        final_path = DEST + '/BPANIM_' + nom
        if EAL.does_asset_exist(final_path):
            da0 = unreal.load_asset('/Game/Fighters/Defs/DA_Fighter_BurnPanthera')
            for p in ('combo_chain', 'power_combo', 'fatal_combo'):
                arr = list(da0.get_editor_property(p))
                touche = False
                for atk in arr:
                    an = atk.get_editor_property('anim')
                    if an and an.get_path_name().startswith(DEST + '/'):
                        atk.set_editor_property('anim', ref); touche = True
                if touche:
                    da0.set_editor_property(p, arr)
            EAL.save_loaded_asset(da0)
            EAL.delete_asset(final_path)
            # Un asset supprime reste en memoire et fait echouer la creation
            # suivante au meme chemin (« creation refusee », mesure du 07/09).
            unreal.SystemLibrary.collect_garbage()
        fab = unreal.AnimSequenceFactory()
        fab.set_editor_property('target_skeleton', sk)
        dst = TOOLS.create_asset('BPANIM_' + nom, DEST, unreal.AnimSequence, fab)
        assert dst, 'creation refusee : %s' % nom
        n_frames = max(int(round(brut.get_play_length() * 30.0)) + 1, 2)
        ctrl = dst.get_editor_property('controller')
        ctrl.open_bracket('build')
        ctrl.set_frame_rate(unreal.FrameRate(30, 1), False)
        ctrl.set_number_of_frames(unreal.FrameNumber(n_frames - 1), False)
        # Le bassin est le SEUL os autorise a bouger : sans cela elle ne peut
        # pas s'accroupir, et un balayage jambes repliees en l'air ne balaie
        # rien. On ne reprend que son DEPLACEMENT (delta par rapport a sa
        # premiere image), jamais sa position absolue — les unites restent
        # celles de la pose de reference.
        # le squelette ecrit ses pistes en minuscules : comparer tel quel
        # laissait le bassin fige (constat du 07/09)
        nom_bassin = next(n for n in noms_os if n.lower() == 'hips')
        h0 = AL.get_bone_pose_for_frame(brut, nom_bassin, 0, False).translation
        # La garde felinne descend le bassin de 16,5 cm. Prendre le DELTA par
        # rapport a l'image 0 effacait cette descente : chaque clip repartait
        # de la hauteur de reference (mesure du 07/09, bassin 99,8 partout).
        # On utilise donc la hauteur ABSOLUE du clip — mais seulement si les
        # unites concordent, verifie ici plutot que suppose.
        ecart_origine = abs(h0.z - ref_local[nom_bassin].z)
        absolu = ecart_origine < 0.5
        r.setdefault('origine_bassin', {})[nom] = {
            'brut_image0': round(h0.z, 3),
            'reference': round(ref_local[nom_bassin].z, 3),
            'mode': 'absolu' if absolu else 'delta'}
        for os_ in noms_os:
            pos, rot, scl = [], [], []
            for f in range(n_frames):
                tr = AL.get_bone_pose_for_frame(brut, os_, min(f, n_frames - 1), False)
                q = tr.rotation
                if os_ == nom_bassin:
                    if absolu:
                        pos.append(tr.translation)
                        d = tr.translation - ref_local[os_]
                    else:
                        d = tr.translation - h0
                        pos.append(ref_local[os_] + d)
                    r.setdefault('bassin_delta_max', {})[nom] = max(
                        r.setdefault('bassin_delta_max', {}).get(nom, 0.0), abs(d.z))
                else:
                    pos.append(ref_local[os_])      # longueurs d'os constantes
                rot.append(unreal.Quat(q.x, q.y, q.z, q.w))
                scl.append(ref_scale[os_])
            try:
                ctrl.add_bone_curve(os_, False)
            except Exception:
                pass
            ctrl.set_bone_track_keys(os_, pos, rot, scl, False)
        ctrl.close_bracket(False)
        dst.set_preview_skeletal_mesh(mesh)

        p0 = unreal.AnimPoseExtensions.get_anim_pose_at_time(dst, 0.0, opts)
        def z(n, p=p0):
            return unreal.AnimPoseExtensions.get_bone_pose(p, n, unreal.AnimPoseSpaces.WORLD).translation.z
        zh, zt = z('Hips'), z('Head')
        # amplitude du coup : hauteur max du pied droit sur tout le clip
        pied_max = 0.0
        for f in range(n_frames):
            pf = unreal.AnimPoseExtensions.get_anim_pose_at_time(dst, f / 30.0, opts)
            pied_max = max(pied_max, z('RightFoot', pf), z('LeftFoot', pf))
        r['clips'][nom] = {'duree_s': dst.get_play_length(), 'images': n_frames,
                           'tete_moins_bassin_cm': zt - zh, 'bassin_cm': zh,
                           'pied_le_plus_haut_cm': pied_max}
        assert 30.0 < (zt - zh) < 60.0, '%s : ecart %.1f cm' % (nom, zt - zh)
        assert 20.0 < zh < 200.0, '%s : bassin %.1f cm' % (nom, zh)
        if nom == 'Repos':
            tetes = [z('Head', unreal.AnimPoseExtensions.get_anim_pose_at_time(
                dst, f / 30.0, opts)) for f in range(0, n_frames, 3)]
            r['clips'][nom]['respiration_cm'] = max(tetes) - min(tetes)
        assert EAL.save_loaded_asset(dst)
        faits[nom] = dst

    # --- cablage sur la chaine de combo ------------------------------------
    backup = out / 'DA_Fighter_BurnPanthera.uasset'
    if not backup.exists():
        f = Path(unreal.SystemLibrary.get_project_content_directory()) \
            / 'Fighters' / 'Defs' / 'DA_Fighter_BurnPanthera.uasset'
        backup.write_bytes(f.read_bytes())
    da = unreal.load_asset('/Game/Fighters/Defs/DA_Fighter_BurnPanthera')
    if 'Repos' in faits:
        da.set_editor_property('idle_anim', faits['Repos'])
        da.set_editor_property('block_anim', faits['Repos'])
        r['repos_cable'] = faits['Repos'].get_name()
    arr = list(da.get_editor_property('combo_chain'))
    r['combo_avant'] = [str(a.get_editor_property('name')) for a in arr]
    for i, atk in enumerate(arr):
        if i < 4:
            atk.set_editor_property('anim', faits[CLIPS[i]])
    da.set_editor_property('combo_chain', arr)
    # la chaine de pouvoir reprend les memes gestes, charges de magma
    arr2 = list(da.get_editor_property('power_combo'))
    for i, atk in enumerate(arr2):
        if i < 4:
            atk.set_editor_property('anim', faits[CLIPS[i]])
    da.set_editor_property('power_combo', arr2)
    # la chaine fatale : ses poings et son balayage, ecrits pour elle
    arr3 = list(da.get_editor_property('fatal_combo'))
    r['fatal_avant'] = [str(a.get_editor_property('name')) for a in arr3]
    for i, atk in enumerate(arr3):
        if i < len(POINGS) and POINGS[i] in faits:
            atk.set_editor_property('anim', faits[POINGS[i]])
    da.set_editor_property('fatal_combo', arr3)
    assert EAL.save_loaded_asset(da)
    r['fatal_apres'] = [(str(a.get_editor_property('name')),
                         a.get_editor_property('anim').get_name()
                         if a.get_editor_property('anim') else None)
                        for a in da.get_editor_property('fatal_combo')]
    r['combo_apres'] = [(str(a.get_editor_property('name')),
                         a.get_editor_property('anim').get_name())
                        for a in da.get_editor_property('combo_chain')]
except Exception as e:
    r['error'] = repr(e); unreal.log_error('AWG_KICKS ' + repr(e))
(out / 'kicks.json').write_text(json.dumps(r, indent=2))
unreal.log_warning('AWG_KICKS ' + json.dumps(r))
