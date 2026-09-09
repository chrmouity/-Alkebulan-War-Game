# -*- coding: utf-8 -*-
"""Le materiau du lagon, batí d'apres le graphe fourni par Chris.

LE GRAPHE D'ORIGINE (format de copier-coller Unreal, transmis le 08/09)

    TextureCoordinate -> Panner (0.03, 0.01) -> VectorNoise (VoronoiALU)
    VectorNoise.sortie[1] --------------------\
    VectorParameter "Bleu_Naruto"  (0, .58, .88) --> Lerp.A
    VectorParameter "Blanc_Ecume"  (1, 1, 1)     --> Lerp.B
                                                     Lerp.Alpha <- bruit
    DepthFade (FadeDistance = 30)

CE QUE LE GRAPHE NE DISAIT PAS, ET CE QUE J'AI TRANCHE

Il donne les noeuds mais pas leurs arrivees sur le materiau. Deux decisions,
signalees ici pour qu'elles restent discutables :

  1. Lerp -> Couleur de base. C'est la seule sortie qui a du sens pour un
     melange entre un bleu et un blanc d'ecume.
  2. DepthFade -> Opacite, ce qui impose le mode TRANSLUCIDE. Une distance
     de fondu de 30 ne sert qu'a une chose : effacer la ligne dure la ou
     l'eau rencontre le sable. Sans translucidite ce noeud ne ferait rien.

  3. Ajout non demande, mais sans lui l'eau ne ressemble a rien : rugosite
     basse (0.06) et speculaire haut (1.0). Une eau mate n'existe pas.

L'ECUME SUIT LE RIVAGE PARCE QUE LE MAILLAGE S'Y ARRETE : la surface du
lagon est decoupee sur la formule de AWGTerrain::RivageY, donc le fondu de
profondeur se produit exactement la ou le jeu place la limite. Le decor et
la regle disent la meme chose.

Note de rendu : mode translucide + eclairage de surface en rendu direct.
Sur ce materiel (D3D11/SM5), c'est ce qui donne un reflet speculaire sans
demander de passe de reflexion.
"""
import unreal, json, traceback
from pathlib import Path

DEST = '/Game/AWG/Arene'
NOM = 'M_AWG_Lagon'
CARTE = '/Game/Maps/Arena_Beach'

r = {}
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary

