# -*- coding: utf-8 -*-
"""Pose les os des doigts DANS l'armature, les pondere, et ferme le poing.

CE QUE FAIT CE SCRIPT

  1. Retrouve les cinq chaines de chaque main a partir de la geometrie
     (methode validee au rendu : axes propres par Jacobi, metacarpo-
     phalangienne mesuree a l'epaisseur, pouce trouve au debordement).
  2. Cree 30 os dans l'armature existante, enfants de LeftHand/RightHand.
     Aucun os existant n'est touche : ni son nom, ni son parent, ni sa
     matrice de repos. Les 11 clips restent donc valides — c'est le seul
     type d'ajout qui garantit cela sans reecrire les pistes.
  3. REDISTRIBUE les poids. On ne relance pas une ponderation automatique
     du personnage (elle detruirait la chevelure et le visage) : on ne
     touche QUE la part de poids qui etait sur l'os de main, et on la
     repartit entre la paume et les segments de doigts. Le fondu avec
     l'avant-bras au poignet est ainsi preserve intact.
  4. FERME LE POING et rend l'image. Un os bien place mais mal pondere
     dechire la chair ; seule une pose extreme le montre. C'est le test
     d'acceptation, pas une illustration.

CONVENTION DE NOMMAGE : celle du squelette existant (Mixamo), donc
LeftHandIndex1..3, LeftHandThumb1..3, etc. Un nommage etranger obligerait
a traduire dans le Control Rig et dans le C++.
"""
import sys, json, math, bpy
from mathutils import Vector, Matrix, Euler

