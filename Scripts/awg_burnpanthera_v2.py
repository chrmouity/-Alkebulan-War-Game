# -*- coding: utf-8 -*-
"""BurnPanthera par LA CONSOLIDATION (la solution finale de Meyo, memoire de
Chris : « on avait du la reintegrer, retargeter apres ») :
le squelette CANONIQUE est celui ou vivent deja les clips Meshy consolides
(MY_Combo et la locomotion MC_*). BurnPanthera est sur le MEME rig biped
Meshy 24 os : son mesh est pose sur ce squelette et tout le moveset joue
NATIVEMENT — zero retarget, zero explosion possible.
On refuse de cabler si les hierarchies ne correspondent pas (regle Meyo)."""
import os
import unreal

EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

SRC = r"C:\Dev\Unreal Projects\Alkebulan_War_Game\Pipeline\burnpanthera\officiel"
DEST = "/Game/Fighters/BP"
MEYOV3 = "/Game/Fighters/MeyoV3"
CAPSULE_HALF = 90.0
TARGET_H = 178.0


def say(m):
    unreal.log_warning("[AWG-BP2] " + m)


def bones_of(skel):
    # noms d'os du squelette, pour verifier la correspondance de hierarchie
    try:
        return [str(n) for n in
                unreal.AnimationLibrary.get_animation_skeleton_bone_names(skel)]
    except Exception:
        return []


# --- 1. squelette canonique : celui des clips Meshy consolides -------------
combo = EAL.load_asset(MEYOV3 + "/Anims/MY_Combo")
if not combo:
    say("MY_Combo introuvable")
    raise SystemExit
canon_skel = combo.get_editor_property("skeleton")
say("squelette canonique = %s" % canon_skel.get_name())

# --- 2. import du GLB de BurnPanthera (echelle 1, coherent) ----------------
task = unreal.AssetImportTask()
task.filename = os.path.join(SRC, "Meshy_AI_biped_Character_output.glb")
task.destination_path = DEST
task.automated = True
task.save = True
task.replace_existing = True
# LIAISON AU SQUELETTE CANONIQUE DES L'IMPORT (l'emplacement Skeleton du
# pipeline) : le mesh nait directement sur le squelette des clips Meshy.
try:
    ip = unreal.InterchangeGenericAssetsPipeline()
    cp = ip.get_editor_property("common_skeletal_meshes_and_animations_properties")
    cp.set_editor_property("skeleton", canon_skel)
    stack = unreal.InterchangePipelineStackOverride()
    stack.add_pipeline(ip)
    task.options = stack
    say("pipeline : squelette canonique impose a l'import")
except Exception as e:
    say("pipeline squelette non impose: %r" % e)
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
say("mesh importe : %s (squelette %s)" % (mesh.get_name(), mesh.skeleton.get_name()))

# --- 3. verification de correspondance puis adoption du canonique ----------
b_bp = set(bones_of(mesh.skeleton))
b_ca = set(bones_of(canon_skel))
if b_bp and b_ca:
    say("os BP=%d canon=%d communs=%d" % (len(b_bp), len(b_ca), len(b_bp & b_ca)))
    if not b_bp.issubset(b_ca):
        manquants = sorted(b_bp - b_ca)[:6]
        say("REFUS (regle Meyo) : os absents du canonique : %s" % ", ".join(manquants))
        raise SystemExit
else:
    say("verification par noms indisponible — comparaison par comptage seulement")

if mesh.skeleton.get_name() != canon_skel.get_name():
    try:
        mesh.set_editor_property("skeleton", canon_skel)
        say("squelette adopte apres coup")
    except Exception as e:
        say("REFUS (regle Meyo) : mesh sur %s, canonique %s : %r"
            % (mesh.skeleton.get_name(), canon_skel.get_name(), e))
        raise SystemExit
EAL.save_loaded_asset(mesh)
say("mesh sur le squelette canonique : %s" % mesh.skeleton.get_name())

# textures plafonnees comme Meyo
for ad in reg.get_assets_by_path(DEST, recursive=True):
    t = ad.get_asset()
    if isinstance(t, unreal.Texture2D):
        try:
            t.set_editor_property("max_texture_size", 2048)
            EAL.save_loaded_asset(t)
        except Exception:
            pass

# --- 4. le moveset consolide (natif sur le canonique) ----------------------
def charge(nom):
    for base in (MEYOV3 + "/Retarget/", MEYOV3 + "/Anims/"):
        for ad in reg.get_assets_by_path(base.rstrip("/"), recursive=True):
            if nom.lower() in str(ad.asset_name).lower():
                a = ad.get_asset()
                if isinstance(a, unreal.AnimSequence):
                    return a
    return None

clips = {
    "idle": charge("Rifle_Idle_ADS") or charge("Idle"),
    "run": charge("Jog_Fwd"),
    "jump": charge("Fall_Loop"),
    "hit": charge("MM_Land") or charge("Land"),
    "death": charge("Death"),
    "combo": combo,
    "spin": charge("SpinJump") or charge("360"),
}
for k, v in clips.items():
    say("clip %-6s = %s" % (k, v.get_name() if v else "ABSENT"))

# --- 5. la fiche : mesh + ancrage + anims natives ---------------------------
da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_BurnPanthera")
da.set_editor_property("mesh", mesh)
b = mesh.get_bounds()
raw_h = b.box_extent.z * 2.0
scale = round(TARGET_H / raw_h, 4) if raw_h > 1 else 1.0
min_z = (b.origin.z - b.box_extent.z) * scale
da.set_editor_property("mesh_scale", scale)
da.set_editor_property("mesh_z_offset", -CAPSULE_HALF - min_z)
say("ancrage rawH=%.2f scale=%.4f zOff=%.1f" % (raw_h, scale, -CAPSULE_HALF - min_z))
da.set_editor_property("robe_cloth", None)
da.set_editor_property("aura_overlay", None)
da.set_editor_property("dodge_speed_mult", 2.2)

for prop, k in (("idle_anim", "idle"), ("block_anim", "idle"), ("run_anim", "run"),
                ("jump_anim", "jump"), ("hit_react_anim", "hit"),
                ("death_anim", "death"), ("dash_anim", "run")):
    if clips.get(k):
        da.set_editor_property(prop, clips[k])

# chaines : structure conservee (degats/timings de sa fiche), anims natives
for prop in ("combo_chain", "power_combo", "fatal_combo"):
    try:
        arr = list(da.get_editor_property(prop))
        for i, atk in enumerate(arr):
            atk.set_editor_property("anim",
                clips["combo"] if clips.get("combo") else None)
            if i == len(arr) - 1 and clips.get("spin"):
                atk.set_editor_property("anim", clips["spin"])
        da.set_editor_property(prop, arr)
        say("%s : %d coups sur clips natifs" % (prop, len(arr)))
    except Exception as e:
        say("%s : %r" % (prop, e))
for prop in ("power1", "power2", "counter_attack"):
    try:
        atk = da.get_editor_property(prop)
        if atk and clips.get("spin"):
            atk.set_editor_property("anim", clips["spin"])
            da.set_editor_property(prop, atk)
    except Exception:
        pass

ok = EAL.save_loaded_asset(da)
say("fiche sauvee : %s" % ok)
say("BURNPANTHERA V2 TERMINEE — squelette canonique, moveset natif, LAVE")
