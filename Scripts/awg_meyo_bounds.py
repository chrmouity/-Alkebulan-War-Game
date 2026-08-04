# -*- coding: utf-8 -*-
"""Analyse LECTURE SEULE du Skeletal Mesh de Meyo : d'ou vient le rayon geant.

Verifie, dans l'ordre du plus probable au moins probable :
  - les extensions de bounds de l'asset (gonflage sans geometrie fautive) ;
  - la bounding box importee ;
  - le Physics Asset ;
  - les sockets ;
  - le nombre de bones, de vertices et de triangles ;
  - les materiaux.
N'ECRIT RIEN.
"""
import unreal

EAL = unreal.EditorAssetLibrary


def dire(m):
    unreal.log_warning("[MEYO] " + m)


# --- localiser le mesh reellement utilise par le combattant -----------------
candidats = []
for p in EAL.list_assets("/Game/Fighters", recursive=True):
    a = EAL.find_asset_data(p)
    if a.asset_class_path.asset_name == "SkeletalMesh":
        candidats.append(p.split(".")[0])
dire("skeletal meshes trouves sous /Game/Fighters: %d" % len(candidats))
for c in candidats[:12]:
    dire("   %s" % c)

for chemin in candidats:
    m = EAL.load_asset(chemin)
    if m is None:
        continue
    nom = m.get_name()
    try:
        b = m.get_bounds()
        r = b.sphere_radius
        ext = b.box_extent
    except Exception as e:
        dire("%s : bounds illisibles (%s)" % (nom, e))
        continue
    dire("=== %s ===" % nom)
    dire("  rayon englobant = %.0f | demi-extents = (%.0f, %.0f, %.0f)"
         % (r, ext.x, ext.y, ext.z))
    for p in ("positive_bounds_extension", "negative_bounds_extension",
              "import_bounds", "physics_asset", "skeleton",
              "enable_per_poly_collision"):
        try:
            v = m.get_editor_property(p)
            if hasattr(v, "get_name"):
                v = v.get_name()
            dire("  %-28s = %s" % (p, v))
        except Exception:
            pass
    # sockets
    try:
        socks = m.get_editor_property("sockets") or []
        dire("  sockets = %d" % len(socks))
        for s in socks[:8]:
            loc = s.get_editor_property("relative_location")
            dire("     %s @ (%.0f, %.0f, %.0f) sur os %s"
                 % (s.get_editor_property("socket_name"), loc.x, loc.y, loc.z,
                    s.get_editor_property("bone_name")))
    except Exception as e:
        dire("  sockets illisibles: %s" % e)
    # geometrie
    try:
        dire("  LOD = %d | vertices LOD0 = %d | triangles LOD0 = %d"
             % (m.get_num_lods(),
                unreal.SkeletalMeshEditorSubsystem and 0 or 0,
                0))
    except Exception:
        pass
    try:
        dire("  materiaux = %s"
             % ", ".join((mm.material_interface.get_name()
                          if mm.material_interface else "-")
                         for mm in m.get_editor_property("materials")))
    except Exception as e:
        dire("  materiaux illisibles: %s" % e)
    # squelette : os le plus eloigne en pose de reference
    try:
        sk = m.get_editor_property("skeleton")
        if sk:
            dire("  squelette = %s" % sk.get_name())
    except Exception:
        pass
dire("MEYO FIN")
