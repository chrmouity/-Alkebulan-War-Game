# -*- coding: utf-8 -*-
"""Conversion des clips de BurnPanthera — meme methode que la chaine Meyo
(Pipeline/meyo/construire_anims_v4.py), facteurs inverses car ses clips
arrivent en METRES la ou ceux de Meyo etaient deja convertis.

Mesures qui fondent les facteurs (awg_bp_diag_clip.py) :
  Spine     translation = 0.101   -> attendu ~10 cm   => membres x100
  LeftFoot  translation = 0.396   -> attendu ~40 cm   => membres x100
  Hips      translation = -786.98 -> en jeu -74 373   => le bind porte
            l'echelle 100 sur la racine : on divise donc par 100 et on
            reflete cette echelle dans la piste (comme pour Meyo).
"""
import unreal

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()

DEST = "/Game/Fighters/BP"
OUT_DIR = DEST + "/Converti"
FACTEUR_MEMBRES = 100.0
FACTEUR_HIPS = 0.01


def say(m):
    unreal.log_warning("[AWG-CONV] " + m)


mesh = EAL.load_asset(DEST + "/SK_BurnPantheraV4")
skel = mesh.skeleton
say("squelette : %s" % skel.get_name())

sources = []
for p in EAL.list_assets(DEST + "/Natifs", recursive=True):
    a = EAL.load_asset(p)
    if isinstance(a, unreal.AnimSequence):
        sources.append(a)
say("clips a convertir : %s" % ", ".join(a.get_name() for a in sources))

noms_os = [str(n) for n in AL.get_animation_track_names(sources[0])] if sources else []
say("pistes d'os : %d" % len(noms_os))

convertis = {}
for src in sources:
    nom_dst = "BPC_" + src.get_name().replace("BPANIM_", "")
    if EAL.does_asset_exist(OUT_DIR + "/" + nom_dst):
        EAL.delete_asset(OUT_DIR + "/" + nom_dst)
    fab = unreal.AnimSequenceFactory()
    fab.set_editor_property("target_skeleton", skel)
    dst = TOOLS.create_asset(nom_dst, OUT_DIR, unreal.AnimSequence, fab)
    if not dst:
        say("  ECHEC creation %s" % nom_dst)
        continue
    n_frames = max(int(round(src.get_play_length() * 30.0)), 2)
    ctrl = dst.get_editor_property("controller")
    ctrl.open_bracket("build")
    ctrl.set_frame_rate(unreal.FrameRate(30, 1), False)
    ctrl.set_number_of_frames(unreal.FrameNumber(n_frames - 1), False)
    for os_ in noms_os:
        pos, rot, scl = [], [], []
        for f in range(n_frames):
            try:
                t = AL.get_bone_pose_for_frame(src, os_, min(f, n_frames - 1), False)
            except Exception:
                t = unreal.Transform()
            loc = t.translation
            est_hips = (os_.strip().lower() == "hips")
            fac = FACTEUR_HIPS if est_hips else FACTEUR_MEMBRES
            pos.append(unreal.Vector(loc.x * fac, loc.y * fac, loc.z * fac))
            q = t.rotation
            rot.append(unreal.Quat(q.x, q.y, q.z, q.w))
            s = 100.0 if est_hips else 1.0
            scl.append(unreal.Vector(s, s, s))
        try:
            ctrl.add_bone_curve(os_, False)
        except Exception:
            pass
        ctrl.set_bone_track_keys(os_, pos, rot, scl, False)
    ctrl.close_bracket(False)
    EAL.save_loaded_asset(dst)
    convertis[src.get_name()] = dst
    say("  %s -> %s (%d os, %d frames)" % (src.get_name(), nom_dst, len(noms_os), n_frames))

da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_BurnPanthera")
course = next((a for n, a in convertis.items() if "Course" in n), None)
marche = next((a for n, a in convertis.items() if "Marche" in n), None)
if course:
    for prop in ("run_anim", "dash_anim"):
        da.set_editor_property(prop, course)
    say("run/dash = %s" % course.get_name())
if marche:
    for prop in ("idle_anim", "block_anim"):
        da.set_editor_property(prop, marche)
    say("idle/block = %s" % marche.get_name())
say("fiche sauvee : %s" % EAL.save_loaded_asset(da))
say("CONVERSION TERMINEE")