def dire(m):
    print("AWG_RIG " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DOSSIER = a[0], a[1]
SORTIE_FBX = a[2] if len(a) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
if SRC.lower().endswith(('.glb', '.gltf')):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.import_scene.fbx(filepath=SRC)

arm = next((o for o in bpy.context.scene.objects if o.type == 'ARMATURE'), None)
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert arm and maillages

DOIGTS_LONGS = ['Index', 'Middle', 'Ring', 'Pinky']
FRACTIONS = [0.0, 0.45, 0.75]          # proximale 45 %, intermediaire 30 %
FRACTIONS_POUCE = [0.0, 0.38, 0.70]    # metacarpien puis deux phalanges


# ------------------------------------------------------------- Jacobi 3x3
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
        theta = 0.5 * math.atan2(2.0 * apq, aqq - app) if abs(aqq - app) > 1e-18 \
            else math.pi / 4.0
        c, s = math.cos(theta), math.sin(theta)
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


def sommets_domines(nom_os):
    """Les sommets que cet os DOMINE (poids majoritaire > 0,5).
    Sert a lire la FORME de la main : on veut le nuage propre, sans la zone
    de fondu avec l'avant-bras qui tirerait les axes principaux."""
    out = []
    for o in maillages:
        noms = [g.name for g in o.vertex_groups]
        if nom_os not in noms:
            continue
        cible = noms.index(nom_os)
        for v in o.data.vertices:
            if not v.groups:
                continue
            meilleur = max(v.groups, key=lambda g: g.weight)
            if meilleur.group == cible and meilleur.weight > 0.5:
                out.append((o, v.index, o.matrix_world @ v.co))
    return out


def sommets_influences(nom_os):
    """Tous les sommets que cet os influence, MEME FAIBLEMENT.

    C'est l'ensemble a repondérer, et la nuance est ce qui fait la
    difference entre une main qui se ferme et une main qui se dechire : en
    ne traitant que les sommets DOMINES, ceux dont le poids de main valait
    0,4 gardaient leurs anciennes influences, ne s'enroulaient pas, et
    leurs triangles s'etiraient jusqu'a leurs voisins plies — d'ou la
    membrane noire vue au poing ferme.
    On ne redistribue de toute facon QUE la part de poids qui etait sur la
    main : les autres influences du sommet ne sont jamais touchees.
    """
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


# =====================================================================
#  1. TROUVER LES CHAINES
# =====================================================================
plan = {}
for nom_main in [b.name for b in arm.data.bones if 'hand' in b.name.lower()]:
    trio = sommets_domines(nom_main)
    if len(trio) < 100:
        continue
    pts = [t[2] for t in trio]
    centre = Vector((0, 0, 0))
    for p in pts:
        centre += p
    centre /= len(pts)
    axes, vals = axes_propres(pts, centre)
    longe, lateral, normale = axes
    poignet = arm.matrix_world @ arm.data.bones[nom_main].head_local
    if (centre - poignet).dot(longe) < 0:
        longe = -longe

    proj = [((p - poignet).dot(longe), (p - poignet).dot(lateral),
             (p - poignet).dot(normale)) for p in pts]
    amin, amax = min(x[0] for x in proj), max(x[0] for x in proj)
    portee = amax - amin
    lmin, lmax = min(x[1] for x in proj), max(x[1] for x in proj)
    dire("%s : %d sommets, portee %.4f, aplatissement %.1f"
         % (nom_main, len(pts), portee, vals[1] / max(vals[2], 1e-12)))

    # --- cote du pouce, par debordement lateral ---
    def bornes(f0, f1):
        z = [x[1] for x in proj
             if amin + portee * f0 <= x[0] <= amin + portee * f1]
        return (min(z), max(z)) if len(z) > 20 else (None, None)

    dg, dd = bornes(0.60, 0.80)
    pg, pd = bornes(0.18, 0.50)
    cote, bord_pouce = 1.0, None
    if None not in (dg, dd, pg, pd):
        cote = 1.0 if (pd - dd) >= (dg - pg) else -1.0
        bord_pouce = dd if cote > 0 else dg
    dire("  pouce du cote %+d (bord a %.4f)" % (int(cote), bord_pouce or 0.0))

    # --- creux entre doigts, sur la tranche distale ---
    CASES = 60
    distal = [x for x in proj if x[0] >= amin + portee * 0.62]
    hist = [0.0] * CASES

    def case(l):
        return min(max(int((l - lmin) / max(lmax - lmin, 1e-9) * (CASES - 1)),
                       0), CASES - 1)

    for x in distal:
        hist[case(x[1])] += 1.0
    for _ in range(3):
        hist = [(hist[max(i - 1, 0)] + hist[i] + hist[min(i + 1, CASES - 1)]) / 3.0
                for i in range(CASES)]
    pic = max(hist) or 1.0

    # LA PLUS LONGUE PLAGE CONTINUE, et elle seule. Sur la main droite, un
    # ilot de sommets isole a gauche etait separe du reste par un vide ; mon
    # seuil de remplissage l'incluait, et l'un des trois creux tombait DANS
    # ce vide, donnant une palmure absurde a 0,05. Deux doigts s'en trouvaient
    # decales de plusieurs centimetres (vu au rendu).
    plages, courante = [], None
    for i, h in enumerate(hist):
        if h > pic * 0.15:
            courante = [i, i] if courante is None else [courante[0], i]
        elif courante is not None:
            plages.append(courante)
            courante = None
    if courante is not None:
        plages.append(courante)
    if not plages:
        continue
    i0, i1 = max(plages, key=lambda p: p[1] - p[0])
    dire("  plages du profil : %s -> retenue [%d..%d]"
         % (plages, i0, i1))

    # UN CREUX ENTRE DEUX DOIGTS A DEUX DOIGTS AUTOUR DE LUI. Sans cette
    # exigence, la rampe au bord du profil passait pour un creux : sur la
    # main droite, la case 24 — a la lisiere de la zone dense — etait retenue,
    # d'ou une palmure a 0,05 et deux doigts dont l'os partait du poignet.
    # On impose donc que les deux voisinages soient DENSES, pas seulement
    # plus hauts que le creux.
    marge_bord = max(3, int((i1 - i0) * 0.12))
    creux = []
    for i in range(i0 + marge_bord, i1 - marge_bord + 1):
        if hist[i] > hist[i - 1] or hist[i] > hist[i + 1]:
            continue
        if hist[i] <= pic * 0.10:          # un vrai creux garde de la chair
            continue
        g = max(hist[max(i0, i - 6):i] or [0.0])
        d = max(hist[i + 1:min(i1, i + 7)] or [0.0])
        if min(g, d) < pic * 0.55:         # un cote est vide : ce n'est pas un doigt
            continue
        creux.append((min(g, d) - hist[i], i))
    creux.sort(reverse=True)
    # Deux creux voisins decrivent le meme espace interdigital : on les
    # ecarte d'au moins un huitieme de la largeur de main.
    coupes = []
    for _, i in creux:
        if all(abs(i - j) >= max(4, (i1 - i0) // 8) for j in coupes):
            coupes.append(i)
        if len(coupes) == 3:
            break
    coupes.sort()
    profil = ''.join(' ' if h <= 0 else
                     ('.' if h < pic * 0.2 else
                      (':' if h < pic * 0.5 else
                       ('o' if h < pic * 0.8 else '#'))) for h in hist)
    dire("  profil |%s|" % profil)
    dire("  creux : %s" % coupes)
    if len(coupes) < 3:
        dire("  ATTENTION : moins de trois creux, les doigts ne seront pas separes")
        continue

    def niveau_palmure(coupe):
        TR = 20
        vu = False
        for k in range(TR - 1, 2, -1):
            a0 = amin + portee * (k / float(TR))
            a1 = amin + portee * ((k + 1) / float(TR))
            t = [x for x in proj if a0 <= x[0] < a1]
            if len(t) < 20:
                continue
            h = [0.0] * CASES
            for x in t:
                h[case(x[1])] += 1.0
            for _ in range(2):
                h = [(h[max(i - 1, 0)] + h[i] + h[min(i + 1, CASES - 1)]) / 3.0
                     for i in range(CASES)]
            p_ = max(h) or 1.0
            g = max(h[max(0, coupe - 7):coupe] or [0.0])
            d = max(h[coupe + 1:min(CASES, coupe + 8)] or [0.0])
            if min(g, d) - h[coupe] >= p_ * 0.22:
                vu = True
                continue
            if vu:
                return a0
        return None

    palmures = {c: niveau_palmure(c) for c in coupes}

    bandes = [[] for _ in range(4)]
    for x in proj:
        c = case(x[1])
        k = 0
        while k < len(coupes) and c > coupes[k]:
            k += 1
        bandes[min(k, 3)].append(x)

    ordre = sorted(range(4),
                   key=lambda k: (sum(x[1] for x in bandes[k]) / len(bandes[k]))
                   if bandes[k] else 0.0, reverse=(cote > 0))

    chaines = []
    for rang, k in enumerate(ordre):
        bande = bandes[k]
        if len(bande) < 12:
            continue
        avances = sorted(x[0] for x in bande)
        pointe = avances[int(len(avances) * 0.99)]
        voisines = [palmures[c] for c in
                    ([coupes[k - 1]] if k > 0 else []) +
                    ([coupes[k]] if k < len(coupes) else [])
                    if palmures.get(c) is not None]
        palmure = sum(voisines) / len(voisines) if voisines else None
        base = None
        # L'EPAISSEUR DE REFERENCE VIENT DU QUART DISTAL, pas de la palmure.
        # La faire dependre de la palmure la rendait fausse des que celle-ci
        # l'etait : on comparait alors l'epaisseur de la paume a elle-meme,
        # le test ne se declenchait jamais, et l'os de l'annulaire partait du
        # poignet. Le quart distal, lui, est du doigt quoi qu'il arrive.
        ref = [x for x in bande if x[0] >= amin + portee * 0.75]
        if len(ref) >= 10:
            ep_doigt = max(x[2] for x in ref) - min(x[2] for x in ref)
            TR = 24
            for kk in range(TR - 1, 1, -1):
                a0 = amin + portee * (kk / float(TR))
                a1 = amin + portee * ((kk + 1) / float(TR))
                t = [x for x in bande if a0 <= x[0] < a1]
                if len(t) < 8:
                    continue
                if (max(x[2] for x in t) - min(x[2] for x in t)) > ep_doigt * 1.45:
                    base = a1
                    break
        if base is None:
            base = (palmure - 0.30 * (pointe - palmure)) if palmure is not None \
                else avances[int(len(avances) * 0.12)]
        longueur = pointe - base
        if longueur < portee * 0.15:
            continue
        seul = [x for x in bande if x[0] >= base] or bande
        lm = sum(x[1] for x in seul) / len(seul)
        nm = sum(x[2] for x in seul) / len(seul)
        arts = [poignet + longe * (base + longueur * f) + lateral * lm + normale * nm
                for f in FRACTIONS + [1.0]]
        chaines.append((DOIGTS_LONGS[rang], arts))
        dire("  %-7s base %.4f longueur %.4f" % (DOIGTS_LONGS[rang], base, longueur))

    # --- LE POUCE : CE QUI RESTE ---
    # Le reperer au debordement lateral marchait a gauche (+0,033) et pas a
    # droite (+0,004) : la mesure dependait de la pose de la main. Or le
    # pouce a une definition qui n'en depend pas — c'est la seule partie de
    # la main qui n'appartient ni a la paume ni aux quatre doigts longs.
    # On retire donc ce qu'on a deja compris, et on regarde ce qui subsiste.
    # Son axe propre est calcule sur lui seul : le pouce ne pointe pas dans
    # la direction des autres doigts, l'y projeter le raccourcissait.
    if chaines:
        segs = [(arts[i], arts[i + 1]) for _, arts in chaines for i in range(3)]
        # LA PAUME N'EST PAS UNE LIGNE. Representee par un seul segment
        # poignet -> ligne des articulations, ses bords lateraux tombaient a
        # plus d'un centimetre de l'axe et passaient pour du « reste » : le
        # pouce ressortait a 12 cm avec 600 sommets. Quatre metacarpiens,
        # du poignet vers chaque articulation, couvrent la vraie surface —
        # et c'est aussi l'anatomie.
        for _, arts in chaines:
            segs.append((poignet, arts[0]))

        def dist_seg(p, a, b):
            ab = b - a
            l2 = ab.length_squared
            if l2 < 1e-12:
                return (p - a).length
            t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
            return (p - (a + ab * t)).length

        # DEUX SIGNAUX, PAS UN. La distance aux chaines ne suffit pas : la
        # paume est epaisse et large, la moitie de ses sommets tombe a plus
        # d'un centimetre de tout segment. On exige donc AUSSI que le sommet
        # soit lateralement AU-DELA du doigt le plus externe — car le pouce
        # est, par construction, le seul a sortir de l'eventail des quatre.
        lat_doigts = [sum(x[1] for x in bandes[k]) / len(bandes[k])
                      for k in ordre if bandes[k]]
        bord = (max(lat_doigts) if cote > 0 else min(lat_doigts)) \
            if lat_doigts else 0.0
        marge = (lmax - lmin) * 0.03
        # PLAFOND ANATOMIQUE. Le pouce d'une main ouverte ne depasse pas la
        # ligne des articulations des doigts longs. Sans ce plafond, le nuage
        # du pouce droit s'etendait jusqu'a 0,105 le long de la main : sa
        # derniere phalange se posait a cote de l'index, s'appropriait sa
        # chair, et le poing ferme etirait les aretes entre les deux d'un
        # facteur 31 (mesure par comparaison des longueurs d'aretes).
        mcp = sorted((arts[0] - poignet).dot(longe) for _, arts in chaines)
        plafond = mcp[len(mcp) // 2] * 1.05
        seuil_d = portee * 0.085
        restes = []
        for p, x in zip(pts, proj):
            dehors_lat = (x[1] > bord + marge) if cote > 0 \
                else (x[1] < bord - marge)
            if not dehors_lat:
                continue
            if x[0] > plafond:
                continue
            if min(dist_seg(p, a, b) for a, b in segs) <= seuil_d:
                continue
            restes.append(p)
        dire("  plafond du pouce (ligne des articulations) : %.4f" % plafond)
        dire("  reste du pouce : %d sommets (au-dela de %.4f, cote %+d)"
             % (len(restes), bord, int(cote)))
        if len(restes) >= 15:
            cp = Vector((0, 0, 0))
            for p in restes:
                cp += p
            cp /= len(restes)
            ax_p, _ = axes_propres(restes, cp)
            axe_p = ax_p[0]
            if (cp - poignet).dot(axe_p) < 0:
                axe_p = -axe_p

            # AJUSTEMENT ROBUSTE. Le premier axe est calcule sur un nuage qui
            # contient encore quelques sommets voles a l'index — a droite, le
            # pouce ressortait a 8,7 cm au lieu de 4,7 et arrachait un eclat
            # de chair a l'index quand le poing se fermait (vu au rendu).
            # On garde donc uniquement ce qui tient dans le TUBE autour de
            # l'axe, puis on refait la mesure sur ce qui reste.
            rayon_tube = portee * 0.09
            serres = [p for p in restes
                      if ((p - cp) - axe_p * (p - cp).dot(axe_p)).length
                      <= rayon_tube]
            if len(serres) >= 12:
                cp = sum(serres, Vector((0, 0, 0))) / len(serres)
                ax_p, _ = axes_propres(serres, cp)
                axe_p = ax_p[0]
                if (cp - poignet).dot(axe_p) < 0:
                    axe_p = -axe_p
                dire("  pouce resserre : %d -> %d sommets"
                     % (len(restes), len(serres)))
                restes = serres

            le_long = sorted((p - poignet).dot(axe_p) for p in restes)
            base = le_long[int(len(le_long) * 0.04)]
            pointe = le_long[int(len(le_long) * 0.99)]
            longueur = pointe - base
            # decalage transversal moyen, pour que l'axe passe DANS le pouce
            reste_lat = sum(((p - poignet) - axe_p * (p - poignet).dot(axe_p)
                             for p in restes), Vector((0, 0, 0))) / len(restes)
            # GARDE SUR LE RESULTAT. Les contraintes en amont (tube, plafond)
            # ont fait passer la dechirure de x31 a x25 sans la supprimer :
            # l'axe propre du pouce est oblique, un plafond mesure sur l'axe
            # de la main ne le borne donc pas vraiment. On verifie ici ce qui
            # compte vraiment — qu'aucune articulation du pouce ne vienne se
            # poser dans la chair d'un doigt long — et on raccourcit la
            # chaine jusqu'a ce que ce soit vrai.
            garde = portee * 0.10
            for _essai in range(14):
                arts = [poignet + axe_p * (base + longueur * f) + reste_lat
                        for f in FRACTIONS_POUCE + [1.0]]
                conflit = min(
                    (min(dist_seg(q, a, b) for a, b in segs) for q in arts[1:]),
                    default=1e9)
                if conflit >= garde or longueur <= portee * 0.18:
                    break
                longueur *= 0.92
            dire("  pouce : longueur retenue %.4f, ecart minimal aux doigts "
                 "longs %.4f (garde %.4f)" % (longueur, conflit, garde))
            chaines.insert(0, ('Thumb', arts))
            dire("  %-7s base %.4f longueur %.4f (axe propre)"
                 % ('Thumb', base, longueur))

    # Deux ensembles, deux usages : la forme se lit sur les sommets domines,
    # les poids se redistribuent sur TOUS ceux que la main influence.
    influences = sommets_influences(nom_main)
    dire("  sommets a repondérer : %d (dont %d domines)"
         % (len(influences), len(trio)))
    plan[nom_main] = {'chaines': chaines, 'normale': normale,
                      'trio': trio, 'poids': influences,
                      'portee': portee, 'poignet': poignet}

# =====================================================================
#  2. CREER LES OS
# =====================================================================
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
inv = arm.matrix_world.inverted()
os_crees = {}
for nom_main, d in plan.items():
    prefixe = nom_main.replace('Hand', '') + 'Hand'   # LeftHand / RightHand
    for nom_doigt, arts in d['chaines']:
        parent = arm.data.edit_bones[nom_main]
        for i in range(3):
            eb = arm.data.edit_bones.new('%s%s%d' % (prefixe, nom_doigt, i + 1))
            eb.head = inv @ arts[i]
            eb.tail = inv @ arts[i + 1]
            eb.parent = parent
            eb.use_connect = (i > 0)
            # Roulis commun : l'axe Z de chaque os pointe vers la normale de
            # la paume, donc la flexion est TOUJOURS une rotation autour de X
            # local. Sans cela chaque doigt se plierait sur son propre axe et
            # aucune pose de main ne serait ecrivable simplement.
            eb.align_roll((inv.to_3x3() @ d['normale']).normalized())
            parent = eb
            os_crees.setdefault(nom_main, []).append(eb.name)
bpy.ops.object.mode_set(mode='OBJECT')
dire("os crees : %d" % sum(len(v) for v in os_crees.values()))

# =====================================================================
#  3. REDISTRIBUER LES POIDS
# =====================================================================
# On ne touche QUE la part de poids qui etait sur l'os de main. Le fondu
# avec l'avant-bras au poignet reste donc exactement ce qu'il etait, et le
# reste du personnage — chevelure comprise — n'est jamais approche.
def distance_segment(p, a, b):
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-12:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    return (p - (a + ab * t)).length


rapport_poids = {}
for nom_main, d in plan.items():
    # Segments candidats : la PAUME d'abord (du poignet a la ligne des
    # articulations), puis chaque phalange.
    bases = [arts[0] for _, arts in d['chaines'] if _ != 'Thumb']
    ligne = sum(bases, Vector((0, 0, 0))) / len(bases) if bases else d['poignet']
    segments = [('__PAUME__', d['poignet'], ligne, '__PAUME__')]
    for nom_doigt, arts in d['chaines']:
        prefixe = nom_main.replace('Hand', '') + 'Hand'
        for i in range(3):
            segments.append(('%s%s%d' % (prefixe, nom_doigt, i + 1),
                             arts[i], arts[i + 1], nom_doigt))

    # groupes de sommets
    for o in maillages:
        for nom, _, _, _ in segments:
            if nom != '__PAUME__' and nom not in o.vertex_groups:
                o.vertex_groups.new(name=nom)

    comptes = {nom: 0 for nom, _, _, _ in segments}
    # Un doigt fait environ 5,5 % de la longueur de la main ; on autorise une
    # fois et demie ce rayon pour couvrir la chair et le fondu a la palmure.
    rayon_influence = d['portee'] * 0.085
    rayon_exterieur = d['portee'] * 0.17
    surveillance = {nom: 0.0 for nom, _, _, _ in segments}
    laisses = 0
    for o, vi, p in d['poids']:
        gi = o.vertex_groups[nom_main].index
        v = o.data.vertices[vi]
        poids_main = next((g.weight for g in v.groups if g.group == gi), 0.0)
        if poids_main <= 0.0:
            continue
        # UN SOMMET N'APPARTIENT QU'A UN DOIGT. Avec les trois os les plus
        # proches toutes chaines confondues, un sommet du bout de l'index
        # pouvait recevoir du poids d'un os du pouce ou du majeur : au poing
        # ferme, cela arrachait un eclat de chair a l'index (vu au rendu,
        # absent au repos — donc bien cause par la ponderation).
        # On determine d'abord LE doigt du sommet, puis on ne melange que ses
        # phalanges entre elles, plus la paume qui assure le raccord.
        distances = [(max(distance_segment(p, a, b), 1e-5), nom, chaine)
                     for nom, a, b, chaine in segments]
        # LA CHAINE SE CHOISIT PARMI LES DOIGTS SEULS. En la cherchant parmi
        # tous les segments, la paume comprise, un sommet legerement plus
        # proche d'un metacarpien se voyait refuser TOUTE influence de doigt,
        # alors que son voisin immediat en recevait 0,92 : d'ou une arete de
        # 2,7 mm etiree a 6,8 cm. La frontiere n'etait pas dans le fondu,
        # elle etait dans ce choix. La paume, elle, reste toujours candidate.
        candidats = [x for x in distances if x[2] != '__PAUME__']
        proche_doigt, _, chaine_du_sommet = min(candidats) if candidats \
            else (1e9, None, None)
        proche = min(x[0] for x in distances)
        # RAYON D'INFLUENCE. Sans lui, un sommet du poignet pouvait etre
        # capture par la phalange la plus proche « en distance relative » et
        # partir avec elle : au poing ferme, une membrane noire s'etirait de
        # l'index jusqu'au poignet (normales retournees, donc on voyait
        # l'interieur). Au-dela du rayon, le poids reste simplement sur la
        # main — le comportement d'avant le rig, donc sans regression.
        # FONDU, PAS SEUIL. Couper net au rayon d'influence laissait un
        # sommet a 100 % sur la main colle a son voisin a 0,92 sur une
        # phalange : l'arete entre les deux s'etirait d'un facteur 25 — la
        # garde etait devenue la cause. La part rendue aux doigts decroit
        # donc progressivement entre le rayon interieur et l'exterieur.
        if proche_doigt >= rayon_exterieur:
            laisses += 1
            continue
        t = (rayon_exterieur - proche_doigt) / (rayon_exterieur - rayon_influence)
        fondu = min(1.0, max(0.0, t))
        fondu = fondu * fondu * (3.0 - 2.0 * fondu)   # lissage en S
        infl = [(1.0 / (dd ** 4), nom) for dd, nom, ch in distances
                if ch == chaine_du_sommet or ch == '__PAUME__']
        infl.sort(reverse=True)
        infl = infl[:3]                     # trois os au plus par sommet
        total = sum(w for w, _ in infl)
        # `fondu` module la part cedee aux doigts : pleine au coeur du doigt,
        # nulle au rayon exterieur. Ce qui n'est pas cede reste sur la main,
        # donc la somme des poids du sommet ne change jamais.
        cede = 0.0
        for w, nom in infl:
            if nom == '__PAUME__':
                continue                    # la paume garde son poids de main
            part = poids_main * (w / total) * fondu
            if part < 0.002:
                continue
            o.vertex_groups[nom].add([vi], part, 'REPLACE')
            cede += part
            comptes[nom] += 1
            if part > 0.3:
                dd = next(x[0] for x in distances if x[1] == nom)
                surveillance[nom] = max(surveillance[nom], dd)
        o.vertex_groups[nom_main].add([vi], max(0.0, poids_main - cede),
                                      'REPLACE')
        comptes['__PAUME__'] += 1

    rapport_poids[nom_main] = comptes
    # ------------------------------------------------------------------
    # LISSAGE DES POIDS SUR LE MAILLAGE
    #
    # J'ai cherche la cause des dechirures une par une : capture a distance,
    # frontiere des sommets traites, melange entre doigts, seuil dur, choix
    # de la chaine. Chaque correction en supprimait une partie sans la faire
    # disparaitre — parce que le probleme n'est pas UNE cause mais une
    # CLASSE de causes : deux sommets voisins avec des poids tres differents
    # etirent l'arete qui les joint, quelle qu'en soit la raison.
    #
    # On traite donc la classe. Quelques passes de moyenne sur le voisinage
    # rendent le champ de poids continu par construction. C'est la pratique
    # courante en rig, et cela dispense de deviner d'ou vient chaque saut.
    # La somme des poids par sommet est conservee : le fondu avec
    # l'avant-bras n'est pas touche.
    noms_lisses = [nom for nom, _, _, _ in segments if nom != '__PAUME__'] \
        + [nom_main]
    for o in maillages:
        idx = {n: o.vertex_groups[n].index for n in noms_lisses
               if n in o.vertex_groups}
        if len(idx) < 2:
            continue
        concernes = sorted({vi for oo, vi, _ in d['poids'] if oo == o})
        if not concernes:
            continue
        dedans = set(concernes)
        voisins = {vi: [] for vi in concernes}
        for e in o.data.edges:
            i, j = e.vertices
            if i in dedans and j in dedans:
                voisins[i].append(j)
                voisins[j].append(i)
        W = {}
        for vi in concernes:
            v = o.data.vertices[vi]
            W[vi] = {n: next((g.weight for g in v.groups if g.group == k), 0.0)
                     for n, k in idx.items()}
        totaux = {vi: sum(W[vi].values()) for vi in concernes}
        LAMBDA = 0.5
        for _ in range(6):
            nouveau = {}
            for vi in concernes:
                vs = voisins[vi]
                if not vs:
                    nouveau[vi] = W[vi]
                    continue
                moy = {n: sum(W[vj][n] for vj in vs) / len(vs) for n in idx}
                nouveau[vi] = {n: (1.0 - LAMBDA) * W[vi][n] + LAMBDA * moy[n]
                               for n in idx}
            W = nouveau
        lisses = 0
        for vi in concernes:
            s = sum(W[vi].values())
            if s <= 1e-6:
                continue
            k = totaux[vi] / s          # on rend au sommet son poids d'origine
            for n in idx:
                o.vertex_groups[n].add([vi], W[vi][n] * k, 'REPLACE')
            lisses += 1
        dire("  poids lisses sur %d sommets (%d aretes internes)"
             % (lisses, sum(len(v) for v in voisins.values()) // 2))

    pires = sorted(((v, k) for k, v in surveillance.items() if k != '__PAUME__'),
                   reverse=True)[:4]
    dire("  rayon d'influence %.4f ; sommets laisses entierement a la main : %d"
         % (rayon_influence, laisses))
    dire("  os les plus etires (distance du sommet le plus lointain qu'il tient a plus de 0,3) :")
    for v, k in pires:
        dire("    %-22s %.4f %s" % (k, v, 'OK' if v <= rayon_influence else 'TROP LOIN'))

with open('%s/rig_mains.json' % DOSSIER, 'w', encoding='utf-8') as f:
    json.dump({k: {kk: vv for kk, vv in v.items()}
               for k, v in rapport_poids.items()}, f, indent=1)

# =====================================================================
#  4. FERMER LE POING ET RENDRE
# =====================================================================
# Un os bien place mais mal pondere dechire la chair. Seule une pose
# extreme le montre : la main au repos a l'air correcte quoi qu'on fasse.
arm.data.pose_position = 'POSE'
COURBURE = [math.radians(-55), math.radians(-75), math.radians(-60)]
for nom_main, noms in os_crees.items():
    for n in noms:
        pb = arm.pose.bones[n]
        pb.rotation_mode = 'XYZ'
        rang = int(n[-1]) - 1
        angle = COURBURE[rang]
        if 'Thumb' in n:
            angle *= 0.55           # le pouce ne se replie pas comme un doigt
        pb.rotation_euler = Euler((angle, 0.0, 0.0))
bpy.context.view_layer.update()

for o in maillages:
    o.color = (0.62, 0.60, 0.58, 1.0)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 1000
sc.render.resolution_y = 1000
sh = sc.display.shading
sh.light = 'STUDIO'
sh.color_type = 'SINGLE'
sh.single_color = (0.72, 0.68, 0.64)
sh.show_shadows = True
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.curvature_ridge_factor = 1.5
sh.curvature_valley_factor = 1.8

cam_data = bpy.data.cameras.new('Cam')
cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('Cam', cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

for nom_main, d in plan.items():
    pts = [t[2] for t in d['trio']]
    c = Vector((0, 0, 0))
    for p in pts:
        c += p
    c /= len(pts)
    rayon = max((p - c).length for p in pts)
    cam_data.ortho_scale = rayon * 2.6
    for nom_vue, direction, haut in (
            ('poing_dessus', Vector((0, 0, 1)), Vector((0, 1, 0))),
            ('poing_profil', Vector((1, 0, 0)), Vector((0, 0, 1)))):
        z = direction.normalized()
        x = haut.cross(z)
        if x.length < 1e-6:
            x = Vector((1, 0, 0))
        x.normalize()
        y = z.cross(x)
        loc = c + z * (rayon * 6.0)
        cam.matrix_world = Matrix(((x.x, y.x, z.x, loc.x),
                                   (x.y, y.y, z.y, loc.y),
                                   (x.z, y.z, z.z, loc.z),
                                   (0.0, 0.0, 0.0, 1.0)))
        sc.render.filepath = '%s/%s_%s.png' % (DOSSIER, nom_main, nom_vue)
        bpy.ops.render.render(write_still=True)
        dire("rendu %s" % sc.render.filepath)

if SORTIE_FBX:
    for pb in arm.pose.bones:
        pb.rotation_euler = Euler((0, 0, 0))
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=SORTIE_FBX, use_selection=True,
                             object_types={'ARMATURE', 'MESH'},
                             add_leaf_bones=False, bake_anim=False,
                             apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_NONE',
                             mesh_smooth_type='FACE')
    dire("export %s" % SORTIE_FBX)

dire("os total dans l'armature : %d" % len(arm.data.bones))
dire("FIN")
