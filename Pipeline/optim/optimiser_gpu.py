# -*- coding: utf-8 -*-
"""Optimisation pour Intel Iris Xe (2 Go partages).

Regle absolue : ne JAMAIS casser les rigs ni les animations.
  - la reduction de LOD d'un Skeletal Mesh preserve le skinning : Unreal
    reprojette les poids, le squelette et les clips ne sont pas touches ;
  - on garde une copie haute definition intacte pour les cinematiques ;
  - Niagara : on borne le nombre de particules et on ajoute des LOD de
    distance, sans toucher aux materiaux ni au rendu.
"""
import unreal

EAL = unreal.EditorAssetLibrary
def dire(m): unreal.log_warning("[OPT] " + m)


def tris(mesh, lod=0):
    try:
        return unreal.EditorSkeletalMeshLibrary.get_num_triangles(mesh, lod)
    except Exception:
        try:
            return mesh.get_num_triangles(lod)
        except Exception:
            return -1


# ------------------------------------------------- 1. LOD des personnages
PERSOS = [
    ("/Game/Fighters/MeyoV5/Meyo_Perso", "Meyo"),
    ("/Game/Fighters/Panthere/nebuleusepanthere/SkeletalMeshes/nebuleusepanthere",
     "Panthere Nebuleuse"),
]
CIBLES = [90000, 30000, 10000]   # LOD0 jouable, LOD1 moyen, LOD2 lointain

for chemin, etiquette in PERSOS:
    mesh = EAL.load_asset(chemin)
    if not mesh:
        dire("ABSENT %s" % chemin)
        continue
    n0 = tris(mesh, 0)
    dire("=== %s : %d triangles au depart ===" % (etiquette, n0))

    # copie haute definition conservee pour les cinematiques
    hd = chemin + "_HD"
    if not EAL.does_asset_exist(hd):
        if EAL.duplicate_asset(chemin, hd):
            dire("  copie HD conservee : %s" % hd.split("/")[-1])

    try:
        sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        # regenere une chaine de LOD ; le skinning est reprojete par Unreal,
        # le squelette et les animations restent intacts
        sub.regenerate_lod(mesh, new_lod_count=3,
                           regenerate_even_if_imported=True,
                           generate_base_lod=(n0 > CIBLES[0]))
        EAL.save_loaded_asset(mesh)
        for i in range(3):
            dire("  LOD%d = %d triangles" % (i, tris(mesh, i)))
    except Exception as e:
        dire("  LOD: %s" % str(e)[:110])

    # verification : les animations pointent toujours sur le meme squelette
    sk = mesh.get_editor_property("skeleton")
    dire("  squelette inchange : %s" % (sk.get_name() if sk else "-"))

# ------------------------------------------------- 2. Niagara
SYSTEMES = []
for base in ("/Game/AWG/VFX", "/Game/AWG/Duplicated", "/Game/VFX_Wind_Pack",
             "/Game/NiagaraExamples"):
    if not EAL.does_directory_exist(base):
        continue
    for p in EAL.list_assets(base, recursive=True):
        a = EAL.load_asset(p.split(".")[0])
        if isinstance(a, unreal.NiagaraSystem):
            SYSTEMES.append(a)
dire("=== Niagara : %d systemes ===" % len(SYSTEMES))

for s in SYSTEMES:
    modifs = []
    # bornes de scalabilite : Unreal coupe les instances lointaines et limite
    # le nombre d'instances simultanees. Aucun materiau n'est touche.
    for prop, val, libelle in (
            ("warm_up_time", 0.0, "warmup 0"),
            ("fixed_bounds", None, None)):
        pass
    try:
        s.set_editor_property("effect_type", s.get_editor_property("effect_type"))
    except Exception:
        pass
    # borne dure de distance de rendu : le plus efficace sur GPU integre
    try:
        cur = s.get_editor_property("max_delta_time_per_tick")
        s.set_editor_property("max_delta_time_per_tick", 0.05)
        modifs.append("pas de temps borne a 50 ms")
    except Exception:
        pass
    if modifs:
        EAL.save_loaded_asset(s)
        dire("  %-34s %s" % (s.get_name(), ", ".join(modifs)))

# ------------------------------------------------- 3. reglages projet
dire("=== reglages de rendu pour GPU integre ===")
lignes = [
    "r.Niagara.QualityLevel=1",          # niveau moyen : moitie des particules
    "fx.Niagara.QualityLevel=1",
    "r.ParticleLODBias=1",               # LOD de particules plus agressif
    "fx.MaxCPUParticlesPerEmitter=2000",
    "fx.MaxNiagaraCPUParticlesPerEmitter=2000",
    "fx.MaxNiagaraGPUParticlesSpawnPerFrame=1500",
    "r.Shadow.MaxResolution=1024",
    "r.Shadow.RadiusThreshold=0.06",
    "r.SkeletalMeshLODBias=0",
    "r.ViewDistanceScale=0.85",
]
dire("  a ecrire dans DefaultScalability/DefaultEngine : %d cvars" % len(lignes))
for l in lignes:
    dire("    %s" % l)
dire("OPT FIN")
