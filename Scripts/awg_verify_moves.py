# -*- coding: utf-8 -*-
"""Re-probe the two suspect clips across several bones (a kick moves legs, not
forearms). Any clip that is static on every bone gets replaced by a working one
so no move in Meyo's list is a frozen pose."""
import unreal

EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
FOLDER = "/Game/Fighters/MeyoV2/Retarget"
# A healthy retargeted clip moves ~6 of the 12 sampled bones. One or two moving
# bones means the motion never transferred (root slide only) — treat as frozen.
MIN_MOVING_BONES = 3


def say(m):
    unreal.log_warning("[AWG-VERIFY] " + m)


def probe(anim):
    """Return (moving_bone_count, tested, list_of_moving_bones)."""
    tracks = [str(t) for t in AL.get_animation_track_names(anim)]
    picks = [t for t in tracks if any(k in t.lower() for k in
             ("thigh", "calf", "foot", "hand", "forearm", "upperarm",
              "spine", "hip", "head"))]
    picks = picks[:12] or tracks[:12]
    d = anim.get_play_length()
    moving = []
    for b in picks:
        sigs = set()
        for f in (0.0, 0.2, 0.4, 0.6, 0.8):
            try:
                tr = AL.get_bone_pose_for_time(anim, b, d * f, False)
                r = tr.rotation.rotator()
                sigs.add("%.1f/%.1f/%.1f" % (r.pitch, r.yaw, r.roll))
            except Exception:
                pass
        if len(sigs) > 1:
            moving.append(b)
    return len(moving), len(picks), moving


results = {}
for name in ("MV_Hurricane_Kick",
             "MV_Meyo_attaque_par_moiArmature_Vortex_Eau_BleuAction",
             "MV_Meyo_attaque_par_moiArmature_Vortex_Eau_PressionAction",
             "MV_Leg_Sweep__1_",
             "M2_MM_Attack_01"):
    a = EAL.load_asset(FOLDER + "/" + name)
    if not a:
        say("%s MISSING" % name)
        continue
    n, total, bones = probe(a)
    results[name] = n
    say("%-56s %2d/%-2d bones move  dur=%.2f  %s"
        % (name, n, total, a.get_play_length(), bones[:5]))

# --- repair anything that is frozen on every bone ---
da = EAL.load_asset("/Game/Fighters/Defs/DA_Fighter_Meyo")
if da:
    changed = False

    def working(*names):
        for nm in names:
            a = EAL.load_asset(FOLDER + "/" + nm)
            if a and results.get(nm, 99) >= MIN_MOVING_BONES:
                return a
        return EAL.load_asset(FOLDER + "/M2_MM_ChargedAttack")

    # power2 (Hurricane Kick)
    p2 = da.get_editor_property("power2")
    cur = p2.get_editor_property("anim")
    if cur and results.get(cur.get_name(), 99) < MIN_MOVING_BONES:
        rep = working("M2_MM_ChargedAttack")
        p2.set_editor_property("anim", rep)
        da.set_editor_property("power2", p2)
        say("power2 was frozen -> %s" % rep.get_name())
        changed = True

    chain = list(da.get_editor_property("combo_chain"))
    for i, atk in enumerate(chain):
        a = atk.get_editor_property("anim")
        if a and results.get(a.get_name(), 99) < MIN_MOVING_BONES:
            rep = working("M2_MM_Attack_03")
            atk.set_editor_property("anim", rep)
            say("combo%d was frozen -> %s" % (i + 1, rep.get_name()))
            changed = True
    if changed:
        da.set_editor_property("combo_chain", chain)
        EAL.save_loaded_asset(da)
        say("DA_Fighter_Meyo repaired")
    else:
        say("no frozen clip assigned - nothing to repair")

    say("=== final Meyo move list ===")
    for prop in ("idle_anim", "run_anim", "jump_anim", "hit_react_anim", "death_anim"):
        a = da.get_editor_property(prop)
        say("   %-15s %s" % (prop, a.get_name() if a else "NONE"))
    for i, atk in enumerate(da.get_editor_property("combo_chain")):
        a = atk.get_editor_property("anim")
        say("   combo%-10d %s" % (i + 1, a.get_name() if a else "NONE"))
    for prop in ("power1", "power2"):
        a = da.get_editor_property(prop).get_editor_property("anim")
        say("   %-15s %s" % (prop, a.get_name() if a else "NONE"))

say("VERIFY DONE")
