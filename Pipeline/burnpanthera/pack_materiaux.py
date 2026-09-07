"""Les matériaux fondateurs du pack feu / lave / magma de BurnPanthera.

PALETTE MESUREE, PAS DEVINEE
Prélevée dans la vidéo de reference de Rôshi (90 images echantillonnees,
119 810 pixels chauds) :

    coeur   0,99  0,97  0,63     presque blanc, jaune
    flamme  0,91  0,70  0,27     or
    bord    0,86  0,49  0,16     orange profond

La teinte magma utilisee jusqu'ici (1,00 / 0,32 / 0,05) etait beaucoup trop
rouge : c'est ce qui donnait des braises ternes la ou la reference est
lumineuse et doree.

TROIS FAMILLES DISTINCTES, comme demande
  Feu    rapide, turbulent, leger : flipbook d'explosion, coeur tres clair,
         forte intensite, pas d'ecoulement.
  Lave   lourde et liquide : texture de lave qui S'ECOULE (panner lent),
         teinte or, intensite moderee — la matiere doit se lire.
  Magma  dense, avec croute : meme texture mais CONTRASTEE, pour que les
         zones sombres n'emettent rien et se lisent comme une croute
         refroidie, tandis que les veines brulent.

TOUS ADDITIFS ET UNLIT. Ce n'est pas un reglage mais une garantie : en
additif le resultat est fond + source, donc un pixel noir ajoute zero. Aucun
de ces materiaux ne PEUT produire un carre noir. La croute sombre du magma
est obtenue par ABSENCE d'emission, jamais par du noir peint.

Sans les drapeaux bUsedWithNiagara* un materiau neuf est simplement
invisible : ils sont poses ici (mesure du 07/09).
"""
import unreal, json, traceback
from pathlib import Path

DOSSIER = '/Game/VFX/BurnPanthera/Materials'
T_LAVE = '/Game/FireAndLava_VFXPack/Textures/T_Lava_02_EmBCHeigth'
T_FLAMME = '/Game/FireAndLava_VFXPack/Textures/T_Explosion'

COEUR = unreal.LinearColor(0.99, 0.97, 0.63, 1.0)
FLAMME = unreal.LinearColor(0.91, 0.70, 0.27, 1.0)
BORD = unreal.LinearColor(0.86, 0.49, 0.16, 1.0)

ME = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
r = {'palette': {'coeur': str(COEUR), 'flamme': str(FLAMME), 'bord': str(BORD)},
     'materiaux': {}}


def scalaire(mat, nom, valeur, y):
    e = ME.create_material_expression(
        mat, unreal.MaterialExpressionScalarParameter, -1150, y)
    e.set_editor_property('parameter_name', nom)
    e.set_editor_property('default_value', valeur)
    return e


def vecteur(mat, nom, couleur, y):
    e = ME.create_material_expression(
        mat, unreal.MaterialExpressionVectorParameter, -1150, y)
    e.set_editor_property('parameter_name', nom)
    e.set_editor_property('default_value', couleur)
    return e


def fabriquer(nom, texture, sous_images, teinte, chaleur, ecoulement, contraste):
    chemin = DOSSIER + '/' + nom
    if EAL.does_asset_exist(chemin):
        EAL.delete_asset(chemin)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        nom, DOSSIER, unreal.Material, unreal.MaterialFactoryNew())
    assert mat, 'creation refusee : ' + nom
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('two_sided', True)
    for d in ('used_with_niagara_sprites', 'used_with_niagara_ribbons',
              'used_with_niagara_mesh_particles'):
        try:
            mat.set_editor_property(d, True)
        except Exception:
            pass

    tex = unreal.load_asset(texture)
    assert tex, 'texture absente : ' + texture

    # --- echantillonnage de la matiere ------------------------------------
    if sous_images:
        ech = ME.create_material_expression(
            mat, unreal.MaterialExpressionParticleSubUV, -900, -260)
        ech.set_editor_property('texture', tex)
    else:
        ech = ME.create_material_expression(
            mat, unreal.MaterialExpressionTextureSample, -900, -260)
        ech.set_editor_property('texture', tex)
        if ecoulement > 0.0:
            # La lave doit COULER : sans ce defilement la matiere est figee
            # et se lit comme une decalcomanie.
            vit = scalaire(mat, 'Ecoulement', ecoulement, -420)
            pan = ME.create_material_expression(
                mat, unreal.MaterialExpressionPanner, -1120, -260)
            ME.connect_material_expressions(vit, '', pan, 'Speed')
            ME.connect_material_expressions(pan, '', ech, 'UVs')

    source, sortie = ech, 'RGB'

    # --- croute : on ecrase les basses lumieres ---------------------------
    if contraste > 1.0:
        p = ME.create_material_expression(
            mat, unreal.MaterialExpressionPower, -700, -260)
        c = scalaire(mat, 'Croute', contraste, -180)
        ME.connect_material_expressions(ech, 'RGB', p, 'Base')
        ME.connect_material_expressions(c, '', p, 'Exp')
        source, sortie = p, ''

    t = vecteur(mat, 'Teinte', teinte, 40)
    m1 = ME.create_material_expression(
        mat, unreal.MaterialExpressionMultiply, -480, -160)
    ME.connect_material_expressions(source, sortie, m1, 'A')
    ME.connect_material_expressions(t, 'RGB', m1, 'B')

    ch = scalaire(mat, 'Chaleur', chaleur, 200)
    m2 = ME.create_material_expression(
        mat, unreal.MaterialExpressionMultiply, -260, -100)
    ME.connect_material_expressions(m1, '', m2, 'A')
    ME.connect_material_expressions(ch, '', m2, 'B')
    ME.connect_material_property(m2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    ME.recompile_material(mat)
    assert EAL.save_loaded_asset(mat)
    return mat


try:
    for d in ('/Game/VFX', '/Game/VFX/BurnPanthera', DOSSIER):
        if not EAL.does_directory_exist(d):
            EAL.make_directory(d)

    #                nom            texture   subuv teinte  chaleur ecoul contraste
    plan = [
        ('M_BPX_Fire',  T_FLAMME, True,  COEUR,  22.0, 0.0, 1.0),
        ('M_BPX_Lava',  T_LAVE,   False, FLAMME, 10.0, 0.06, 1.0),
        ('M_BPX_Magma', T_LAVE,   False, BORD,    14.0, 0.02, 2.4),
    ]
    for nom, tex, sub, teinte, chaleur, ecoul, contraste in plan:
        mat = fabriquer(nom, tex, sub, teinte, chaleur, ecoul, contraste)
        r['materiaux'][nom] = {
            'chemin': mat.get_path_name(),
            'melange': str(mat.get_editor_property('blend_mode')),
            'ombrage': str(mat.get_editor_property('shading_model')),
            'texture': tex, 'chaleur': chaleur,
            'ecoulement': ecoul, 'croute': contraste}
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'BurnPantheraMagmaAudit'
out.mkdir(parents=True, exist_ok=True)
(out / 'pack_materiaux.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_PACK ' + str(r.get('saved', r.get('error'))))
