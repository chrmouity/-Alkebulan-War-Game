# -*- coding: utf-8 -*-
"""Family-tuning step 1:
 A. ROLLBACK the blanket x4000 pack boost (from the JSON backup).
 B. INSPECT the materials actually used by the four wind systems we spawn:
    parent blend mode / shading model / domain + MI scalar & vector params.
 C. Slice environment: SkyAtmosphere + sun atmosphere flag + SkyLight fill +
    real sand floor material (characters lit, sky no longer black void).
"""
import json
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def say(m):
    unreal.log_warning("[AWG-FAM1] " + m)


# ---------- A. rollback ----------
try:
    with open(r"C:\Dev\Unreal Projects\Alkebulan_War_Game\Saved\pack_boost_backup.json") as f:
        backup = json.load(f)
    n = 0
    for path, params in backup.items():
        mi = EAL.load_asset(path)
        if not mi:
            continue
        for pname, val in params.items():
            MEL.set_material_instance_scalar_parameter_value(mi, pname, val)
            n += 1
        EAL.save_loaded_asset(mi)
    say("ROLLBACK: %d parametres restaures" % n)
except Exception as e:
    say("rollback: %r" % e)

# ---------- B. inspection ----------
SYSTEMS = ["NS_Wind_Slash", "NS_Wind_Burst", "NS_Wind_Whirlwind", "NS_Dirt_Explosion_Small"]
for sysname in SYSTEMS:
    found = None
    for ad in reg.get_assets_by_path("/Game", recursive=True):
        if str(ad.asset_name) == sysname:
            found = ad
            break
    if not found:
        say(sysname + ": introuvable")
        continue
    say("=== %s ===" % sysname)
    deps = reg.get_dependencies(found.package_name,
                                unreal.AssetRegistryDependencyOptions())
    for dep in deps or []:
        dpath = str(dep)
        if "/Game/" not in dpath:
            continue
        a = EAL.load_asset(dpath)
        if isinstance(a, unreal.MaterialInstanceConstant):
            parent = a.get_editor_property("parent")
            base = parent.get_base_material() if parent else None
            say("  MI %s parent=%s blend=%s shading=%s domain=%s"
                % (a.get_name(),
                   parent.get_name() if parent else "-",
                   base.get_editor_property("blend_mode") if base else "?",
                   base.get_editor_property("shading_model") if base else "?",
                   base.get_editor_property("material_domain") if base else "?"))
            for spv in a.get_editor_property("scalar_parameter_values"):
                say("     S %s=%.3f"
                    % (spv.get_editor_property("parameter_info").get_editor_property("name"),
                       spv.get_editor_property("parameter_value")))
            for vpv in a.get_editor_property("vector_parameter_values"):
                c = vpv.get_editor_property("parameter_value")
                say("     V %s=(%.2f %.2f %.2f %.2f)"
                    % (vpv.get_editor_property("parameter_info").get_editor_property("name"),
                       c.r, c.g, c.b, c.a))
        elif isinstance(a, unreal.Material):
            say("  MAT %s blend=%s shading=%s"
                % (a.get_name(), a.get_editor_property("blend_mode"),
                   a.get_editor_property("shading_model")))

# ---------- C. slice environment ----------
les.load_level("/Game/Maps/Arena_Slice")
have = set(a.get_actor_label() for a in eas.get_all_level_actors())
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Slice_Lumiere":
        a.light_component.set_editor_property("atmosphere_sun_light", True)
        say("soleil: atmosphere ON")
    elif a.get_actor_label() == "Slice_Sol":
        sable = EAL.load_asset("/Game/Arena/Beach/Materials/M_AWG_SandV3")
        if sable:
            a.static_mesh_component.set_material(0, sable)
            say("sol -> SandV3")
if "Slice_Atmo" not in have:
    atm = eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    atm.set_actor_label("Slice_Atmo")
    say("SkyAtmosphere ajoutee")
if "Slice_SkyLight" not in have:
    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 400))
    sky.set_actor_label("Slice_SkyLight")
    c = sky.light_component
    c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("real_time_capture", True)
    say("SkyLight realtime ajoutee (remplissage personnages)")
les.save_current_level()
say("FAM1 DONE")
