# -*- coding: utf-8 -*-
"""Audit du maillage REELLEMENT JOUE (SK_BurnPantheraV4.fbx).

DEUX QUESTIONS, DEUX EPREUVES

1. LA MAIN EST-ELLE UNE MOUFLE ?
   Mon diagnostic precedent portait sur le GLB source (615 025 sommets), pas
   sur le V4 (74 689) qui est l'asset joue. Une decimation par huit conserve
   la forme, donc la conclusion devrait tenir — mais « devrait » n'est pas
   une mesure. On refait l'histogramme de densite en travers de la main sur
   le V4 lui-meme.

2. LES POIDS `Head` SONT-ILS FAUTIFS ?
   38 464 sommets domines par Head sur 74 689, c'est plus de la moitie. Astra
   a raison de refuser d'en conclure quoi que ce soit : une chevelure dense
   peut legitimement peser autant, et retirer ces poids en masse detruirait
   les cheveux.
   Le nombre ne prouve rien ; le MOUVEMENT, si. On fait donc tourner la tete
   de 40 degres et on mesure de combien chaque sommet se deplace, range par
   tranche de hauteur. Si le ventre bouge quand la tete tourne, c'est
   demontre. S'il ne bouge pas, les poids sont sains et c'est de la chevelure.
   C'est Blender qui calcule la deformation, pas moi : on lit la peau reelle,
   pas une reimplementation du melange lineaire.
"""
import sys, json, math, bpy
from mathutils import Vector, Euler

