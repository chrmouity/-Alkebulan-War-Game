# -*- coding: utf-8 -*-
"""AUDIT EN LECTURE SEULE de CR_BurnPantheraV2.

Aucune ecriture. L'editeur de Chris est ouvert et verrouille les assets ;
et surtout, la consigne est d'auditer avant de toucher.

CE QU'ON CHERCHE, DANS L'ORDRE D'IMPORTANCE

  1. Sur quel maillage/squelette le rig est-il construit ? Le rig s'appelle
     V2 alors que le personnage joue desormais le V5. Si la hierarchie du
     rig ne correspond plus au squelette joue, tout le reste est sans objet.
  2. Les transformations INITIALES des controles. La deformation observee
     quand on met Z=20 sur LeftKnee_PV_ctrl vient forcement de la geometrie
     de la chaine ; il faut donc les positions reelles de la hanche, du
     genou et de la cheville pour calculer ou DOIT se trouver le pole.
  3. Les noeuds du graphe et leur ordre d'execution, pour reperer les
     doubles ecritures (Set Transform apres le solveur IK).

Le script est defensif : l'API RigVM change entre versions, on rapporte ce
qu'on trouve plutot que de supposer des noms de methodes.
"""
import unreal, json, traceback
from pathlib import Path

CR = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'
r = {}


def essayer(nom, f, defaut=None):
    try:
        return f()
    except Exception as ex:
        r.setdefault('api_indisponible', {})[nom] = str(ex)[:140]
        return defaut


try:
    bp = unreal.EditorAssetLibrary.load_asset(CR)
    assert bp, 'Control Rig introuvable'
    r['asset'] = bp.get_path_name()
    r['classe'] = bp.get_class().get_name()

    # --- 1. sur quoi ce rig est-il construit ? ---
    for prop in ('preview_skeletal_mesh', 'source_hierarchy_import',
                 'preview_mesh'):
        v = essayer('prop_' + prop, lambda p=prop: bp.get_editor_property(p))
        if v is not None:
            r['maillage_' + prop] = str(v.get_path_name()) \
                if hasattr(v, 'get_path_name') else str(v)

    # --- 2. la hierarchie du rig ---
    hier = essayer('get_hierarchy', lambda: bp.get_hierarchy())
    if hier is None:
        hier = essayer('hierarchy_prop',
                       lambda: bp.get_editor_property('hierarchy'))
    r['hierarchie_lue'] = hier is not None

    if hier is not None:
        cles = essayer('get_all_keys', lambda: list(hier.get_all_keys()), [])
        os_liste, ctrl_liste, autres = [], [], []
        for k in cles:
            t = str(k.type)
            n = str(k.name)
            if 'BONE' in t.upper():
                os_liste.append((n, k))
            elif 'CONTROL' in t.upper():
                ctrl_liste.append((n, k))
            else:
                autres.append((n, t))
        r['nb_os'] = len(os_liste)
        r['nb_controles'] = len(ctrl_liste)
        r['nb_autres'] = len(autres)
        r['controles'] = sorted(n for n, _ in ctrl_liste)
        r['os'] = sorted(n for n, _ in os_liste)

        # --- 3. LA GEOMETRIE DE LA JAMBE GAUCHE ---
        # C'est elle qui donne la bonne position du pole vector. On prend les
        # transformations INITIALES (pose de reference), pas les courantes :
        # les courantes portent deja le Z=20 fautif.
        def initiale(nom, type_cle):
            for n, k in (os_liste if type_cle == 'os' else ctrl_liste):
                if n.lower() == nom.lower():
                    tr = essayer('init_' + nom,
                                 lambda kk=k: hier.get_initial_global_transform(kk))
                    if tr is None:
                        tr = essayer('glob_' + nom,
                                     lambda kk=k: hier.get_global_transform(kk))
                    if tr is not None:
                        p = tr.translation
                        return [round(p.x, 4), round(p.y, 4), round(p.z, 4)]
            return None

        geo = {}
        for nom in ('LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase',
                    'RightUpLeg', 'RightLeg', 'RightFoot',
                    'LeftArm', 'LeftForeArm', 'LeftHand',
                    'RightArm', 'RightForeArm', 'RightHand', 'Hips'):
            p = initiale(nom, 'os')
            if p:
                geo[nom] = p
        r['os_positions_initiales'] = geo

        gc = {}
        for n, k in ctrl_liste:
            tr = essayer('ctrl_init_' + n,
                         lambda kk=k: hier.get_initial_global_transform(kk))
            cur = essayer('ctrl_cur_' + n,
                          lambda kk=k: hier.get_global_transform(kk))
            e = {}
            if tr is not None:
                p = tr.translation
                e['initiale'] = [round(p.x, 4), round(p.y, 4), round(p.z, 4)]
            if cur is not None:
                p = cur.translation
                e['courante'] = [round(p.x, 4), round(p.y, 4), round(p.z, 4)]
            gc[n] = e
        r['controles_transformations'] = gc

    # --- 4. le graphe ---
    modeles = essayer('get_all_models', lambda: list(bp.get_all_models()), [])
    if not modeles:
        m = essayer('get_model', lambda: bp.get_model())
        modeles = [m] if m else []
    r['nb_graphes'] = len(modeles)
    graphes = []
    for g in modeles:
        noeuds = essayer('get_nodes', lambda gg=g: list(gg.get_nodes()), [])
        par_type = {}
        details = []
        for n in noeuds:
            nom_n = essayer('node_name', lambda nn=n: str(nn.get_node_title()),
                            '?')
            cls = n.get_class().get_name()
            par_type[cls] = par_type.get(cls, 0) + 1
            details.append(nom_n)
        graphes.append({
            'nom': essayer('graph_name', lambda gg=g: str(gg.get_node_path()),
                           '?'),
            'nb_noeuds': len(noeuds),
            'par_classe': par_type,
            'titres': sorted(set(details)),
        })
    r['graphes'] = graphes
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])

out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
out.mkdir(parents=True, exist_ok=True)
(out / 'controlrig.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
unreal.log_warning('AWG_CR os=%s controles=%s graphes=%s'
                   % (r.get('nb_os'), r.get('nb_controles'), r.get('nb_graphes')))
