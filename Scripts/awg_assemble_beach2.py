# -*- coding: utf-8 -*-
"""Assemble the Blender-authored beach assets in Unreal (assembly = UE only).

  - imports SM_* FBX from C:/wamp64/www/3D/_Arenes/Plage_Alkebulan (Nanite off)
  - terrain replaces the flat sand plane (complex collision = walkable dunes)
  - cliff arc replaces the primitive cliff, falls re-seated in its carved channels
  - palms + boulders scattered outside the 25 m fight circle
  - simple PBR materials: rock, trunk, frond (sand/ocean/falls already exist)
"""
import math
import random
import unreal

random.seed(11)
EAL = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

SRC = r"C:\wamp64\www\3D\_Arenes\Plage_Alkebulan"
DST = "/Game/Arena/Beach/Meshes"
NAMES = ["SM_Terrain_Plage", "SM_Falaise", "SM_Palmier_A", "SM_Palmier_B",
         "SM_Rocher_A", "SM_Rocher_B", "SM_Rocher_C"]


def say(m):
    unreal.log_warning("[AWG-ASM] " + m)


def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


def simple_mat(name, color, roughness):
    path = "/Game/Arena/Beach/Materials/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    mat = ASSET_TOOLS.create_asset(name, "/Game/Arena/Beach/Materials",
                                   unreal.Material, unreal.MaterialFactoryNew())
    c = ex(mat, unreal.MaterialExpressionConstant3Vector, -420, -80)
    c.set_editor_property("constant", unreal.LinearColor(*color))
    n = ex(mat, unreal.MaterialExpressionNoise, -600, 120)
    n.set_editor_property("scale", 0.02)
    n.set_editor_property("levels", 3)
    mixc = ex(mat, unreal.MaterialExpressionMultiply, -240, -40)
    dim = ex(mat, unreal.MaterialExpressionAdd, -420, 120)
    dim.set_editor_property("const_b", 0.75)
    MEL.connect_material_expressions(n, "", dim, "A")
    MEL.connect_material_expressions(c, "", mixc, "A")
    MEL.connect_material_expressions(dim, "", mixc, "B")
    r = ex(mat, unreal.MaterialExpressionConstant, -240, 220)
    r.set_editor_property("r", roughness)
    MEL.connect_material_property(mixc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    say(name + " created")
    return mat


# ---------------- import ----------------
tasks = []
for n in NAMES:
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    smd = ui.static_mesh_import_data
    smd.set_editor_property("combine_meshes", True)
    try:
        smd.set_editor_property("build_nanite", False)   # Iris Xe: SM5, no Nanite
    except Exception:
        pass
    t = unreal.AssetImportTask()
    t.set_editor_property("automated", True)
    t.set_editor_property("filename", SRC + "\\" + n + ".fbx")
    t.set_editor_property("destination_path", DST)
    t.set_editor_property("destination_name", n)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", True)
    t.set_editor_property("options", ui)
    tasks.append(t)
ASSET_TOOLS.import_asset_tasks(tasks)

meshes = {}
for n in NAMES:
    p = DST + "/" + n + "." + n
    m = EAL.load_asset(p)
    if not m:
        say("MISSING " + n)
        continue
    # walkable/blocking world geometry collides on its real triangles
    if n in ("SM_Terrain_Plage", "SM_Falaise") or n.startswith("SM_Rocher"):
        bs = m.get_editor_property("body_setup")
        if bs:
            bs.set_editor_property("collision_trace_flag",
                                   unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    EAL.save_loaded_asset(m)
    meshes[n] = m
say("imported %d/%d meshes" % (len(meshes), len(NAMES)))

# white tropical sand: real albedo, no grey mud
m_sand = simple_mat("M_AWG_SandV2", (0.58, 0.54, 0.45, 1.0), 0.85)
m_rock = simple_mat("M_AWG_Roche", (0.16, 0.14, 0.13, 1.0), 0.92)
m_trunk = simple_mat("M_AWG_TroncPalmier", (0.23, 0.15, 0.09, 1.0), 0.85)
m_frond = simple_mat("M_AWG_Feuille", (0.06, 0.30, 0.10, 1.0), 0.6)
m_falls = EAL.load_asset("/Game/Arena/Beach/Materials/M_AWG_WaterfallLit")


def place(mesh, label, loc, rot=(0, 0, 0), scale=(1, 1, 1), mats=None):
    a = eas.spawn_actor_from_object(mesh, unreal.Vector(*loc),
                                    unreal.Rotator(rot[0], rot[1], rot[2]))
    a.set_actor_label(label)
    a.set_actor_scale3d(unreal.Vector(*scale))
    a.static_mesh_component.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    if mats:
        for i, mm in enumerate(mats):
            a.static_mesh_component.set_material(i, mm)
    return a


# ---------------- rebuild the level around the new assets ----------------
les.load_level("/Game/Maps/Arena_Beach")
KEEP = ("Beach_Ocean", "Beach_Exposure")
removed = 0
for a in list(eas.get_all_level_actors()):
    label = a.get_actor_label()
    if label.startswith("Beach_") and label not in KEEP:
        eas.destroy_actor(a)
        removed += 1
say("removed %d old primitive actors" % removed)

if "SM_Terrain_Plage" in meshes:
    place(meshes["SM_Terrain_Plage"], "Beach_Terrain", (0, 0, -2),
          mats=[m_sand] if m_sand else None)
if "SM_Falaise" in meshes:
    place(meshes["SM_Falaise"], "Beach_Falaise", (0, 0, 0), mats=[m_rock])

# falls seated in the carved channels: sin(13a)=1 -> every 27.7 deg on the arc
plane = EAL.load_asset("/Engine/BasicShapes/Plane")
CY = -4600.0
k = 0
for i in range(5, 15):
    a_deg = (90.0 + 360.0 * i) / 13.0
    if not (125.0 <= a_deg <= 415.0):
        continue
    a = math.radians(a_deg)
    r = 6420.0
    x, y = r * math.cos(a), r * math.sin(a) + CY
    yaw = a_deg + 180.0
    k += 1
    f = place(plane, "Beach_Fall_%02d" % k, (x, y, 1650.0),
              rot=(-90.0, yaw, 0.0), scale=(6.0, 33.0, 1.0), mats=[m_falls])
    f.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    k += 1
    a2 = math.radians(a_deg + 3.2)
    f2 = place(plane, "Beach_Fall_%02d" % k, (r * math.cos(a2), r * math.sin(a2) + CY, 1250.0),
               rot=(-90.0, a_deg + 183.2, 0.0), scale=(2.4, 25.0, 1.0), mats=[m_falls])
    f2.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
say("%d falls seated in cliff channels" % k)

# palms ring the cliff base and the beach flanks, outside the fight circle
pi = 0
for ang in range(130, 411, 20):
    a = math.radians(ang + random.uniform(-6, 6))
    r = random.uniform(5300, 5900)
    x, y = r * math.cos(a), r * math.sin(a) + CY
    if math.hypot(x, y) < 3000:
        continue
    pi += 1
    v = "SM_Palmier_A" if random.random() < 0.6 else "SM_Palmier_B"
    if v in meshes:
        place(meshes[v], "Beach_Palmier_%02d" % pi, (x, y, 0),
              rot=(0, random.uniform(0, 360), 0),
              scale=(random.uniform(0.9, 1.3),) * 3, mats=[m_trunk, m_frond])
say("%d palms placed" % pi)

ri = 0
for _ in range(9):
    a = math.radians(random.uniform(0, 360))
    r = random.uniform(2900, 4300)
    x, y = r * math.cos(a), r * math.sin(a)
    if y > 2200:            # not in the ocean
        continue
    ri += 1
    v = random.choice(["SM_Rocher_A", "SM_Rocher_B", "SM_Rocher_C"])
    if v in meshes:
        place(meshes[v], "Beach_Rocher_%02d" % ri, (x, y, 0),
              rot=(0, random.uniform(0, 360), 0), mats=[m_rock])
say("%d boulders placed" % ri)

les.save_current_level()
say("ASSEMBLY DONE")
