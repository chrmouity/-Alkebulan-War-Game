# -*- coding: utf-8 -*-
"""Import Meyo's six hand-authored combat moves and wire the ones that pass.

Authored in Blender against her exact rig (same bone names), exported to
C:\\wamp64\\www\\3D\\Meyo\\Mouvements\\authored. Each clip is imported onto her
canonical skeleton, checked for real motion, and only then wired:

  [Y] fatal combo   : DoubleFrappe -> PaumeDouce -> CoupPiedTournant -> PoingTerre
  [Ctrl] counter    : RiposteEsquive
  [Z] aura          : AuraChakra

A clip that fails the motion check leaves the existing (verified) slot as is.
"""
import os
import unreal

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC = r"C:\wamp64\www\3D\Meyo\Mouvements\authored"
DEST = "/Game/Fighters/MeyoV3/Authored"
CLIPS = ["Meyo_PaumeDouce", "Meyo_PoingTerre", "Meyo_CoupPiedTournant",
         "Meyo_DoubleFrappe", "Meyo_RiposteEsquive", "Meyo_AuraChakra"]


def say(m):
    unreal.log_warning("[AWG-AUTH] " + m)


da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
mesh = da.get_editor_property("mesh")
skel = mesh.skeleton
say("target skeleton = %s" % skel.get_name())


def import_anim(path, dest):
    ui = unreal.FbxImportUI()
    ui.import_mesh = False
    ui.import_as_skeletal = False
    ui.import_animations = True
    ui.import_materials = False
    ui.import_textures = False
    ui.skeleton = skel
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    task.options = ui
    ASSET_TOOLS.import_asset_tasks([task])
    for p in list(task.imported_object_paths):
        a = unreal.load_asset(p)
        if isinstance(a, unreal.AnimSequence):
            return a
    for ad in reg.get_assets_by_path(dest, recursive=True):
        a = ad.get_asset()
        if isinstance(a, unreal.AnimSequence):
            return a
    return None


def moving_bones(anim):
    try:
        tracks = [str(t) for t in AL.get_animation_track_names(anim)]
        picks = [t for t in tracks if any(k in t.lower() for k in
                 ("leg", "foot", "arm", "hand", "spine", "hips", "head"))][:12]
        d = anim.get_play_length()
        n = 0
        for b in picks:
            sigs = set()
            for f in (0.0, 0.25, 0.5, 0.75):
                tr = AL.get_bone_pose_for_time(anim, b, d * f, False)
                r = tr.rotation.rotator()
                sigs.add("%.1f/%.1f/%.1f" % (r.pitch, r.yaw, r.roll))
            if len(sigs) > 1:
                n += 1
        return n, len(picks)
    except Exception:
        return -1, 0


imported = {}
for name in CLIPS:
    path = os.path.join(SRC, name + ".fbx")
    if not os.path.isfile(path):
        say("MISSING %s" % name)
        continue
    a = import_anim(path, DEST + "/" + name)
    if not a:
        say("%-24s import FAILED" % name)
        continue
    n, tot = moving_bones(a)
    ok = n >= 3
    say("%-24s dur=%.2fs moves %d/%d bones  %s"
        % (name, a.get_play_length(), n, tot, "OK" if ok else "REJECTED"))
    if ok:
        imported[name] = a


def mk(name, anim, dmg, hit=(0.25, 0.55), rng=250.0, knock=(200.0, 50.0),
       stun=0.35, rate=1.3, cancel=0.5, shake=1.0):
    atk = unreal.AWGAttack()
    atk.set_editor_property("name", name)
    atk.set_editor_property("anim", anim)
    atk.set_editor_property("damage", dmg)
    atk.set_editor_property("hit_window_start", hit[0])
    atk.set_editor_property("hit_window_end", hit[1])
    atk.set_editor_property("range", rng)
    atk.set_editor_property("knockback", unreal.Vector2D(knock[0], knock[1]))
    atk.set_editor_property("hit_stun", stun)
    atk.set_editor_property("play_rate", rate)
    atk.set_editor_property("combo_cancel_time", cancel)
    atk.set_editor_property("projectile_spawn_time", -1.0)
    atk.set_editor_property("hit_shake", shake)
    return atk


changed = []

fatal_plan = [("DoubleFrappe", "Meyo_DoubleFrappe", 8.0,
               dict(hit=(0.28, 0.60), rate=1.5, cancel=0.55)),
              ("PaumeDouce", "Meyo_PaumeDouce", 9.0,
               dict(hit=(0.25, 0.62), rate=1.5, cancel=0.60)),
              ("PiedTournant", "Meyo_CoupPiedTournant", 11.0,
               dict(hit=(0.30, 0.62), rng=300.0, rate=1.4, cancel=0.70,
                    knock=(500.0, 180.0), stun=0.5)),
              ("PoingDeTerre", "Meyo_PoingTerre", 24.0,
               dict(hit=(0.42, 0.62), rng=320.0, rate=1.3,
                    knock=(1200.0, 560.0), stun=1.1, shake=2.4))]
if all(key in imported for _, key, _2, _3 in fatal_plan):
    chain = [mk(n, imported[k], d, **kw) for n, k, d, kw in fatal_plan]
    da.set_editor_property("fatal_combo", chain)
    changed.append("[Y] fatal = 4 coups auteurs")

if "Meyo_RiposteEsquive" in imported:
    da.set_editor_property("counter_attack",
                           mk("RiposteEsquive", imported["Meyo_RiposteEsquive"], 14.0,
                              hit=(0.35, 0.62), rate=1.6, knock=(650.0, 260.0), shake=1.5))
    changed.append("[Ctrl] contre = RiposteEsquive")

if "Meyo_AuraChakra" in imported:
    da.set_editor_property("aura_anim", imported["Meyo_AuraChakra"])
    changed.append("[Z] aura = AuraChakra")

EAL.save_loaded_asset(da)
say("WIRED: %s" % ("; ".join(changed) if changed else "rien (clips rejetés)"))
say("AUTHORED IMPORT DONE")
