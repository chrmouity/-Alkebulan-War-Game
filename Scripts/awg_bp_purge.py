# -*- coding: utf-8 -*-
"""Vide /Game/Fighters/BP pour que le prochain import cree SON PROPRE
squelette (sinon Unreal reutilise celui de l'asset existant)."""
import unreal
EAL = unreal.EditorAssetLibrary
unreal.log_warning("[AWG-PURGE] suppression de /Game/Fighters/BP")
ok = EAL.delete_directory("/Game/Fighters/BP")
unreal.log_warning("[AWG-PURGE] resultat=%s reste=%d assets"
                   % (ok, len(EAL.list_assets("/Game/Fighters/BP", recursive=True))))
