# -*- coding: utf-8 -*-
"""Ou sont les doigts, d'apres la GEOMETRIE — pas d'apres une supposition.

LE PROBLEME

Le maillage a des doigts modelises ; le squelette n'en a aucun. Pour poser
des os il faut savoir ou passent les cinq chaines, et cela ne se devine pas :
chaque personnage a sa main, sa pose de depart, son echelle.

LA METHODE

  1. On ne garde que les sommets reellement PONDERES a l'os de main. C'est
     la definition la moins arbitraire de « ce qui appartient a la main ».
  2. On calcule l'axe principal de ce nuage par analyse en composantes
     principales. C'est l'axe poignet -> bout des doigts, quelle que soit
     l'orientation de la main dans la scene.
  3. Dans la moitie distale, on regroupe les sommets par proximite laterale.
     Cinq groupes = cinq doigts. Le pouce se detache generalement le premier
     puisqu'il part d'ailleurs.
  4. Chaque groupe donne une chaine : on la parcourt de la base a la pointe
     et on place trois articulations aux fractions usuelles d'une phalange.

TOUT EST FAIT DANS L'ESPACE DE L'ARMATURE, jamais en coordonnees monde :
ces fichiers arrivent avec des echelles d'objets incoherentes entre le
maillage et l'armature (mesure : un os de main annonce a 16,9 « metres »
pour un personnage de 2,7 de haut).
"""
import sys, json, math, bpy
from mathutils import Vector, Matrix

