# -*- coding: utf-8 -*-
"""Etape 1 : import de MeyoV4_Fixed.fbx dans /Game/Fighters/MeyoV4_Fixed/
avec Import Uniform Scale = 1 et creation d'un NOUVEAU squelette."""
import unreal

EAL = unreal.EditorAssetLibrary
FBX = "C:/Dev/Unreal Projects/Alkebulan_War_Game/Pipeline/meyo/MeyoV4_Fixed.fbx"
DEST = "/Game/Fighters/MeyoV4_Fixed"

def dire(m): unreal.log_warning("[IMP] " + m)

opts = unreal.FbxImportUI()
opts.set_editor_property("import_mesh", True)
opts.set_editor_property("import_as_skeletal", True)
opts.set_editor_property("import_animations", False)
opts.set_editor_property("import_materials", True)
opts.set_editor_property("import_textures", True)
opts.set_editor_property("create_physics_asset", True)
opts.set_editor_property("skeleton", None)          # NOUVEAU squelette
opts.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)

sk = opts.skeletal_mesh_import_data
sk.set_editor_property("import_uniform_scale", 1.0)   # AUCUNE compensation
sk.set_editor_property("import_translation", unreal.Vector(0, 0, 0))
sk.set_editor_property("import_rotation", unreal.Rotator(0, 0, 0))
sk.set_editor_property("convert_scene", True)
sk.set_editor_property("normal_import_method",
                       unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)

t = unreal.AssetImportTask()
t.set_editor_property("filename", FBX)
t.set_editor_property("destination_path", DEST)
t.set_editor_property("automated", True)
t.set_editor_property("replace_existing", True)
t.set_editor_property("save", True)
t.set_editor_property("options", opts)

unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
crees = list(t.get_editor_property("imported_object_paths") or [])
dire("assets crees: %d" % len(crees))
for c in crees:
    dire("   %s" % c)

# --- verification immediate ------------------------------------------------
for p in EAL.list_assets(DEST, recursive=True):
    a = EAL.load_asset(p.split(".")[0])
    if isinstance(a, unreal.SkeletalMesh):
        b = a.get_bounds()
        dire("=== %s ===" % a.get_name())
        dire("  rayon bounds = %.2f | extents=(%.1f, %.1f, %.1f)"
             % (b.sphere_radius, b.box_extent.x, b.box_extent.y, b.box_extent.z))
        s = a.get_editor_property("skeleton")
        dire("  squelette   = %s" % (s.get_name() if s else "-"))
        pa = a.get_editor_property("physics_asset")
        dire("  physics     = %s" % (pa.get_name() if pa else "aucun"))
        try:
            mats = a.get_editor_property("materials")
            dire("  materiaux   = %s" % ", ".join(
                (m.material_interface.get_name() if m.material_interface else "-") for m in mats))
        except Exception:
            pass
dire("IMP FIN")
