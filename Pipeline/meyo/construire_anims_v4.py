# -*- coding: utf-8 -*-
"""Reconstruit les animations de Meyo sur le squelette sain MeyoV4_Fixed_Skeleton.

Pas d'IK-retarget : l'ancien et le nouveau squelette ont les MEMES 24 os, seule
l'echelle differe. Regle prouvee par mesures (sessions de diagnostic) :
  - rotations : copiees telles quelles ;
  - translations des membres : constantes de longueur d'os -> x0.01
    (l'armature source portait une echelle objet de 0.01) ;
  - translation du bassin (Hips, racine) :
      MY_*  (natives Meshy)   : deja en cm -> x1
      MC_*/V3_* (via Manny)   : reduites a l'echelle 0.01 -> x100 ;
  - echelles : forcees a (1,1,1), ce qui purge le scale (0,0,0) observe
    sur Hips a l'evaluation de MC_MM_Fall_Loop.

Sorties dans /Game/Fighters/MeyoV4_Fixed/Animations/ (creees, pas renommees).
Ensuite : mise a jour de DA_Fighter_Meyo (idle/run/jump/block + combo + arts),
reconstruction des lignes Meyo de DT_Attacks, materiau propre, Physics Asset.
"""
import unreal

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()

V4_MESH = "/Game/Fighters/MeyoV4_Fixed/MeyoV4_Fixed"
V4_SKEL = "/Game/Fighters/MeyoV4_Fixed/MeyoV4_Fixed_Skeleton"
OUT_DIR = "/Game/Fighters/MeyoV4_Fixed/Animations"

SOURCES = [
    ("/Game/Fighters/MeyoV3/Anims/MY_Combo",                "M4_Combo",      1.0),
    ("/Game/Fighters/MeyoV3/Anims/MY_Slide",                "M4_Slide",      1.0),
    ("/Game/Fighters/MeyoV3/Anims/MY_SpinJump",             "M4_SpinJump",   1.0),
    ("/Game/Fighters/MeyoV3/Anims/MY_WaterDash",            "M4_WaterDash",  1.0),
    ("/Game/Fighters/MeyoV3/Anims/MY_WaterSurge",           "M4_WaterSurge", 1.0),
    ("/Game/Fighters/MeyoV3/Retarget/V3_MM_Idle",           "M4_Idle",       100.0),
    ("/Game/Fighters/MeyoV3/Retarget/MC_MF_Unarmed_Jog_Fwd","M4_Jog",        100.0),
    ("/Game/Fighters/MeyoV3/Retarget/MC_MM_Fall_Loop",      "M4_Fall",       100.0),
    ("/Game/Fighters/MeyoV3/Retarget/MC_MM_Land",           "M4_Land",       100.0),
    ("/Game/Fighters/MeyoV3/Retarget/MC_MM_Death_Front_01", "M4_Death",      100.0),
]
FACTEUR_MEMBRES = 0.0001


def dire(m):
    unreal.log_warning("[BUILD] " + m)


skel = EAL.load_asset(V4_SKEL)
mesh = EAL.load_asset(V4_MESH)
if not skel or not mesh:
    raise RuntimeError("squelette ou mesh V4 introuvable")

mapping = {}   # ancien chemin complet -> nouvel objet

