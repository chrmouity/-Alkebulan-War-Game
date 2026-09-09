# -*- coding: utf-8 -*-
"""Autorise les materiaux du semis sur le rendu INSTANCIE.

LE PIEGE, DEUXIEME EDITION

Le projet connait deja ce defaut du cote Niagara : un materiau n'est
autorise pour aucun type de rendu tant qu'on ne lui a pas coche le drapeau
correspondant, et Unreal le pose a la volee en jeu SANS l'enregistrer — la
panne revient donc a chaque lancement.

Meme piege ici, variante « maillages instancies ». Le journal du 08/09 est
formel :

    Material M_AWG_Oyat missing bUsedWithInstancedStaticMeshes=True!
    Default Material will be used in game.

Les 1194 instances du semis rendaient donc avec le materiau par defaut. On
pose le drapeau et on ENREGISTRE.

Les quatre materiaux concernes : les deux crees pour le semis, et deux
materiaux deja anciens du projet qui n'avaient jamais servi a de
l'instanciation.
"""
import unreal, json, traceback
from pathlib import Path

MATERIAUX = [
    '/Game/AWG/Arene/Props/M_AWG_Oyat',
    '/Game/AWG/Arene/Props/M_AWG_BoisFlotte',
    '/Game/Arena/Beach/Materials/M_AWG_RocheV2',
    '/Game/Arena/Beach/Materials/M_AWG_SandV3',
]

r = {'materiaux': {}}
EAL = unreal.EditorAssetLibrary
try:
    for chemin in MATERIAUX:
        mat = EAL.load_asset(chemin)
        if not mat:
            r['materiaux'][chemin] = 'introuvable'
            continue
        nom = mat.get_name()
        avant = bool(mat.get_editor_property('used_with_instanced_static_meshes'))
        if not avant:
            mat.set_editor_property('used_with_instanced_static_meshes', True)
            unreal.MaterialEditingLibrary.recompile_material(mat)
            EAL.save_loaded_asset(mat)
        # relecture : on ne suppose pas que l'ecriture a pris
        relu = EAL.load_asset(chemin)
        apres = bool(relu.get_editor_property('used_with_instanced_static_meshes'))
        r['materiaux'][nom] = {'avant': avant, 'apres': apres,
                               'corrige': (not avant) and apres}
        unreal.log_warning('AWG_FLAG %-22s %s -> %s' % (nom, avant, apres))
    r['tous_ok'] = all(isinstance(v, dict) and v['apres']
                       for v in r['materiaux'].values())
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'drapeaux.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
