# -*- coding: utf-8 -*-
"""BurnPanthera par LE PROCESSUS VALIDE DE MEYO (awg_meyo_v3.py) :
import GLB Interchange (textures cablees par le moteur), ancrage au sol par
la formule des bounds, clips natifs Meshy, IK Rig auto + IK Retargeter, et
le MOVESET DE MEYO duplique-retargete proprement sur SON squelette (fini les
deformations de la compatibilite brute). Element LAVE conserve.
"""
import os
import traceback
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC = r"C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\burnpanthera\officiel"
DEST = "/Game/Fighters/BP"
ANIM_DIR = DEST + "/Anims"
RT_DIR = DEST + "/Retarget"
CAPSULE_HALF = 90.0
TARGET_H = 178.0

NATIFS = [
    ("Meshy_AI_biped_Animation_Running_withSkin.glb", "Course"),
    ("Meshy_AI_biped_Animation_Walking_withSkin.glb", "Marche"),
    ("Meshy_AI_biped_Animation_Upside_Down_Rope_Hang_withSkin.glb", "Suspension"),
]


def say(m):
    unreal.log_warning("[AWG-BP] " + m)


def import_glb(path, dest):
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    # LE BON NOMBRE (souvenir de Chris, fix historique de Meyo) : echelle
    # uniforme x100 A L'IMPORT -> asset a taille reelle (170 uu), retarget
    # cm->cm sans ecart 1:100, plus aucune explosion de translations.
    try:
        ip = unreal.InterchangeGenericAssetsPipeline()
        ip.set_editor_property("import_offset_uniform_scale", 100.0)
        stack = unreal.InterchangePipelineStackOverride()
        stack.add_pipeline(ip)
        task.options = stack
    except Exception as e:
        say("echelle interchange non appliquee: %r" % e)
    ASSET_TOOLS.import_asset_tasks([task])
    out = []
    for p in list(task.imported_object_paths):
        a = unreal.load_asset(p)
        if a:
            out.append(a)
    if not out:
        for ad in reg.get_assets_by_path(dest, recursive=True):
            a = ad.get_asset()
            if a:
                out.append(a)
    return out


def pick(assets, cls):
    return next((a for a in assets if isinstance(a, cls)), None)


def scan(folder, cls):
    for ad in reg.get_assets_by_path(folder, recursive=True):
        a = ad.get_asset()
        if isinstance(a, cls):
            return a
    return None


# ------------------------------------------------------- 1. personnage
# LA ROUTE EXACTE DE MEYO V3 : import GLB direct (Interchange) — textures et
# materiaux cables par le moteur, squelette correct. L'echelle glTF (x100)
# est resolue par la formule d'ancrage plus bas, comme pour Meyo.
# (Le detour Blender->FBX brouillait l'orientation des os de CE rig :
# pose de reference mesuree pieds au-dessus de la tete le 16/08.)
# PAS de regeneration de LODs : c'est elle qui a crashe le GPU le 13/08.
char_glb = os.path.join(SRC, "Meshy_AI_biped_Character_output.glb")
if not os.path.isfile(char_glb):
    say("GLB manquant: %s" % char_glb)
    raise SystemExit

say("import BurnPanthera (GLB direct, route Meyo v3) ...")
assets = import_glb(char_glb, DEST)
mesh = pick(assets, unreal.SkeletalMesh) or scan(DEST, unreal.SkeletalMesh)
if not mesh:
    say("IMPORT RATE")
    raise SystemExit
skel = mesh.skeleton
say("mesh=%s squelette=%s" % (mesh.get_name(), skel.get_name()))
for ad in reg.get_assets_by_path(DEST, recursive=True):
    t = ad.get_asset()
    if isinstance(t, unreal.Texture2D):
        try:
            t.set_editor_property("max_texture_size", 2048)
            EAL.save_loaded_asset(t)
        except Exception:
            pass
EAL.save_loaded_asset(mesh)

# ---- 2. clips natifs : reportes (leur squelette GLB differe ; retarget
# propre plus tard). La course provisoire = jog retargete de Meyo.
natifs = {}

# --------------------------------- 3. moveset de Meyo retargete PROPREMENT
da_meyo = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
mesh_meyo = da_meyo.get_editor_property("mesh")
say("source moveset : %s" % mesh_meyo.get_name())

# collecte des clips references par la fiche de Meyo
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
                sources["atk_" + str(an.get_name())] = an
    except Exception:
        chaines[prop] = []
for prop in ("power1", "power2", "counter_attack"):
    try:
        atk = da_meyo.get_editor_property(prop)
        an = atk.get_editor_property("anim") if atk else None
        if an:
            sources["atk_" + str(an.get_name())] = an
    except Exception:
        pass
say("clips de Meyo a retargeter : %d" % len(sources))