for chemin_src, nom_dst, fac_hips in SOURCES:
    src = EAL.load_asset(chemin_src)
    if src is None:
        dire("ABSENT %s" % chemin_src)
        continue
    n_frames = AL.get_num_frames(src)
    ips = AL.get_sequence_length(src)
    noms_os = [str(n) for n in AL.get_animation_track_names(src)]
    dire("%s -> %s | %d frames, %.2fs, %d pistes"
         % (src.get_name(), nom_dst, n_frames, ips, len(noms_os)))

    dst_path = "%s/%s" % (OUT_DIR, nom_dst)
    if EAL.does_asset_exist(dst_path):
        EAL.delete_asset(dst_path)
    fab = unreal.AnimSequenceFactory()
    fab.set_editor_property("target_skeleton", skel)
    dst = TOOLS.create_asset(nom_dst, OUT_DIR, unreal.AnimSequence, fab)
    if dst is None:
        dire("  ECHEC creation %s" % nom_dst)
        continue
    dst.set_editor_property("preview_pose_asset", None)

    ctrl = dst.get_editor_property("controller")
    ctrl.open_bracket("build")
    ctrl.set_frame_rate(unreal.FrameRate(30, 1), False)
    ctrl.set_number_of_frames(unreal.FrameNumber(max(n_frames - 1, 1)), False)

    dire("  pistes: %s" % ", ".join(repr(o) for o in noms_os[:3]))
    for os_ in noms_os:
        pos_keys, rot_keys, scl_keys = [], [], []
        for f in range(n_frames):
            try:
                t = AL.get_bone_pose_for_frame(src, os_, f, False)
            except Exception:
                t = unreal.Transform()
            loc = t.translation
            est_hips = (os_.strip().lower() == "hips")
            fac = fac_hips if est_hips else FACTEUR_MEMBRES
            pos_keys.append(unreal.Vector(loc.x * fac, loc.y * fac, loc.z * fac))
            q = t.rotation
            rot_keys.append(unreal.Quat(q.x, q.y, q.z, q.w))
            # La pose de bind V4 porte l'echelle 100 sur Hips (conversion m->cm
            # posee par l'importeur FBX sur la racine) : l'anim doit la refleter,
            # sinon les matrices de skinning ecrasent les vertex (mesure).
            s = 100.0 if est_hips else 1.0
            scl_keys.append(unreal.Vector(s, s, s))
        try:
            ctrl.add_bone_curve(os_, False)
        except Exception:
            pass
        ctrl.set_bone_track_keys(os_, pos_keys, rot_keys, scl_keys, False)
    ctrl.close_bracket(False)
    EAL.save_loaded_asset(dst)
    mapping[src.get_path_name()] = dst
    dire("  OK %s (%d os)" % (dst.get_path_name(), len(noms_os)))

dire("anims reconstruites: %d" % len(mapping))

# ---------------------------------------------------------------- DA update
da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
par_nom = {p.split("/")[-1].split(".")[0]: a for p, a in mapping.items()}

directs = {"idle_anim": "M4_Idle", "run_anim": "M4_Jog",
           "jump_anim": "M4_Fall", "block_anim": "M4_Idle"}
inv = {a.get_name(): a for a in par_nom.values()}
for champ, nouveau in directs.items():
    try:
        if nouveau in inv:
            da.set_editor_property(champ, inv[nouveau])
            dire("DA %s = %s" % (champ, nouveau))
    except Exception as e:
        dire("DA %s ECHEC: %s" % (champ, str(e)[:60]))

# remplacement generique dans les tableaux de structs (combo, arts...)
paires = [(p, a.get_path_name()) for p, a in mapping.items()]
props = [n for n in dir(da) if not n.startswith("_")]
for n in props:
    try:
        v = da.get_editor_property(n)
    except Exception:
        continue
    if isinstance(v, unreal.AnimSequenceBase):
        p = v.get_path_name()
        if p in mapping:
            da.set_editor_property(n, mapping[p])
            dire("DA %s -> %s" % (n, mapping[p].get_name()))
    elif isinstance(v, unreal.Array):
        change = False
        nouveaux = []
        for e in v:
            if isinstance(e, unreal.StructBase):
                t = e.export_text()
                t2 = t
                for old_p, new_p in paires:
                    t2 = t2.replace(old_p, new_p)
                if t2 != t:
                    e.import_text(t2)
                    change = True
            nouveaux.append(e)
        if change:
            da.set_editor_property(n, nouveaux)
            dire("DA tableau %s: references remplacees" % n)
EAL.save_loaded_asset(da)

# ---------------------------------------------------------------- DT rebuild
combo = da.get_editor_property("combo_chain")
chemins = []
for atk in combo:
    a = atk.get_editor_property("anim")
    chemins.append(a.get_path_name() if a else "")
dire("combo_chain apres remplacement: %s" % ", ".join(c.split(".")[-1] or "-" for c in chemins))

