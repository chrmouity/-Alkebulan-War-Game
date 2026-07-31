# -*- coding: utf-8 -*-
"""Additive animations cannot be played on an AnimSingleNodeInstance - they
render as a broken/T pose. Report which project anims are additive and repoint
every fighter's hit-react to a non-additive clip."""
import unreal

EAL = unreal.EditorAssetLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def say(m):
    unreal.log_warning("[AWG-ADD] " + m)


def is_additive(anim):
    try:
        t = anim.get_editor_property("additive_anim_type")
        return t != unreal.AdditiveAnimationType.AAT_NONE
    except Exception as e:
        return "ERR %r" % e


# ---------- 1. Survey candidate source anims ----------
say("=== source mannequin anims ===")
CANDIDATES = [
    "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Fall_Loop",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Jump",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Land",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Dash",
    "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01",
    "/Game/Characters/Mannequins/Anims/Death/MM_Death_Back_01",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_02",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_03",
    "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_ChargedAttack",
]
for p in CANDIDATES:
    a = EAL.load_asset(p)
    if a:
        say("%-6s %s" % ("ADD!" if is_additive(a) is True else "ok", a.get_name()))

say("=== all HitReact clips ===")
for ad in reg.get_assets_by_path("/Game/Characters/Mannequins/Anims/Rifle/HitReact", recursive=True):
    a = ad.get_asset()
    if isinstance(a, unreal.AnimSequence):
        say("%-6s %s" % ("ADD!" if is_additive(a) is True else "ok", a.get_name()))

# ---------- 2. Audit + repair every fighter's assigned anims ----------
say("=== fighter defs ===")
for ad in reg.get_assets_by_path("/Game/Fighters/Defs", recursive=True):
    da = ad.get_asset()
    if not isinstance(da, unreal.AWGFighterDef):
        continue
    name = da.get_name()
    changed = False

    def bad(prop):
        a = da.get_editor_property(prop)
        return a is not None and is_additive(a) is True

    for prop in ("idle_anim", "run_anim", "jump_anim", "hit_react_anim",
                 "block_anim", "death_anim"):
        a = da.get_editor_property(prop)
        if a is None:
            continue
        if is_additive(a) is True:
            say("%s.%s is ADDITIVE (%s)" % (name, prop, a.get_name()))
            if prop == "hit_react_anim":
                # Prefer a non-additive full-body reaction from the same retarget set.
                folder = a.get_path_name().rsplit("/", 1)[0]
                repl = None
                for cand in reg.get_assets_by_path(folder, recursive=True):
                    c = cand.get_asset()
                    if not isinstance(c, unreal.AnimSequence) or is_additive(c) is True:
                        continue
                    n = c.get_name().lower()
                    if "death" in n or "land" in n or "attack_01" in n:
                        repl = c
                        if "land" in n:
                            break
                if repl:
                    da.set_editor_property("hit_react_anim", repl)
                    say("   -> hit_react repointed to %s" % repl.get_name())
                else:
                    da.set_editor_property("hit_react_anim", da.get_editor_property("idle_anim"))
                    say("   -> hit_react fell back to idle (no non-additive clip found)")
                changed = True
            else:
                da.set_editor_property(prop, None)
                say("   -> %s cleared" % prop)
                changed = True

    # combo / power anims
    chain = list(da.get_editor_property("combo_chain"))
    for i, atk in enumerate(chain):
        a = atk.get_editor_property("anim")
        if a and is_additive(a) is True:
            say("%s.combo%d ADDITIVE (%s) -> cleared" % (name, i + 1, a.get_name()))
            atk.set_editor_property("anim", None)
            changed = True
    if changed:
        da.set_editor_property("combo_chain", chain)
        EAL.save_loaded_asset(da)
        say("%s SAVED" % name)
    else:
        say("%s: no additive anims" % name)

say("ADDITIVE FIX DONE")
