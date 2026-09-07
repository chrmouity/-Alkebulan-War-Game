"""Que contient exactement la base Niagara creee a la main par Chris ?

On ne suppose rien : on liste les emetteurs, leurs renderers, leurs modules
et tout ce que l'API expose pour les modifier. C'est cet inventaire qui
decide de ce qui est constructible par script et de ce qui devra passer par
l'editeur.
"""
import unreal, json, traceback
from pathlib import Path

BASE = '/Game/FX/NS_BurnPanthera_Magma_Base'
out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'BurnPantheraMagmaAudit'
out.mkdir(parents=True, exist_ok=True)
r = {'systeme': BASE}

try:
    s = unreal.load_asset(BASE)
    r['charge'] = bool(s)
    if s:
        r['classe'] = s.get_class().get_name()
        # ce que l'API expose sur le systeme lui-meme
        r['api_systeme'] = [n for n in dir(s) if not n.startswith('_')
                            and any(k in n.lower() for k in
                                    ('emitter', 'handle', 'compile', 'param',
                                     'expose', 'user', 'variable'))]

    # tout objet Niagara appartenant a ce systeme
    objets = []
    for o in unreal.ObjectIterator():
        try:
            p = o.get_path_name()
            if BASE not in p:
                continue
            cls = o.get_class().get_name()
        except Exception:
            continue
        d = {'classe': cls, 'chemin': p.split('.', 1)[-1]}
        if 'RendererProperties' in cls:
            try:
                m = o.get_editor_property('material')
                d['materiau'] = m.get_path_name() if m else None
            except Exception:
                pass
            d['proprietes'] = [n for n in dir(o) if not n.startswith('_')][:40]
        objets.append(d)
    r['objets'] = objets
    r['nb_objets'] = len(objets)
    r['emetteurs'] = [o for o in objets if o['classe'] in
                      ('NiagaraEmitter', 'VersionedNiagaraEmitterData')]
    r['renderers'] = [o for o in objets if 'RendererProperties' in o['classe']]

    # l'API permet-elle d'ajouter un renderer ou un emetteur ?
    r['pistes_api'] = {
        'NiagaraSystem': [n for n in dir(unreal.NiagaraSystem)
                          if not n.startswith('_')],
        'classes_renderer': [n for n in dir(unreal)
                             if 'NiagaraRibbonRenderer' in n
                             or 'NiagaraSpriteRenderer' in n
                             or 'NiagaraMeshRenderer' in n],
        'utilitaires': [n for n in dir(unreal)
                        if 'Niagara' in n and ('Script' in n or 'Clipboard' in n
                                               or 'Editor' in n)],
    }
except Exception:
    r['erreur'] = traceback.format_exc()
    unreal.log_error(r['erreur'])

(out / 'base_magma.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_BASE %s objets' % r.get('nb_objets'))
