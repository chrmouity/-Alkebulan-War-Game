# -*- coding: utf-8 -*-
"""Orchestrateur du pipeline de production 3D d'Alkebulan War Game.

Usage :
    python Pipeline/awg_pipeline.py "panthere de vent stylisee anime" --nom PanthereVent
    python Pipeline/awg_pipeline.py --reprendre runs/2026-08-03_1042_PanthereVent

Chaque etape ecrit dans Pipeline/runs/<id>/ et n'ecrit JAMAIS dans le jeu avant
l'etape 5. Une etape qui echoue arrete le run : le projet reste intact.
"""
import argparse
import datetime as _dt
import json
import os
import subprocess
import sys
import time
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIPELINE = os.path.join(RACINE, "Pipeline")
RUNS = os.path.join(PIPELINE, "runs")
BLENDER = r"C:\Program Files\Blender Foundation\Blender 4.0\blender.exe"
UE_CMD = r"C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
UE_EDITOR = r"C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe"
UPROJECT = os.path.join(RACINE, "Alkebulan_War_Game.uproject")
RC = "http://localhost:30010/remote/object/call"
CLE_TEST_MESHY = "msy_dummy_api_key_for_test_mode_12345678"


def cles():
    """Clés API. Absentes -> mode test Meshy (aucun credit consomme)."""
    chemin = os.path.join(PIPELINE, "cles.json")
    if os.path.exists(chemin):
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)
    return {"meshy": CLE_TEST_MESHY, "tripo": ""}


class Run:
    """Un run = un dossier horodate + un journal. Toute etape y laisse sa trace."""

    def __init__(self, nom, prompt):
        horodate = _dt.datetime.now().strftime("%Y-%m-%d_%H%M")
        self.id = "%s_%s" % (horodate, nom)
        self.dossier = os.path.join(RUNS, self.id)
        os.makedirs(self.dossier, exist_ok=True)
        self.nom = nom
        self.journal = []
        self.ecrire_etape("depart", {"prompt": prompt, "nom": nom})

    def chemin(self, *parties):
        return os.path.join(self.dossier, *parties)

    def ecrire_etape(self, etape, donnees):
        donnees = dict(donnees, etape=etape, heure=_dt.datetime.now().isoformat())
        self.journal.append(donnees)
        with open(self.chemin("journal.json"), "w", encoding="utf-8") as f:
            json.dump(self.journal, f, indent=2, ensure_ascii=False)
        print("[%s] %s" % (etape, json.dumps(donnees, ensure_ascii=False)[:200]))


# --------------------------------------------------------------------------
# Etape 1 : genese du modele (Meshy ou Tripo3D)
# --------------------------------------------------------------------------
def etape1_generer(run, prompt, fournisseur="meshy", style=None):
    k = cles()
    if fournisseur == "meshy":
        entete = {"Authorization": "Bearer %s" % k["meshy"],
                  "Content-Type": "application/json"}
        # art_style n'accepte que "realistic" sur cette version de l'API : on ne
        # l'envoie que s'il est explicitement demande, sinon Meshy refuse (400).
        charge = {"mode": "preview", "prompt": prompt}
        if style:
            charge["art_style"] = style
        corps = json.dumps(charge).encode()
        req = urllib.request.Request("https://api.meshy.ai/openapi/v2/text-to-3d",
                                     data=corps, headers=entete, method="POST")
        with urllib.request.urlopen(req, timeout=60) as r:
            tache = json.load(r)["result"]
        run.ecrire_etape("1_tache_creee", {"fournisseur": "meshy", "tache": tache})

        url_etat = "https://api.meshy.ai/openapi/v2/text-to-3d/%s" % tache
        for _ in range(120):  # 10 min max
            req = urllib.request.Request(url_etat, headers=entete)
            with urllib.request.urlopen(req, timeout=60) as r:
                etat = json.load(r)
            if etat.get("status") == "SUCCEEDED":
                break
            if etat.get("status") in ("FAILED", "CANCELED"):
                raise RuntimeError("Meshy a echoue: %s" % etat.get("task_error"))
            time.sleep(5)
        else:
            raise TimeoutError("Meshy: delai depasse")

        url_glb = etat["model_urls"]["glb"]
        brut = run.chemin("1_brut.glb")
        urllib.request.urlretrieve(url_glb, brut)
        run.ecrire_etape("1_telecharge", {"fichier": brut,
                                          "octets": os.path.getsize(brut)})
        return brut
    raise NotImplementedError("fournisseur %s: a brancher sur le meme contrat" % fournisseur)


# --------------------------------------------------------------------------
# Etapes 2-4 : Blender headless (import, correction, export)
# --------------------------------------------------------------------------
def etapes234_blender(run, glb):
    script = os.path.join(PIPELINE, "blender_corriger.py")
    sortie = run.chemin("4_export")
    os.makedirs(sortie, exist_ok=True)
    cmd = [BLENDER, "--background", "--python", script, "--",
           "--entree", glb, "--sortie", sortie, "--nom", run.nom]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    rapport = [l for l in res.stdout.splitlines() if l.startswith("AWG_BL")]
    run.ecrire_etape("234_blender", {"code": res.returncode, "rapport": rapport})
    if res.returncode != 0:
        raise RuntimeError("Blender a echoue:\n%s" % res.stdout[-2000:])
    fbx = os.path.join(sortie, "%s.fbx" % run.nom)
    if not os.path.exists(fbx):
        raise RuntimeError("Blender n'a pas produit %s" % fbx)
    return fbx


