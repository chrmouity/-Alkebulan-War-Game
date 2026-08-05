# -*- coding: utf-8 -*-
"""Fill the universal action slots for every fighter on the roster.

Same grammar for all of them — G physical combo, L chakra combo, Y fatal
physical finisher, Ctrl counter, Z healing aura — but each one is built from
that fighter's OWN clips, so the moves stay respective to the character.

Written generically: any fighter added later gets slotted the same way, as long
as their clips live on their mesh's skeleton.
"""
import unreal

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def say(m):
    unreal.log_warning("[AWG-SLOTS] " + m)


def clips_for(da):
    """Every AnimSequence that can actually play on this fighter's mesh."""
    mesh = da.get_editor_property("mesh")
    if not mesh or not mesh.skeleton:
        return {}, None
    skel_name = mesh.skeleton.get_name()
    found = {}
    for ad in reg.get_assets_by_path("/Game/Fighters", recursive=True):
        a = ad.get_asset()
        if not isinstance(a, unreal.AnimSequence):
            continue
        s = a.get_editor_property("skeleton")
        if s and s.get_name() == skel_name:
            found[a.get_name()] = a
    return found, skel_name


def pick(clips, *needles):
    for n in needles:
        for nm, a in clips.items():
            if n.lower() in nm.lower():
                return a
    return None


def mk(name, anim, dmg, chakra=0.0, hit=(0.22, 0.50), rng=250.0, knock=(200.0, 50.0),
       stun=0.35, rate=1.5, cancel=0.42, proj=-1.0, shake=1.0, launch=False):
    atk = unreal.AWGAttack()
    atk.set_editor_property("name", name)
    if anim:
        atk.set_editor_property("anim", anim)
    atk.set_editor_property("damage", dmg)
    atk.set_editor_property("chakra_cost", chakra)
    atk.set_editor_property("hit_window_start", hit[0])
    atk.set_editor_property("hit_window_end", hit[1])
    atk.set_editor_property("range", rng)
    atk.set_editor_property("knockback", unreal.Vector2D(knock[0], knock[1]))
    atk.set_editor_property("hit_stun", stun)
    atk.set_editor_property("play_rate", rate)
    atk.set_editor_property("combo_cancel_time", cancel)
    atk.set_editor_property("projectile_spawn_time", proj)
    if proj >= 0:
        atk.set_editor_property("projectile_class", unreal.AWGProjectile)
    atk.set_editor_property("hit_shake", shake)
    atk.set_editor_property("launches_apparition", launch)
    return atk


# Per-fighter recipe: which of their clips fills which slot.
RECIPES = {
    "DA_Fighter_Meyo": {
        # [L] her REAL martial moves, water-laced: each strike is one of Meyo's
        # authored combat animations, the element rides on top of the blow.
        "power": [
            ("FrappeVague", ("DoubleFrappe", "Combo"), 12.0, dict(proj=0.30, hit=(0.16, 0.40),
                                                                  knock=(300.0, 90.0), shake=1.2)),
            ("PaumeTorrent", ("PaumeDouce", "Combo"), 14.0, dict(proj=0.42, hit=(0.30, 0.52),
                                                                 knock=(420.0, 160.0))),
            ("PiedDuCourant", ("CoupPiedTournant", "Combo"), 16.0, dict(hit=(0.30, 0.55),
                                                                        knock=(520.0, 220.0),
                                                                        shake=1.6)),
            ("DragonMontant", ("SpinJump", "WaterDash"), 24.0, dict(proj=0.32, hit=(0.28, 0.62),
                                                                    rng=310.0,
                                                                    knock=(1000.0, 500.0),
                                                                    stun=0.9, shake=2.0,
                                                                    launch=True)),
        ],
        # [Y] pure physical finisher, no chakra at all
        "fatal": [
            ("Enchainement1", ("Combo",), 9.0, dict(hit=(0.08, 0.20), rate=2.0, cancel=0.22)),
            ("Enchainement2", ("Combo",), 10.0, dict(hit=(0.32, 0.44), rate=2.0, cancel=0.48)),
            ("Enchainement3", ("Combo",), 12.0, dict(hit=(0.58, 0.72), rate=1.9, cancel=0.76)),
            ("CoupFatal", ("SpinJump",), 26.0, dict(hit=(0.30, 0.66), rng=320.0,
                                                    knock=(1200.0, 560.0), stun=1.1, shake=2.4)),
        ],
        "counter": ("RiposteDeau", ("WaterSurge", "Combo"), 14.0,
                    dict(proj=0.22, rate=1.8, hit=(0.15, 0.40), knock=(650.0, 260.0), shake=1.5)),
        "aura": ("WaterDash", "Slide"),  # PLUS de repli fusil: si aucune anim
        # adaptee n'existe, le slot reste vide et une erreur explicite est logee
        # (decision Chris: jamais d'animation sans rapport en silence).
    },
    "DA_Fighter_Panthere": {
        "power": [
            ("LameDeVent", ("Attack_01",), 12.0, dict(proj=0.28, hit=(0.20, 0.45),
                                                      knock=(300.0, 90.0), shake=1.2)),
            ("BourrasqueGriffue", ("Attack_02",), 14.0, dict(hit=(0.30, 0.50),
                                                             knock=(420.0, 160.0))),
            ("PantherOfTheStorm", ("ChargedAttack", "Attack_03"), 30.0,
             dict(proj=0.35, hit=(0.30, 0.70), rng=320.0, knock=(1100.0, 520.0),
                  stun=1.0, shake=2.4, launch=True)),
        ],
        "fatal": [
            ("Griffe1", ("Attack_01",), 9.0, dict(hit=(0.16, 0.34), rate=2.1, cancel=0.40)),
            ("Griffe2", ("Attack_02",), 10.0, dict(hit=(0.16, 0.34), rate=2.1, cancel=0.40)),
            ("Griffe3", ("Attack_03",), 12.0, dict(hit=(0.20, 0.44), rate=2.0, cancel=0.55)),
            ("CoupFatal", ("ChargedAttack", "Attack_03"), 26.0,
             dict(hit=(0.28, 0.64), rng=320.0, knock=(1200.0, 560.0), stun=1.1, shake=2.4)),
        ],
        "counter": ("RiposteDeVent", ("Attack_01",), 14.0,
                    dict(rate=2.0, hit=(0.12, 0.34), knock=(650.0, 260.0), shake=1.5)),
        "aura": ("Idle_ADS", "MM_Idle"),
    },
}

