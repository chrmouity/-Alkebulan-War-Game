# -*- coding: utf-8 -*-
"""Etape 5 : import de l'asset corrige dans Unreal.

Execute par UnrealEditor-Cmd -ExecutePythonScript. Ecrit uniquement dans
/Game/Generated/<nom> : aucun asset existant du jeu ne peut etre ecrase.
"""
import os

import unreal

FBX = os.environ.get("AWG_FBX", "")
NOM = os.environ.get("AWG_NOM", "Asset")
DEST = "/Game/Generated/%s" % NOM


def dire(m):
    unreal.log_warning("AWG_IMPORT %s" % m)


def importer():
    if not FBX or not os.path.exists(FBX):
        dire("ECHEC: fichier introuvable %s" % FBX)
        return None

    options = unreal.FbxImportUI()
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_textures", True)
    options.set_editor_property("import_materials", True)
    options.set_editor_property("automated_import_should_detect_type", True)

    tache = unreal.AssetImportTask()
    tache.set_editor_property("filename", FBX)
    tache.set_editor_property("destination_path", DEST)
    tache.set_editor_property("automated", True)
    tache.set_editor_property("replace_existing", True)
    tache.set_editor_property("save", True)
    tache.set_editor_property("options", options)

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([tache])
    crees = list(tache.get_editor_property("imported_object_paths") or [])
    if not crees:
        dire("ECHEC: aucun asset cree")
        return None
    for c in crees:
        dire("cree: %s" % c)
    dire("OK %d asset(s) dans %s" % (len(crees), DEST))
    return crees


importer()
