"""Passe anti-noir sur TOUS les effets de lave de BurnPanthera.

Ce qui declenche cette passe : la capture du vrai combat (combat_reel.png du
07/09, chaine fatale reelle) montre une masse sombre sur les combattants et
des DIZAINES de carres noirs qui volent. Le carre noir n'avait donc ete
elimine que sur sa trainee de membre ; il est intact partout ailleurs.

Le mecanisme est connu et mesure : les materiaux du pack sont MASKED ou
OPAQUE et souvent DEFAULT_LIT, avec des textures dont le fond est opaque.
Sous l'exposition verrouillee du jeu (EV 12), un tel quad rend noir.

La correction est la meme que celle qui a marche sur la trainee, et elle est
structurelle : chaque materiau fautif est remplace par une variante ADDITIVE
et UNLIT construite avec SA PROPRE TEXTURE. En additif le resultat est
fond + source : un pixel noir ajoute zero, donc le fond opaque devient
inoffensif et la matiere de la texture est conservee. Un tel materiau ne
PEUT pas noircir l'image.

Portee volontairement limitee aux systemes FL_ (feu et lave), qui sont ceux
de BurnPanthera : Meyo (MW_) et Panthere Nebuleuse (W_) ne sont pas touches.
Les variantes sont ecrites sous son dossier ; les materiaux d'origine du pack
ne sont jamais modifies.
"""
import unreal, json, traceback
from pathlib import Path

DOSSIER_VAR = '/Game/Fighters/BurnPanthera/VFX/Auto'
PREFIXE = '/Game/AWG/VFX/NS_AWG_FL_'
ADDITIF = unreal.BlendMode.BLEND_ADDITIVE
UNLIT = unreal.MaterialShadingModel.MSM_UNLIT
MAGMA = unreal.LinearColor(1.0, 0.38, 0.10, 1.0)
CHALEUR = 6.0
ME = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
r = {'systemes': {}, 'variantes': {}, 'convertis': 0, 'deja_sains': 0}
variantes = {}


def texture_de(base):
    """La texture principale d'un materiau : on garde SA matiere."""
    trouvees = []
    for o in unreal.ObjectIterator():
        try:
            if not o.get_class().get_name().startswith('MaterialExpressionTexture'):
                continue
            if o.get_outer() != base:
                continue
            t = o.get_editor_property('texture')
        except Exception:
            continue
        if t:
            trouvees.append(t)
    return trouvees[0] if trouvees else None


def variante(base, sprite):
    """Variante additive/unlit d'un materiau, construite avec sa texture."""
    cle = base.get_name() + ('_S' if sprite else '_R')
    if cle in variantes:
        return variantes[cle]
    nom = 'M_BPA_' + cle
    chemin = DOSSIER_VAR + '/' + nom
    if EAL.does_asset_exist(chemin):
        EAL.delete_asset(chemin)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        nom, DOSSIER_VAR, unreal.Material, unreal.MaterialFactoryNew())
    assert mat, 'creation refusee : ' + nom
    mat.set_editor_property('blend_mode', ADDITIF)
    mat.set_editor_property('shading_model', UNLIT)
    mat.set_editor_property('two_sided', True)
    # Sans ces drapeaux le materiau est simplement invisible (mesure du 07/09)
    for d in ('used_with_niagara_sprites', 'used_with_niagara_ribbons',
              'used_with_niagara_mesh_particles'):
        try:
            mat.set_editor_property(d, True)
        except Exception:
            pass

    tex = texture_de(base)
    teinte = ME.create_material_expression(
        mat, unreal.MaterialExpressionVectorParameter, -900, 40)
    teinte.set_editor_property('parameter_name', 'TeinteAme')
    teinte.set_editor_property('default_value', MAGMA)
    chaleur = ME.create_material_expression(
        mat, unreal.MaterialExpressionScalarParameter, -900, 200)
    chaleur.set_editor_property('parameter_name', 'Chaleur')
    chaleur.set_editor_property('default_value', CHALEUR)

    source = teinte
    sortie = 'RGB'
    if tex:
        ech = ME.create_material_expression(
            mat, (unreal.MaterialExpressionParticleSubUV if sprite
                  else unreal.MaterialExpressionTextureSample), -900, -200)
        ech.set_editor_property('texture', tex)
        m0 = ME.create_material_expression(
            mat, unreal.MaterialExpressionMultiply, -620, -80)
        ME.connect_material_expressions(ech, 'RGB', m0, 'A')
        ME.connect_material_expressions(teinte, 'RGB', m0, 'B')
        source, sortie = m0, ''

    fin = ME.create_material_expression(
        mat, unreal.MaterialExpressionMultiply, -380, -40)
    ME.connect_material_expressions(source, sortie, fin, 'A')
    ME.connect_material_expressions(chaleur, '', fin, 'B')
    ME.connect_material_property(fin, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    ME.recompile_material(mat)
    assert EAL.save_loaded_asset(mat)
    variantes[cle] = mat
    r['variantes'][nom] = {'origine': base.get_path_name(),
                           'texture': tex.get_path_name() if tex else None}
    return mat


try:
    if not EAL.does_directory_exist(DOSSIER_VAR):
        EAL.make_directory(DOSSIER_VAR)
    systemes = [c.split('.')[0] for c in EAL.list_assets('/Game/AWG/VFX', recursive=False)
                if c.split('.')[0].startswith(PREFIXE)]
    charges = [unreal.load_asset(c) for c in systemes]
    charges = [s for s in charges if s]
    r['nb_systemes'] = len(charges)

    a_sauver = set()
    for o in unreal.ObjectIterator():
        try:
            cls = o.get_class().get_name()
            if 'RendererProperties' not in cls:
                continue
            p = o.get_path_name()
            if not p.startswith(PREFIXE):
                continue
            m = o.get_editor_property('material')
        except Exception:
            continue
        if not m:
            continue
        base = m
        try:
            while isinstance(base, unreal.MaterialInstance):
                base = base.get_editor_property('parent')
        except Exception:
            base = None
        if not base:
            continue
        try:
            melange = base.get_editor_property('blend_mode')
            ombrage = base.get_editor_property('shading_model')
        except Exception:
            continue
        sys_nom = p.split(':')[0].split('/')[-1]
        fiche = r['systemes'].setdefault(sys_nom, {'sains': 0, 'convertis': []})
        if melange == ADDITIF and ombrage == UNLIT:
            fiche['sains'] += 1
            r['deja_sains'] += 1
            continue
        # fautif : masque/opaque ou eclaire -> variante additive unlit
        nouveau = variante(base, 'Sprite' in cls)
        o.set_editor_property('material', nouveau)
        fiche['convertis'].append({'renderer': cls, 'avant': base.get_name(),
                                   'melange': str(melange), 'ombrage': str(ombrage)})
        r['convertis'] += 1
        a_sauver.add(p.split(':')[0])

    for chemin in a_sauver:
        s = unreal.load_asset(chemin)
        if s:
            EAL.save_loaded_asset(s)
    r['systemes_sauves'] = sorted(a_sauver)
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

Path(r'C:\Dev\Unreal Projects\Alkebulan_War_Game\Saved\BurnPantheraMagmaAudit'
     r'\anti_noir.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_ANTINOIR convertis=%s sains=%s'
                   % (r.get('convertis'), r.get('deja_sains')))
