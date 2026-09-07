"""Deux defauts designes par Chris en jeu, le 7 septembre.

Ce qu'il a vu, manette en main :
  - le feu rend, mais « comme du chakra rouge a peine visible » ;
  - « la lave est noire » ;
  - « ce qui tombe du ciel est tout noir » ;
  - plus de carres noirs.

DEUX CAUSES, TOUTES DEUX DE MA PASSE ANTI-NOIR

1. J'ai applique un materiau ADDITIF a TOUS les renderers, y compris aux
   MAILLAGES. Un maillage additif portant une texture sombre ne s'ajoute
   presque pas au fond : il devient noir. Les blocs de lave qui tombent du
   ciel sont des mesh particles — c'est exactement ce qu'il decrit.

   L'additif n'est le bon choix que pour les sprites et les rubans, ou la
   matiere est lumineuse par nature. Un maillage doit rester OPAQUE, mais
   UNLIT avec un emissif : il est alors visible, il brille, et il ne peut
   pas etre noir puisque l'emissif est positif. On ajoute un plancher
   d'emission pour que meme la croute la plus sombre garde une braise.

2. Je n'avais corrige la palette que sur les trois materiaux neufs. Les 13
   variantes automatiques etaient restees sur l'ancienne teinte rouge
   (1,00 / 0,38 / 0,10) — d'ou le « chakra rouge ». On leur pose la palette
   relevee dans la video de Rôshi.
"""
import unreal, json, traceback
from pathlib import Path

# palette mesuree sur 90 images de la reference (119 810 pixels chauds)
FLAMME = unreal.LinearColor(0.91, 0.70, 0.27, 1.0)
COEUR = unreal.LinearColor(0.99, 0.97, 0.63, 1.0)
DOSSIER_MESH = '/Game/Fighters/BurnPanthera/VFX/Auto'
T_LAVE = '/Game/FireAndLava_VFXPack/Textures/T_Lava_02_EmBCHeigth'
PREFIXES = ('/Game/AWG/VFX/NS_AWG_FL_', '/Game/VFX/BurnPanthera/',
            '/Game/FX/NS_BurnPanthera_Magma_Base')

ME = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
r = {'reteintes': [], 'meshes': [], 'erreurs': []}


