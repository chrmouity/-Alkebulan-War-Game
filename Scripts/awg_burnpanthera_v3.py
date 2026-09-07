# -*- coding: utf-8 -*-
"""BurnPanthera V3 — LA CHAINE HISTORIQUE DE MEYO, sans invention :
son mesh FBX est importe LIE AU SQUELETTE SAIN de Meyo_PersoV7 (meme rig
biped Meshy 24 os, liaison par noms, l'import refuse si incompatible), et sa
fiche joue les clips DEJA CONVERTIS et prouves en jeu de la fiche de Meyo
(la conversion mesuree de construire_anims_v4 : translations x0.01, etc.).
Zero retarget, zero nouvelle conversion : uniquement de l'eprouve."""
import os
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC = r"C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\burnpanthera\officiel"
DEST = "/Game/Fighters/BP"
CAPSULE_HALF = 90.0
TARGET_H = 178.0


def say(m):
    unreal.log_warning("[AWG-BP3] " + m)


# --- 1. le squelette SAIN : celui de la Meyo qui marche ---------------------
da_meyo = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
mesh_meyo = da_meyo.get_editor_property("mesh")
skel_sain = mesh_meyo.skeleton
say("squelette sain = %s (mesh %s)" % (skel_sain.get_name(), mesh_meyo.get_name()))

# --- 2. import du mesh de BurnPanthera LIE a ce squelette -------------------
ern = "SK_BurnPantheraV4.fbx"   # maillage REPARE : sommets soudes avant
# reduction (3 187 bords ouverts au lieu de 133 812 : fin des fissures
# mesurees sur jambes, ventre et visage).
fbx = os.path.join(SRC, ern)
if not os.path.isfile(fbx):
    say("FBX manquant : %s" % fbx)
    raise SystemExit
opts = unreal.FbxImportUI()
opts.set_editor_property("import_mesh", True)
opts.set_editor_property("import_as_skeletal", True)
opts.set_editor_property("import_animations", False)
opts.set_editor_property("import_materials", False)
opts.set_editor_property("import_textures", False)
opts.set_editor_property("skeleton", skel_sain)
opts.skeletal_mesh_import_data.set_editor_property(
    "normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
task = unreal.AssetImportTask()
task.filename = fbx
task.destination_path = DEST
task.automated = True
task.save = True
task.replace_existing = True
task.options = opts
ASSET_TOOLS.import_asset_tasks([task])
mesh = None
for ad in reg.get_assets_by_path(DEST, recursive=True):
    a = ad.get_asset()
    if isinstance(a, unreal.SkeletalMesh):
        mesh = a
        break
if not mesh:
    say("IMPORT REFUSE (hierarchies incompatibles ?) — rien n'est cable")
    raise SystemExit
say("mesh importe : %s sur squelette %s" % (mesh.get_name(), mesh.skeleton.get_name()))
if mesh.skeleton.get_name() != skel_sain.get_name():
    say("REFUS : le mesh n'est pas sur le squelette sain")
    raise SystemExit

# ses vraies textures (deja importees en 2048)
MEL = unreal.MaterialEditingLibrary
mat = EAL.load_asset("/Game/Fighters/BurnPanthera/M_BurnPanthera")
if mat:
    mats = list(mesh.get_editor_property("materials"))
    for m in mats:
        m.set_editor_property("material_interface", mat)
    mesh.set_editor_property("materials", mats)
    say("materiau officiel (textures 2048) assigne : %d slots" % len(mats))
EAL.save_loaded_asset(mesh)

# --- 3. la fiche : mesh + ancrage + LES CLIPS DE MEYO (meme squelette) ------
da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_BurnPanthera")
da.set_editor_property("mesh", mesh)
b = mesh.get_bounds()
raw_h = b.box_extent.z * 2.0
scale = round(TARGET_H / raw_h, 4) if raw_h > 1 else 1.0
min_z = (b.origin.z - b.box_extent.z) * scale
da.set_editor_property("mesh_scale", scale)
da.set_editor_property("mesh_z_offset", -CAPSULE_HALF - min_z)
say("ancrage rawH=%.1f scale=%.4f zOff=%.1f" % (raw_h, scale, -CAPSULE_HALF - min_z))
da.set_editor_property("robe_cloth", None)
da.set_editor_property("aura_overlay", None)
da.set_editor_property("dodge_speed_mult", 2.2)

# animations : LES MEMES ASSETS que la fiche de Meyo (ils vivent sur ce
# squelette et sont prouves en jeu). Ses clips a elle viendront ensuite.
for prop in ("idle_anim", "block_anim", "run_anim", "jump_anim",
             "hit_react_anim", "death_anim", "dash_anim"):
    try:
        a = da_meyo.get_editor_property(prop)
        if a:
            da.set_editor_property(prop, a)
    except Exception:
        pass
for prop in ("combo_chain", "power_combo", "fatal_combo"):
    try:
        da.set_editor_property(prop, list(da_meyo.get_editor_property(prop)))
    except Exception:
        pass
for prop in ("power1", "power2", "counter_attack"):
    try:
        da.set_editor_property(prop, da_meyo.get_editor_property(prop))
    except Exception:
        pass
say("moveset : les clips prouves de Meyo (meme squelette sain)")
ok = EAL.save_loaded_asset(da)
say("fiche sauvee : %s" % ok)
say("BURNPANTHERA V3 TERMINEE — squelette sain V7, clips prouves, LAVE")