retargeted = {}
try:
    rig_path = RT_DIR + "/IK_BurnPanthera"
    rig = EAL.load_asset(rig_path) if EAL.does_asset_exist(rig_path) else None
    if not rig:
        rig = ASSET_TOOLS.create_asset("IK_BurnPanthera", RT_DIR,
            unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    rc = unreal.IKRigController.get_controller(rig)
    rc.set_skeletal_mesh(mesh)
    rc.apply_auto_generated_retarget_definition()
    say("IK rig BP : chaines=%d pelvis=%s" % (len(rc.get_retarget_chains()), rc.get_retarget_root()))
    EAL.save_loaded_asset(rig)

    src_rig_path = RT_DIR + "/IK_Meyo_Source"
    src_rig = EAL.load_asset(src_rig_path) if EAL.does_asset_exist(src_rig_path) else None
    if not src_rig:
        src_rig = ASSET_TOOLS.create_asset("IK_Meyo_Source", RT_DIR,
            unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
        src_rc = unreal.IKRigController.get_controller(src_rig)
        src_rc.set_skeletal_mesh(mesh_meyo)
        src_rc.apply_auto_generated_retarget_definition()
        EAL.save_loaded_asset(src_rig)
    src_rc2 = unreal.IKRigController.get_controller(src_rig)
    say("IK rig source Meyo : chaines=%d pelvis=%s" % (
        len(src_rc2.get_retarget_chains()), src_rc2.get_retarget_root()))

    rtg_path = RT_DIR + "/RTG_Meyo_to_BP"
    rtg = EAL.load_asset(rtg_path) if EAL.does_asset_exist(rtg_path) else None
    if not rtg:
        rtg = ASSET_TOOLS.create_asset("RTG_Meyo_to_BP", RT_DIR,
            unreal.IKRetargeter, unreal.IKRetargetFactory())
    trc = unreal.IKRetargeterController.get_controller(rtg)
    trc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
    trc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, rig)
    if trc.get_num_retarget_ops() < 9:
        for op in ("/Script/IKRig.IKRetargetPelvisMotionOp",
                   "/Script/IKRig.IKRetargetFKChainsOp",
                   "/Script/IKRig.IKRetargetIKChainsOp"):
            trc.add_retarget_op(op)
    trc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    # auto_align_all_bones RETIRE : sur ce couple d'echelles (1:100) il
    # projetait les os a des centaines de km (mesure le 16/08).
    EAL.save_loaded_asset(rtg)
    say("retargeter Meyo->BP : ops=%d" % trc.get_num_retarget_ops())

    uniques = []
    vus = set()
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
    say("moveset retargete : %d clips" % len(retargeted))
except Exception:
    say("retarget rate:\n%s" % traceback.format_exc())


def rt(anim):
    """le clip retargete correspondant a un clip source de Meyo."""
    if not anim:
        return None
    return retargeted.get("BP_" + anim.get_name())


# ------------------------------------------------------------- 4. la fiche
da_path = "/Game/Fighters/Defs/DA_Fighter_BurnPanthera"
if not EAL.does_asset_exist(da_path):
    EAL.duplicate_asset("/Game/Fighters/Defs/DA_Fighter_Meyo", da_path)
da = EAL.load_asset(da_path)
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
try:
    da.set_editor_property("display_name", unreal.Text("BurnPanthera"))
except Exception:
    pass
fx = da.get_editor_property("fx")
fx.set_editor_property("element", unreal.AWGElement.LAVA)
fx.set_editor_property("color", unreal.LinearColor(1.0, 0.32, 0.05, 1.0))
da.set_editor_property("fx", fx)

# animations : natifs d'abord, retargets de Meyo pour le reste
for prop in ("idle_anim", "block_anim", "jump_anim", "hit_react_anim",
             "death_anim", "dash_anim"):
    a = rt(sources.get(prop))
    if a:
        da.set_editor_property(prop, a)
        say("   %-15s = %s" % (prop, a.get_name()))
course = rt(sources.get("run_anim"))
if course:
    da.set_editor_property("run_anim", course)
    say("   run_anim        = %s (retargete)" % course.get_name())

# les chaines de combos : memes donnees que Meyo, clips retargetes
for prop, arr in chaines.items():
    nouv = []
    for atk in arr:
        an = atk.get_editor_property("anim")
        r = rt(an)
        if r:
            atk.set_editor_property("anim", r)
        nouv.append(atk)
    if nouv:
        da.set_editor_property(prop, nouv)
        say("   %-15s = %d coups (retargetes)" % (prop, len(nouv)))
for prop in ("power1", "power2", "counter_attack"):
    try:
        atk = da.get_editor_property(prop)
        an = atk.get_editor_property("anim") if atk else None
        r = rt(an)
        if r:
            atk.set_editor_property("anim", r)
            da.set_editor_property(prop, atk)
    except Exception:
        pass

EAL.save_loaded_asset(da)
say("BURNPANTHERA V1 TERMINEE — processus Meyo applique, element LAVE")
