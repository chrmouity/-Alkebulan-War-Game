# -*- coding: utf-8 -*-
"""La trainee de membre est-elle seulement BRANCHEE ?

ONZE HYPOTHESES ONT ETE ELIMINEES sur cet effet invisible : materiau,
drapeaux Niagara, echelle heritee de l'os, distance parcourue nulle,
emission a l'interieur du corps... Toutes portaient sur le RENDU.

Aucune n'a verifie le plus simple : le notify `UAWGLimbTrailNotify` expose
`Effet` comme une propriete a assigner DANS L'EDITEUR. Si personne ne l'a
remplie — et Chris ne peut pas cabler a la souris — l'effet vaut nul, le
notify ne fait rien, et il n'y a jamais eu la moindre particule a voir.

On regarde donc : sur quelles animations le notify est pose, ce que vaut
son `Effet`, quel os il suit, et si l'interrupteur console l'autorise.
"""
import unreal, json, traceback
from pathlib import Path

r = {'anims_avec_notify': [], 'erreurs': []}
try:
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    tous = reg.get_assets_by_class(
        unreal.TopLevelAssetPath('/Script/Engine', 'AnimSequence'), True)
    r['anims_examinees'] = len(tous)

    poses = 0
    for ad in tous:
        anim = ad.get_asset()
        if not anim:
            continue
        try:
            pistes = anim.get_editor_property('notifies')
        except Exception:
            continue
        for ev in pistes or []:
            etat = None
            for prop in ('notify_state_class', 'notify'):
                try:
                    v = ev.get_editor_property(prop)
                    if v:
                        etat = v
                        break
                except Exception:
                    pass
            if not etat:
                continue
            cls = etat.get_class().get_name()
            if 'LimbTrail' not in cls:
                continue
            poses += 1
            effet = None
            socket = None
            echelle = None
            ecart = None
            try:
                effet = etat.get_editor_property('effet')
            except Exception as ex:
                r['erreurs'].append('effet : %s' % str(ex)[:80])
            for nom, cible in (('socket', 'socket'), ('echelle', 'echelle'),
                               ('ecart_membre', 'ecart')):
                try:
                    val = etat.get_editor_property(nom)
                    if cible == 'socket':
                        socket = str(val)
                    elif cible == 'echelle':
                        echelle = float(val)
                    else:
                        ecart = float(val)
                except Exception:
                    pass
            r['anims_avec_notify'].append({
                'anim': anim.get_name(),
                'classe': cls,
                'effet': effet.get_path_name() if effet else None,
                'socket': socket,
                'echelle': echelle,
                'ecart_membre': ecart,
            })
    r['notifies_poses'] = poses

    # L'asset existe-t-il, et ou ?
    for chemin in ('/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail',
                   '/Game/Fighters/BP/BurnPanthera/VFX/NS_BP_MagmaLimbTrail'):
        r['existe_' + chemin.split('/')[3]] = \
            unreal.EditorAssetLibrary.does_asset_exist(chemin)
    r['chemin_reel'] = ('/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail'
                        if unreal.EditorAssetLibrary.does_asset_exist(
                            '/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail')
                        else None)

    unreal.log_warning('AWG_TRN %d animations, %d notify de trainee poses'
                       % (len(tous), poses))
    for e in r['anims_avec_notify']:
        unreal.log_warning('AWG_TRN   %-30s effet=%s socket=%s echelle=%s'
                           % (e['anim'], e['effet'] or 'AUCUN (VIDE)',
                              e['socket'], e['echelle']))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'trainee.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
