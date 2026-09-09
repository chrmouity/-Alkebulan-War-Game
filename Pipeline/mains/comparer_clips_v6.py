# -*- coding: utf-8 -*-
"""Compare les poses des clips avant et apres l'ajout des os de doigts.

C'EST LA SEULE MESURE QUI TRANCHE

L'ordre des os des maillages a change — Unreal insere les doigts juste
apres chaque main, ce qui repousse l'epaule droite, le cou et la tete. Cela
ne prouve rien : les clips sont indexes sur le squelette, pas sur le
maillage, et Unreal remappe. Plutot que de raisonner sur des index, on
compare ce qui compte : la POSE JOUEE, os par os, aux memes instants.

Verdict par clip, et ecart maximal en centimetres et en degres. Tolerance :
1 millimetre et un centieme de degre — au-dela, ce n'est plus du bruit
d'arrondi.
"""
import json, sys
from pathlib import Path

BASE = Path(r'C:\Dev\Unreal Projects\Alkebulan_War_Game\Saved\Audit')
avant = json.loads((BASE / 'clips_avant_v6.json').read_text(encoding='utf-8'))
apres = json.loads((BASE / 'clips_apres_v6.json').read_text(encoding='utf-8'))

TOL_CM = 0.1        # un millimetre
TOL_DEG = 0.01

noms_a = set(avant['clips'])
noms_b = set(apres['clips'])
print('AWG_CMP clips avant %d, apres %d' % (len(noms_a), len(noms_b)))
perdus = sorted(noms_a - noms_b)
nouveaux = sorted(noms_b - noms_a)
if perdus:
    print('AWG_CMP CLIPS DISPARUS : %s' % ', '.join(perdus))
if nouveaux:
    print('AWG_CMP clips apparus : %s' % ', '.join(nouveaux))

pires = []
casses = []
for nom in sorted(noms_a & noms_b):
    A, B = avant['clips'][nom], apres['clips'][nom]
    souci = []
    if abs(A['duree'] - B['duree']) > 1e-4:
        souci.append('duree %.4f -> %.4f' % (A['duree'], B['duree']))
    if A['pistes'] != B['pistes']:
        souci.append('pistes %d -> %d' % (A['pistes'], B['pistes']))
    manquantes = set(A['noms_pistes']) - set(B['noms_pistes'])
    if manquantes:
        souci.append('pistes perdues : %s' % ', '.join(sorted(manquantes)[:4]))

    dmax_cm, dmax_deg, ou = 0.0, 0.0, ''
    for f in A['poses']:
        pa, pb = A['poses'][f], B['poses'].get(f, {})
        for os_nom, va in pa.items():
            vb = pb.get(os_nom)
            if vb is None:
                souci.append('pose absente : %s a t=%s' % (os_nom, f))
                continue
            dc = max(abs(va[i] - vb[i]) for i in range(3))
            dd = max(abs(va[i] - vb[i]) for i in range(3, 6))
            if dc > dmax_cm:
                dmax_cm, ou = dc, '%s @%s' % (os_nom, f)
            dmax_deg = max(dmax_deg, dd)
    etat = 'OK'
    if souci or dmax_cm > TOL_CM or dmax_deg > TOL_DEG:
        etat = 'ECART'
        casses.append(nom)
    pires.append((dmax_cm, dmax_deg, nom, etat, ou, souci))

pires.sort(reverse=True)
print('AWG_CMP %-34s %9s %9s  %s' % ('clip', 'depl.max', 'rot.max', 'verdict'))
for dc, dd, nom, etat, ou, souci in pires:
    ligne = 'AWG_CMP %-34s %9.4f %9.4f  %s' % (nom, dc, dd, etat)
    if ou and dc > 0:
        ligne += '  (%s)' % ou
    print(ligne)
    for s in souci:
        print('AWG_CMP     ! %s' % s)

print('AWG_CMP VERDICT : %d clips identiques, %d avec ecart, %d disparus'
      % (len(pires) - len(casses), len(casses), len(perdus)))
