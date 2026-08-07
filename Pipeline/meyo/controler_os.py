# -*- coding: utf-8 -*-
"""Controle de securite AVANT import : aucun os ne doit exploser.
Le piege connu de ce projet : des translations d'os a des milliers d'unites."""
import sys, bpy
def dire(m):
    print("AWG_CTL " + m); sys.stdout.flush()
SRC = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
if arm is None:
    dire("ECHEC: pas d'armature"); sys.exit(1)
act = arm.animation_data.action if arm.animation_data else None
dire("action=%s  echelle armature=(%.4f, %.4f, %.4f)"
     % (act.name if act else "-", arm.scale.x, arm.scale.y, arm.scale.z))
d, f = (int(act.frame_range[0]), int(act.frame_range[1])) if act else (1, 1)
pire_t, pire_os, pire_fr = 0.0, "-", 0
nan = []
for fr in range(d, f + 1, max(1, (f - d) // 12)):
    bpy.context.scene.frame_set(fr)
    bpy.context.view_layer.update()
    for pb in arm.pose.bones:
        m = arm.matrix_world @ pb.matrix
        t = m.translation
        if any(x != x for x in (t.x, t.y, t.z)):
            nan.append((pb.name, fr)); continue
        if t.length > pire_t:
            pire_t, pire_os, pire_fr = t.length, pb.name, fr
sc_min, sc_max, sc_os = 1e9, 0.0, "-"
bpy.context.scene.frame_set(d + (f - d) // 2)
bpy.context.view_layer.update()
for pb in arm.pose.bones:
    s = pb.matrix.to_scale()
    mn, mx = min(s), max(s)
    if mn < sc_min: sc_min = mn
    if mx > sc_max: sc_max, sc_os = mx, pb.name
dire("os le plus eloigne : %s a %.3f m (frame %d)" % (pire_os, pire_t, pire_fr))
dire("echelles d'os : min=%.4f  max=%.4f (%s)" % (sc_min, sc_max, sc_os))
dire("valeurs NaN : %d" % len(nan))
ok = (pire_t < 5.0) and (sc_min > 0.01) and (sc_max < 10.0) and not nan
dire("VERDICT: %s" % ("SAIN - import autorise" if ok else "DANGEREUX - import refuse"))
