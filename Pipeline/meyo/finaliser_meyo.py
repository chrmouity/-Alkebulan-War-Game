# -*- coding: utf-8 -*-
"""Finalisation de Meyo — passe assets.

1. NS_Wind_Slash duplique dans /Game/AWG/VFX/ avec trail re-parente sur le
   master additif (le pack reste intact) — c'est LUI l'eventail noir :
   rayon 2617 par instance, douzaine d'instances persistantes mesurees.
2. MI_AWG_Wind_Slash_Refraction_fromPack re-parente sur M_AWG_VentAdditif.
3. Materiaux Meyo: dossier Materials/, MI_Meyo_Corps, verification textures.
4. MeyoV4_GameReady: copie + LODs generes (l'original HQ n'est pas touche).
5. Physics Asset: tentative par factory, sondee proprement.
6. M_AWG_CreatureToon: peau d'eau vivante (motif en ecoulement + crete ecume)
   pour le Leviathan — parametres aux noms deja pilotes par le C++.
"""
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()


def dire(m):
    unreal.log_warning("[FINAL] " + m)


# ------------------------------------------------------------- 1+2 wind slash
SRC_NS = "/Game/VFX_Wind_Pack/VFX_Niagara/NS_Wind_Slash"
DST_NS = "/Game/AWG/VFX/NS_AWG_Wind_Slash"
ADDITIF = EAL.load_asset("/Game/FX/Materials/M_AWG_VentAdditif")
NOTRE_MI = EAL.load_asset("/Game/AWG/Duplicated/MI_AWG_Wind_Slash_Refraction_fromPack")

if NOTRE_MI and ADDITIF:
    NOTRE_MI.set_editor_property("parent", ADDITIF)
    EAL.save_loaded_asset(NOTRE_MI)
    dire("MI trail re-parente sur le master additif")

if not EAL.does_asset_exist(DST_NS):
    if EAL.duplicate_asset(SRC_NS, DST_NS):
        dire("NS_Wind_Slash duplique -> %s" % DST_NS)
EAL.load_asset(DST_NS)
n_swap = 0
for o in unreal.ObjectIterator():
    try:
        if "RendererProperties" not in o.get_class().get_name():
            continue
        if "NS_AWG_Wind_Slash" not in o.get_path_name():
            continue
        m = o.get_editor_property("material")
        if m and "Refraction" in m.get_name() and NOTRE_MI:
            o.modify()
            o.set_editor_property("material", NOTRE_MI)
            n_swap += 1
    except Exception:
        pass
EAL.save_asset(DST_NS, True)
dire("renderers du slash re-pointes: %d (copie AWG, pack intact)" % n_swap)

# ------------------------------------------------------------- 3 materiaux
MAT_DIR = "/Game/Fighters/MeyoV4_Fixed/Materials"
base = EAL.load_asset("/Game/Fighters/MeyoV4_Fixed/M_AWG_MeyoPeau")
for tp in ("/Game/Fighters/MeyoV3/Meshy_AI_biped_Character_output/Textures/texture_0",
           "/Game/Fighters/MeyoV3/Meshy_AI_biped_Character_output/Textures/texture_01"):
    t = EAL.load_asset(tp)
    if t:
        dire("texture %s | %dx%d | srgb=%s" % (t.get_name(),
             t.blueprint_get_size_x(), t.blueprint_get_size_y),
             ) if False else dire("texture %s | srgb=%s"
             % (t.get_name(), t.get_editor_property("srgb")))
mi_path = "%s/MI_Meyo_Corps" % MAT_DIR
if base and not EAL.does_asset_exist(mi_path):
    fabmi = unreal.MaterialInstanceConstantFactoryNew()
    mi = TOOLS.create_asset("MI_Meyo_Corps", MAT_DIR,
                            unreal.MaterialInstanceConstant, fabmi)
    mi.set_editor_property("parent", base)
    EAL.save_loaded_asset(mi)
    dire("MI_Meyo_Corps cree dans Materials/")
mi = EAL.load_asset(mi_path)
mesh = EAL.load_asset("/Game/Fighters/MeyoV4_Fixed/MeyoV4_Fixed")
if mi and mesh:
    mats = mesh.get_editor_property("materials")
    for sm in mats:
        sm.set_editor_property("material_interface", mi)
    mesh.set_editor_property("materials", mats)
    EAL.save_loaded_asset(mesh)
    dire("MI_Meyo_Corps assigne au mesh")

