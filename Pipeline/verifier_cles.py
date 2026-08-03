# -*- coding: utf-8 -*-
"""Verifie que les cles de Pipeline/cles.json fonctionnent vraiment.

    python Pipeline/verifier_cles.py

N'affiche jamais la cle : uniquement son prefixe, sa longueur et le verdict du
serveur. Une cle invalide se voit tout de suite au lieu de faire echouer un run
complet vingt minutes plus tard.
"""
import json
import os
import sys
import urllib.error
import urllib.request

PIPELINE = os.path.dirname(os.path.abspath(__file__))
CLES = os.path.join(PIPELINE, "cles.json")


def masquer(cle):
    if not cle:
        return "(vide)"
    return "%s… (%d caracteres)" % (cle[:6], len(cle))


def appeler(url, entetes):
    req = urllib.request.Request(url, headers=entetes)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, ""
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:200].decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def verifier_meshy(cle):
    if not cle:
        return "Meshy : aucune cle -> le pipeline tournera en mode test"
    code, detail = appeler(
        "https://api.meshy.ai/openapi/v2/text-to-3d?page_size=1",
        {"Authorization": "Bearer %s" % cle})
    if code == 200:
        return "Meshy : OK (%s)" % masquer(cle)
    if code in (401, 403):
        return "Meshy : REFUSEE (%s) — cle invalide ou offre sans acces API" % masquer(cle)
    return "Meshy : reponse inattendue %s — %s" % (code, detail)


def verifier_tripo(cle):
    if not cle:
        return "Tripo3D : aucune cle -> fournisseur indisponible"
    code, detail = appeler("https://api.tripo3d.ai/v2/openapi/user/balance",
                           {"Authorization": "Bearer %s" % cle})
    if code == 200:
        return "Tripo3D : OK (%s)" % masquer(cle)
    if code in (401, 403):
        return "Tripo3D : REFUSEE (%s)" % masquer(cle)
    return "Tripo3D : reponse inattendue %s — %s" % (code, detail)


def main():
    if not os.path.exists(CLES):
        print("Pipeline/cles.json est absent.")
        return 1
    with open(CLES, encoding="utf-8") as f:
        k = json.load(f)
    print(verifier_meshy(k.get("meshy", "").strip()))
    print(verifier_tripo(k.get("tripo", "").strip()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