def dire(m):
    print("AWG_V4 " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = a[0], a[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
if SRC.lower().endswith(('.glb', '.gltf')):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.import_scene.fbx(filepath=SRC)

arm = next((o for o in bpy.context.scene.objects if o.type == 'ARMATURE'), None)
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert arm and maillages, "il faut une armature et un maillage"

r = {'source': SRC, 'os': len(arm.data.bones), 'maillages': []}
for o in maillages:
    r['maillages'].append({
        'nom': o.name,
        'sommets': len(o.data.vertices),
        'faces': len(o.data.polygons),
        'materiaux': [m.name if m else None for m in o.data.materials],
    })
    dire("maillage %-28s %6d sommets, %6d faces, materiaux : %s"
         % (o.name, len(o.data.vertices), len(o.data.polygons),
            ', '.join(m.name if m else '?' for m in o.data.materials) or 'aucun'))

vers_arm = arm.matrix_world.inverted()

# =====================================================================
#  EPREUVE 1 — la main est-elle separable ?
# =====================================================================
r['mains'] = {}
for nom_main in [b.name for b in arm.data.bones if 'hand' in b.name.lower()]:
    pts = []
    for o in maillages:
        noms = [g.name for g in o.vertex_groups]
        if nom_main not in noms:
            continue
        cible = noms.index(nom_main)
        m = vers_arm @ o.matrix_world
        for v in o.data.vertices:
            if not v.groups:
                continue
            meilleur = max(v.groups, key=lambda g: g.weight)
            if meilleur.group == cible and meilleur.weight > 0.5:
                pts.append(m @ v.co)
    if len(pts) < 30:
        dire("%s : %d sommets domines — trop peu" % (nom_main, len(pts)))
        r['mains'][nom_main] = {'sommets': len(pts), 'verdict': 'indeterminable'}
        continue

    centre = Vector((0, 0, 0))
    for p in pts:
        centre += p
    centre /= len(pts)
    cov = [[0.0] * 3 for _ in range(3)]
    for p in pts:
        d = p - centre
        for i in range(3):
            for j in range(3):
                cov[i][j] += d[i] * d[j]
    v = Vector((1.0, 1.0, 1.0)).normalized()
    for _ in range(40):
        w = Vector((cov[0][0]*v.x + cov[0][1]*v.y + cov[0][2]*v.z,
                    cov[1][0]*v.x + cov[1][1]*v.y + cov[1][2]*v.z,
                    cov[2][0]*v.x + cov[2][1]*v.y + cov[2][2]*v.z))
        if w.length < 1e-12:
            break
        v = w.normalized()
    axe = v
    poignet = arm.data.bones[nom_main].head_local.copy()
    if (centre - poignet).dot(axe) < 0:
        axe = -axe
    ref = Vector((0, 0, 1))
    if abs(axe.dot(ref)) > 0.9:
        ref = Vector((1, 0, 0))
    lat = axe.cross(ref).normalized()

    proj = [((p - poignet).dot(axe), (p - poignet).dot(lat)) for p in pts]
    amin, amax = min(x[0] for x in proj), max(x[0] for x in proj)
    lmin, lmax = min(x[1] for x in proj), max(x[1] for x in proj)
    dire("%s : %d sommets, portee %.4f, largeur %.4f"
         % (nom_main, len(pts), amax - amin, lmax - lmin))

    CASES = 44
    tranches = []
    for t in range(5):
        a0 = amin + (amax - amin) * (t / 5.0)
        a1 = amin + (amax - amin) * ((t + 1) / 5.0)
        vals = [x[1] for x in proj if a0 <= x[0] < a1]
        if not vals:
            continue
        hist = [0] * CASES
        for l in vals:
            i = int((l - lmin) / max(lmax - lmin, 1e-9) * (CASES - 1))
            hist[min(max(i, 0), CASES - 1)] += 1
        pic = max(hist) or 1
        ligne = ''.join(' ' if h == 0 else
                        ('.' if h < pic*0.15 else
                         (':' if h < pic*0.4 else
                          ('o' if h < pic*0.7 else '#'))) for h in hist)
        bosses, vide = 0, 2
        for h in hist:
            if h > pic * 0.08:
                if vide >= 2:
                    bosses += 1
                vide = 0
            else:
                vide += 1
        dire("  tranche %d/5 |%s| %d bosse(s), %d sommets"
             % (t + 1, ligne, bosses, len(vals)))
        tranches.append({'tranche': t + 1, 'bosses': bosses,
                         'sommets': len(vals), 'profil': ligne})
    distales = [t['bosses'] for t in tranches if t['tranche'] >= 4]
    moufle = all(b <= 1 for b in distales) if distales else True
    r['mains'][nom_main] = {
        'sommets': len(pts), 'tranches': tranches,
        'verdict': 'MOUFLE' if moufle else 'DOIGTS SEPARES'}
    dire("VERDICT %s : %s" % (nom_main, r['mains'][nom_main]['verdict']))

# =====================================================================
#  EPREUVE 2 — la tete entraine-t-elle le corps ?
# =====================================================================
# On fait tourner la tete et on lit la peau DEFORMEE PAR BLENDER. Aucune
# reimplementation du melange lineaire : c'est le meme calcul que le moteur.
depsgraph = bpy.context.evaluated_depsgraph_get()


def positions_evaluees(o):
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    out = [o.matrix_world @ v.co.copy() for v in me.vertices]
    ev.to_mesh_clear()
    return out


nom_tete = next((b.name for b in arm.data.bones
                 if b.name.lower() in ('head', 'tete')), None)
if not nom_tete:
    nom_tete = next((b.name for b in arm.data.bones if 'head' in b.name.lower()), None)

if nom_tete:
    bpy.context.view_layer.objects.active = arm
    arm.data.pose_position = 'POSE'
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = Euler((0, 0, 0))
    bpy.context.view_layer.update()
    avant = {o.name: positions_evaluees(o) for o in maillages}

    pb = arm.pose.bones[nom_tete]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = Euler((0.0, 0.0, math.radians(40.0)))
    bpy.context.view_layer.update()
    apres = {o.name: positions_evaluees(o) for o in maillages}

    zs = [p.z for ps in avant.values() for p in ps]
    zmin, zmax = min(zs), max(zs)
    hauteur = zmax - zmin
    dire("epreuve de rotation : %s tourne de 40 deg ; personnage haut de %.3f"
         % (nom_tete, hauteur))

    BANDES = 10
    stats = [{'n': 0, 'max': 0.0, 'somme': 0.0} for _ in range(BANDES)]
    for nom_o in avant:
        for p0, p1 in zip(avant[nom_o], apres[nom_o]):
            d = (p1 - p0).length
            i = int((p0.z - zmin) / max(hauteur, 1e-9) * (BANDES - 1))
            i = min(max(i, 0), BANDES - 1)
            s = stats[i]
            s['n'] += 1
            s['somme'] += d
            s['max'] = max(s['max'], d)

    r['rotation_tete'] = {'os': nom_tete, 'angle_deg': 40.0,
                          'hauteur': round(hauteur, 4), 'bandes': []}
    dire("bande      hauteur          sommets   depl.moyen   depl.max   (en %% de la taille)")
    for i, s in enumerate(stats):
        z0 = zmin + hauteur * i / BANDES
        z1 = zmin + hauteur * (i + 1) / BANDES
        moy = s['somme'] / s['n'] if s['n'] else 0.0
        pct = 100.0 * s['max'] / max(hauteur, 1e-9)
        barre = '#' * min(int(pct / 2), 40)
        dire("%2d/10  %6.3f..%6.3f  %7d   %8.4f   %8.4f  %5.1f%% %s"
             % (i + 1, z0, z1, s['n'], moy, s['max'], pct, barre))
        r['rotation_tete']['bandes'].append({
            'bande': i + 1, 'z_min': round(z0, 4), 'z_max': round(z1, 4),
            'sommets': s['n'], 'deplacement_moyen': round(moy, 5),
            'deplacement_max': round(s['max'], 5),
            'pct_taille': round(pct, 2)})

    # Le verdict : le bas du corps doit rester IMMOBILE quand la tete tourne.
    bas = [s for i, s in enumerate(stats) if i < 5]     # moitie inferieure
    bouge_bas = max((s['max'] for s in bas if s['n']), default=0.0)
    seuil = hauteur * 0.005                             # 0,5 % de la taille
    r['rotation_tete']['deplacement_max_moitie_basse'] = round(bouge_bas, 5)
    r['rotation_tete']['seuil'] = round(seuil, 5)
    if bouge_bas > seuil:
        r['rotation_tete']['verdict'] = 'PONDERATION FAUTIVE'
        dire("VERDICT POIDS : FAUTIF — la moitie basse du corps se deplace de "
             "%.4f (seuil %.4f) quand la tete tourne" % (bouge_bas, seuil))
    else:
        r['rotation_tete']['verdict'] = 'SAINE (chevelure, pas le corps)'
        dire("VERDICT POIDS : SAIN — la moitie basse ne bouge que de %.4f "
             "(seuil %.4f). Les sommets domines par Head sont de la CHEVELURE."
             % (bouge_bas, seuil))
else:
    dire("aucun os de tete trouve")

with open(DST, 'w', encoding='utf-8') as f:
    json.dump(r, f, indent=1)
dire("FIN")