# --------------------------------------------------------------------------
# Etape 5 : import Unreal (toujours dans /Game/Generated)
# --------------------------------------------------------------------------
def etape5_importer(run, fbx):
    script = os.path.join(PIPELINE, "ue_importer.py")
    os.environ["AWG_FBX"] = fbx
    os.environ["AWG_NOM"] = run.nom
    cmd = [UE_CMD, UPROJECT, "-ExecutePythonScript=%s" % script,
           "-stdout", "-unattended", "-nosplash"]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=1200)
    lignes = [l for l in res.stdout.splitlines() if "AWG_IMPORT" in l]
    run.ecrire_etape("5_import_ue", {"code": res.returncode, "lignes": lignes})
    if not any("OK" in l for l in lignes):
        raise RuntimeError("import Unreal non confirme")
    return "/Game/Generated/%s" % run.nom


# --------------------------------------------------------------------------
# Etape 6 : test en jeu + captures, par Remote Control
# --------------------------------------------------------------------------
def _rc(objet, fonction, params=None):
    corps = json.dumps({"objectPath": objet, "functionName": fonction,
                        "parameters": params or {}}).encode()
    req = urllib.request.Request(RC, data=corps, method="PUT",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def etape6_tester(run, carte="Arena_Slice", captures=6):
    jeu = subprocess.Popen([UE_EDITOR, UPROJECT, carte, "-game", "-windowed",
                            "-resx=1280", "-resy=720", "-AutoDuel",
                            "-RCWebControlEnable"])
    try:
        monde = "/Game/Maps/%s.%s" % (carte, carte)
        for _ in range(40):  # attente du serveur Remote Control
            try:
                _rc("/Script/Engine.Default__KismetSystemLibrary", "GetGameName")
                break
            except Exception:
                time.sleep(5)
        else:
            raise TimeoutError("Remote Control injoignable")

        pc = _rc("/Script/Engine.Default__GameplayStatics", "GetPlayerController",
                 {"WorldContextObject": monde, "PlayerIndex": 0})["ReturnValue"]
        _rc("%s:PersistentLevel.AWGFightingGameMode_0" % monde, "ConfirmSelection")
        time.sleep(6)
        avant = _lister_captures()
        for _ in range(captures):
            _rc("/Script/Engine.Default__KismetSystemLibrary", "ExecuteConsoleCommand",
                {"WorldContextObject": monde, "Command": "HighResShot 1280x720",
                 "SpecificPlayer": pc})
            time.sleep(4)
        nouvelles = [c for c in _lister_captures() if c not in avant]
        run.ecrire_etape("6_test", {"captures": nouvelles})
        return nouvelles
    finally:
        jeu.terminate()


def _lister_captures():
    d = os.path.join(RACINE, "Saved", "Screenshots", "WindowsEditor")
    return sorted(os.path.join(d, f) for f in os.listdir(d)) if os.path.isdir(d) else []


def rapport(run, captures, chemin_ue):
    lignes = ["# Rapport de run — %s" % run.id, "",
              "## Fait", "- asset genere, corrige, exporte, importe dans `%s`" % chemin_ue,
              "", "## Verifie",
              "- %d captures prises dans le jeu en marche" % len(captures)]
    lignes += ["  - `%s`" % os.path.basename(c) for c in captures]
    lignes += ["", "## Non verifie",
               "- la lisibilite artistique reste a valider a l'oeil : le pipeline",
               "  ne se prononce pas sur la qualite visuelle."]
    with open(run.chemin("rapport.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lignes))
    return run.chemin("rapport.md")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt", nargs="?", help="description du modele a generer")
    ap.add_argument("--nom", required=False, default="Asset")
    ap.add_argument("--fournisseur", default="meshy", choices=["meshy", "tripo"])
    ap.add_argument("--style", default=None, help="art_style Meshy (ex: realistic)")
    ap.add_argument("--depuis-glb", help="repartir d'un GLB deja telecharge")
    ap.add_argument("--sans-test", action="store_true")
    a = ap.parse_args()
    if not a.prompt and not a.depuis_glb:
        ap.error("donne un prompt ou --depuis-glb")

    os.makedirs(RUNS, exist_ok=True)
    run = Run(a.nom, a.prompt or a.depuis_glb)
    glb = a.depuis_glb or etape1_generer(run, a.prompt, a.fournisseur, a.style)
    fbx = etapes234_blender(run, glb)
    chemin_ue = etape5_importer(run, fbx)
    captures = [] if a.sans_test else etape6_tester(run)
    print("RAPPORT: %s" % rapport(run, captures, chemin_ue))


if __name__ == "__main__":
    sys.exit(main())
