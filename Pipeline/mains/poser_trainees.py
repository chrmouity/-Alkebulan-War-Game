# -*- coding: utf-8 -*-
"""Pose la trainee de magma sur les clips de BurnPanthera.

LE DEFAUT, ENFIN NOMME

Onze hypotheses ont ete eliminees sur cette trainee invisible, toutes sur
le rendu. La mesure du 08/09 tranche autrement : sur 570 animations du
projet, le notify `AWGLimbTrailNotify` est pose ZERO fois. Il n'y a jamais
eu la moindre particule a voir — le systeme Niagara existait, la classe C++
fonctionnait, et rien ne les reliait.

Les relier demande d'ouvrir chaque animation dans l'editeur et de remplir
la propriete `Effet` a la souris. Chris ne peut pas le faire ; on le fait
donc par script.

QUEL MEMBRE ? ON LE MESURE.

Deviner « Poing1 -> main droite » marcherait peut-etre, mais Balayage,
CoupDeGrace ou EruptionFinale ne disent pas quel membre frappe. On calcule
donc, pour chaque clip, la VITESSE de chaque extremite pendant la fenetre
de frappe, et on retient la plus rapide. C'est elle qui porte le coup, donc
elle qui doit trainer du magma.
"""
import unreal, json, traceback
from pathlib import Path

EFFET = '/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail'
SQUELETTE = '/Game/Fighters/BP/SK_BurnPantheraV4_Skeleton'
# Les clips authores pour elle. Les autres clips lies au squelette
# appartiennent a Meyo ou sont des restes d'import : on n'y touche pas.
CLIPS = ['BPANIM_Poing1', 'BPANIM_Poing2', 'BPANIM_FrappeMagma1',
         'BPANIM_FrappeMagma2', 'BPANIM_FrappeMagma3', 'BPANIM_Balayage',
         'BPANIM_CoupDeGrace', 'BPANIM_EruptionFinale', 'BPANIM_BondAvant',
         # La sequence felinne porte un coup de pied tournant : elle doit
         # trainer du magma comme les autres frappes. L'oublier apres l'avoir
         # authoree serait exactement le defaut qu'on vient de corriger.
         'BPANIM_SequenceFeline']
MEMBRES = ['LeftHand', 'RightHand', 'LeftFoot', 'RightFoot']
# Fenetre : un peu plus large que la fenetre de degats (0,30 a 0,60) pour
# que la trainee amorce avant l'impact et s'eteigne apres.
DEBUT, FIN = 0.22, 0.72
# La sequence felinne dure 3,3 s et son coup tombe aux deux tiers, pas au
# milieu : une fenetre unique pour tous les clips ferait trainer le magma
# pendant sa mise en place.
FENETRES = {'BPANIM_SequenceFeline': (0.52, 0.78)}