for def_name, recipe in RECIPES.items():
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    if not da:
        say("%s missing, skipping" % def_name)
        continue
    clips, skel = clips_for(da)
    say("=== %s : %d clips on %s" % (def_name, len(clips), skel))

    # [L] power combo
    power = []
    for nm, needles, dmg, kw in recipe["power"]:
        a = pick(clips, *needles)
        if a:
            power.append(mk(nm, a, dmg, **kw))
        else:
            say("   power '%s': no clip for %s" % (nm, needles))
    if power:
        da.set_editor_property("power_combo", power)
        da.set_editor_property("power_combo_chakra_cost", 40.0)
        say("   [L] power combo: %d hits" % len(power))

    # [Y] fatal combo — pure physical, costs nothing
    fatal = []
    for nm, needles, dmg, kw in recipe["fatal"]:
        a = pick(clips, *needles)
        if a:
            fatal.append(mk(nm, a, dmg, **kw))
        else:
            say("   fatal '%s': no clip for %s" % (nm, needles))
    if fatal:
        da.set_editor_property("fatal_combo", fatal)
        say("   [Y] fatal combo: %d hits" % len(fatal))

    # [Ctrl] counter
    nm, needles, dmg, kw = recipe["counter"]
    a = pick(clips, *needles)
    if a:
        da.set_editor_property("counter_attack", mk(nm, a, dmg, **kw))
        da.set_editor_property("counter_chakra_cost", 20.0)
        say("   [Ctrl] counter: %s (%s)" % (nm, a.get_name()[:34]))

    # [Z] healing aura
    a = pick(clips, *recipe["aura"])
    if a:
        da.set_editor_property("aura_anim", a)
        da.set_editor_property("aura_heal_rate", 4.5)
        da.set_editor_property("aura_chakra_cost", 12.0)
        say("   [Z] aura: %s" % a.get_name()[:40])

    EAL.save_loaded_asset(da)

# ---- final audit: every slot filled, every clip on the right skeleton ----
say("================ AUDIT ================")
for def_name in RECIPES:
    da = EAL.load_asset("/Game/Fighters/Defs/" + def_name)
    if not da:
        continue
    mesh = da.get_editor_property("mesh")
    skel = mesh.skeleton.get_name() if mesh and mesh.skeleton else "NONE"
    bad = []

    def chk(label, a):
        if not a:
            bad.append(label)
            return
        s = a.get_editor_property("skeleton")
        if not s or s.get_name() != skel:
            bad.append(label + "(skel)")

    for p in ("idle_anim", "run_anim", "jump_anim", "hit_react_anim", "death_anim", "aura_anim"):
        chk(p, da.get_editor_property(p))
    for label, arr in (("G", da.get_editor_property("combo_chain")),
                       ("L", da.get_editor_property("power_combo")),
                       ("Y", da.get_editor_property("fatal_combo"))):
        for i, atk in enumerate(arr):
            chk("%s%d" % (label, i + 1), atk.get_editor_property("anim"))
    chk("Ctrl", da.get_editor_property("counter_attack").get_editor_property("anim"))

    say("%-22s G=%d L=%d Y=%d  %s"
        % (def_name,
           len(da.get_editor_property("combo_chain")),
           len(da.get_editor_property("power_combo")),
           len(da.get_editor_property("fatal_combo")),
           "ALL SLOTS OK" if not bad else "MISSING/BAD: " + ", ".join(bad)))

say("SLOTS DONE")
