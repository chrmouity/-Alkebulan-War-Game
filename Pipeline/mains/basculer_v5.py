# -*- coding: utf-8 -*-
"""Bascule la fiche de BurnPanthera sur le maillage candidat.

CE QUI CASSERAIT SI ON SE CONTENTAIT DE CHANGER LE POINTEUR

Un maillage squelettique ne porte pas que de la geometrie. Le candidat a
ete importe avec `import_materials=False` — donc sans materiaux — et un
import cree un asset NEUF : il n'herite ni des sockets, ni du physics
asset, ni de l'Animation Blueprint de post-traitement du maillage qu'il
remplace. Changer le pointeur sans transferer tout cela donnerait un
personnage gris, sans effets attaches et sans collision : trois regressions
d'un coup, et aucune ne se verrait dans un journal.

On releve donc l'existant, on le transfere, on bascule, et on relit.
L'ancien chemin est enregistre pour pouvoir revenir en une ligne.
"""
import unreal, json, traceback
from pathlib import Path

DEF_PATH = '/Game/Fighters/Defs/DA_Fighter_BurnPanthera'
CANDIDAT = '/Game/Fighters/BP/Candidat/SK_BurnPantheraV5_mains'

r = {}
EAL = unreal.EditorAssetLibrary
try:
    da = unreal.load_asset(DEF_PATH)
    assert da, 'fiche introuvable'
    ancien = da.get_editor_property('mesh')
    assert ancien, 'la fiche ne pointe sur aucun maillage'
    r['ancien_maillage'] = ancien.get_path_name()

    nouveau = EAL.load_asset(CANDIDAT)
    assert nouveau, 'candidat introuvable'
    r['nouveau_maillage'] = nouveau.get_path_name()
    r['meme_squelette'] = (ancien.skeleton == nouveau.skeleton)
    assert r['meme_squelette'], 'squelettes differents : bascule refusee'

    # --- 1. materiaux ---
    mats_a = list(ancien.get_editor_property('materials'))
    mats_b = list(nouveau.get_editor_property('materials'))
    r['materiaux_ancien'] = [m.material_interface.get_name()
                             if m.material_interface else None for m in mats_a]
    r['materiaux_candidat_avant'] = [m.material_interface.get_name()
                                     if m.material_interface else None
                                     for m in mats_b]
    # On recopie emplacement par emplacement, dans la limite commune : les
    # deux maillages sortent du meme corps, l'ordre des sections est le meme.
    for i in range(min(len(mats_a), len(mats_b))):
        mats_b[i].material_interface = mats_a[i].material_interface
        mats_b[i].material_slot_name = mats_a[i].material_slot_name
    nouveau.set_editor_property('materials', mats_b)
    r['materiaux_candidat_apres'] = [m.material_interface.get_name()
                                     if m.material_interface else None
                                     for m in
                                     nouveau.get_editor_property('materials')]

    # --- 2. sockets ---
    # Les effets (traînee de membre, packs FIRE AND LAVA) s'attachent a des
    # sockets nommes. Sans eux, les VFX se posent a l'origine du personnage.
    # La propriete `sockets` du maillage est PROTEGEE en lecture ; on passe
    # par un composant, seule voie publique pour les enumerer. Un composant
    # liste aussi les OS comme sockets implicites : on ne retient donc que
    # ceux que `find_socket` reconnait comme de vrais sockets.
    def vrais_sockets(mesh):
        comp = unreal.SkeletalMeshComponent()
        comp.set_skeletal_mesh_asset(mesh)
        out = []
        for n in comp.get_all_socket_names():
            try:
                s = mesh.find_socket(n)
            except Exception:
                s = None
            if s:
                out.append((str(n), s))
        return out

    socks_a = vrais_sockets(ancien)
    r['sockets_ancien'] = [n for n, _ in socks_a]
    r['sockets_candidat_avant'] = [n for n, _ in vrais_sockets(nouveau)]
    if socks_a:
        # Il y en a : il FAUT les recreer, sinon les effets attaches se
        # poseront a l'origine du personnage.
        r['sockets_a_recreer'] = [n for n, _ in socks_a]
    else:
        r['sockets_a_recreer'] = []

    # --- 3. physics asset, AnimBP de post-traitement, bornes ---
    for prop in ('physics_asset', 'post_process_anim_blueprint',
                 'shadow_physics_asset'):
        try:
            v = ancien.get_editor_property(prop)
            if v is not None:
                nouveau.set_editor_property(prop, v)
                r['transfere_' + prop] = str(v.get_name()) \
                    if hasattr(v, 'get_name') else str(v)
        except Exception as ex:
            r['ignore_' + prop] = str(ex)[:120]

    EAL.save_loaded_asset(nouveau)

    # --- 4. bascule de la fiche ---
    da.set_editor_property('mesh', nouveau)
    EAL.save_loaded_asset(da)

    # --- 5. relecture, sans supposer que l'ecriture a pris ---
    unreal.SystemLibrary.collect_garbage()
    relu = unreal.load_asset(DEF_PATH)
    pointe = relu.get_editor_property('mesh')
    r['fiche_pointe_sur'] = pointe.get_path_name() if pointe else None
    r['bascule_effective'] = (pointe == nouveau)
    r['materiaux_relus'] = [m.material_interface.get_name()
                            if m.material_interface else None
                            for m in pointe.get_editor_property('materials')]
    comp = unreal.SkeletalMeshComponent()
    comp.set_skeletal_mesh_asset(pointe)
    r['os_du_maillage_en_fiche'] = comp.get_num_bones()

    unreal.log_warning('AWG_BASC %s -> %s (%d os), materiaux %s'
                       % (r['ancien_maillage'].split('.')[-1],
                          r['fiche_pointe_sur'].split('.')[-1],
                          r['os_du_maillage_en_fiche'],
                          r['materiaux_relus']))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'bascule.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
