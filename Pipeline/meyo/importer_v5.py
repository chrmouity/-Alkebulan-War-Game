# -*- coding: utf-8 -*-
"""Installation propre de Meyo (V5) depuis les nouveaux fichiers de Chris.

Comme pour Panthere : UN personnage rigge + ses clips importes sur SON
squelette. Aucun retarget, aucune reconstruction de cles.
"""
import unreal

EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
BASE = "C:/Dev/Unreal Projects/Alkebulan_War_Game/Pipeline/meyo/fbx_neufs"
DEST = "/Game/Fighters/MeyoV5"


def dire(m):
    unreal.log_warning("[V5] " + m)


def tache(fichier, dest, opts):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fichier)
    t.set_editor_property("destination_path", dest)
    t.set_editor_property("automated", True)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", True)
    t.set_editor_property("options", opts)
    return t


# ---------------------------------------------------------------- personnage
o = unreal.FbxImportUI()
o.set_editor_property("import_mesh", True)
o.set_editor_property("import_as_skeletal", True)
o.set_editor_property("import_animations", False)
o.set_editor_property("import_materials", False)
o.set_editor_property("import_textures", False)
o.set_editor_property("create_physics_asset", True)
o.set_editor_property("skeleton", None)
o.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
sk = o.skeletal_mesh_import_data
sk.set_editor_property("import_uniform_scale", 1.0)
sk.set_editor_property("convert_scene", True)
TOOLS.import_asset_tasks([tache(BASE + "/Meyo_Perso.fbx", DEST, o)])

mesh = None
squelette = None
for p in EAL.list_assets(DEST, recursive=True):
    a = EAL.load_asset(p.split(".")[0])
    if isinstance(a, unreal.SkeletalMesh):
        mesh = a
    elif isinstance(a, unreal.Skeleton):
        squelette = a
if not mesh or not squelette:
    raise RuntimeError("import du personnage incomplet")
b = mesh.get_bounds()
dire("PERSONNAGE %s | rayon=%.1f extents=(%.0f,%.0f,%.0f) | squelette=%s | physics=%s"
     % (mesh.get_name(), b.sphere_radius, b.box_extent.x, b.box_extent.y,
        b.box_extent.z, squelette.get_name(),
        mesh.get_editor_property("physics_asset").get_name()
        if mesh.get_editor_property("physics_asset") else "AUCUN"))

# materiau : la meme peau texturee que precedemment (memes textures d'origine)
mi = EAL.load_asset("/Game/Fighters/MeyoV4_Fixed/Materials/MI_Meyo_Corps")
if mi:
    mats = mesh.get_editor_property("materials")
    for sm in mats:
        sm.set_editor_property("material_interface", mi)
    mesh.set_editor_property("materials", mats)
    EAL.save_loaded_asset(mesh)
    dire("MI_Meyo_Corps assigne (%d slot(s))" % len(mats))

# ---------------------------------------------------------------- clips
CLIPS = ["MEY_Attack_A", "MEY_Attack_B", "MEY_Marche", "MEY_Esquive",
         "MEY_Glissade", "MEY_Slide", "MEY_WaterDash", "MEY_WaterSurge",
         "MEY_IdleEau", "MEY_Garde"]
importes = {}
for nom in CLIPS:
    oa = unreal.FbxImportUI()
    oa.set_editor_property("import_mesh", False)
    oa.set_editor_property("import_as_skeletal", False)
    oa.set_editor_property("import_animations", True)
    oa.set_editor_property("import_materials", False)
    oa.set_editor_property("import_textures", False)
    oa.set_editor_property("skeleton", squelette)
    oa.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    oa.anim_sequence_import_data.set_editor_property("snap_to_closest_frame_boundary", True)
    oa.anim_sequence_import_data.set_editor_property("use_default_sample_rate", False)
    ta = tache("%s/%s.fbx" % (BASE, nom), DEST + "/Animations", oa)
    ta.set_editor_property("destination_name", nom)
    TOOLS.import_asset_tasks([ta])

for p in EAL.list_assets(DEST + "/Animations", recursive=True):
    a = EAL.load_asset(p.split(".")[0])
    if isinstance(a, unreal.AnimSequence):
        importes[a.get_name()] = a
        dire("CLIP %s | %.2fs | squelette=%s"
             % (a.get_name(), unreal.AnimationLibrary.get_sequence_length(a),
                a.get_skeleton().get_name() if a.get_skeleton() else "-"))
dire("clips importes: %d" % len(importes))


def clip(motif):
    for n, a in importes.items():
        if motif.lower() in n.lower():
            return a
    return None


