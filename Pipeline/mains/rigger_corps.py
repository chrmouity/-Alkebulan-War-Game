# -*- coding: utf-8 -*-
"""Torsions et orteils, poses sur le V5 (qui porte deja les doigts).

DEUX FAMILLES, DEUX BUTS DIFFERENTS

  LES TORSIONS ne servent pas a poser : elles servent a DEFORMER. Un
  avant-bras sans os de torsion se vrille comme une chaussette des que le
  poignet tourne, parce que toute la rotation est absorbee sur une seule
  articulation. Deux os intermediaires repartissent ce roulis le long du
  membre. Elles ne bougent jamais d'elles-memes : c'est le code qui leur
  donnera une fraction du roulis de l'os suivant (voir AWGAnimInstance).

  LES ORTEILS servent a poser : appui, poussee, reception. Le pied est dans
  une sandale ouverte avec cinq orteils modelises (verifie au rendu), donc
  ils peuvent porter des os.

TOUT EST ADDITIF. Chaque nouvel os est ENFANT d'un os existant ; aucun n'est
insere dans une chaine animee. C'est ce qui a donne 0,0000 d'ecart sur les
46 clips lors de l'ajout des doigts, et la meme verification sera rejouee.

LA LECON DE LA PASSE PRECEDENTE EST APPLIQUEE D'EMBLEE : les poids sont
LISSES sur le voisinage a la fin. Chercher les discontinuites une par une
m'a coute cinq iterations pour les mains ; ici on traite la classe tout de
suite.
"""
import sys, json, math, bpy
from mathutils import Vector, Matrix, Euler