def dire(m):
    print("AWG_DG " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DST, NOM = a[0], a[1], a[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
if SRC.lower().endswith(('.glb', '.gltf')):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.import_scene.fbx(filepath=SRC)

arm = next((o for o in bpy.context.scene.objects if o.type == 'ARMATURE'), None)
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert arm and maillages, "il faut une armature et un maillage"

# Passage dans l'espace de l'armature : c'est le seul repere ou les os et
# les sommets sont comparables.
vers_arm = arm.matrix_world.inverted()


def sommets_de(nom_os, seuil=0.25):
    """Les sommets que cet os influence vraiment, en espace armature."""
    out = []
    for o in maillages:
        idx = {g.name: i for i, g in enumerate(o.vertex_groups)}
        if nom_os not in idx:
            continue
        gi = idx[nom_os]
        m = vers_arm @ o.matrix_world
        for v in o.data.vertices:
            for g in v.groups:
                if g.group == gi and g.weight >= seuil:
                    out.append(m @ v.co)
                    break
    return out


def acp(points, centre):
    """Axe principal du nuage, par iteration de la puissance sur la matrice
    de covariance. Trente iterations suffisent largement ; on evite ainsi
    toute dependance a numpy, absent du Python de Blender par defaut."""
    cov = [[0.0] * 3 for _ in range(3)]
    for p in points:
        d = p - centre
        for i in range(3):
            for j in range(3):
                cov[i][j] += d[i] * d[j]
    v = Vector((1.0, 1.0, 1.0)).normalized()
    for _ in range(30):
        w = Vector((
            cov[0][0] * v.x + cov[0][1] * v.y + cov[0][2] * v.z,
            cov[1][0] * v.x + cov[1][1] * v.y + cov[1][2] * v.z,
            cov[2][0] * v.x + cov[2][1] * v.y + cov[2][2] * v.z))
        if w.length < 1e-12:
            break
        v = w.normalized()
    return v


resultat = {'personnage': NOM, 'mains': {}}

for nom_main in [b.name for b in arm.data.bones
                 if 'hand' in b.name.lower() or b.name.lower().endswith('_hand')]:
    pts = sommets_de(nom_main)
    if len(pts) < 60:
        resultat['mains'][nom_main] = {'erreur': 'trop peu de sommets (%d)' % len(pts)}
        dire("%s : seulement %d sommets ponderes — main ignoree" % (nom_main, len(pts)))
        continue

    os_main = arm.data.bones[nom_main]
    poignet = os_main.head_local.copy()

    centre = Vector((0, 0, 0))
    for p in pts:
        centre += p
    centre /= len(pts)

    axe = acp(pts, centre)
    # L'axe doit pointer du poignet VERS les doigts, pas l'inverse.
    if (centre - poignet).dot(axe) < 0:
        axe = -axe

    # Repere local de la main : l'axe long, et deux axes transverses.
    ref = Vector((0, 0, 1))
    if abs(axe.dot(ref)) > 0.9:
        ref = Vector((1, 0, 0))
    lat = axe.cross(ref).normalized()      # ecartement des doigts
    epais = axe.cross(lat).normalized()    # epaisseur paume

    proj = [((p - poignet).dot(axe), (p - poignet).dot(lat),
             (p - poignet).dot(epais), p) for p in pts]
    portee = max(x[0] for x in proj)
    dire("%s : %d sommets, portee %.4f (unites armature)"
         % (nom_main, len(pts), portee))

    # LA TRANCHE DISTALE. Au-dela de 55 % de la portee on est dans les
    # doigts et plus dans la paume : c'est la que les chaines se separent.
    distal = [x for x in proj if x[0] >= portee * 0.55]
    if len(distal) < 30:
        resultat['mains'][nom_main] = {'erreur': 'tranche distale vide'}
        continue

    # Regroupement par ecartement lateral : on trie et on coupe aux trous.
    distal.sort(key=lambda x: x[1])
    ecart_total = distal[-1][1] - distal[0][1]
    # Un doigt fait environ un cinquieme de la largeur de main ; on coupe
    # des qu'un intervalle depasse le quart d'une largeur de doigt.
    seuil_coupe = max(ecart_total / 5.0 * 0.28, 1e-6)
    groupes = [[distal[0]]]
    for prec, cur in zip(distal, distal[1:]):
        if cur[1] - prec[1] > seuil_coupe:
            groupes.append([])
        groupes[-1].append(cur)
    groupes = [g for g in groupes if len(g) >= 8]
    dire("%s : ecart lateral %.4f, seuil de coupe %.4f -> %d groupes"
         % (nom_main, ecart_total, seuil_coupe, len(groupes)))

    doigts = []
    for g in groupes:
        base = min(x[0] for x in g)
        pointe = max(x[0] for x in g)
        lat_moy = sum(x[1] for x in g) / len(g)
        ep_moy = sum(x[2] for x in g) / len(g)
        doigts.append({
            'sommets': len(g),
            'avance_base': round(base, 5),
            'avance_pointe': round(pointe, 5),
            'longueur': round(pointe - base, 5),
            'lateral': round(lat_moy, 5),
            'epaisseur': round(ep_moy, 5),
            # Les trois articulations, aux fractions anatomiques usuelles :
            # metacarpo-phalangienne, puis 45 % et 75 % de la longueur.
            'articulations': [
                [round(c, 5) for c in (poignet + axe * (base + (pointe - base) * f)
                                       + lat * lat_moy + epais * ep_moy)]
                for f in (0.0, 0.45, 0.75)],
        })
    doigts.sort(key=lambda d: d['lateral'])
    resultat['mains'][nom_main] = {
        'sommets': len(pts),
        'poignet': [round(c, 5) for c in poignet],
        'axe': [round(c, 5) for c in axe],
        'lateral': [round(c, 5) for c in lat],
        'portee': round(portee, 5),
        'doigts': doigts,
    }
    for i, d in enumerate(doigts):
        dire("  doigt %d : %4d sommets, longueur %.4f, ecart lateral %+.4f"
             % (i, d['sommets'], d['longueur'], d['lateral']))

with open(DST, 'w', encoding='utf-8') as f:
    json.dump(resultat, f, indent=1)

# --- controle de vraisemblance ---
for nom, m in resultat['mains'].items():
    if 'doigts' not in m:
        continue
    n = len(m['doigts'])
    verdict = 'OK' if n == 5 else ('SUSPECT (%d au lieu de 5)' % n)
    dire("VERDICT %s / %s : %s" % (NOM, nom, verdict))