# ---------------------------------------------------------------- cablage DA
da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
da.set_editor_property("mesh", mesh)
da.set_editor_property("mesh_scale", 1.0)
assoc = {
    "idle_anim": clip("IdleEau"), "run_anim": clip("Marche"),
    "block_anim": clip("Garde"), "aura_anim": clip("WaterDash"),
}
for champ, a in assoc.items():
    if a:
        try:
            da.set_editor_property(champ, a)
            dire("DA %s = %s" % (champ, a.get_name()))
        except Exception as e:
            dire("DA %s: %s" % (champ, str(e)[:50]))
# jump/death/hit_react : gardent les M4 (compatibles ancien squelette ? NON —
# ils sont sur MeyoV4_Fixed_Skeleton). On les remplace par des clips V5 proches.
try:
    da.set_editor_property("jump_anim", clip("Esquive"))
    dire("DA jump_anim = MEY_Esquive (repli V5, pas d'anim de saut fournie)")
except Exception:
    pass
try:
    da.set_editor_property("death_anim", clip("Glissade"))
    da.set_editor_property("hit_react_anim", clip("Garde"))
    dire("DA death/hit_react remplaces par des clips V5")
except Exception:
    pass

# combo : Attack_A -> Attack_B -> Glissade
combo = da.get_editor_property("combo_chain")
voulu = [clip("Attack_A"), clip("Attack_B"), clip("Glissade"), clip("Slide")]
for i, atk in enumerate(combo):
    if i < len(voulu) and voulu[i]:
        atk.set_editor_property("anim", voulu[i])
da.set_editor_property("combo_chain", combo)
dire("combo_chain -> %s" % ", ".join(
    (a.get_editor_property("anim").get_name()
     if a.get_editor_property("anim") else "-") for a in combo))

# arts (power/fatal) : remplacer toute reference M4_* par l'equivalent V5
corr = {"M4_WaterDash": clip("WaterDash"), "M4_WaterSurge": clip("WaterSurge"),
        "M4_Slide": clip("Slide"), "M4_Combo": clip("Attack_A"),
        "M4_SpinJump": clip("Esquive"), "M4_Idle": clip("IdleEau"),
        "M4_Jog": clip("Marche"), "M4_Fall": clip("Esquive"),
        "M4_Land": clip("Garde"), "M4_Death": clip("Glissade")}
paires = []
for old_n, new_a in corr.items():
    if new_a:
        paires.append(("/Game/Fighters/MeyoV4_Fixed/Animations/%s.%s" % (old_n, old_n),
                       new_a.get_path_name()))
for n in dir(da):
    if n.startswith("_"):
        continue
    try:
        v = da.get_editor_property(n)
    except Exception:
        continue
    if isinstance(v, unreal.AnimSequenceBase):
        for op, np_ in paires:
            if v.get_path_name() == op:
                da.set_editor_property(n, EAL.load_asset(np_.split(".")[0]))
                dire("DA %s -> V5" % n)
    elif isinstance(v, unreal.Array):
        change = False
        elems = []
        for e in v:
            if isinstance(e, unreal.StructBase):
                t = e.export_text()
                t2 = t
                for op, np_ in paires:
                    t2 = t2.replace(op, np_)
                if t2 != t:
                    e.import_text(t2)
                    change = True
            elems.append(e)
        if change:
            da.set_editor_property(n, elems)
            dire("DA tableau %s -> V5" % n)
EAL.save_loaded_asset(da)

# ---------------------------------------------------------------- DT rebuild
chemins = []
for atk in da.get_editor_property("combo_chain"):
    a = atk.get_editor_property("anim")
    chemins.append(a.get_path_name() if a else "")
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
pan = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Panthere")
for i, (slot, s, a, r, c, dmg, hs, ht, bs, kb, rng) in enumerate(FRAMES):
    ch = pan.get_editor_property("combo_chain")
    if i < len(ch):
        an = ch[i].get_editor_property("anim")
        if an:
            rows.append('Panthere_%s,"%s",%d,%d,%d,%d,%.1f,%d,%d,%d,"%s",%.0f,0'
                        % (slot, an.get_path_name(), s, a, r, c, dmg, hs, ht, bs, kb, rng))
dt = EAL.load_asset("/Game/Data/DT_Attacks")
ok = unreal.DataTableFunctionLibrary.fill_data_table_from_csv_string(
    dt, header + "\n" + "\n".join(rows))
EAL.save_loaded_asset(dt)
dire("DT_Attacks: %d lignes, fill=%s" % (len(rows), ok))
dire("V5 FIN")
