# -*- coding: utf-8 -*-
"""BurnPanthera V5 — SON squelette + retarget propre.

Diagnostic mesure : forcer son mesh sur le squelette de Meyo la posait dans
UNE POSE DE REFERENCE QUI N'EST PAS LA SIENNE -> corps retourne et flottant
(constate en jeu). Elle garde donc SON squelette (issu de son FBX a taille
reelle, 170 uu) et les clips de Meyo sont RETARGETES dessus.

Le retarget explosait avant parce que le GLB arrivait a l'echelle 0.01
(rapport 1:100 avec Meyo) ; avec le FBX a taille reelle les deux rigs sont
dans les memes unites et l'operation est saine.
"""
import os
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC = r"C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\burnpanthera\officiel"
DEST = "/Game/Fighters/BP"
RT_DIR = DEST + "/Retarget"
CAPSULE_HALF = 90.0
TARGET_H = 178.0


def say(m):
    unreal.log_warning("[AWG-BP5] " + m)


# --- 0. purge : sans elle, l'import REUTILISE le squelette de l'asset
# existant (cause mesuree du corps retourne et flottant) --------------------
EAL.delete_directory(DEST)
say("purge %s : reste %d assets" % (DEST, len(EAL.list_assets(DEST, recursive=True))))

# --- 1. import avec SON PROPRE squelette -----------------------------------
fbx = os.path.join(SRC, "SK_BurnPantheraV4.fbx")
opts = unreal.FbxImportUI()
opts.set_editor_property("import_mesh", True)
opts.set_editor_property("import_as_skeletal", True)
opts.set_editor_property("import_animations", False)
opts.set_editor_property("import_materials", False)
opts.set_editor_property("import_textures", False)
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
    say("IMPORT RATE")
    raise SystemExit
skel = mesh.skeleton
b = mesh.get_bounds()
say("mesh=%s squelette PROPRE=%s bounds %.0f x %.0f x %.0f uu"
    % (mesh.get_name(), skel.get_name(),
       b.box_extent.x * 2, b.box_extent.y * 2, b.box_extent.z * 2))

mat = EAL.load_asset("/Game/Fighters/BurnPanthera/M_BurnPanthera")
if mat:
    mats = list(mesh.get_editor_property("materials"))
    for m in mats:
        m.set_editor_property("material_interface", mat)
    mesh.set_editor_property("materials", mats)
    say("textures officielles assignees (%d slots)" % len(mats))
EAL.save_loaded_asset(mesh)

# --- 2. retarget des clips de Meyo sur SON squelette ------------------------
da_meyo = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
mesh_meyo = da_meyo.get_editor_property("mesh")
say("source = %s" % mesh_meyo.get_name())

sources = {}
for prop in ("idle_anim", "block_anim", "run_anim", "jump_anim",
             "hit_react_anim", "death_anim", "dash_anim"):
    try:
        a = da_meyo.get_editor_property(prop)
        if a:
            sources[prop] = a
    except Exception:
        pass
chaines = {}
for prop in ("combo_chain", "power_combo", "fatal_combo"):
    try:
        arr = list(da_meyo.get_editor_property(prop))
        chaines[prop] = arr
        for atk in arr:
            an = atk.get_editor_property("anim")
            if an:
                sources["atk_" + an.get_name()] = an
    except Exception:
        chaines[prop] = []
for prop in ("power1", "power2", "counter_attack"):
    try:
        atk = da_meyo.get_editor_property(prop)
        an = atk.get_editor_property("anim") if atk else None
        if an:
            sources["atk_" + an.get_name()] = an
    except Exception:
        pass
say("clips a retargeter : %d" % len(sources))

