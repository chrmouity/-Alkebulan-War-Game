# -*- coding: utf-8 -*-
"""Releve exact d'un squelette : hierarchie, positions de repos, poids.

C'est le document de reference avant tout re-rig. On ne concoit pas une
insertion d'os sur une hierarchie supposee : une erreur de parent ou une
position de repos decalee de deux centimetres detruit silencieusement les
clips deja authores.

Sortie : un JSON avec, pour chaque os, son parent, sa tete, sa queue, sa
longueur, et le nombre de sommets qu'il influence reellement.
"""
import sys, json, bpy
from mathutils import Vector

def dire(m):
    print("AWG_SQ " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DST, NOM = a[0], a[1], a[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
if SRC.lower().endswith(('.glb', '.gltf')):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.import_scene.fbx(filepath=SRC)

arm = next((o for o in bpy.context.scene.objects if o.type == 'ARMATURE'), None)
maillages = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert arm, "aucune armature"

# Combien de sommets chaque os influence vraiment. Un os declare mais sans
# poids ne deforme rien : il ne sert qu'a porter ses enfants.
influence = {}
for o in maillages:
    idx_vers_nom = {i: g.name for i, g in enumerate(o.vertex_groups)}
    for v in o.data.vertices:
        for g in v.groups:
            if g.weight <= 0.001:
                continue
            n = idx_vers_nom.get(g.group)
            if n:
                influence[n] = influence.get(n, 0) + 1

mw = arm.matrix_world
zs = [(o.matrix_world @ v.co).z for o in maillages for v in o.data.vertices]
hauteur = (max(zs) - min(zs)) if zs else 1.0

os_liste = []
for b in arm.data.bones:
    tete = mw @ b.head_local
    queue = mw @ b.tail_local
    os_liste.append({
        'nom': b.name,
        'parent': b.parent.name if b.parent else None,
        'tete': [round(c, 5) for c in tete],
        'queue': [round(c, 5) for c in queue],
        'longueur': round((queue - tete).length, 5),
        'sommets_influences': influence.get(b.name, 0),
        'enfants': [c.name for c in b.children],
    })

r = {
    'personnage': NOM,
    'source': SRC,
    'hauteur_personnage': round(hauteur, 5),
    'nb_os': len(os_liste),
    'nb_maillages': len(maillages),
    'nb_sommets': sum(len(o.data.vertices) for o in maillages),
    'os': os_liste,
}
with open(DST, 'w', encoding='utf-8') as f:
    json.dump(r, f, indent=1)

dire("%s : %d os, %d sommets, hauteur %.3f"
     % (NOM, len(os_liste), r['nb_sommets'], hauteur))
racines = [o['nom'] for o in os_liste if not o['parent']]
dire("racine(s) : %s" % ', '.join(racines))
morts = [o['nom'] for o in os_liste if o['sommets_influences'] == 0]
dire("os sans aucun poids de peau : %s" % (', '.join(morts) or 'aucun'))