def dire(m):
    print("AWG_CRP " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DOSSIER = a[0], a[1]
SORTIE = a[2] if len(a) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
dire("depart : %d os, %d sommets"
     % (len(arm.data.bones), sum(len(o.data.vertices) for o in maillages)))


def axes_propres(points, centre):
    A = [[0.0] * 3 for _ in range(3)]
    for p in points:
        d = p - centre
        for i in range(3):
            for j in range(3):
                A[i][j] += d[i] * d[j]
    V = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    for _ in range(12):
        p_, q_, best = 0, 1, 0.0
        for i in range(3):
            for j in range(i + 1, 3):
                if abs(A[i][j]) > best:
                    best, p_, q_ = abs(A[i][j]), i, j
        if best < 1e-14:
            break
        app, aqq, apq = A[p_][p_], A[q_][q_], A[p_][q_]
        th = 0.5 * math.atan2(2.0 * apq, aqq - app) if abs(aqq - app) > 1e-18 \
            else math.pi / 4.0
        c, s = math.cos(th), math.sin(th)
        for k in range(3):
            akp, akq = A[k][p_], A[k][q_]
            A[k][p_] = c * akp - s * akq
            A[k][q_] = s * akp + c * akq
        for k in range(3):
            apk, aqk = A[p_][k], A[q_][k]
            A[p_][k] = c * apk - s * aqk
            A[q_][k] = s * apk + c * aqk
        for k in range(3):
            vkp, vkq = V[k][p_], V[k][q_]
            V[k][p_] = c * vkp - s * vkq
            V[k][q_] = s * vkp + c * vkq
    vals = [A[i][i] for i in range(3)]
    vecs = [Vector((V[0][i], V[1][i], V[2][i])).normalized() for i in range(3)]
    ordre = sorted(range(3), key=lambda i: -vals[i])
    return [vecs[i] for i in ordre], [vals[i] for i in ordre]


def domines(nom_os):
    out = []
    for o in maillages:
        noms = [g.name for g in o.vertex_groups]
        if nom_os not in noms:
            continue
        cible = noms.index(nom_os)
        for v in o.data.vertices:
            if not v.groups:
                continue
            b = max(v.groups, key=lambda g: g.weight)
            if b.group == cible and b.weight > 0.5:
                out.append((o, v.index, o.matrix_world @ v.co))
    return out


def influences(nom_os):
    out = []
    for o in maillages:
        noms = [g.name for g in o.vertex_groups]
        if nom_os not in noms:
            continue
        cible = noms.index(nom_os)
        for v in o.data.vertices:
            for g in v.groups:
                if g.group == cible and g.weight > 0.001:
                    out.append((o, v.index, o.matrix_world @ v.co))
                    break
    return out


def dist_seg(p, a, b):
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-12:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    return (p - (a + ab * t)).length


# =====================================================================
#  1. LES ORTEILS — meme methode que les doigts, cas plus simple
# =====================================================================
# Pas de pouce a traiter a part : les cinq orteils sont alignes cote a cote.
# Deux articulations par orteil suffisent (proximale et distale) : un
# troisieme os sur un orteil de deux centimetres ne se verrait jamais et
# couterait un os du budget.
ORTEILS = ['Big', 'Long', 'Middle', 'Ring', 'Little']
FRACTIONS_ORTEIL = [0.0, 0.55]
plan_orteils = {}

for nom_pied in [b.name for b in arm.data.bones if 'toebase' in b.name.lower()]:
    trio = domines(nom_pied)
    if len(trio) < 100:
        dire("%s : %d sommets, ignore" % (nom_pied, len(trio)))
        continue
    pts = [t[2] for t in trio]
    centre = sum(pts, Vector((0, 0, 0))) / len(pts)
    axes, vals = axes_propres(pts, centre)
    base_os = arm.matrix_world @ arm.data.bones[nom_pied].head_local
    queue_os = arm.matrix_world @ arm.data.bones[nom_pied].tail_local

    # PAS D'AXES PROPRES POUR UN PIED. La main est une palette plate : ses
    # trois axes se separent nettement (aplatissement mesure 6,4). Un pied
    # est trapu — aplatissement 1,7 — donc les deux derniers axes propres
    # sont interchangeables et l'axe « transversal » tombe au hasard, ce qui
    # projetait les cinq orteils les uns sur les autres.
    # L'anatomie donne mieux, et sans ambiguite : l'axe de l'os va du
    # cou-de-pied vers les orteils, et un personnage debout a le dessus du
    # pied vers le haut du monde.
    longe = (queue_os - base_os).normalized()
    if longe.length < 1e-6 or (centre - base_os).dot(longe) < 0:
        longe = (centre - base_os).normalized()
    haut = Vector((0.0, 0.0, 1.0))
    lateral = haut.cross(longe)
    if lateral.length < 1e-6:
        lateral = Vector((1.0, 0.0, 0.0))
    lateral.normalize()
    normale = longe.cross(lateral).normalized()
    dire("  axes anatomiques (aplatissement propre %.1f, non utilise)"
         % (vals[1] / max(vals[2], 1e-12)))
    proj = [((p - base_os).dot(longe), (p - base_os).dot(lateral),
             (p - base_os).dot(normale), p) for p in pts]
    amin, amax = min(x[0] for x in proj), max(x[0] for x in proj)
    portee = amax - amin
    lmin, lmax = min(x[1] for x in proj), max(x[1] for x in proj)
    dire("%s : %d sommets, portee %.4f, aplatissement %.1f"
         % (nom_pied, len(pts), portee, vals[1] / max(vals[2], 1e-12)))

    CASES = 60

    def case(l):
        return min(max(int((l - lmin) / max(lmax - lmin, 1e-9) * (CASES - 1)),
                       0), CASES - 1)

    distal = [x for x in proj if x[0] >= amin + portee * 0.55]
    hist = [0.0] * CASES
    for x in distal:
        hist[case(x[1])] += 1.0
    for _ in range(3):
        hist = [(hist[max(i - 1, 0)] + hist[i] + hist[min(i + 1, CASES - 1)]) / 3.0
                for i in range(CASES)]
    pic = max(hist) or 1.0
    plages, cur = [], None
    for i, h in enumerate(hist):
        if h > pic * 0.15:
            cur = [i, i] if cur is None else [cur[0], i]
        elif cur is not None:
            plages.append(cur)
            cur = None
    if cur is not None:
        plages.append(cur)
    if not plages:
        continue
    i0, i1 = max(plages, key=lambda p: p[1] - p[0])
    marge = max(3, int((i1 - i0) * 0.10))
    creux = []
    for i in range(i0 + marge, i1 - marge + 1):
        if hist[i] > hist[i - 1] or hist[i] > hist[i + 1]:
            continue
        if hist[i] <= pic * 0.10:
            continue
        g = max(hist[max(i0, i - 5):i] or [0.0])
        d = max(hist[i + 1:min(i1, i + 6)] or [0.0])
        if min(g, d) < pic * 0.50:
            continue
        creux.append((min(g, d) - hist[i], i))
    creux.sort(reverse=True)
    coupes = []
    for _, i in creux:
        if all(abs(i - j) >= max(3, (i1 - i0) // 9) for j in coupes):
            coupes.append(i)
        if len(coupes) == 4:
            break
    coupes.sort()
    profil = ''.join(' ' if h <= 0 else
                     ('.' if h < pic * 0.2 else
                      (':' if h < pic * 0.5 else
                       ('o' if h < pic * 0.8 else '#'))) for h in hist)
    dire("  profil |%s|" % profil)
    dire("  creux : %s (attendu 4)" % coupes)
    if len(coupes) < 4:
        dire("  ATTENTION : %d creux au lieu de 4, orteils non separes" % len(coupes))
        continue

    bandes = [[] for _ in range(5)]
    for x in proj:
        c = case(x[1])
        k = 0
        while k < len(coupes) and c > coupes[k]:
            k += 1
        bandes[min(k, 4)].append(x)
    # LE GROS ORTEIL EST DU COTE INTERNE. Le reperer a la largeur s'est
    # trompe de cote sur le pied droit — « Big » y sortait a 2,87 cm et
    # « Ring » a 5,05, soit l'ordre exactement inverse. La largeur d'une
    # bande depend du decoupage ; la position, non : le gros orteil est
    # toujours celui qui regarde l'autre pied, donc le plus proche du plan
    # sagittal (X = 0, le personnage etant centre sur l'axe du monde).
    ecarts = [abs(sum(x[3].x for x in b) / len(b)) if b else 1e9
              for b in bandes]
    ordre = list(range(5)) if ecarts[0] <= ecarts[-1] else list(range(4, -1, -1))
    dire("  distance au plan sagittal par bande : %s -> gros orteil a %s"
         % (', '.join('%.3f' % e for e in ecarts),
            'gauche' if ordre[0] == 0 else 'droite'))

    chaines = []
    for rang, k in enumerate(ordre):
        bande = bandes[k]
        if len(bande) < 10:
            continue
        av = sorted(x[0] for x in bande)
        pointe = av[int(len(av) * 0.98)]
        # base : la ou la bande cesse d'avoir l'epaisseur d'un orteil
        ref = [x for x in bande if x[0] >= amin + portee * 0.75]
        base = None
        if len(ref) >= 8:
            ep = max(x[2] for x in ref) - min(x[2] for x in ref)
            for kk in range(23, 1, -1):
                a0 = amin + portee * (kk / 24.0)
                a1 = amin + portee * ((kk + 1) / 24.0)
                t = [x for x in bande if a0 <= x[0] < a1]
                if len(t) < 6:
                    continue
                if (max(x[2] for x in t) - min(x[2] for x in t)) > ep * 1.45:
                    base = a1
                    break
        if base is None:
            base = av[int(len(av) * 0.25)]
        longueur = pointe - base
        if longueur < portee * 0.12:
            continue
        seul = [x for x in bande if x[0] >= base] or bande
        lm = sum(x[1] for x in seul) / len(seul)
        nm = sum(x[2] for x in seul) / len(seul)
        arts = [base_os + longe * (base + longueur * f) + lateral * lm + normale * nm
                for f in FRACTIONS_ORTEIL + [1.0]]
        chaines.append((ORTEILS[rang], arts))
        dire("  %-7s base %.4f longueur %.4f" % (ORTEILS[rang], base, longueur))

    plan_orteils[nom_pied] = {
        'chaines': chaines, 'normale': normale, 'portee': portee,
        'origine': base_os, 'poids': influences(nom_pied)}

# =====================================================================
#  2. LES TORSIONS
# =====================================================================
# Deux os par segment, a 40 % et 80 % de sa longueur. Ce sont des ENFANTS
# du segment, pas des maillons d'une chaine : chacun recevra sa propre
# fraction de roulis, et les chainer les ferait se composer.
TORSIONS = []
for cote in ('Left', 'Right'):
    for parent, enfant in ((cote + 'Arm', cote + 'ForeArm'),
                           (cote + 'ForeArm', cote + 'Hand'),
                           (cote + 'UpLeg', cote + 'Leg'),
                           (cote + 'Leg', cote + 'Foot')):
        if parent in arm.data.bones and enfant in arm.data.bones:
            TORSIONS.append((parent, enfant))

plan_torsions = {}
for parent, enfant in TORSIONS:
    b = arm.data.bones[parent]
    tete = arm.matrix_world @ b.head_local
    queue = arm.matrix_world @ b.tail_local
    axe = queue - tete
    if axe.length < 1e-6:
        continue
    plan_torsions[parent] = {
        'tete': tete, 'queue': queue, 'enfant': enfant,
        'poids': influences(parent),
        # LA POSITION DE LA STATION EST AUSSI SA FRACTION DE ROULIS.
        # Une torsion ideale repartit l'angle lineairement le long du
        # membre : rotation(t) = t x angle. Si un os assis a 80 % du
        # segment ne tourne que de 65 % de l'angle, le champ cesse d'etre
        # lineaire et chaque gradient de poids devient du cisaillement —
        # mesure : pic d'etirement x2,11 au poignet contre x1,66 sans
        # torsion du tout, l'inverse du but recherche.
        # Avec des stations a 1/3 et 2/3 et les MEMES fractions de roulis,
        # l'interpolation des poids reproduit exactement rotation(t) = t.a,
        # et le cisaillement residuel est nul par construction.
        'stations': [(0.0, parent),
                     (1.0 / 3.0, parent + 'Twist1'),
                     (2.0 / 3.0, parent + 'Twist2')],
    }
    dire("torsion sur %-14s (vers %s), longueur %.4f"
         % (parent, enfant, axe.length))

# =====================================================================
#  3. CREATION DES OS
# =====================================================================
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
inv = arm.matrix_world.inverted()
crees = []

for nom_pied, d in plan_orteils.items():
    prefixe = nom_pied.replace('ToeBase', '') + 'Toe'
    for nom_orteil, arts in d['chaines']:
        parent = arm.data.edit_bones[nom_pied]
        for i in range(2):
            eb = arm.data.edit_bones.new('%s%s%d' % (prefixe, nom_orteil, i + 1))
            eb.head = inv @ arts[i]
            eb.tail = inv @ arts[i + 1]
            eb.parent = parent
            eb.use_connect = (i > 0)
            eb.align_roll((inv.to_3x3() @ d['normale']).normalized())
            parent = eb
            crees.append(eb.name)

for parent_nom, d in plan_torsions.items():
    pb = arm.data.edit_bones[parent_nom]
    axe = d['queue'] - d['tete']
    for frac, nom in d['stations'][1:]:
        eb = arm.data.edit_bones.new(nom)
        eb.head = inv @ (d['tete'] + axe * frac)
        eb.tail = inv @ (d['tete'] + axe * min(frac + 0.2, 1.0))
        eb.parent = pb          # ENFANT du segment, jamais chaine
        eb.use_connect = False
        eb.roll = pb.roll       # meme roulis que le parent : la torsion se
                                # lit alors comme une rotation pure autour
                                # de l'axe du membre
        crees.append(eb.name)

bpy.ops.object.mode_set(mode='OBJECT')
dire("os crees : %d (%d au total)" % (len(crees), len(arm.data.bones)))

# =====================================================================
#  4. POIDS
# =====================================================================
rapport = {}

# --- orteils : on repartit le poids du ToeBase entre les cinq chaines ---
for nom_pied, d in plan_orteils.items():
    prefixe = nom_pied.replace('ToeBase', '') + 'Toe'
    segments = [('__PIED__', d['origine'],
                 sum((a[0] for _, a in d['chaines']), Vector((0, 0, 0)))
                 / max(len(d['chaines']), 1), '__PIED__')]
    for nom_orteil, arts in d['chaines']:
        for i in range(2):
            segments.append(('%s%s%d' % (prefixe, nom_orteil, i + 1),
                             arts[i], arts[i + 1], nom_orteil))
    for o in maillages:
        for nom, _, _, _ in segments:
            if nom != '__PIED__' and nom not in o.vertex_groups:
                o.vertex_groups.new(name=nom)
    r_int, r_ext = d['portee'] * 0.10, d['portee'] * 0.22
    for o, vi, p in d['poids']:
        gi = o.vertex_groups[nom_pied].index
        v = o.data.vertices[vi]
        w0 = next((g.weight for g in v.groups if g.group == gi), 0.0)
        if w0 <= 0.0:
            continue
        dists = [(max(dist_seg(p, a, b), 1e-5), nom, ch)
                 for nom, a, b, ch in segments]
        cand = [x for x in dists if x[2] != '__PIED__']
        if not cand:
            continue
        pd, _, ch = min(cand)
        if pd >= r_ext:
            continue
        t = min(1.0, max(0.0, (r_ext - pd) / (r_ext - r_int)))
        fondu = t * t * (3.0 - 2.0 * t)
        infl = sorted(((1.0 / (dd ** 4), nom) for dd, nom, c in dists
                       if c == ch or c == '__PIED__'), reverse=True)[:3]
        tot = sum(w for w, _ in infl)
        cede = 0.0
        for w, nom in infl:
            if nom == '__PIED__':
                continue
            part = w0 * (w / tot) * fondu
            if part < 0.002:
                continue
            o.vertex_groups[nom].add([vi], part, 'REPLACE')
            cede += part
        o.vertex_groups[nom_pied].add([vi], max(0.0, w0 - cede), 'REPLACE')

# --- torsions : repartition le long du membre ---
for parent_nom, d in plan_torsions.items():
    axe = d['queue'] - d['tete']
    L2 = axe.length_squared
    noms = [n for _, n in d['stations']]
    for o in maillages:
        for n in noms:
            if n not in o.vertex_groups:
                o.vertex_groups.new(name=n)
    for o, vi, p in d['poids']:
        gi = o.vertex_groups[parent_nom].index
        v = o.data.vertices[vi]
        w0 = next((g.weight for g in v.groups if g.group == gi), 0.0)
        if w0 <= 0.0:
            continue
        t = max(0.0, min(1.0, (p - d['tete']).dot(axe) / L2))
        # interpolation lineaire entre les deux stations qui encadrent t
        st = d['stations']
        parts = {n: 0.0 for _, n in st}
        if t <= st[0][0]:
            parts[st[0][1]] = 1.0
        elif t >= st[-1][0]:
            parts[st[-1][1]] = 1.0
        else:
            for (f0, n0), (f1, n1) in zip(st, st[1:]):
                if f0 <= t <= f1:
                    u = (t - f0) / max(f1 - f0, 1e-9)
                    parts[n0] += 1.0 - u
                    parts[n1] += u
                    break
        # ON ECRIT TOUTES LES STATIONS, Y COMPRIS LES NULLES. En sautant
        # celles a zero, le parent conservait son poids d'origine alors que
        # toute son influence devait passer aux torsions : un sommet se
        # retrouvait a RightUpLeg=0,79 ET RightUpLegTwist2=0,54, somme
        # superieure a 1, et l'arete voisine s'etirait d'un facteur 27.
        # Le lissage ne pouvait rien y faire : il conserve la somme des
        # poids, donc il preservait l'erreur au lieu de la corriger.
        for n, k in parts.items():
            o.vertex_groups[n].add([vi], w0 * k, 'REPLACE')

# =====================================================================
#  5. LISSAGE — applique d'emblee, pas apres cinq iterations
# =====================================================================
groupes_touches = set()
for d in plan_orteils.values():
    for nom_orteil, _ in d['chaines']:
        pass
for nom in crees:
    groupes_touches.add(nom)
for nom_pied in plan_orteils:
    groupes_touches.add(nom_pied)
for parent_nom in plan_torsions:
    groupes_touches.add(parent_nom)

for o in maillages:
    idx = {n: o.vertex_groups[n].index for n in groupes_touches
           if n in o.vertex_groups}
    if len(idx) < 2:
        continue
    concernes = set()
    for d in list(plan_orteils.values()) + list(plan_torsions.values()):
        for oo, vi, _ in d['poids']:
            if oo == o:
                concernes.add(vi)
    concernes = sorted(concernes)
    if not concernes:
        continue
    dedans = set(concernes)
    vois = {vi: [] for vi in concernes}
    for e in o.data.edges:
        i, j = e.vertices
        if i in dedans and j in dedans:
            vois[i].append(j)
            vois[j].append(i)
    W = {}
    for vi in concernes:
        v = o.data.vertices[vi]
        W[vi] = {n: next((g.weight for g in v.groups if g.group == k), 0.0)
                 for n, k in idx.items()}
    totaux = {vi: sum(W[vi].values()) for vi in concernes}
    for _ in range(6):
        nv = {}
        for vi in concernes:
            vs = vois[vi]
            if not vs:
                nv[vi] = W[vi]
                continue
            moy = {n: sum(W[vj][n] for vj in vs) / len(vs) for n in idx}
            nv[vi] = {n: 0.5 * W[vi][n] + 0.5 * moy[n] for n in idx}
        W = nv
    for vi in concernes:
        s = sum(W[vi].values())
        if s <= 1e-6:
            continue
        k = totaux[vi] / s
        for n in idx:
            o.vertex_groups[n].add([vi], W[vi][n] * k, 'REPLACE')
    dire("poids lisses sur %d sommets (%d groupes)" % (len(concernes), len(idx)))

if SORTIE:
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = Euler((0, 0, 0))
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=SORTIE, use_selection=True,
                             object_types={'ARMATURE', 'MESH'},
                             add_leaf_bones=False, bake_anim=False,
                             apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_NONE',
                             mesh_smooth_type='FACE')
    dire("export %s" % SORTIE)

dire("TOTAL %d os" % len(arm.data.bones))
dire("FIN")