def materiau_mesh():
    """Maillage de lave : OPAQUE et UNLIT, emissif avec plancher.

    Opaque parce qu'un maillage doit avoir de la matiere ; unlit parce que
    l'eclairage du jeu (EV 12) noircit les materiaux du pack ; plancher
    d'emission pour que la croute la plus sombre garde une braise au lieu
    de tomber au noir.
    """
    nom = 'M_BPA_Mesh_Lave'
    chemin = DOSSIER_MESH + '/' + nom
    if EAL.does_asset_exist(chemin):
        EAL.delete_asset(chemin)
        unreal.SystemLibrary.collect_garbage()
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        nom, DOSSIER_MESH, unreal.Material, unreal.MaterialFactoryNew())
    assert mat, 'creation refusee'
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    for d in ('used_with_niagara_sprites', 'used_with_niagara_ribbons',
              'used_with_niagara_mesh_particles'):
        try:
            mat.set_editor_property(d, True)
        except Exception:
            pass

    tex = unreal.load_asset(T_LAVE)
    ech = ME.create_material_expression(
        mat, unreal.MaterialExpressionTextureSample, -900, -200)
    ech.set_editor_property('texture', tex)

    plancher = ME.create_material_expression(
        mat, unreal.MaterialExpressionScalarParameter, -900, 60)
    plancher.set_editor_property('parameter_name', 'Braise')
    plancher.set_editor_property('default_value', 0.18)
    somme = ME.create_material_expression(
        mat, unreal.MaterialExpressionAdd, -680, -140)
    ME.connect_material_expressions(ech, 'RGB', somme, 'A')
    ME.connect_material_expressions(plancher, '', somme, 'B')

    teinte = ME.create_material_expression(
        mat, unreal.MaterialExpressionVectorParameter, -900, 200)
    teinte.set_editor_property('parameter_name', 'TeinteAme')
    teinte.set_editor_property('default_value', FLAMME)
    m1 = ME.create_material_expression(
        mat, unreal.MaterialExpressionMultiply, -460, -100)
    ME.connect_material_expressions(somme, '', m1, 'A')
    ME.connect_material_expressions(teinte, 'RGB', m1, 'B')

    chaleur = ME.create_material_expression(
        mat, unreal.MaterialExpressionScalarParameter, -900, 340)
    chaleur.set_editor_property('parameter_name', 'Chaleur')
    chaleur.set_editor_property('default_value', 4.0)
    m2 = ME.create_material_expression(
        mat, unreal.MaterialExpressionMultiply, -240, -60)
    ME.connect_material_expressions(m1, '', m2, 'A')
    ME.connect_material_expressions(chaleur, '', m2, 'B')
    ME.connect_material_property(m2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    ME.recompile_material(mat)
    assert EAL.save_loaded_asset(mat)
    return mat


try:
    # --- 1. la palette sur toutes les variantes ---------------------------
    for dossier in (DOSSIER_MESH, '/Game/VFX/BurnPanthera/Materials',
                    '/Game/Fighters/BurnPanthera/VFX'):
        if not EAL.does_directory_exist(dossier):
            continue
        for c in EAL.list_assets(dossier, recursive=False):
            m = unreal.load_asset(c.split('.')[0])
            if not isinstance(m, unreal.Material):
                continue
            touche = False
            for o in unreal.ObjectIterator():
                try:
                    if o.get_class().get_name() != 'MaterialExpressionVectorParameter':
                        continue
                    if o.get_outer() != m:
                        continue
                    if str(o.get_editor_property('parameter_name')) not in (
                            'TeinteAme', 'Teinte'):
                        continue
                except Exception:
                    continue
                o.set_editor_property('default_value', FLAMME)
                touche = True
            if touche:
                ME.recompile_material(m)
                EAL.save_loaded_asset(m)
                r['reteintes'].append(m.get_name())

    # --- 2. les maillages sortent de l'additif ---------------------------
    # ObjectIterator ne voit que ce qui est CHARGE : sans ce prechargement
    # la boucle ne trouvait aucun renderer (mesure : 0 maillage).
    charges = 0
    for dossier in ('/Game/AWG/VFX', '/Game/VFX/BurnPanthera/Fire',
                    '/Game/VFX/BurnPanthera/Lava', '/Game/VFX/BurnPanthera/Magma',
                    '/Game/FX'):
        if not EAL.does_directory_exist(dossier):
            continue
        for c in EAL.list_assets(dossier, recursive=False):
            court = c.split('.')[0]
            if 'NS_' not in court:
                continue
            if unreal.load_asset(court):
                charges += 1
    r['systemes_charges'] = charges

    mesh_mat = materiau_mesh()
    a_sauver = set()
    for o in unreal.ObjectIterator():
        try:
            cls = o.get_class().get_name()
            if 'MeshRendererProperties' not in cls:
                continue
            p = o.get_path_name()
        except Exception:
            continue
        if not any(p.startswith(x) for x in PREFIXES):
            continue
        try:
            o.set_editor_property('material', mesh_mat)
            r['meshes'].append(p.split(':')[-1][:60])
            a_sauver.add(p.split('.')[0] if '.' in p.split(':')[0] else p.split(':')[0])
        except Exception as e:
            # certains renderers de maillage exposent une LISTE de materiaux
            try:
                o.set_editor_property('mesh_renderer_material_overrides', [])
                r['erreurs'].append('%s : %s' % (cls, repr(e)[:60]))
            except Exception:
                r['erreurs'].append('%s : %s' % (cls, repr(e)[:60]))
    for chemin in a_sauver:
        s = unreal.load_asset(chemin)
        if s:
            EAL.save_loaded_asset(s)
    r['systemes_sauves'] = sorted(a_sauver)
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'BurnPantheraMagmaAudit'
out.mkdir(parents=True, exist_ok=True)
(out / 'mesh_teinte.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_MESHTEINTE %s reteintes, %s maillages'
                   % (len(r['reteintes']), len(r['meshes'])))