header = ("Name,Anim,StartupFrames,ActiveFrames,RecoveryFrames,CancelFrame,"
          "Damage,HitstopFrames,HitstunFrames,BlockstunFrames,Knockback,Range,ChakraCost")
FRAMES = [("G1", 10, 4, 12, 14, 8.0, 4, 16, 7, "(X=200,Y=40)", 250.0),
          ("G2", 11, 4, 14, 16, 9.0, 5, 18, 8, "(X=260,Y=60)", 260.0),
          ("G3", 14, 6, 20, 22, 12.0, 7, 24, 10, "(X=520,Y=220)", 280.0)]
rows = []
for i, (slot, s, a, r, c, dmg, hs, ht, bs, kb, rng) in enumerate(FRAMES):
    if i < len(chemins) and chemins[i]:
        rows.append('Meyo_%s,"%s",%d,%d,%d,%d,%.1f,%d,%d,%d,"%s",%.0f,0'
                    % (slot, chemins[i], s, a, r, c, dmg, hs, ht, bs, kb, rng))
# conserver les lignes Panthere existantes
dt = EAL.load_asset("/Game/Data/DT_Attacks")
pan = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Panthere")
for i, (slot, s, a, r, c, dmg, hs, ht, bs, kb, rng) in enumerate(FRAMES):
    ch = pan.get_editor_property("combo_chain")
    if i < len(ch):
        an = ch[i].get_editor_property("anim")
        if an:
            rows.append('Panthere_%s,"%s",%d,%d,%d,%d,%.1f,%d,%d,%d,"%s",%.0f,0'
                        % (slot, an.get_path_name(), s, a, r, c, dmg, hs, ht, bs, kb, rng))
ok = unreal.DataTableFunctionLibrary.fill_data_table_from_csv_string(
    dt, header + "\n" + "\n".join(rows))
EAL.save_loaded_asset(dt)
dire("DT_Attacks: %d lignes, fill=%s" % (len(rows), ok))

# ---------------------------------------------------------------- materiau
MEL = unreal.MaterialEditingLibrary
MAT = "/Game/Fighters/MeyoV4_Fixed/M_AWG_MeyoPeau"
TEX = "/Game/Fighters/MeyoV3/Meshy_AI_biped_Character_output/Textures/texture_0"
tex = EAL.load_asset(TEX)
if tex and not EAL.does_asset_exist(MAT):
    m = TOOLS.create_asset("M_AWG_MeyoPeau", "/Game/Fighters/MeyoV4_Fixed",
                           unreal.Material, unreal.MaterialFactoryNew())
    n_tex = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -500, 0)
    n_tex.set_editor_property("texture", tex)
    MEL.connect_material_property(n_tex, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    n_r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 260)
    n_r.set_editor_property("r", 0.8)
    MEL.connect_material_property(n_r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    n_s = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 360)
    n_s.set_editor_property("r", 0.1)
    MEL.connect_material_property(n_s, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    dire("materiau M_AWG_MeyoPeau cree (texture Meyo, plus de materiau d'import)")
mat = EAL.load_asset(MAT)
if mat and mesh:
    mats = mesh.get_editor_property("materials")
    nouveaux = []
    for sm in mats:
        sm.set_editor_property("material_interface", mat)
        nouveaux.append(sm)
    mesh.set_editor_property("materials", nouveaux)
    EAL.save_loaded_asset(mesh)
    dire("materiau assigne au mesh (%d slot(s))" % len(nouveaux))

# ---------------------------------------------------------------- physics
try:
    fabp = unreal.PhysicsAssetFactory()
    pa = TOOLS.create_asset("PHYS_MeyoV4_Fixed", "/Game/Fighters/MeyoV4_Fixed",
                            unreal.PhysicsAsset, fabp)
    if pa:
        dire("PhysicsAsset cree: %s" % pa.get_path_name())
except Exception as e:
    dire("PhysicsAsset: echec factory (%s) - non bloquant, note au rapport" % str(e)[:80])

dire("BUILD FIN")
