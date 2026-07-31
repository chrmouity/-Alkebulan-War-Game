# -*- coding: utf-8 -*-
"""Why is Meyo brown? Dump her skeletal mesh's material slots: material name,
parent flags, textures, blend mode. If a slot is empty or its material lost
used_with_skeletal_mesh, that's the mud."""
import unreal

EAL = unreal.EditorAssetLibrary
P = ("/Game/Fighters/MeyoV3/Anims/Combo/Meshy_AI_biped_Animation_Weapon_Combo_1_withSkin/"
     "SkeletalMeshes/Meshy_AI_biped_Animation_Weapon_Combo_1_withSkin")


def say(m):
    unreal.log_warning("[AWG-DIAG] " + m)


mesh = EAL.load_asset(P)
if not mesh:
    say("MESH INTROUVABLE: " + P)
else:
    mats = mesh.get_editor_property("materials")
    say("%d slots" % len(mats))
    for i, sm in enumerate(mats):
        mi = sm.get_editor_property("material_interface")
        if not mi:
            say("slot %d: VIDE" % i)
            continue
        base = mi.get_base_material() if hasattr(mi, "get_base_material") else mi
        flags = ""
        try:
            flags = "skel=%s" % base.get_editor_property("used_with_skeletal_mesh")
        except Exception:
            pass
        texs = []
        try:
            used = mi.get_used_textures()
            texs = [t.get_name() for t in used][:4]
        except Exception:
            pass
        say("slot %d: %s (base=%s %s) tex=%s"
            % (i, mi.get_name(), base.get_name(), flags, ",".join(texs) if texs else "AUCUNE"))
    # textures présentes dans le dossier ?
    folder = P.rsplit("/", 1)[0].replace("/SkeletalMeshes", "")
    n_tex = 0
    for ap in EAL.list_assets(folder, recursive=True):
        if "Texture" in str(EAL.find_asset_data(ap).asset_class_path.asset_name):
            n_tex += 1
    say("textures dans %s : %d" % (folder, n_tex))
say("DIAG DONE")
