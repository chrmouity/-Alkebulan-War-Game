"""Lecture d'un profil CSV : ce qui compte, et rien d'autre.

On ecarte les 400 premieres images : elles couvrent le menu et l'apparition
des combattants, pas le combat. Le regime etabli est la seule chose a
optimiser.
"""
import csv
import json
import statistics
import sys
from pathlib import Path

DEBUT = 400


def serie(rows, col):
    v = []
    for r in rows[DEBUT:]:
        try:
            x = float(r.get(col, ''))
        except (TypeError, ValueError):
            continue
        if 0 < x < 100000:
            v.append(x)
    return sorted(v)


def resume(chemin, etiquette):
    rows = list(csv.DictReader(
        open(chemin, encoding='utf-8', errors='ignore')))
    ft = serie(rows, 'FrameTime')
    if not ft:
        print('profil vide')
        return {}
    d = {'etiquette': etiquette, 'images': len(ft)}
    d['fps_moyen'] = round(1000.0 / statistics.mean(ft), 1)
    d['fps_median'] = round(1000.0 / ft[len(ft) // 2], 1)
    d['fps_bas_5pc'] = round(1000.0 / ft[int(len(ft) * 0.95)], 1)
    d['ms_moyen'] = round(statistics.mean(ft), 2)
    d['ms_median'] = round(ft[len(ft) // 2], 2)
    d['ms_pire_5pc'] = round(ft[int(len(ft) * 0.95)], 2)
    for col, cle in (('GPUTime', 'gpu'), ('GameThreadTime', 'fil_jeu'),
                     ('RenderThreadTime', 'fil_rendu'),
                     ('RHIThreadTime', 'fil_rhi'),
                     ('RHI/DrawCalls', 'draw_calls'),
                     ('RHI/PrimitivesDrawn', 'triangles')):
        v = serie(rows, col)
        if v:
            d[cle + '_moyen'] = round(statistics.mean(v), 2)
            d[cle + '_median'] = round(v[len(v) // 2], 2)

    postes = []
    for c in rows[0]:
        if not (c.startswith('GPU/') or c.startswith('Exclusive/')):
            continue
        v = serie(rows, c)
        if v and statistics.mean(v) > 0.2:
            postes.append((round(statistics.mean(v), 2), c))
    d['postes'] = [{'ms': m, 'nom': c} for m, c in sorted(postes, reverse=True)[:16]]

    print('%s — %d images de combat' % (etiquette, d['images']))
    print('  FPS   moyen %5.1f   median %5.1f   5%% bas %5.1f'
          % (d['fps_moyen'], d['fps_median'], d['fps_bas_5pc']))
    print('  ms    moyen %5.2f   median %5.2f   pire5%% %5.2f'
          % (d['ms_moyen'], d['ms_median'], d['ms_pire_5pc']))
    print('  GPU %5.2f | fil jeu %5.2f | fil rendu %5.2f | RHI %5.2f'
          % (d.get('gpu_moyen', 0), d.get('fil_jeu_moyen', 0),
             d.get('fil_rendu_moyen', 0), d.get('fil_rhi_moyen', 0)))
    print('  draw calls %s | triangles %s'
          % (d.get('draw_calls_median'), d.get('triangles_median')))
    print('  --- postes ---')
    for p in d['postes'][:12]:
        print('  %-46s %7.2f ms' % (p['nom'][:46], p['ms']))
    return d


if __name__ == '__main__':
    chemin = sys.argv[1]
    etiquette = sys.argv[2] if len(sys.argv) > 2 else Path(chemin).stem
    res = resume(chemin, etiquette)
    if res:
        Path(chemin).with_suffix('.json').write_text(
            json.dumps(res, indent=2), encoding='utf-8')
