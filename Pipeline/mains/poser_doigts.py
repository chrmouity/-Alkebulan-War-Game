# -*- coding: utf-8 -*-
"""Place les os des doigts d'apres la geometrie, et les REND pour verification.

L'ERREUR PRECEDENTE, ET SA CAUSE EXACTE

Mes deux diagnostics statistiques se contredisaient. La cause n'etait ni le
seuil ni le nombre de cases : je construisais l'axe transversal comme un
perpendiculaire ARBITRAIRE a l'axe long (`axe.cross((0,0,1))`). Rien ne
garantissait qu'il soit dans le plan de la paume — et quand il tombait sur
l'EPAISSEUR de la main, les cinq doigts se projetaient les uns sur les
autres en une seule bosse. D'ou « moufle ».

LA CORRECTION

Une main est un objet plat. Sa matrice de covariance a donc trois axes bien
separes, et on les prend TOUS LES TROIS par diagonalisation de Jacobi :

    plus grande valeur propre  -> axe long    (poignet -> bout des doigts)
    valeur moyenne             -> axe lateral (en travers de la paume)
    plus petite                -> normale     (epaisseur)

L'axe lateral n'est plus devine : il est mesure. Les doigts se separent
alors dessus, meme joints, parce que leurs creux y laissent des creux.

PLACEMENT DES ARTICULATIONS

Proportions anatomiques standard depuis la metacarpo-phalangienne :
proximale 45 %, intermediaire 30 %, distale 25 %. Le pouce est traite a
part : il ne part pas du meme endroit et son premier segment est un
metacarpien, pas une phalange.

VERIFICATION

Le script ne se contente pas de placer : il pose des marqueurs aux
articulations et rend l'image. Un placement faux se voit ; un critere faux
se discute.
"""
import sys, json, math, bpy, bmesh
from mathutils import Vector, Matrix

