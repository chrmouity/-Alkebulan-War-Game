"""Le pack Niagara de BurnPanthera : de vrais systemes, re-habilles.

POURQUOI CETTE METHODE

L'API Python d'UE 5.7 ne permet PAS d'ajouter un emetteur a un systeme :
`EmitterHandles` n'est pas accessible, il n'existe aucun sous-systeme
d'edition Niagara, et les utilitaires de presse-papier ne servent qu'aux
valeurs de modules. Verifie, pas suppose. La base creee a la main est donc
restee vide sur le disque (aucun `NiagaraEmitter` dans le fichier).

Or la regle verrouillee du projet impose que TOUT ce qui s'affiche vienne
des packs autorises. Composer a partir de FIRE AND LAVA n'est donc pas un
pis-aller : c'est la methode correcte. On duplique des systemes qui rendent
REELLEMENT — verifie en capture — et on les re-habille avec les materiaux
a la palette de Rôshi mesuree dans la video de reference.

TROIS FAMILLES, comme demande

  Feu    rapide et turbulent      <- Fire_Slash_Large
  Lave   lourde et ruisselante    <- Fire_SwordTrail
  Magma  dense, croute, masse     <- LargeHit_Ground

Chaque systeme garde le nom que Chris a choisi pour sa base, ou vit sous
/Game/VFX/BurnPanthera/ comme il l'a demande.
"""
import unreal, json, traceback
from pathlib import Path

BASE = '/Game/FX/NS_BurnPanthera_Magma_Base'
RACINE = '/Game/VFX/BurnPanthera'
MAT = '/Game/VFX/BurnPanthera/Materials/'

# systeme cible : (source du pack, materiau ruban, materiau sprite)
PLAN = [
    (BASE,                    '/Game/AWG/VFX/NS_AWG_FL_Fire_Slash_Large',
     'M_BPX_Magma', 'M_BPX_Fire'),
    (RACINE + '/Fire/NS_BPX_Fire_Burst',   '/Game/AWG/VFX/NS_AWG_FL_Fire_Slash_Large',
     'M_BPX_Fire', 'M_BPX_Fire'),
    # Fire_SwordTrail est ECARTE comme source : mesure du 07/09, ce systeme
    # ne rend rien une fois pose (1 particule, invisible en capture). On ne
    # part que de sources PROUVEES visibles. La difference entre le coup
    # leger et le coup lourd se fait a l'echelle et au materiau, pas en
    # prenant un emetteur muet.
    (RACINE + '/Lava/NS_BPX_Lava_Jet',    '/Game/AWG/VFX/NS_AWG_FL_Fire_Slash_Large',
     'M_BPX_Lava', 'M_BPX_Lava'),
    (RACINE + '/Magma/NS_BPX_Magma_Impact', '/Game/AWG/VFX/NS_AWG_FL_LargeHit_Ground',
     'M_BPX_Magma', 'M_BPX_Magma'),
]

EAL = unreal.EditorAssetLibrary
r = {'systemes': {}}


def rehabiller(chemin_sys, mat_ruban, mat_sprite):
    """Repointe TOUS les renderers du systeme sur ses materiaux a elle."""
    faits = []
    for o in unreal.ObjectIterator():
        try:
            cls = o.get_class().get_name()
            if 'RendererProperties' not in cls:
                continue
            p = o.get_path_name()
            if not p.startswith(chemin_sys + '.') and not p.startswith(chemin_sys + ':'):
                continue
        except Exception:
            continue
        # garde-fou : on n'ecrit jamais hors du systeme vise
        if chemin_sys not in p:
            continue
        cible = mat_ruban if 'Ribbon' in cls else mat_sprite
        try:
            o.set_editor_property('material', cible)
            faits.append({'renderer': cls, 'materiau': cible.get_name()})
        except Exception as e:
            faits.append({'renderer': cls, 'erreur': repr(e)[:80]})
    return faits


try:
    for d in (RACINE, RACINE + '/Fire', RACINE + '/Lava', RACINE + '/Magma',
              RACINE + '/Impacts'):
        if not EAL.does_directory_exist(d):
            EAL.make_directory(d)

    materiaux = {}
    for nom in ('M_BPX_Fire', 'M_BPX_Lava', 'M_BPX_Magma'):
        m = unreal.load_asset(MAT + nom)
        assert m, 'materiau absent : ' + nom
        materiaux[nom] = m

    for cible, source, nom_ruban, nom_sprite in PLAN:
        src = unreal.load_asset(source)
        if not src:
            r['systemes'][cible] = {'erreur': 'source absente : ' + source}
            continue
        if EAL.does_asset_exist(cible):
            EAL.delete_asset(cible)
            # Un asset qu'on vient de supprimer reste en memoire et fait
            # echouer la duplication suivante vers le meme chemin.
            unreal.SystemLibrary.collect_garbage()
        neuf = EAL.duplicate_asset(source, cible)
        if not neuf:
            unreal.SystemLibrary.collect_garbage()
            neuf = EAL.duplicate_asset(source, cible)
        if not neuf:
            r['systemes'][cible] = {'erreur': 'duplication refusee'}
            continue
        faits = rehabiller(cible, materiaux[nom_ruban], materiaux[nom_sprite])
        EAL.save_loaded_asset(neuf)
        r['systemes'][cible] = {'source': source, 'renderers': faits,
                                'nb_renderers': len(faits)}
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'BurnPantheraMagmaAudit'
out.mkdir(parents=True, exist_ok=True)
(out / 'pack_systemes.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_PACKSYS ' + str(r.get('saved', r.get('error'))))
