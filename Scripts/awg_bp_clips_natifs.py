# -*- coding: utf-8 -*-
"""Diagnostic + correctif : ses CLIPS NATIFS sur SON squelette.

Mesure en jeu : avec les clips de Meyo retargetes, sa tete est a 1,2 uu de
son bassin — le squelette s'ecrase parce que ces clips portent les
translations converties de Meyo (facteur 0,01 de sa chaine historique), qui
ne correspondent pas aux longueurs d'os de BurnPanthera.

Ses clips natifs (exportes par la meme recette que son mesh, donc a la meme
echelle) n'ont pas ce probleme : on les importe sur SON squelette et on les
cable. On mesure ensuite l'ecart tete/bassin pour confirmer.
"""
import os
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC = r"C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\burnpanthera\officiel"
DEST = "/Game/Fighters/BP"
ANIMS = DEST + "/Natifs"


def say(m):
    unreal.log_warning("[AWG-NAT] " + m)


mesh = EAL.load_asset(DEST + "/SK_BurnPantheraV4")
skel = mesh.skeleton
say("squelette cible : %s" % skel.get_name())

# longueurs de reference du squelette (ce que les clips DOIVENT respecter)
try:
    rp = mesh.get_editor_property("reference_skeleton")
except Exception:
    pass

# clips RE-EXPORTES a la recette du mesh (les anciens ANIM_BP_* dataient de
# la version qui appliquait la rotation glTF : repere different -> personnage
# sous le sol et replie).
fichiers = [("BPANIM_Course.fbx", "Course"),
            ("BPANIM_Marche.fbx", "Marche")]
natifs = {}
for f, joli in fichiers:
    chemin = os.path.join(SRC, f)
    if not os.path.isfile(chemin):
        say("absent : %s" % f)
        continue
    o = unreal.FbxImportUI()
    o.set_editor_property("import_mesh", False)
    o.set_editor_property("import_as_skeletal", False)
    o.set_editor_property("import_animations", True)
    o.set_editor_property("import_materials", False)
    o.set_editor_property("import_textures", False)
    o.set_editor_property("skeleton", skel)
    o.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    t = unreal.AssetImportTask()
    t.filename = chemin
    t.destination_path = ANIMS + "/" + joli
    t.automated = True
    t.save = True
    t.replace_existing = True
    t.options = o
    ASSET_TOOLS.import_asset_tasks([t])
    seq = None
    for ad in reg.get_assets_by_path(ANIMS + "/" + joli, recursive=True):
        a = ad.get_asset()
        if isinstance(a, unreal.AnimSequence):
            seq = a
            break
    if seq:
        natifs[joli] = seq
        say("%s -> %s (%.2fs) sur %s" % (joli, seq.get_name()[:34],
            seq.get_play_length(), seq.get_editor_property("skeleton").get_name()))

# --- cablage : ses clips natifs partout ou c'est possible -------------------
da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_BurnPanthera")
course = natifs.get("Course")
marche = natifs.get("Marche")
if course:
    for prop in ("run_anim", "dash_anim"):
        da.set_editor_property(prop, course)
    say("run/dash = %s (NATIF)" % course.get_name()[:34])
if marche:
    for prop in ("idle_anim", "block_anim"):
        da.set_editor_property(prop, marche)
    say("idle/block = %s (NATIF, en attendant sa garde)" % marche.get_name()[:34])
say("fiche sauvee : %s" % EAL.save_loaded_asset(da))
say("CLIPS NATIFS CABLES")
