# -*- coding: utf-8 -*-
"""Releve la pose des 11 clips de BurnPanthera, os par os, instant par instant.

POURQUOI CE RELEVE

Ajouter 30 os de doigts ne DEVRAIT rien changer aux clips existants : ils
sont purement additifs, enfants des os de main, et aucune piste d'animation
ne les mentionne. Mais « devrait » n'est pas une mesure — et c'est
exactement ce genre de raccourci qui a coute quatre iterations sur la
ponderation.

On enregistre donc l'etat AVANT l'import, on importe, on rejoue le meme
releve, et on compare os par os. Si un seul des 24 os d'origine bouge d'un
millimetre, on le saura.

Usage : le meme script sert aux deux passes ; c'est l'argument qui change
le fichier de sortie.
"""
import unreal, json, traceback
from pathlib import Path

import os
# L'etiquette passe par l'environnement : le commandlet `-script=` n'accepte
# qu'un chemin, et tout argument supplementaire coupe la ligne de commande.
ETIQUETTE = os.environ.get('AWG_ETIQUETTE', 'avant')

DEF_PATH = '/Game/Fighters/Defs/DA_Fighter_BurnPanthera'
INSTANTS = [0.0, 0.15, 0.35, 0.55, 0.75, 0.95]   # fractions de la duree

r = {'etiquette': ETIQUETTE, 'clips': {}, 'erreurs': []}
try:
    da = unreal.load_asset(DEF_PATH)
    assert da, 'fiche BurnPanthera introuvable'
    mesh = da.get_editor_property('mesh')
    sk = mesh.skeleton
    r['maillage'] = mesh.get_path_name()
    r['squelette'] = sk.get_path_name()

    # Les os du squelette, dans l'ordre de la hierarchie.
    os_noms = [str(b) for b in sk.get_editor_property('bone_tree')] \
        if sk.get_editor_property('bone_tree') else []
    if not os_noms:
        # Repli : la table des os passe par le maillage.
        os_noms = [str(n) for n in
                   unreal.AnimationLibrary.get_animation_track_names(None)] \
            if False else []
    r['nb_os_squelette'] = len(os_noms)

    # On rassemble TOUS les clips lies a ce squelette : la fiche n'en cite
    # qu'une partie, or ce sont bien les 11 qu'il faut verifier.
    registre = unreal.AssetRegistryHelpers.get_asset_registry()
    # En 5.7 la classe se designe par un TopLevelAssetPath, pas par une
    # chaine : passer 'AnimSequence' echoue a la conversion.
    tous = registre.get_assets_by_class(
        unreal.TopLevelAssetPath('/Script/Engine', 'AnimSequence'), True)
    clips = []
    for ad in tous:
        asset = ad.get_asset()
        if not asset:
            continue
        if asset.get_editor_property('skeleton') == sk:
            clips.append(asset)
    r['nb_clips_trouves'] = len(clips)

    for clip in clips:
        nom = clip.get_name()
        duree = clip.get_play_length()
        noms_pistes = [str(n) for n in
                       unreal.AnimationLibrary.get_animation_track_names(clip)]
        e = {'duree': round(duree, 5),
             'images': clip.get_editor_property('number_of_sampled_keys')
             if hasattr(clip, 'number_of_sampled_keys') else None,
             'pistes': len(noms_pistes),
             'noms_pistes': sorted(noms_pistes),
             'poses': {}}
        for f in INSTANTS:
            t = duree * f
            pose = {}
            for os_nom in noms_pistes:
                try:
                    tr = unreal.AnimationLibrary.get_bone_pose_for_time(
                        clip, os_nom, t, True)
                    loc = tr.translation
                    rot = tr.rotation.rotator()
                    pose[os_nom] = [round(loc.x, 4), round(loc.y, 4),
                                    round(loc.z, 4), round(rot.pitch, 3),
                                    round(rot.yaw, 3), round(rot.roll, 3)]
                except Exception as ex:
                    r['erreurs'].append('%s / %s : %s' % (nom, os_nom, ex))
            e['poses']['%.2f' % f] = pose
        r['clips'][nom] = e
        unreal.log_warning('AWG_CLIP %-28s duree %.3f, %d pistes'
                           % (nom, duree, len(noms_pistes)))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / ('clips_%s.json' % ETIQUETTE)).write_text(
    json.dumps(r, indent=1), encoding='utf-8')
unreal.log_warning('AWG_CLIPS %s : %d clips, %d erreurs'
                   % (ETIQUETTE, len(r['clips']), len(r['erreurs'])))
