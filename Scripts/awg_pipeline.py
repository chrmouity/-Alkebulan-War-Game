# -*- coding: utf-8 -*-
"""
Alkebulan War Game - asset pipeline.
Run inside the Unreal editor (UnrealEditor-Cmd -run=pythonscript).

Steps:
  1. Import the main fighter (Meyo, Mixamo rig) + native attack anims
     (Hurricane Kick, Leg Sweep, Vortex d'eau customs).
  2. Import the rigged GLB fighters (Panthere Nebuleuse, Leopard Cloak,
     Guerrier Bleu) - one skeleton each, duplicates skipped.
  3. Import the Sailspire island arena static mesh.
  4. Retarget the project's mannequin anim set (idle/jog/jump/hit/death/attacks)
     onto every new fighter skeleton with auto-generated IK rigs.
  5. Create UAWGFighterDef data assets wiring meshes + anims + move lists.
  6. Build the arena map (island, lighting, fight platform, player starts).

Every step logs; failures are collected and reported at the end so one broken
asset never blocks the rest.
"""
import os
import traceback
import unreal

DL = r"C:\Users\chris\Downloads"

SUMMARY = []
ERRORS = []


def log(msg):
    unreal.log("[AWG] " + msg)
    SUMMARY.append(msg)


def err(msg):
    unreal.log_error("[AWG] " + msg)
    ERRORS.append(msg)


ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary


def asset_exists(path):
    return EAL.does_asset_exist(path)


def load(path):
    return EAL.load_asset(path) if asset_exists(path) else None


# ---------------------------------------------------------------- FBX imports

def make_fbx_task(filename, destination, ui):
    task = unreal.AssetImportTask()
    task.filename = filename
    task.destination_path = destination
    task.automated = True
    task.save = True
    task.replace_existing = True
    task.options = ui
    return task


def import_skeletal_fbx(filename, destination, name_hint):
    """Import an FBX as skeletal mesh (+ its skeleton, materials, textures)."""
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = True
    ui.import_animations = True
    ui.import_materials = True
    ui.import_textures = True
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    ui.skeletal_mesh_import_data.set_editor_property("import_morph_targets", True)
    ui.skeletal_mesh_import_data.set_editor_property("convert_scene", True)
    task = make_fbx_task(filename, destination, ui)
    ASSET_TOOLS.import_asset_tasks([task])
    meshes = [p for p in list(task.imported_object_paths)
              if unreal.load_asset(p).__class__.__name__ == "SkeletalMesh"]
    if not meshes:
        err("Skeletal import failed: %s" % filename)
        return None, None
    mesh = unreal.load_asset(meshes[0])
    skel = mesh.skeleton
    log("Imported skeletal mesh %s (%s)" % (mesh.get_name(), name_hint))
    return mesh, skel


def import_anim_fbx(filename, destination, skeleton):
    """Import animation-only FBX onto an existing skeleton. Returns anim assets."""
    ui = unreal.FbxImportUI()
    ui.import_mesh = False
    ui.import_as_skeletal = False
    ui.import_animations = True
    ui.import_materials = False
    ui.import_textures = False
    ui.skeleton = skeleton
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
    task = make_fbx_task(filename, destination, ui)
    ASSET_TOOLS.import_asset_tasks([task])
    anims = []
    for p in list(task.imported_object_paths):
        a = unreal.load_asset(p)
        if isinstance(a, unreal.AnimSequence):
            anims.append(a)
    if anims:
        log("Imported %d anim(s) from %s" % (len(anims), os.path.basename(filename)))
    else:
        err("No animation imported from %s" % filename)
    return anims


def import_static_fbx(filename, destination):
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = False
    ui.import_animations = False
    ui.import_materials = True
    ui.import_textures = True
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    ui.static_mesh_import_data.set_editor_property("combine_meshes", True)
    try:
        ui.static_mesh_import_data.set_editor_property("build_nanite", True)
    except Exception:
        pass
    task = make_fbx_task(filename, destination, ui)
    ASSET_TOOLS.import_asset_tasks([task])
    for p in list(task.imported_object_paths):
        a = unreal.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            log("Imported static mesh %s" % a.get_name())
            return a
    err("Static import failed: %s" % filename)
    return None


