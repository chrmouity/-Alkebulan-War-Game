# -*- coding: utf-8 -*-
"""Fix Meyo's vortex powers + verify every asset the game needs. Report via log_warning."""
import unreal

EAL = unreal.EditorAssetLibrary
REPORT = []


def say(msg):
    unreal.log_warning("[AWG-VERIFY] " + msg)
    REPORT.append(msg)


def load(p):
    return EAL.load_asset(p) if EAL.does_asset_exist(p) else None


# ---------- 1. Fix Meyo powers ----------
meyo = load("/Game/Fighters/Defs/DA_Fighter_Meyo")
vortex_p = load("/Game/Fighters/Meyo/Anims/Meyo_attaque_par_moiArmature_Vortex_Eau_PressionAction")
vortex_b = load("/Game/Fighters/Meyo/Anims/Meyo_attaque_par_moiArmature_Vortex_Eau_BleuAction")
hurricane = load("/Game/Fighters/Meyo/Anims/Hurricane_Kick")
legsweep = load("/Game/Fighters/Meyo/Anims/Leg_Sweep__1_")

if meyo:
    p1 = meyo.get_editor_property("power1")
    if vortex_p:
        p1.set_editor_property("anim", vortex_p)
        p1.set_editor_property("name", "VortexEauPression")
        meyo.set_editor_property("power1", p1)
        say("FIXED Meyo Power1 -> Vortex_Eau_Pression")
    p2 = meyo.get_editor_property("power2")
    if hurricane and not p2.get_editor_property("anim"):
        p2.set_editor_property("anim", hurricane)
        meyo.set_editor_property("power2", p2)
        say("FIXED Meyo Power2 -> Hurricane Kick")
    # Bonus: use Vortex Bleu as last combo hit if the chain is short
    chain = list(meyo.get_editor_property("combo_chain"))
    if vortex_b and len(chain) < 5:
        atk = unreal.AWGAttack()
        atk.set_editor_property("name", "VortexBleu")
        atk.set_editor_property("anim", vortex_b)
        atk.set_editor_property("damage", 11.0)
        atk.set_editor_property("hit_window_start", 0.3)
        atk.set_editor_property("hit_window_end", 0.65)
        atk.set_editor_property("knockback", unreal.Vector2D(800.0, 350.0))
        atk.set_editor_property("hit_stun", 0.7)
        chain.append(atk)
        meyo.set_editor_property("combo_chain", chain)
        say("ADDED Meyo combo finisher: Vortex Bleu (%d hits total)" % len(chain))
    EAL.save_loaded_asset(meyo)

# ---------- 2. Verify all fighter defs ----------
for name in ("DA_Fighter_MeshyBiped", "DA_Fighter_Meyo", "DA_Fighter_Panthere",
             "DA_Fighter_LeopardCloak", "DA_Fighter_GuerrierBleu"):
    da = load("/Game/Fighters/Defs/" + name)
    if not da:
        say("MISSING def: " + name)
        continue
    mesh = da.get_editor_property("mesh")
    idle = da.get_editor_property("idle_anim")
    run = da.get_editor_property("run_anim")
    death = da.get_editor_property("death_anim")
    hit = da.get_editor_property("hit_react_anim")
    chain = da.get_editor_property("combo_chain")
    p1 = da.get_editor_property("power1")
    p2 = da.get_editor_property("power2")
    scale = da.get_editor_property("mesh_scale")
    ok = mesh and idle and run and len(chain) >= 3
    say("%s %s: mesh=%s scale=%.3f idle=%s run=%s death=%s hit=%s combo=%d p1=%s p2=%s" % (
        "OK " if ok else "BAD", name,
        mesh.get_name() if mesh else "NONE", scale,
        "Y" if idle else "N", "Y" if run else "N",
        "Y" if death else "N", "Y" if hit else "N", len(chain),
        p1.get_editor_property("anim").get_name() if p1.get_editor_property("anim") else "NONE",
        p2.get_editor_property("anim").get_name() if p2.get_editor_property("anim") else "NONE"))

# ---------- 3. Verify the arena map ----------
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if EAL.does_asset_exist("/Game/Maps/Arena_Sailspire"):
    les.load_level("/Game/Maps/Arena_Sailspire")
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    labels = sorted(a.get_actor_label() for a in actors)
    say("MAP actors: " + ", ".join(labels))
    needed = ["AWG_Sun", "AWG_SkyLight", "AWG_Platform", "AWG_Start_P1", "AWG_Start_P2"]
    missing = [n for n in needed if n not in labels]
    if missing:
        say("MAP MISSING: " + ", ".join(missing))
        # Rebuild missing pieces
        import importlib.util
        say("Re-running arena builder...")
        spec = importlib.util.spec_from_file_location(
            "awg_pipeline",
            r"C:\Users\chris\OneDrive\Documents\Unreal Projects\Alkebulan_War_Game\Scripts\awg_pipeline.py")
        # NOTE: don't execute the full pipeline; only build what's missing inline.
        easy = eas
        def spawn(label, cls, loc, rot=unreal.Rotator(0, 0, 0)):
            a = easy.spawn_actor_from_class(cls, loc, rot)
            a.set_actor_label(label)
            return a
        if "AWG_Sun" in missing:
            spawn("AWG_Sun", unreal.DirectionalLight, unreal.Vector(0, 0, 3000), unreal.Rotator(-42, 35, 0))
        if "AWG_SkyLight" in missing:
            s = spawn("AWG_SkyLight", unreal.SkyLight, unreal.Vector(0, 0, 500))
            try:
                s.light_component.set_editor_property("real_time_capture", True)
            except Exception:
                pass
        if "AWG_Platform" in missing:
            cube = load("/Game/LevelPrototyping/Meshes/SM_Cube") or load("/Engine/BasicShapes/Cube")
            p = spawn("AWG_Platform", unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
            p.static_mesh_component.set_static_mesh(cube)
            p.set_actor_scale3d(unreal.Vector(30.0, 30.0, 1.0))
        if "AWG_Start_P1" in missing:
            spawn("AWG_Start_P1", unreal.PlayerStart, unreal.Vector(-450, 0, 200))
        if "AWG_Start_P2" in missing:
            spawn("AWG_Start_P2", unreal.PlayerStart, unreal.Vector(450, 0, 200), unreal.Rotator(0, 180, 0))
        les.save_current_level()
        say("MAP repaired and saved")
else:
    say("MAP MISSING ENTIRELY")

say("VERIFY DONE (%d lines)" % len(REPORT))