# ------------------------------------------------------------- 4 GameReady
GR = "/Game/Fighters/MeyoV4_Fixed/MeyoV4_GameReady"
if not EAL.does_asset_exist(GR):
    if EAL.duplicate_asset("/Game/Fighters/MeyoV4_Fixed/MeyoV4_Fixed", GR):
        dire("copie GameReady creee (l'originale HQ reste intacte)")
gr = EAL.load_asset(GR)
if gr:
    try:
        sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        n = sub.regenerate_lod(gr, new_lod_count=3,
                               regenerate_even_if_imported=True,
                               generate_base_lod=False)
        EAL.save_loaded_asset(gr)
        dire("GameReady: LODs generes -> %s (LOD0 intact, LOD1/2 reduits)" % n)
    except Exception as e:
        dire("GameReady LODs: ECHEC %s" % str(e)[:120])

# ------------------------------------------------------------- 5 physics
try:
    fabp = unreal.PhysicsAssetFactory()
    props = [p for p in dir(fabp) if "mesh" in p.lower() or "skel" in p.lower()]
    dire("PhysicsAssetFactory proprietes: %s" % ", ".join(props))
    cible = gr if gr else mesh
    for pn in ("target_skeletal_mesh", "skeletal_mesh"):
        try:
            fabp.set_editor_property(pn, cible)
            dire("factory.%s = %s" % (pn, cible.get_name()))
            break
        except Exception:
            pass
    pa = TOOLS.create_asset("PHYS_MeyoV4_Fixed", "/Game/Fighters/MeyoV4_Fixed",
                            unreal.PhysicsAsset, fabp)
    if pa:
        EAL.save_loaded_asset(pa)
        for mm in (mesh, gr):
            if mm:
                mm.set_editor_property("physics_asset", pa)
                EAL.save_loaded_asset(mm)
        dire("PHYS_MeyoV4_Fixed cree et assigne")
    else:
        dire("PhysicsAsset: create_asset a rendu None")
except Exception as e:
    dire("PhysicsAsset: %s" % str(e)[:140])

# ------------------------------------------------------------- 6 creature eau
CT = "/Game/FX/Materials/M_AWG_CreatureToon"
ct = EAL.load_asset(CT)
if ct:
    deja = MEL.get_texture_parameter_names(ct)
    if "PatternTex" not in [str(x) for x in deja]:
        def ex(cls, x, y):
            return MEL.create_material_expression(ct, cls, x, y)
        tex = ex(unreal.MaterialExpressionTextureSampleParameter2D, -1500, -300)
        tex.set_editor_property("parameter_name", "PatternTex")
        zz = EAL.load_asset("/Game/FX/Textures/T_ZigzagScroll")
        if zz:
            tex.set_editor_property("texture", zz)
        pan = ex(unreal.MaterialExpressionPanner, -1700, -300)
        pan.set_editor_property("speed_x", 0.25)
        pan.set_editor_property("speed_y", -0.6)
        uv = ex(unreal.MaterialExpressionTextureCoordinate, -1900, -300)
        uv.set_editor_property("u_tiling", 2.0)
        uv.set_editor_property("v_tiling", 2.0)
        MEL.connect_material_expressions(uv, "", pan, "Coordinate")
        MEL.connect_material_expressions(pan, "", tex, "UVs")
        acc = ex(unreal.MaterialExpressionVectorParameter, -1500, -80)
        acc.set_editor_property("parameter_name", "AccentColor")
        acc.set_editor_property("default_value", unreal.LinearColor(0.97, 0.99, 1.0, 1.0))
        m1 = ex(unreal.MaterialExpressionMultiply, -1250, -200)
        MEL.connect_material_expressions(tex, "R", m1, "A")
        MEL.connect_material_expressions(acc, "", m1, "B")
        # injecte l'ecume au sommet de l'emissive existante
        m2 = ex(unreal.MaterialExpressionMultiply, -1100, -200)
        m2.set_editor_property("const_b", 9500.0)
        MEL.connect_material_expressions(m1, "", m2, "A")
        add = ex(unreal.MaterialExpressionAdd, -60, -40)
        ancien = MEL.get_material_property_input_node(ct, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        if ancien:
            MEL.connect_material_expressions(ancien, "", add, "A")
            MEL.connect_material_expressions(m2, "", add, "B")
            MEL.connect_material_property(add, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(ct)
        EAL.save_loaded_asset(ct)
        dire("CreatureToon: motif d'eau en ecoulement + crete d'ecume ajoutes")
    else:
        dire("CreatureToon: motif deja present")
dire("FINAL FIN")