def dire(m):
    print("AWG_OS " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DOSSIER = a[0], a[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
if SRC.lower().endswith(('.glb', '.gltf')):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.import_scene.fbx(filepath=SRC)

arm = next((o for o in bpy.context.scene.objects if o.type == 'ARMATURE'), None)
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert arm and maillages


# ------------------------------------------------------------- Jacobi 3x3
def axes_propres(points, centre):
    """Les trois axes principaux, tries par valeur propre decroissante.
    Diagonalisation de Jacobi : dix balayages suffisent pour une 3x3
    symetrique, et cela evite toute dependance a numpy (absent du Python
    livre avec Blender)."""
    A = [[0.0] * 3 for _ in range(3)]
    for p in points:
        d = p - centre
        for i in range(3):
            for j in range(3):
                A[i][j] += d[i] * d[j]
    V = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    for _ in range(10):
        # le plus grand terme hors diagonale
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
                out.append(o.matrix_world @ v.co)
    return out


DOIGTS = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']
# proportions depuis la metacarpo-phalangienne, en fraction de la longueur
FRACTIONS = [0.0, 0.45, 0.75]
resultat = {'source': SRC, 'mains': {}}
marqueurs = []

for nom_main in [b.name for b in arm.data.bones if 'hand' in b.name.lower()]:
    pts = sommets_domines(nom_main)
    if len(pts) < 100:
        dire("%s ignoree (%d sommets)" % (nom_main, len(pts)))
        continue

    centre = Vector((0, 0, 0))
    for p in pts:
        centre += p
    centre /= len(pts)
    axes, vals = axes_propres(pts, centre)
    longe, lateral, normale = axes
    poignet = arm.matrix_world @ arm.data.bones[nom_main].head_local
    if (centre - poignet).dot(longe) < 0:
        longe = -longe
    dire("%s : %d sommets ; valeurs propres %.5f / %.5f / %.5f "
         "(rapport plat = %.1f)"
         % (nom_main, len(pts), vals[0], vals[1], vals[2],
            vals[1] / max(vals[2], 1e-12)))

    proj = [((p - poignet).dot(longe), (p - poignet).dot(lateral),
             (p - poignet).dot(normale), p) for p in pts]
    amin, amax = min(x[0] for x in proj), max(x[0] for x in proj)
    portee = amax - amin
    lmin, lmax = min(x[1] for x in proj), max(x[1] for x in proj)

    # --- LE POUCE : on le trouve par le VIDE qui l'entoure.
    # Ma premiere methode comparait la moyenne laterale du proximal au
    # milieu de la main. Elle donnait le mauvais cote : la chaine du pouce
    # partait du poignet et traversait le dos de la main (vu au rendu).
    # Le pouce est en realite le seul lobe SEPARE du reste par un vide, dans
    # la region mi-proximale ou les quatre doigts longs n'existent pas
    # encore. On cherche donc le plus grand trou de l'histogramme lateral
    # de cette region, et le pouce est le petit paquet situe au-dela.
    def bornes_laterales(f0, f1):
        """Les bords lateraux de la main entre deux fractions d'avance."""
        z = [x[1] for x in proj
             if amin + portee * f0 <= x[0] <= amin + portee * f1]
        return (min(z), max(z)) if len(z) > 20 else (None, None)

    # Zone des quatre doigts longs : mesuree la ou SEULS eux existent.
    dg, dd = bornes_laterales(0.60, 0.80)
    # Region proximale : la paume, PLUS le pouce.
    pg, pd = bornes_laterales(0.18, 0.50)
    cote = 1.0
    debord_g = debord_d = 0.0
    if None not in (dg, dd, pg, pd):
        debord_d = pd - dd          # debordement du cote des laterales hautes
        debord_g = dg - pg          # debordement du cote des laterales basses
        cote = 1.0 if debord_d >= debord_g else -1.0
    dire("  bords doigts [%.4f .. %.4f] ; bords proximaux [%.4f .. %.4f]"
         % (dg or 0, dd or 0, pg or 0, pd or 0))
    dire("  debordement lateral : bas %+.4f, haut %+.4f -> pouce du cote %+d"
         % (debord_g, debord_d, int(cote)))
    # Le bord du pouce : la ou la main deborde de la zone des doigts.
    bord_pouce = (dd if cote > 0 else dg)

    # --- LES QUATRE DOIGTS : histogramme lateral de la tranche distale,
    # lisse, puis recherche des trois creux les plus profonds. Meme joints,
    # deux doigts laissent un creux entre eux.
    distal = [x for x in proj if x[0] >= amin + portee * 0.62]
    CASES = 60
    hist = [0.0] * CASES
    for x in distal:
        i = int((x[1] - lmin) / max(lmax - lmin, 1e-9) * (CASES - 1))
        hist[min(max(i, 0), CASES - 1)] += 1.0
    # lissage : trois passes de moyenne glissante, sinon le bruit cree des
    # faux creux a chaque case vide
    for _ in range(3):
        hist = [(hist[max(i - 1, 0)] + hist[i] + hist[min(i + 1, CASES - 1)]) / 3.0
                for i in range(CASES)]
    plein = [i for i, h in enumerate(hist) if h > max(hist) * 0.12]
    i0, i1 = (min(plein), max(plein)) if plein else (0, CASES - 1)
    creux = []
    for i in range(i0 + 3, i1 - 2):
        if hist[i] <= hist[i - 1] and hist[i] <= hist[i + 1]:
            voisin = max(max(hist[max(i0, i - 6):i] or [0]),
                         max(hist[i + 1:min(i1, i + 7)] or [0]))
            creux.append((voisin - hist[i], i))
    creux.sort(reverse=True)
    coupes = sorted(i for _, i in creux[:3])
    profil = ''.join(' ' if h <= 0 else
                     ('.' if h < max(hist) * 0.2 else
                      (':' if h < max(hist) * 0.5 else
                       ('o' if h < max(hist) * 0.8 else '#'))) for h in hist)
    dire("  profil lateral distal |%s|" % profil)
    dire("  creux retenus aux cases %s (sur %d)" % (coupes, CASES))

    def case(l):
        return int((l - lmin) / max(lmax - lmin, 1e-9) * (CASES - 1))

    def niveau_palmure(coupe):
        """L'avance a laquelle le creux entre deux doigts DISPARAIT.

        C'est la seule facon honnete de trouver la metacarpo-phalangienne
        sans la deviner. Prendre le debut de la bande laterale donnait un
        point au milieu de la paume : chaque bande contient aussi le morceau
        de paume situe sous son doigt.

        On descend du bout de la main vers le poignet, tranche par tranche.
        Tant que les deux doigts sont separes, l'histogramme lateral montre
        un creux a l'endroit de la coupe. Le creux s'efface a la palmure.
        """
        # On ne peut pas conclure sur la premiere tranche venue : tout au
        # bout des doigts il y a trop peu de sommets pour qu'un creux se
        # dessine, et le test se declenchait aussitot — les quatre doigts
        # disparaissaient alors du placement. Il faut donc AVOIR VU le creux
        # avant d'accepter sa disparition.
        TRANCHES = 20
        vu = False
        for k in range(TRANCHES - 1, 2, -1):
            a0 = amin + portee * (k / float(TRANCHES))
            a1 = amin + portee * ((k + 1) / float(TRANCHES))
            tranche = [x for x in proj if a0 <= x[0] < a1]
            if len(tranche) < 20:
                continue
            h = [0.0] * CASES
            for x in tranche:
                h[min(max(case(x[1]), 0), CASES - 1)] += 1.0
            for _ in range(2):
                h = [(h[max(i - 1, 0)] + h[i] + h[min(i + 1, CASES - 1)]) / 3.0
                     for i in range(CASES)]
            pic = max(h) or 1.0
            g = max(h[max(0, coupe - 7):coupe] or [0.0])
            d = max(h[coupe + 1:min(CASES, coupe + 8)] or [0.0])
            creux = min(g, d) - h[coupe]
            if creux >= pic * 0.22:
                vu = True
                continue
            if vu:
                return a0          # le creux existait, il vient de s'effacer
        return None

    palmures = {c: niveau_palmure(c) for c in coupes}
    dire("  palmures mesurees : %s"
         % ', '.join('case %d -> avance %.4f' % (c, v)
                     for c, v in palmures.items() if v is not None))

    bandes = [[] for _ in range(len(coupes) + 1)]
    for x in proj:
        c = case(x[1])
        k = 0
        while k < len(coupes) and c > coupes[k]:
            k += 1
        bandes[k].append(x)

    # trier les bandes du pouce vers l'auriculaire
    ordre = sorted(range(len(bandes)),
                   key=lambda k: (sum(x[1] for x in bandes[k]) / len(bandes[k]))
                   if bandes[k] else 0.0,
                   reverse=(cote > 0))

    infos = []
    os_crees = []
    for rang, k in enumerate(ordre):
        bande = bandes[k]
        if len(bande) < 12:
            continue
        nom_doigt = DOIGTS[min(rang + 1, 4)]   # index, middle, ring, pinky
        avances = sorted(x[0] for x in bande)
        # La pointe : 99e centile, pas le maximum — un sommet isole du
        # maillage decale l'os de plusieurs millimetres.
        pointe = avances[int(len(avances) * 0.99)]

        # LA BASE VIENT DES PALMURES VOISINES, pas du debut de la bande.
        # Un doigt interieur en a deux, un doigt de bord une seule.
        voisines = [palmures[c] for c in (
            [coupes[k - 1]] if k > 0 else []) + (
            [coupes[k]] if k < len(coupes) else []) if palmures.get(c) is not None]
        # LA METACARPO-PHALANGIENNE SE MESURE, elle ne se deduit pas d'un
        # coefficient. Un doigt est mince ; la paume est deux fois plus
        # epaisse. On descend donc du bout vers le poignet et on s'arrete la
        # ou la bande cesse d'avoir l'epaisseur d'un doigt : c'est le
        # knuckle. (Avec un simple recul forfaitaire depuis la palmure, les
        # articulations tombaient trop en avant — visible au rendu.)
        palmure = sum(voisines) / len(voisines) if voisines else None
        ref = [x for x in bande if palmure is not None and x[0] >= palmure]
        base = None
        if len(ref) >= 10:
            ep_doigt = max(x[2] for x in ref) - min(x[2] for x in ref)
            TR = 24
            for kk in range(TR - 1, 1, -1):
                a0 = amin + portee * (kk / float(TR))
                a1 = amin + portee * ((kk + 1) / float(TR))
                t = [x for x in bande if a0 <= x[0] < a1]
                if len(t) < 8:
                    continue
                ep = max(x[2] for x in t) - min(x[2] for x in t)
                if ep > ep_doigt * 1.45:
                    base = a1          # on vient d'entrer dans la paume
                    break
        if base is None:
            base = (palmure - 0.30 * (pointe - palmure)) if palmure is not None \
                else avances[int(len(avances) * 0.12)]
        long_doigt = pointe - base
        if long_doigt < portee * 0.15:
            continue
        # LIGNE MOYENNE DU DOIGT SEUL. Moyenner toute la bande incluait le
        # morceau de paume situe dessous, qui est plus large et plus epais :
        # l'axe de l'os s'en trouvait tire hors du doigt.
        doigt_seul = [x for x in bande if x[0] >= base] or bande
        lat_moy = sum(x[1] for x in doigt_seul) / len(doigt_seul)
        nor_moy = sum(x[2] for x in doigt_seul) / len(doigt_seul)
        arts = []
        for f in FRACTIONS + [1.0]:
            arts.append(poignet + longe * (base + long_doigt * f)
                        + lateral * lat_moy + normale * nor_moy)
        infos.append({'doigt': nom_doigt, 'sommets': len(bande),
                      'base': round(base, 5), 'longueur': round(long_doigt, 5),
                      'lateral': round(lat_moy, 5),
                      'articulations': [[round(c, 5) for c in p] for p in arts]})
        os_crees.append((nom_doigt, arts))
        dire("  %-7s %4d sommets, base %.4f, longueur %.4f, lateral %+.4f"
             % (nom_doigt, len(bande), base, long_doigt, lat_moy))

    # --- LE POUCE, place a part ---
    # Le pouce, ce sont les sommets qui SORTENT de la zone des quatre doigts
    # longs, du cote mesure ci-dessus, et avant que ces doigts commencent.
    # Un seuil en pourcentage de la largeur totale, comme je le faisais,
    # attrapait le bord de la paume ou celui de l'index selon les cas.
    marge = (lmax - lmin) * 0.02
    seuil_lat = bord_pouce + (marge if cote > 0 else -marge) \
        if bord_pouce is not None \
        else lmin + (lmax - lmin) * (0.82 if cote > 0 else 0.18)
    pouce = [x for x in proj
             if (x[1] > seuil_lat if cote > 0 else x[1] < seuil_lat)
             and x[0] < amin + portee * 0.72]
    if len(pouce) >= 12:
        avances = sorted(x[0] for x in pouce)
        base = avances[int(len(avances) * 0.10)]
        pointe = avances[-1]
        long_p = pointe - base
        lat_moy = sum(x[1] for x in pouce) / len(pouce)
        nor_moy = sum(x[2] for x in pouce) / len(pouce)
        # Le pouce a un METACARPIEN puis deux phalanges : les fractions ne
        # sont pas celles des doigts longs.
        arts = [poignet + longe * (base + long_p * f)
                + lateral * lat_moy + normale * nor_moy
                for f in (0.0, 0.38, 0.70, 1.0)]
        infos.insert(0, {'doigt': 'Thumb', 'sommets': len(pouce),
                         'base': round(base, 5), 'longueur': round(long_p, 5),
                         'lateral': round(lat_moy, 5),
                         'articulations': [[round(c, 5) for c in p] for p in arts]})
        os_crees.insert(0, ('Thumb', arts))
        dire("  %-7s %4d sommets, base %.4f, longueur %.4f, lateral %+.4f"
             % ('Thumb', len(pouce), base, long_p, lat_moy))

    # --- CONTROLE CHIFFRE : chaque articulation est-elle DANS la chair ?
    # Un os bien pose est enfoui : la surface la plus proche est a une
    # demi-epaisseur de doigt. Un os qui flotte dehors est loin de tout.
    # C'est la mesure qui accompagne le rendu ; l'image montre, le nombre
    # prouve.
    epaisseur_doigt = portee * 0.055        # ~8 mm sur une main de 15 cm
    ecarts = []
    for nom_doigt, arts in os_crees:
        for i, p in enumerate(arts):
            d = min((p - q).length for q in pts)
            ecarts.append((d, nom_doigt, i))
    ecarts.sort(reverse=True)
    dehors = [e for e in ecarts if e[0] > epaisseur_doigt]
    dire("  distance a la surface : pire %.4f (%s art.%d), tolerance %.4f"
         % (ecarts[0][0], ecarts[0][1], ecarts[0][2], epaisseur_doigt))
    dire("  articulations hors chair : %d / %d %s"
         % (len(dehors), len(ecarts),
            'OK' if not dehors else 'A CORRIGER : '
            + ', '.join('%s#%d' % (e[1], e[2]) for e in dehors[:6])))

    resultat['mains'][nom_main] = {
        'sommets': len(pts), 'portee': round(portee, 5),
        'tolerance_chair': round(epaisseur_doigt, 5),
        'pire_ecart': round(ecarts[0][0], 5),
        'articulations_hors_chair': len(dehors),
        'axe_long': [round(c, 5) for c in longe],
        'axe_lateral': [round(c, 5) for c in lateral],
        'normale': [round(c, 5) for c in normale],
        'aplatissement': round(vals[1] / max(vals[2], 1e-12), 2),
        'doigts': infos}
    dire("  -> %d chaines placees" % len(os_crees))

    # --- marqueurs pour le rendu ---
    taille = portee * 0.035
    for nom_doigt, arts in os_crees:
        for i, p in enumerate(arts):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=taille, location=p,
                                                 segments=10, ring_count=6)
            s = bpy.context.active_object
            s.name = 'ART_%s_%s_%d' % (nom_main, nom_doigt, i)
            s.color = (1.0, 0.15, 0.05, 1.0)
            marqueurs.append(s)
        for p0, p1 in zip(arts, arts[1:]):
            mid = (p0 + p1) * 0.5
            d = p1 - p0
            if d.length < 1e-9:
                continue
            bpy.ops.mesh.primitive_cylinder_add(radius=taille * 0.42,
                                                depth=d.length, location=mid,
                                                vertices=8)
            c = bpy.context.active_object
            c.name = 'OS_%s_%s' % (nom_main, nom_doigt)
            c.rotation_mode = 'QUATERNION'
            c.rotation_quaternion = d.to_track_quat('Z', 'Y')
            c.color = (1.0, 0.75, 0.0, 1.0)
            marqueurs.append(c)

with open('%s/doigts_places.json' % DOSSIER, 'w', encoding='utf-8') as f:
    json.dump(resultat, f, indent=1)

# ------------------------------------------------------------------ rendu
for o in maillages:
    o.color = (0.62, 0.60, 0.58, 1.0)

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 1000
sc.render.resolution_y = 1000
sh = sc.display.shading
sh.light = 'STUDIO'
sh.color_type = 'OBJECT'      # chaque objet porte sa couleur : os en rouge/or
sh.show_shadows = False
sh.show_cavity = True
sh.cavity_type = 'BOTH'
# RAYONS X OBLIGATOIRES. Sans eux, une articulation correctement placee
# — donc a l'interieur du doigt — est invisible, et seules les fautes se
# voient. On rendrait un placement juste indistinguable d'un placement rate.
sh.show_xray = True
sh.xray_alpha = 0.35

cam_data = bpy.data.cameras.new('Cam')
cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('Cam', cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

for nom_main, donnees in resultat['mains'].items():
    pts = sommets_domines(nom_main)
    centre = Vector((0, 0, 0))
    for p in pts:
        centre += p
    centre /= len(pts)
    rayon = max((p - centre).length for p in pts)
    cam_data.ortho_scale = rayon * 2.5
    for nom_vue, direction, haut in (
            ('dessus', Vector((0, 0, 1)), Vector((0, 1, 0))),
            ('face', Vector((0, -1, 0)), Vector((0, 0, 1)))):
        z = direction.normalized()
        x = haut.cross(z)
        if x.length < 1e-6:
            x = Vector((1, 0, 0))
        x.normalize()
        y = z.cross(x)
        loc = centre + z * (rayon * 6.0)
        cam.matrix_world = Matrix(((x.x, y.x, z.x, loc.x),
                                   (x.y, y.y, z.y, loc.y),
                                   (x.z, y.z, z.z, loc.z),
                                   (0.0, 0.0, 0.0, 1.0)))
        sc.render.filepath = '%s/os_%s_%s.png' % (DOSSIER, nom_main, nom_vue)
        bpy.ops.render.render(write_still=True)
        dire("rendu %s" % sc.render.filepath)

dire("FIN")