retargeted = {}
try:
    def rig_pour(nom, m):
        p = RT_DIR + "/" + nom
        r = EAL.load_asset(p) if EAL.does_asset_exist(p) else None
        if not r:
            r = ASSET_TOOLS.create_asset(nom, RT_DIR, unreal.IKRigDefinition,
                                         unreal.IKRigDefinitionFactory())
        c = unreal.IKRigController.get_controller(r)
        c.set_skeletal_mesh(m)
        c.apply_auto_generated_retarget_definition()
        EAL.save_loaded_asset(r)
        say("  rig %-16s chaines=%d pelvis=%s"
            % (nom, len(c.get_retarget_chains()), c.get_retarget_root()))
        return r

    rig_bp = rig_pour("IK_BP", mesh)
    rig_meyo = rig_pour("IK_MeyoSrc", mesh_meyo)

    p = RT_DIR + "/RTG_Meyo_to_BP"
    rtg = EAL.load_asset(p) if EAL.does_asset_exist(p) else None
    if not rtg:
        rtg = ASSET_TOOLS.create_asset("RTG_Meyo_to_BP", RT_DIR,
                                       unreal.IKRetargeter, unreal.IKRetargetFactory())
    trc = unreal.IKRetargeterController.get_controller(rtg)
    trc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, rig_meyo)
    trc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, rig_bp)
    if trc.get_num_retarget_ops() < 9:
        for op in ("/Script/IKRig.IKRetargetPelvisMotionOp",
                   "/Script/IKRig.IKRetargetFKChainsOp",
                   "/Script/IKRig.IKRetargetIKChainsOp"):
            trc.add_retarget_op(op)
    trc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    EAL.save_loaded_asset(rtg)
    say("retargeter pret : ops=%d" % trc.get_num_retarget_ops())

    uniques, vus = [], set()
    for a in sources.values():
        if a.get_path_name() not in vus:
            vus.add(a.get_path_name())
            uniques.append(a)
    data = [unreal.AssetRegistryHelpers.create_asset_data(a) for a in uniques]
    out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        data, mesh_meyo, mesh, rtg, search="", replace="", prefix="BP_",
        suffix="", include_referenced_assets=False, overwrite_existing_files=True)
    for ad in out:
        a = ad.get_asset()
        if not a:
            continue
        cur = a.get_path_name().rsplit(".", 1)[0]
        dst = "%s/%s" % (RT_DIR, a.get_name())
        if not cur.startswith(RT_DIR):
            if EAL.does_asset_exist(dst):
                EAL.delete_asset(dst)
            if EAL.rename_asset(cur, dst):
                a = EAL.load_asset(dst)
        retargeted[a.get_name()] = a
        EAL.save_loaded_asset(a)
    say("clips retargetes : %d" % len(retargeted))
except Exception:
    say("retarget echoue :\n%s" % traceback.format_exc())


def rt(anim):
    return retargeted.get("BP_" + anim.get_name()) if anim else None


# --- 3. la fiche ------------------------------------------------------------
da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_BurnPanthera")
da.set_editor_property("mesh", mesh)
raw_h = b.box_extent.z * 2.0
scale = round(TARGET_H / raw_h, 4) if raw_h > 1 else 1.0
min_z = (b.origin.z - b.box_extent.z) * scale
da.set_editor_property("mesh_scale", scale)
da.set_editor_property("mesh_z_offset", -CAPSULE_HALF - min_z)
say("ancrage rawH=%.1f scale=%.4f zOff=%.1f" % (raw_h, scale, -CAPSULE_HALF - min_z))
da.set_editor_property("robe_cloth", None)
da.set_editor_property("aura_overlay", None)
da.set_editor_property("dodge_speed_mult", 2.2)

for prop in ("idle_anim", "block_anim", "run_anim", "jump_anim",
             "hit_react_anim", "death_anim", "dash_anim"):
    a = rt(sources.get(prop))
    if a:
        da.set_editor_property(prop, a)
        say("   %-15s = %s" % (prop, a.get_name()))
for prop, arr in chaines.items():
    nouv = []
    for atk in arr:
        r = rt(atk.get_editor_property("anim"))
        if r:
            atk.set_editor_property("anim", r)
        nouv.append(atk)
    if nouv:
        da.set_editor_property(prop, nouv)
for prop in ("power1", "power2", "counter_attack"):
    try:
        atk = da_meyo.get_editor_property(prop)
        if atk:
            r = rt(atk.get_editor_property("anim"))
            if r:
                atk.set_editor_property("anim", r)
            da.set_editor_property(prop, atk)
    except Exception:
        pass

say("fiche sauvee : %s" % EAL.save_loaded_asset(da))
say("BURNPANTHERA V5 TERMINEE — son squelette, clips retargetes, LAVE")
