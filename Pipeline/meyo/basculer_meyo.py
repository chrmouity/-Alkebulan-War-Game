# -*- coding: utf-8 -*-
"""Etape 2 : bascule Meyo sur le mesh corrige. Conserve l'ancienne reference."""
import unreal
EAL = unreal.EditorAssetLibrary
def dire(m): unreal.log_warning("[SWAP] " + m)

NEUF = "/Game/Fighters/MeyoV4_Fixed/MeyoV4_Fixed"
cible = None
for p in EAL.list_assets("/Game", recursive=True):
    n = p.split("/")[-1].split(".")[0]
    if n.startswith("DA_Fighter") and "Meyo" in n:
        cible = p.split(".")[0]; break
if not cible:
    raise RuntimeError("DA_Fighter_Meyo introuvable")
dire("data asset: %s" % cible)

d = EAL.load_asset(cible)
ancien = d.get_editor_property("mesh")
dire("ANCIENNE REFERENCE (pour rollback): %s"
     % (ancien.get_path_name() if ancien else "aucune"))
neuf = EAL.load_asset(NEUF)
d.set_editor_property("mesh", neuf)
EAL.save_loaded_asset(d)
dire("NOUVELLE REFERENCE: %s" % d.get_editor_property("mesh").get_path_name())

# les animations restent liees a l'ancien squelette : on le signale
for champ in ("idle_anim", "run_anim", "jump_anim", "block_anim"):
    try:
        a = d.get_editor_property(champ)
        if a:
            sk = a.get_skeleton()
            dire("  %-11s = %-34s squelette=%s" % (champ, a.get_name(),
                 sk.get_name() if sk else "-"))
    except Exception:
        pass
dire("SWAP FIN")
