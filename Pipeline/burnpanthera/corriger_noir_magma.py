"""Le carre noir du ruban magma : cause identifiee, pas contournee.

Constat (capture magma_Poing1.png du 07/09 10:33, echelle portee a 0,8) :
un grand quadrilatere NOIR sort de sa main. Le ruban n'y est pour rien —
il est deja Additif/Unlit depuis la variante d'Astra, et un additif ne peut
pas noircir l'image.

Inspection des CINQ renderers de son systeme (renderers.json) :

  Trail_0      ruban   ADDITIF / UNLIT        M_BP_MagmaLimbTrail   -> sain
  Fire001_0    sprite  MASKED  / UNLIT        M_Fire, MI_Fire       -> sain
  Debris_4     sprite  MASKED  / DEFAULT_LIT  MI_stone_Sprites      -> SUSPECT
  Splashes02_2 sprite  MASKED  / DEFAULT_LIT  MI_Splash (emissive .05) -> SUSPECT

Les deux suspects sont des sprites ECLAIRES d'un pack autore pour une autre
exposition : c'est le profil qui a deja produit tous les carres noirs de ce
projet (regle verrouillee du 07/08 : EV 12, packs autores pour EV 15,8).
Un sprite masque + eclaire dont le masque ne prend pas rend un quad opaque
presque noir.

On ne touche PAS au pack d'origine : seule SA copie est modifiee. Le drapeau
d'activation d'un renderer n'est pas expose au script dans cette version ;
on REPOINTE donc les deux sprites eclaires vers son materiau additif/unlit,
celui du ruban. Un additif ne peut jamais noircir l'image, et les eclats
deviennent des braises magma — ce que la fiche de personnage demande.
"""
import unreal, json, traceback
from pathlib import Path

SYS = '/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail'
SAIN = '/Game/Fighters/BurnPanthera/VFX/M_BP_MagmaLimbTrail'
# les deux renderers eclaires, designes par le materiau qu'ils portent
A_CORRIGER = ('MI_stone_Sprites', 'MI_Splash')
r = {'systeme': SYS, 'materiau_sain': SAIN, 'renderers': []}

try:
    s = unreal.load_asset(SYS)
    assert s, 'systeme introuvable'
    sain = unreal.load_asset(SAIN)
    assert sain, 'materiau additif introuvable'
    touches = 0
    for o in unreal.ObjectIterator():
        try:
            if 'RendererProperties' not in o.get_class().get_name():
                continue
            p = o.get_path_name()
            if SYS not in p:
                continue
        except Exception:
            continue
        try:
            m = o.get_editor_property('material')
        except Exception:
            m = None
        nom_mat = m.get_name() if m else ''
        corrige = False
        if nom_mat in A_CORRIGER:
            o.set_editor_property('material', sain)
            corrige = True
            touches += 1
        r['renderers'].append({'renderer': p.split('.', 1)[-1],
                               'materiau_avant': nom_mat,
                               'repointe': corrige})
    assert touches == len(A_CORRIGER), \
        'attendu %d corrections, obtenu %d' % (len(A_CORRIGER), touches)
    assert unreal.EditorAssetLibrary.save_loaded_asset(s)
    r['saved'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

Path(r'C:\Dev\Unreal Projects\Alkebulan_War_Game\Saved\BurnPantheraMagmaAudit'
     r'\noir.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_NOIR ' + json.dumps(r.get('saved', r.get('error', ''))))