def import_glb(filename, destination):
    """Import a GLB through Interchange; returns (skeletal_mesh, skeleton)."""
    task = unreal.AssetImportTask()
    task.filename = filename
    task.destination_path = destination
    task.automated = True
    task.save = True
    task.replace_existing = True
    ASSET_TOOLS.import_asset_tasks([task])
    mesh = None
    for p in list(task.imported_object_paths):
        a = unreal.load_asset(p)
        if isinstance(a, unreal.SkeletalMesh):
            mesh = a
            break
    if not mesh:
        # Interchange may report only the factory node; scan the folder.
        for ad in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(destination, recursive=True):
            a = ad.get_asset()
            if isinstance(a, unreal.SkeletalMesh):
                mesh = a
                break
    if not mesh:
        err("GLB skeletal import failed: %s" % filename)
        return None, None
    log("Imported GLB skeletal mesh %s" % mesh.get_name())
    return mesh, mesh.skeleton


def mesh_height(mesh):
    try:
        bounds = mesh.get_bounds()
        return bounds.box_extent.z * 2.0
    except Exception:
        return 0.0


# ------------------------------------------------------------- IK retargeting

def build_ik_rig(name, folder, skeletal_mesh):
    path = folder + "/" + name
    if asset_exists(path):
        return load(path)
    rig = ASSET_TOOLS.create_asset(name, folder, unreal.IKRigDefinition,
                                   unreal.IKRigDefinitionFactory())
    ctrl = unreal.IKRigController.get_controller(rig)
    ctrl.set_skeletal_mesh(skeletal_mesh)
    ok = ctrl.apply_auto_generated_retarget_definition()
    if not ok:
        err("Auto retarget definition failed for %s" % name)
    EAL.save_loaded_asset(rig)
    return rig


def retarget_anims(anim_assets, src_mesh, tgt_mesh, folder, prefix):
    """Duplicate+retarget a list of AnimSequences onto tgt_mesh's skeleton."""
    src_rig = build_ik_rig("IK_" + src_mesh.get_name(), "/Game/Fighters/Retarget", src_mesh)
    tgt_rig = build_ik_rig("IK_" + tgt_mesh.get_name(), folder, tgt_mesh)

    rtg_name = "RTG_%s_to_%s" % (src_mesh.get_name(), tgt_mesh.get_name())
    rtg_path = folder + "/" + rtg_name
    rtg = load(rtg_path)
    if not rtg:
        rtg = ASSET_TOOLS.create_asset(rtg_name, folder, unreal.IKRetargeter,
                                       unreal.IKRetargetFactory())
        rc = unreal.IKRetargeterController.get_controller(rtg)
        rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
        rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, tgt_rig)
        rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
        # Align target retarget pose to the source (fixes T-pose vs A-pose).
        try:
            rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET)
        except Exception:
            try:
                rc.auto_align_bones([], unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN,
                                    unreal.RetargetSourceOrTarget.TARGET)
            except Exception:
                unreal.log_warning("[AWG] auto-align not available; using default pose")
        EAL.save_loaded_asset(rtg)

    asset_data = [unreal.AssetRegistryHelpers.create_asset_data(a) for a in anim_assets]
    out = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        asset_data, src_mesh, tgt_mesh, rtg,
        search="", replace="", prefix=prefix, suffix="",
        include_referenced_assets=False, overwrite_existing_files=True)
    result = {}
    for ad in out:
        a = ad.get_asset()
        if not a:
            continue
        # Batch op drops duplicates in /Game root; move them under the fighter folder.
        src_path = a.get_path_name().rsplit(".", 1)[0]
        dst_path = "%s/%s" % (folder, a.get_name())
        if not src_path.startswith(folder):
            if EAL.does_asset_exist(dst_path):
                EAL.delete_asset(dst_path)
            if EAL.rename_asset(src_path, dst_path):
                a = EAL.load_asset(dst_path)
        result[a.get_name()] = a
        EAL.save_loaded_asset(a)
    log("Retargeted %d/%d anims -> %s" % (len(result), len(anim_assets), tgt_mesh.get_name()))
    return result


