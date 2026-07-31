# -*- coding: utf-8 -*-
"""Arm the Panther of the Storm's offensive form and audit the whole roster.

Power 2 on the wind fighters launches the apparition itself at the opponent
(the beast charges). The defensive form is driven from C++ by holding guard at
full chakra, so nothing is needed here for it.
"""
import unreal

EAL = unreal.EditorAssetLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def say(m):
    unreal.log_warning("[AWG-PANTH] " + m)


# --- make sure the renamed mesh is still the wind apparition ---
panther = None
for ad in reg.get_assets_by_path("/Game/FX/Wind", recursive=True):
    a = ad.get_asset()
    if isinstance(a, unreal.StaticMesh):
        if "panther" in a.get_name().lower() or "lion" in a.get_name().lower():
            panther = a
            break
say("wind apparition mesh = %s" % (panther.get_name() if panther else "NOT FOUND"))

WIND_DEFS = ["DA_Fighter_Panthere", "DA_Fighter_LeopardCloak", "DA_Fighter_GuerrierBleu"]

for name in WIND_DEFS:
    da = EAL.load_asset("/Game/Fighters/Defs/" + name)
    if not da:
        say("%s missing" % name)
        continue
    fx = da.get_editor_property("fx")
    if panther:
        fx.set_editor_property("apparition_mesh", panther)
        da.set_editor_property("fx", fx)

    # Power 2 = the beast charges the opponent.
    p2 = da.get_editor_property("power2")
    p2.set_editor_property("name", "PantherOfTheStorm")
    p2.set_editor_property("launches_apparition", True)
    p2.set_editor_property("projectile_spawn_time", 0.35)
    p2.set_editor_property("projectile_class", unreal.AWGProjectile)
    p2.set_editor_property("chakra_cost", 50.0)
    p2.set_editor_property("damage", 30.0)
    p2.set_editor_property("hit_stun", 1.0)
    p2.set_editor_property("knockback", unreal.Vector2D(1100.0, 520.0))
    p2.set_editor_property("hit_shake", 2.4)
    da.set_editor_property("power2", p2)
    EAL.save_loaded_asset(da)
    say("%s: power2 -> Panther charges (launches_apparition=True)" % name)

# --- full roster audit ---
say("================ ROSTER ================")
for ad in sorted(reg.get_assets_by_path("/Game/Fighters/Defs", recursive=True),
                 key=lambda a: str(a.asset_name)):
    da = ad.get_asset()
    if not isinstance(da, unreal.AWGFighterDef):
        continue
    fx = da.get_editor_property("fx")
    mesh = da.get_editor_property("mesh")
    skel = mesh.skeleton.get_name() if mesh and mesh.skeleton else "NONE"
    chain = da.get_editor_property("combo_chain")
    p1 = da.get_editor_property("power1")
    p2 = da.get_editor_property("power2")

    # every clip must live on the mesh's skeleton or it will not play
    bad = []
    def chk(label, a):
        if not a:
            bad.append(label + "=NONE")
            return
        s = a.get_editor_property("skeleton")
        if not s or s.get_name() != skel:
            bad.append(label + "=SKEL")
    for p in ("idle_anim", "run_anim", "jump_anim", "hit_react_anim", "death_anim"):
        chk(p, da.get_editor_property(p))
    for i, atk in enumerate(chain):
        chk("combo%d" % (i + 1), atk.get_editor_property("anim"))
    chk("power1", p1.get_editor_property("anim"))
    chk("power2", p2.get_editor_property("anim"))

    say("%-26s %s" % (da.get_name(), da.get_editor_property("display_name")))
    say("   element=%-6s combo=%d  p1=%-18s p2=%-18s charge=%s"
        % (str(fx.get_editor_property("element")).split(".")[-1],
           len(chain),
           p1.get_editor_property("name"),
           p2.get_editor_property("name"),
           p2.get_editor_property("launches_apparition")))
    say("   apparition=%s" % (fx.get_editor_property("apparition_mesh").get_name()
                              if fx.get_editor_property("apparition_mesh") else "-"))
    say("   %s" % ("ALL CLIPS OK" if not bad else "PROBLEMS: " + ", ".join(bad)))

say("PANTHER MODES DONE")
