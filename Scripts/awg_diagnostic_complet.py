# -*- coding: utf-8 -*-
"""DIAGNOSTIC LECTURE SEULE des VFX noirs. N'ECRIT RIEN.

Releve, pour chaque systeme Niagara utilise par le jeu :
  - les materiaux et instances atteignables ;
  - Blend Mode, Shading Model, Translucency Lighting Mode ;
  - quelles entrees sont branchees (BaseColor / Emissive / Opacity / Refraction) ;
  - si le graphe lit ParticleColor.
Puis l'etat d'eclairage de la carte : PPV et exposition, soleil, SkyLight.
"""
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
REG = unreal.AssetRegistryHelpers.get_asset_registry()
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

SYSTEMES = [
    "/Game/VFX_Wind_Pack/VFX_Niagara/NS_Wind_Slash",
    "/Game/VFX_Wind_Pack/VFX_Niagara/NS_Wind_Whirlwind",
    "/Game/VFX_Wind_Pack/VFX_Niagara/NS_Wind_Burst",
    "/Game/NiagaraExamples/FX_Explosions/NS_Dirt_Explosion_Small",
]
MP = unreal.MaterialProperty


def dire(m):
    unreal.log_warning("[DIAG] " + m)


def branche(mat, prop):
    try:
        return "oui" if MEL.get_material_property_input_node(mat, prop) else "non"
    except Exception:
        return "?"


def lit_particle_color(mat):
    try:
        for e in MEL.get_material_expressions(mat):
            if "ParticleColor" in e.get_class().get_name():
                return "oui"
    except Exception:
        return "?"
    return "non"


def deps(chemin, prof=3, vus=None):
    vus = vus if vus is not None else set()
    if prof <= 0 or chemin in vus:
        return vus
    vus.add(chemin)
    opts = unreal.AssetRegistryDependencyOptions(
        include_soft_package_references=True, include_hard_package_references=True)
    for d in (REG.get_dependencies(chemin, opts) or []):
        d = str(d)
        if d.startswith("/Game"):
            deps(d, prof - 1, vus)
    return vus


dire("======== MATERIAUX PAR SYSTEME NIAGARA ========")
for sp in SYSTEMES:
    if not EAL.does_asset_exist(sp):
        dire("ABSENT %s" % sp)
        continue
    dire("--- %s ---" % sp.split("/")[-1])
    for pkg in sorted(deps(sp)):
        nom = pkg.split("/")[-1]
        a = EAL.load_asset("%s.%s" % (pkg, nom))
        if a is None:
            continue
        if isinstance(a, unreal.MaterialInstance):
            base = a.get_editor_property("parent")
            while isinstance(base, unreal.MaterialInstance):
                base = base.get_editor_property("parent")
            dire("  MI %-38s parent=%s" % (nom, base.get_name() if base else "-"))
            continue
        if not isinstance(a, unreal.Material):
            continue
        dire("  MAT %-37s blend=%-18s shading=%-16s TLM=%s"
             % (nom,
                str(a.get_editor_property("blend_mode")).split(".")[-1].rstrip(">").split(":")[0],
                str(a.get_editor_property("shading_model")).split(".")[-1].rstrip(">").split(":")[0],
                str(a.get_editor_property("translucency_lighting_mode")).split(".")[-1].rstrip(">").split(":")[0]))
        dire("      entrees: BaseColor=%s Emissive=%s Opacity=%s Refraction=%s | lit ParticleColor=%s"
             % (branche(a, MP.MP_BASE_COLOR), branche(a, MP.MP_EMISSIVE_COLOR),
                branche(a, MP.MP_OPACITY), branche(a, MP.MP_REFRACTION),
                lit_particle_color(a)))

dire("======== ECLAIRAGE DE Arena_Slice ========")
les.load_level("/Game/Maps/Arena_Slice")
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.PostProcessVolume):
        s = a.get_editor_property("settings")
        dire("PPV %s | unbound=%s | priorite=%s | active=%s"
             % (a.get_actor_label(), a.get_editor_property("unbound"),
                a.get_editor_property("priority"), a.get_editor_property("enabled")))
        dire("  exposition: methode=%s min=%s max=%s bias=%s physcam=%s"
             % (s.get_editor_property("auto_exposure_method"),
                s.get_editor_property("auto_exposure_min_brightness"),
                s.get_editor_property("auto_exposure_max_brightness"),
                s.get_editor_property("auto_exposure_bias"),
                s.get_editor_property("auto_exposure_apply_physical_camera_exposure")))
        dire("  courbe: toe=%s slope=%s shoulder=%s | bloom=%s | saturation=%s"
             % (s.get_editor_property("film_toe"), s.get_editor_property("film_slope"),
                s.get_editor_property("film_shoulder"),
                s.get_editor_property("bloom_intensity"),
                s.get_editor_property("color_saturation").x))
    elif isinstance(a, unreal.DirectionalLight):
        c = a.light_component
        r = a.get_actor_rotation()
        dire("SOLEIL %s | %s lux | pitch=%.0f yaw=%.0f | atmosphere=%s | ombres=%s"
             % (a.get_actor_label(), c.get_editor_property("intensity"),
                r.pitch, r.yaw, c.get_editor_property("atmosphere_sun_light"),
                c.get_editor_property("cast_shadows")))
    elif isinstance(a, unreal.SkyLight):
        c = a.light_component
        dire("SKYLIGHT %s | intensite=%s | source=%s | capture_temps_reel=%s"
             % (a.get_actor_label(), c.get_editor_property("intensity"),
                c.get_editor_property("source_type"),
                c.get_editor_property("real_time_capture")))
    elif isinstance(a, unreal.ExponentialHeightFog):
        dire("BROUILLARD present: %s" % a.get_actor_label())
dire("DIAG FIN")