# --------------------------------------------------------------- fighter defs

def make_attack(name, anim, damage, chakra=0.0, hit=(0.30, 0.60), rng=220.0,
                knock=(500.0, 150.0), stun=0.45, proj_time=-1.0, rate=1.0,
                cancel=0.65, shake=1.0):
    atk = unreal.AWGAttack()
    atk.set_editor_property("name", name)
    if anim:
        atk.set_editor_property("anim", anim)
    atk.set_editor_property("damage", damage)
    atk.set_editor_property("chakra_cost", chakra)
    atk.set_editor_property("hit_window_start", hit[0])
    atk.set_editor_property("hit_window_end", hit[1])
    atk.set_editor_property("range", rng)
    atk.set_editor_property("knockback", unreal.Vector2D(knock[0], knock[1]))
    atk.set_editor_property("hit_stun", stun)
    atk.set_editor_property("projectile_spawn_time", proj_time)
    if proj_time >= 0:
        atk.set_editor_property("projectile_class", unreal.AWGProjectile)
    atk.set_editor_property("play_rate", rate)
    atk.set_editor_property("combo_cancel_time", cancel)
    atk.set_editor_property("hit_shake", shake)
    return atk


def create_fighter_def(name, display, mesh, anims, combo, power1, power2,
                       mesh_scale=1.0, yaw=-90.0):
    folder = "/Game/Fighters/Defs"
    path = folder + "/" + name
    if asset_exists(path):
        da = load(path)
    else:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.AWGFighterDef)
        da = ASSET_TOOLS.create_asset(name, folder, unreal.AWGFighterDef, factory)
    da.set_editor_property("display_name", display)
    da.set_editor_property("mesh", mesh)
    da.set_editor_property("mesh_scale", mesh_scale)
    da.set_editor_property("mesh_z_offset", -90.0)
    da.set_editor_property("mesh_yaw_offset", yaw)
    for prop, key in (("idle_anim", "idle"), ("run_anim", "run"),
                      ("jump_anim", "jump"), ("hit_react_anim", "hit"),
                      ("block_anim", "block"), ("death_anim", "death")):
        if anims.get(key):
            da.set_editor_property(prop, anims[key])
    da.set_editor_property("combo_chain", combo)
    if power1:
        da.set_editor_property("power1", power1)
    if power2:
        da.set_editor_property("power2", power2)
    EAL.save_loaded_asset(da)
    log("FighterDef %s ready" % name)
    return da


def pick(retargeted, *needles):
    """Find a retargeted anim whose name contains any needle."""
    for needle in needles:
        for name, a in retargeted.items():
            if needle.lower() in name.lower():
                return a
    return None


# --------------------------------------------------------------------- arena

