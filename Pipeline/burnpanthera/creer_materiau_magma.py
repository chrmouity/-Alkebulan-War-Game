"""Les materiaux magma de BurnPanthera — les siens, pas ceux d'un pack.

POURQUOI (bissection du 07/09, captures Saved/BurnPantheraMagmaAudit) :

  - Le carre noir d'un metre devant elle venait des sprites M_Fire / MI_Fire
    du pack FIRE AND LAVA. Ils sont masques et unlit, mais leur flipbook
    T_Explosion a un FOND OPAQUE : en 5.7 le masque ne coupe pas et on
    obtient une carte noire. Meme panne que MW_Hit ecarte des impacts en
    aout.
  - Une fois ces sprites neutralises, plus rien n'etait visible : le ruban
    repris du pack n'emet quasiment pas a EV 12.

LA SOLUTION, ET POURQUOI ELLE TIENT :

  En melange ADDITIF, le resultat est fond + source. Un pixel noir ajoute
  donc ZERO : le fond opaque du flipbook devient inoffensif AU LIEU d'etre
  un carre noir. On peut ainsi reutiliser les textures du pack autorise —
  celles qui donnent a la lave sa vraie matiere — sans leur defaut.

  Additif + unlit : aucun de ces materiaux ne PEUT noircir l'image. Ce n'est
  pas un reglage a surveiller, c'est structurel.

Deux materiaux, parce que deux geometries :
  M_BP_MagmaRibbon — la trainee du membre (ruban) : texture de lave.
  M_BP_MagmaEmber  — braises et eclats (sprites) : flipbook d'explosion,
                     echantillonne en SubUV pour suivre l'animation.

Parametres exposes sur les deux : TeinteAme (couleur du coeur), Chaleur
(intensite emissive, calibree pour l'exposition EV 12 verrouillee).
"""
import unreal, json, traceback
from pathlib import Path

DOSSIER = '/Game/Fighters/BurnPanthera/VFX'
SYS = DOSSIER + '/NS_BP_MagmaLimbTrail'
T_LAVE = '/Game/FireAndLava_VFXPack/Textures/T_Lava_02_EmBCHeigth'
T_FLAMME = '/Game/FireAndLava_VFXPack/Textures/T_Explosion'
MAGMA = unreal.LinearColor(1.0, 0.32, 0.05, 1.0)
CHALEUR = 60.0   # 14 rendait une lueur a peine lisible (capture 07/09 09:10)
ME = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
r = {}


def fabriquer(nom, chemin_texture, sous_images):
    """Materiau additif unlit : texture x teinte x chaleur -> emissif."""
    chemin = DOSSIER + '/' + nom
    if EAL.does_asset_exist(chemin):
        EAL.delete_asset(chemin)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        nom, DOSSIER, unreal.Material, unreal.MaterialFactoryNew())
    assert mat, 'creation refusee : ' + nom
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('two_sided', True)
    # SANS CES DRAPEAUX, RIEN NE S'AFFICHE. Un materiau neuf n'est autorise
    # pour aucun type de rendu : le journal PIE du 07/09 le disait mot pour
    # mot ("needed to have new flag set bUsedWithNiagaraRibbons"). Unreal les
    # pose a la volee en jeu, mais sans les enregistrer — donc invisible a
    # chaque lancement tant qu'ils ne sont pas dans l'asset.
    for drapeau in ('used_with_niagara_sprites', 'used_with_niagara_ribbons',
                    'used_with_niagara_mesh_particles'):
        try:
            mat.set_editor_property(drapeau, True)
        except Exception as e:
            r.setdefault('drapeaux_refuses', []).append(drapeau + ' ' + repr(e))

    tex = unreal.load_asset(chemin_texture)
    assert tex, 'texture absente : ' + chemin_texture
    if sous_images:
        # SubUV : le sprite suit les images du flipbook tout seul
        ech = ME.create_material_expression(
            mat, unreal.MaterialExpressionParticleSubUV, -900, -200)
    else:
        ech = ME.create_material_expression(
            mat, unreal.MaterialExpressionTextureSample, -900, -200)
    ech.set_editor_property('texture', tex)

    teinte = ME.create_material_expression(
        mat, unreal.MaterialExpressionVectorParameter, -900, 40)
    teinte.set_editor_property('parameter_name', 'TeinteAme')
    teinte.set_editor_property('default_value', MAGMA)

    chaleur = ME.create_material_expression(
        mat, unreal.MaterialExpressionScalarParameter, -900, 200)
    chaleur.set_editor_property('parameter_name', 'Chaleur')
    chaleur.set_editor_property('default_value', CHALEUR)

    m1 = ME.create_material_expression(
        mat, unreal.MaterialExpressionMultiply, -600, -80)
    ME.connect_material_expressions(ech, 'RGB', m1, 'A')
    ME.connect_material_expressions(teinte, 'RGB', m1, 'B')

    m2 = ME.create_material_expression(
        mat, unreal.MaterialExpressionMultiply, -380, -40)
    ME.connect_material_expressions(m1, '', m2, 'A')
    ME.connect_material_expressions(chaleur, '', m2, 'B')
    ME.connect_material_property(m2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    ME.recompile_material(mat)
    assert EAL.save_loaded_asset(mat)
    return mat


try:
    ruban = fabriquer('M_BP_MagmaRibbon', T_LAVE, False)
    braise = fabriquer('M_BP_MagmaEmber', T_FLAMME, True)
    r['materiaux'] = {'ruban': ruban.get_path_name(),
                      'braise': braise.get_path_name(),
                      'melange': str(ruban.get_editor_property('blend_mode')),
                      'ombrage': str(ruban.get_editor_property('shading_model'))}

    s = unreal.load_asset(SYS)
    assert s, 'systeme introuvable'
    poses, refuses = [], []
    for o in unreal.ObjectIterator():
        try:
            if 'RendererProperties' not in o.get_class().get_name():
                continue
            p = o.get_path_name()
            if SYS not in p:
                continue
        except Exception:
            continue
        # garde-fou : on n'ecrit QUE dans sa copie, jamais dans le pack
        if not p.startswith(DOSSIER + '/'):
            refuses.append(p)
            continue
        est_ruban = 'Ribbon' in o.get_class().get_name()
        o.set_editor_property('material', ruban if est_ruban else braise)
        poses.append((p.split('.', 1)[-1], 'ruban' if est_ruban else 'braise'))
    r['refuses'] = refuses
    r['renderers'] = poses
    assert len(poses) >= 5, 'attendu au moins 5 renderers, vu %d' % len(poses)
    assert EAL.save_loaded_asset(s)
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

Path(r'C:\Dev\Unreal Projects\Alkebulan_War_Game\Saved\BurnPantheraMagmaAudit'
     r'\materiau.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_MATERIAU ' + str(r.get('saved', r.get('error'))))