r = {'clips': {}, 'erreurs': []}
EAL = unreal.EditorAssetLibrary
try:
    effet = EAL.load_asset(EFFET)
    assert effet, 'systeme Niagara introuvable : ' + EFFET
    r['effet'] = effet.get_path_name()

    # La hierarchie des os : indispensable pour composer les transformations
    # locales en positions reelles.
    sk_mesh = unreal.EditorAssetLibrary.load_asset(
        '/Game/Fighters/BP/Candidat/SK_BurnPantheraV5_mains') \
        or unreal.EditorAssetLibrary.load_asset('/Game/Fighters/BP/SK_BurnPantheraV4')
    comp = unreal.SkeletalMeshComponent()
    comp.set_skeletal_mesh_asset(sk_mesh)
    parents = {}
    for i in range(comp.get_num_bones()):
        n = str(comp.get_bone_name(i))
        try:
            p = str(comp.get_parent_bone(n))
        except Exception:
            p = ''
        parents[n] = p if p and p != 'None' else None
    r['os_hierarchie'] = len(parents)

    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    tous = reg.get_assets_by_class(
        unreal.TopLevelAssetPath('/Script/Engine', 'AnimSequence'), True)
    par_nom = {}
    for ad in tous:
        a = ad.get_asset()
        if a:
            par_nom[a.get_name()] = a

    for nom in CLIPS:
        anim = par_nom.get(nom)
        if not anim:
            r['erreurs'].append('clip absent : ' + nom)
            continue
        duree = anim.get_play_length()
        DEBUT_C, FIN_C = FENETRES.get(nom, (DEBUT, FIN))
        # LES PISTES SONT EN MINUSCULES (`lefthand`) alors que les os du
        # squelette sont en casse mixte (`LeftHand`). Unreal compare les FName
        # sans tenir compte de la casse, mais un test d'appartenance Python y
        # est sensible : il rejetait les quatre membres de chaque clip.
        pistes = {str(n).lower(): str(n) for n in
                  unreal.AnimationLibrary.get_animation_track_names(anim)}

        # --- quel membre va le plus vite pendant la fenetre ? ---
        # EN ESPACE COMPOSANT, PAS EN LOCAL. `get_bone_pose_for_time` rend la
        # transformation relative au parent : pour un membre, sa translation
        # vaut la longueur de l'os et ne bouge pratiquement pas. Mesuree
        # ainsi, la « vitesse » etait du bruit — les neuf clips designaient
        # LeftHand, y compris un balayage, qui est un coup de PIED.
        # On remonte donc la hierarchie et on compose les transformations
        # jusqu'a la racine : c'est le trajet reel du poing ou du pied.
        def pose_composant(os_nom, t):
            chaine = []
            cur = os_nom
            garde = 0
            while cur and garde < 24:
                chaine.append(cur)
                cur = parents.get(cur)
                garde += 1
            total = unreal.Transform()
            for nom_os in reversed(chaine):
                piste_os = pistes.get(nom_os.lower())
                if not piste_os:
                    continue
                loc = unreal.AnimationLibrary.get_bone_pose_for_time(
                    anim, piste_os, t, True)
                total = loc.multiply(total)
            return total.translation

        vitesses = {}
        for os_nom in MEMBRES:
            if not pistes.get(os_nom.lower()):
                continue
            total = 0.0
            precedent = None
            N = 12
            for i in range(N + 1):
                t = duree * (DEBUT_C + (FIN_C - DEBUT_C) * i / float(N))
                try:
                    p = pose_composant(os_nom, t)
                except Exception:
                    precedent = None
                    continue
                if precedent is not None:
                    total += (p - precedent).length()
                precedent = p
            vitesses[os_nom] = total
        if not vitesses:
            r['erreurs'].append('aucune piste de membre : ' + nom)
            continue
        membre = max(vitesses, key=vitesses.get)

        # --- retrait d'un notify precedent, pour rester rejouable ---
        # ATTENTION AUX NOMS : l'API s'appelle add_ANIMATION_notify_state_event
        # et non add_anim_... Ma premiere version utilisait le nom court, qui
        # n'existe pas ; l'exception partait dans la liste d'erreurs et rien
        # n'etait pose. Meme piege pour la lecture : la propriete `notifies`
        # est PROTEGEE, il faut passer par get_animation_notify_events.
        retires = 0
        try:
            if not unreal.AnimationLibrary.is_valid_anim_notify_track_name(
                    anim, 'AWG_Trainee'):
                unreal.AnimationLibrary.add_animation_notify_track(
                    anim, 'AWG_Trainee')
            retires = unreal.AnimationLibrary.remove_animation_notify_events_by_track(
                anim, 'AWG_Trainee')
        except Exception as ex:
            r['erreurs'].append('%s : piste : %s' % (nom, str(ex)[:120]))

        # --- pose du notify ---
        etat = None
        try:
            etat = unreal.AnimationLibrary.add_animation_notify_state_event(
                anim, 'AWG_Trainee', duree * DEBUT_C, duree * (FIN_C - DEBUT_C),
                unreal.AWGLimbTrailNotify)
        except Exception as ex:
            r['erreurs'].append('%s : pose refusee : %s' % (nom, str(ex)[:160]))
        if etat:
            etat.set_editor_property('effet', effet)
            etat.set_editor_property('socket', unreal.Name(membre))
            etat.set_editor_property('echelle', 2.0)
            etat.set_editor_property('ecart_membre', 30.0)
            EAL.save_loaded_asset(anim)

        r['clips'][nom] = {
            'duree': round(duree, 4),
            'membre': membre,
            'vitesses': {k: round(v, 4) for k, v in
                         sorted(vitesses.items(), key=lambda x: -x[1])},
            'pose': bool(etat),
            'anciens_retires': retires,
        }
        unreal.log_warning('AWG_POSE %-24s -> %-10s (parcours %.3f) %s'
                           % (nom, membre, vitesses[membre],
                              'OK' if etat else 'ECHEC'))

    # --- relecture : on ne suppose pas que l'ecriture a pris ---
    unreal.SystemLibrary.collect_garbage()
    controle = 0
    detail = {}
    for nom in CLIPS:
        anim = par_nom.get(nom)
        if not anim:
            continue
        try:
            evs = unreal.AnimationLibrary.get_animation_notify_events(anim)
        except Exception as ex:
            r['erreurs'].append('relecture %s : %s' % (nom, str(ex)[:120]))
            continue
        for ev in evs or []:
            st = ev.get_editor_property('notify_state_class')
            if not st or 'LimbTrail' not in st.get_class().get_name():
                continue
            e = st.get_editor_property('effet')
            s = st.get_editor_property('socket')
            detail[nom] = {'effet': e.get_name() if e else None,
                           'socket': str(s)}
            if e:
                controle += 1
    r['relus_avec_effet'] = controle
    r['relecture'] = detail
    unreal.log_warning('AWG_POSE relecture : %d notify avec effet non nul'
                       % controle)
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'trainees_posees.json').write_text(json.dumps(r, indent=1),
                                          encoding='utf-8')