def build_arena(island_mesh):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    map_path = "/Game/Maps/Arena_Sailspire"
    if asset_exists(map_path):
        les.load_level(map_path)
    else:
        les.new_level(map_path)

    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    existing = {a.get_actor_label(): a for a in eas.get_all_level_actors()}

    def spawn_once(label, cls, loc, rot=unreal.Rotator(0, 0, 0)):
        if label in existing:
            return existing[label]
        a = eas.spawn_actor_from_class(cls, loc, rot)
        a.set_actor_label(label)
        return a

    # Lighting
    sun = spawn_once("AWG_Sun", unreal.DirectionalLight, unreal.Vector(0, 0, 3000),
                     unreal.Rotator(-42, 35, 0))
    try:
        sun.light_component.set_intensity(8.0)
        sun.light_component.set_editor_property("atmosphere_sun_light", True)
    except Exception:
        pass
    spawn_once("AWG_SkyAtmosphere", unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    sky = spawn_once("AWG_SkyLight", unreal.SkyLight, unreal.Vector(0, 0, 500))
    try:
        sky.light_component.set_editor_property("real_time_capture", True)
    except Exception:
        pass
    fog = spawn_once("AWG_Fog", unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    try:
        fog.component.set_editor_property("fog_density", 0.015)
    except Exception:
        pass

    # Island scenery
    if island_mesh:
        isl = spawn_once("AWG_Island", unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
        isl.static_mesh_component.set_static_mesh(island_mesh)
        h = mesh_height(island_mesh)
        if h > 1:
            s = 12000.0 / h  # island ~120m tall scene piece
            isl.set_actor_scale3d(unreal.Vector(s, s, s))
        isl.set_actor_location(unreal.Vector(0, 0, -50), False, False)
        isl.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)

    # Fight platform: flat disc the duel happens on (island tops are uneven).
    cube = unreal.load_asset("/Game/LevelPrototyping/Meshes/SM_Cube")
    if not cube:
        cube = unreal.load_asset("/Engine/BasicShapes/Cube")
    plat = spawn_once("AWG_Platform", unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    plat.static_mesh_component.set_static_mesh(cube)
    plat.set_actor_scale3d(unreal.Vector(30.0, 30.0, 1.0))  # 30m x 30m
    plat.set_actor_location(unreal.Vector(0, 0, 0), False, False)
    plat.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)

    # Player starts facing each other across the platform.
    ps1 = spawn_once("AWG_Start_P1", unreal.PlayerStart, unreal.Vector(-450, 0, 200))
    ps2 = spawn_once("AWG_Start_P2", unreal.PlayerStart, unreal.Vector(450, 0, 200),
                     unreal.Rotator(0, 180, 0))

    les.save_current_level()
    log("Arena map saved: %s" % map_path)


# ---------------------------------------------------------------------- main

def cleanup_stray_retargets():
    """Remove RTG_* assets left in /Game root by a previously crashed run."""
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    for ad in registry.get_assets_by_path("/Game", recursive=False):
        name = str(ad.asset_name)
        if name.startswith("RTG_"):
            EAL.delete_asset(str(ad.package_name))
            log("Cleaned stray asset /Game/%s" % name)


def main():
    cleanup_stray_retargets()
    mannequin_mesh = load("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
    if not mannequin_mesh:
        mannequin_mesh = load("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple")

    mannequin_anim_paths = [
        "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle",
        "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
        "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Fall_Loop",
        "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Jump",
        "/Game/Characters/Mannequins/Anims/Rifle/HitReact/MM_HitReact_Front_Med_01",
        "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01",
        "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01",
        "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_02",
        "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_03",
        "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_ChargedAttack",
    ]
    mannequin_anims = [a for a in (load(p) for p in mannequin_anim_paths) if a]
    log("Mannequin source anims: %d" % len(mannequin_anims))

    # ---------- 1. Main fighter: Meyo ----------
    meyo_mesh = meyo_skel = None
    try:
        meyo_mesh, meyo_skel = import_skeletal_fbx(
            os.path.join(DL, "Meyoprompted (1).fbx"), "/Game/Fighters/Meyo", "Meyo")
    except Exception:
        err("Meyo import: " + traceback.format_exc())

    meyo_native = {}
    if meyo_skel:
        for f, tag in (("Hurricane Kick.fbx", "HurricaneKick"),
                       ("Leg Sweep (1).fbx", "LegSweep"),
                       ("Meyo_attaque_par_moi.fbx", "Vortex")):
            try:
                anims = import_anim_fbx(os.path.join(DL, f),
                                        "/Game/Fighters/Meyo/Anims", meyo_skel)
                for i, a in enumerate(anims):
                    meyo_native["%s_%d" % (tag, i)] = a
            except Exception:
                err("%s import: %s" % (tag, traceback.format_exc()))

    # ---------- 1bis. Already-imported Meshy biped (fix + promote to fighter) ----------
    meshy_mesh = load("/Game/Characters/Meshy_Characters/Meshy_AI_biped_Character_output")
    meshy_walk = load("/Game/Characters/Meshy_Characters/Meshy_AI_biped_Animation_Walking_withSkin_Anim")
    if meshy_mesh:
        log("Found existing Meshy biped (reused, not re-imported)")
    else:
        err("Existing Meshy biped not found in project")

    # ---------- 2. GLB fighters (one per distinct character, duplicates skipped) ----------
    glb_fighters = {}
    for fname, key in (("nebuleusepanthere.glb", "Panthere"),
                       ("leopard+fur+cloak+3d+model.glb", "LeopardCloak"),
                       ("blue-robed+warrior+3d+model.glb", "GuerrierBleu")):
        try:
            m, s = import_glb(os.path.join(DL, fname), "/Game/Fighters/" + key)
            if m:
                glb_fighters[key] = (m, s)
        except Exception:
            err("%s GLB import: %s" % (key, traceback.format_exc()))

    # ---------- 3. Arena island ----------
    island = None
    try:
        island = import_static_fbx(
            os.path.join(DL, r"Meshy_AI_Sailspire_Island_0525080709_texture_fbx",
                         "Meshy_AI_Sailspire_Island_0525080709_texture.fbx"),
            "/Game/Arena/Sailspire")
    except Exception:
        err("Island import: " + traceback.format_exc())

    # ---------- 4. Retarget mannequin set onto each fighter ----------
    retargeted = {}
    if mannequin_mesh and mannequin_anims:
        targets = []
        if meyo_mesh:
            targets.append(("Meyo", meyo_mesh))
        if meshy_mesh:
            targets.append(("MeshyBiped", meshy_mesh))
        for key, (m, _s) in glb_fighters.items():
            targets.append((key, m))
        for key, tgt in targets:
            try:
                retargeted[key] = retarget_anims(
                    mannequin_anims, mannequin_mesh, tgt,
                    "/Game/Fighters/%s/Retarget" % key, "RTG_%s_" % key)
            except Exception:
                err("Retarget %s: %s" % (key, traceback.format_exc()))
                retargeted[key] = {}
    else:
        err("Mannequin mesh or anims missing; retarget skipped")

    # ---------- 5. Fighter definitions ----------
    def anim_set(key):
        r = retargeted.get(key, {})
        return {
            "idle": pick(r, "Idle"),
            "run": pick(r, "Jog_Fwd"),
            "jump": pick(r, "Fall_Loop", "Jump"),
            "hit": pick(r, "HitReact"),
            "block": pick(r, "Idle"),
            "death": pick(r, "Death"),
        }

    def normalize_scale(mesh):
        h = mesh_height(mesh)
        if h <= 1:
            return 1.0
        return round(180.0 / h, 3)

    if meyo_mesh:
        r = retargeted.get("Meyo", {})
        vortex_press = None
        vortex_blue = None
        for name, a in meyo_native.items():
            n = name.lower()
            if "vortex" in n:
                # first vortex stack = mixamo layer; identify by sequence name
                seq = a.get_name().lower()
                if "pression" in seq:
                    vortex_press = a
                elif "bleu" in seq:
                    vortex_blue = a
        hurricane = next((a for k, a in meyo_native.items() if "hurricane" in k.lower()), None)
        legsweep = next((a for k, a in meyo_native.items() if "legsweep" in k.lower()), None)

        combo = []
        for i, (needle, dmg) in enumerate((("Attack_01", 6), ("Attack_02", 7), ("Attack_03", 8))):
            a = pick(r, needle)
            if a:
                combo.append(make_attack("Combo%d" % (i + 1), a, dmg,
                                         hit=(0.25, 0.55), cancel=0.55,
                                         knock=(250, 60) if i < 2 else (650, 250),
                                         stun=0.5))
        if legsweep:
            combo.append(make_attack("Finisher_LegSweep", legsweep, 10,
                                     hit=(0.3, 0.6), knock=(750, 350), stun=0.7))

        power1 = make_attack("VortexEau", vortex_press or vortex_blue or pick(r, "ChargedAttack"),
                             14, chakra=30, proj_time=0.45, stun=0.6,
                             knock=(700, 300), shake=1.4)
        power2 = make_attack("HurricaneKick", hurricane or pick(r, "ChargedAttack"),
                             22, chakra=50, hit=(0.25, 0.75), rng=300,
                             knock=(950, 450), stun=0.9, shake=2.0)
        create_fighter_def("DA_Fighter_Meyo", "Meyo", meyo_mesh,
                           anim_set("Meyo"), combo, power1, power2,
                           mesh_scale=normalize_scale(meyo_mesh))

    # Meshy biped: the character that was already imported in the project.
    if meshy_mesh:
        r = retargeted.get("MeshyBiped", {})
        aset = anim_set("MeshyBiped")
        if not aset.get("run") and meshy_walk:
            aset["run"] = meshy_walk  # its own walk anim as fallback
        combo = []
        for i, (needle, dmg) in enumerate((("Attack_01", 6), ("Attack_02", 7), ("Attack_03", 9))):
            a = pick(r, needle)
            if a:
                combo.append(make_attack("Combo%d" % (i + 1), a, dmg,
                                         hit=(0.25, 0.55), cancel=0.55,
                                         knock=(250, 60) if i < 2 else (700, 280),
                                         stun=0.5))
        power1 = make_attack("SphereChakra", pick(r, "ChargedAttack", "Attack_03"), 14,
                             chakra=30, proj_time=0.4, stun=0.6, knock=(700, 300))
        power2 = make_attack("FrappeTitan", pick(r, "ChargedAttack", "Attack_03"), 22,
                             chakra=50, hit=(0.3, 0.8), rng=300, knock=(950, 450),
                             stun=0.9, shake=2.0)
        create_fighter_def("DA_Fighter_MeshyBiped", "Champion d'Alkebulan",
                           meshy_mesh, aset, combo, power1, power2,
                           mesh_scale=normalize_scale(meshy_mesh))

    display_names = {"Panthere": "Panthère Nébuleuse",
                     "LeopardCloak": "Roi Léopard",
                     "GuerrierBleu": "Guerrier Bleu"}
    for key, (m, _s) in glb_fighters.items():
        r = retargeted.get(key, {})
        combo = []
        for i, (needle, dmg) in enumerate((("Attack_01", 6), ("Attack_02", 7), ("Attack_03", 9))):
            a = pick(r, needle)
            if a:
                combo.append(make_attack("Combo%d" % (i + 1), a, dmg,
                                         hit=(0.25, 0.55), cancel=0.55,
                                         knock=(250, 60) if i < 2 else (700, 280),
                                         stun=0.5))
        power1 = make_attack("Chakra", pick(r, "ChargedAttack", "Attack_03"), 14,
                             chakra=30, proj_time=0.4, stun=0.6, knock=(700, 300))
        power2 = make_attack("Ultime", pick(r, "ChargedAttack", "Attack_03"), 22,
                             chakra=50, hit=(0.3, 0.8), rng=300, knock=(950, 450),
                             stun=0.9, shake=2.0)
        create_fighter_def("DA_Fighter_" + key, display_names[key],
                           m, anim_set(key), combo, power1, power2,
                           mesh_scale=normalize_scale(m))

    # ---------- 6. Arena map ----------
    try:
        build_arena(island)
    except Exception:
        err("Arena build: " + traceback.format_exc())

    EAL.save_directory("/Game/Fighters", recursive=True)

    unreal.log("[AWG] ================= SUMMARY =================")
    for s in SUMMARY:
        unreal.log("[AWG] OK  " + s)
    for e in ERRORS:
        unreal.log_error("[AWG] ERR " + e.splitlines()[0] if e else "")
    unreal.log("[AWG] Done. %d ok, %d errors" % (len(SUMMARY), len(ERRORS)))


main()