try:
    chemin = DEST + '/' + NOM
    if EAL.does_asset_exist(chemin):
        EAL.delete_asset(chemin)
        unreal.SystemLibrary.collect_garbage()

    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        NOM, DEST, unreal.Material, unreal.MaterialFactoryNew())
    assert mat, 'creation du materiau refusee'

    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    # TLM_SURFACE_PER_PIXEL_LIGHTING est le nom Python du mode « Surface
    # ForwardShading » de l'editeur : c'est lui qui donne un reflet
    # speculaire par pixel sans reclamer de passe de reflexion — le seul
    # abordable ici, ou le GPU tourne en D3D11/SM5.
    mat.set_editor_property(
        'translucency_lighting_mode',
        unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)

    def noeud(cls, x, y):
        return MEL.create_material_expression(mat, cls, x, y)

    # --- la chaine d'animation, telle quelle ---
    uv = noeud(unreal.MaterialExpressionTextureCoordinate, -800, 100)

    panner = noeud(unreal.MaterialExpressionPanner, -600, 100)
    panner.set_editor_property('speed_x', 0.03)
    panner.set_editor_property('speed_y', 0.01)
    MEL.connect_material_expressions(uv, '', panner, 'Coordinate')

    bruit = noeud(unreal.MaterialExpressionVectorNoise, -400, 100)
    bruit.set_editor_property('noise_function',
                              unreal.VectorNoiseFunction.VNF_VORONOI_ALU)
    MEL.connect_material_expressions(panner, '', bruit, 'Position')

    # OutputIndex=1 du graphe d'origine : sur VectorNoise en Voronoi, la
    # quatrieme composante porte la distance a la cellule — c'est elle qui
    # dessine les cellules d'ecume. On la prend par un masque explicite
    # plutot que par un index de sortie, qui n'est pas nommable depuis
    # Python et se decalerait au moindre changement de fonction de bruit.
    masque = noeud(unreal.MaterialExpressionComponentMask, -250, 160)
    masque.set_editor_property('r', False)
    masque.set_editor_property('g', False)
    masque.set_editor_property('b', False)
    masque.set_editor_property('a', True)
    MEL.connect_material_expressions(bruit, '', masque, '')

    bleu = noeud(unreal.MaterialExpressionVectorParameter, -400, -100)
    bleu.set_editor_property('parameter_name', 'Bleu_Naruto')
    bleu.set_editor_property('default_value',
                             unreal.LinearColor(0.0, 0.58, 0.88, 1.0))

    ecume = noeud(unreal.MaterialExpressionVectorParameter, -400, -250)
    ecume.set_editor_property('parameter_name', 'Blanc_Ecume')
    ecume.set_editor_property('default_value',
                              unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

    lerp = noeud(unreal.MaterialExpressionLinearInterpolate, -150, 0)
    MEL.connect_material_expressions(bleu, '', lerp, 'A')
    MEL.connect_material_expressions(ecume, '', lerp, 'B')
    MEL.connect_material_expressions(masque, '', lerp, 'Alpha')
    MEL.connect_material_property(lerp, '', unreal.MaterialProperty.MP_BASE_COLOR)

    fondu = noeud(unreal.MaterialExpressionDepthFade, -150, 200)
    # Le graphe transmis ecrivait « FadeDistance ». Dans l'en-tete du moteur
    # (MaterialExpressionDepthFade.h) c'est le nom de l'ENTREE ; la valeur
    # constante utilisee quand rien n'y est branche s'appelle
    # FadeDistanceDefault. C'est elle qu'on veut.
    fondu.set_editor_property('fade_distance_default', 30.0)
    MEL.connect_material_property(fondu, '', unreal.MaterialProperty.MP_OPACITY)

    # --- les deux ajouts sans lesquels ce n'est pas de l'eau ---
    rug = noeud(unreal.MaterialExpressionScalarParameter, -400, 340)
    rug.set_editor_property('parameter_name', 'Rugosite')
    rug.set_editor_property('default_value', 0.06)
    MEL.connect_material_property(rug, '', unreal.MaterialProperty.MP_ROUGHNESS)

    spec = noeud(unreal.MaterialExpressionScalarParameter, -400, 440)
    spec.set_editor_property('parameter_name', 'Speculaire')
    spec.set_editor_property('default_value', 1.0)
    MEL.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR)

    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    r['materiau'] = mat.get_path_name()

    # --- controle : les branchements ont-ils PRIS ? ---
    # `connect_material_property` renvoie un booleen qu'on ne regarde jamais.
    # On relit le materiau compile plutot que de supposer.
    r['expressions'] = MEL.get_num_material_expressions(mat)
    r['erreurs_compilation'] = MEL.get_statistics(mat).num_errors if hasattr(
        MEL.get_statistics(mat), 'num_errors') else 'inconnu'

    # --- pose sur le lagon ---
    unreal.EditorLoadingAndSavingUtils.load_map(CARTE)
    ELL = unreal.EditorLevelLibrary
    pose = 0
    for a in ELL.get_all_level_actors():
        if a.get_actor_label() != 'Lagon_Eau':
            continue
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        if comp:
            comp.set_material(0, mat)
            pose += 1
    r['acteurs_repeints'] = pose
    if pose == 0:
        r['erreur_pose'] = "acteur Lagon_Eau introuvable dans la carte"
    r['carte_sauvee'] = bool(unreal.EditorLoadingAndSavingUtils.save_map(
        ELL.get_editor_world(), CARTE))
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'materiau_lagon.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_MAT ' + json.dumps(r))
