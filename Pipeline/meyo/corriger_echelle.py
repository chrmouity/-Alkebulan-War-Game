# -*- coding: utf-8 -*-
"""Correction MINIMALE du rig de Meyo : appliquer l'echelle de l'armature.
Le rig n'est PAS reconstruit. Aucun os n'est cree, deplace ou renomme.
Export uniquement si TOUS les controles passent."""
import sys, math, bpy
from mathutils import Euler

def dire(m):
    print("AWG_FIX " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
SRC, BLEND, FBX = a[0], a[1], a[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.context.scene.objects if o.type == "MESH")

def hauteur():
    return max((mesh.matrix_world @ v.co).z for v in mesh.data.vertices) - \
           min((mesh.matrix_world @ v.co).z for v in mesh.data.vertices)

h_avant = hauteur()
poids_avant = sum(len(v.groups) for v in mesh.data.vertices)
dire("AVANT | armature echelle=(%.4f,%.4f,%.4f) | hauteur perso=%.4f m | influences=%d"
     % (arm.scale.x, arm.scale.y, arm.scale.z, h_avant, poids_avant))
dire("AVANT | Hips longueur=%.4f m | LeftLeg longueur=%.4f m"
     % (arm.data.bones["Hips"].length, arm.data.bones["LeftLeg"].length))

# --- 2. appliquer l'echelle de l'armature UNIQUEMENT ------------------------
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
dire("echelle de l'armature appliquee")

h_apres = hauteur()
poids_apres = sum(len(v.groups) for v in mesh.data.vertices)
dire("APRES | armature echelle=(%.4f,%.4f,%.4f) | hauteur perso=%.4f m | influences=%d"
     % (arm.scale.x, arm.scale.y, arm.scale.z, h_apres, poids_apres))

# --- 3. controles ----------------------------------------------------------
ok = True
def controle(nom, cond, detail):
    global ok
    dire("  [%s] %-42s %s" % ("OK " if cond else "ECHEC", nom, detail))
    if not cond: ok = False

controle("echelle armature = (1,1,1)",
         all(abs(s - 1.0) < 1e-4 for s in arm.scale),
         "(%.5f, %.5f, %.5f)" % tuple(arm.scale))
controle("hauteur inchangee", abs(h_apres - h_avant) < 0.01,
         "%.4f -> %.4f m" % (h_avant, h_apres))
controle("hauteur dans 1.60-1.90 m", 1.60 <= h_apres <= 1.90, "%.4f m" % h_apres)
controle("poids de skinning conserves", poids_avant == poids_apres,
         "%d -> %d influences" % (poids_avant, poids_apres))
long_max = max(b.length for b in arm.data.bones)
dist_max = max(b.head_local.length for b in arm.data.bones)
controle("aucun os plus long que 1 m", long_max < 1.0, "max=%.4f m" % long_max)
controle("aucun os a plus de 3 m du root", dist_max < 3.0, "max=%.4f m" % dist_max)
for n in ("Hips","LeftUpLeg","LeftLeg","LeftFoot","RightUpLeg","RightLeg","LeftArm","Head"):
    if n in arm.data.bones:
        dire("     %-13s longueur=%.4f m  dist_root=%.4f m"
             % (n, arm.data.bones[n].length, arm.data.bones[n].head_local.length))

# --- 4. tests de pose ------------------------------------------------------
dire("--- tests de pose ---")
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
tests = [("genou gauche","LeftLeg",(math.radians(-60),0,0)),
         ("genou droit","RightLeg",(math.radians(-60),0,0)),
         ("coude gauche","LeftForeArm",(0,0,math.radians(60))),
         ("coude droit","RightForeArm",(0,0,math.radians(60))),
         ("bassin","Hips",(0,0,math.radians(35))),
         ("epaule gauche","LeftArm",(math.radians(45),0,0))]
for nom, os_, rot in tests:
    pb = arm.pose.bones.get(os_)
    if pb is None:
        dire("  [ECHEC] %-14s os absent" % nom); ok = False; continue
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler(rot, "XYZ")
    bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dep)
    m = ev.to_mesh()
    etendue = max((ev.matrix_world @ v.co).length for v in m.vertices)
    ev.to_mesh_clear()
    bon = etendue < 5.0
    dire("  [%s] %-14s etendue max du mesh deforme = %.3f m" % ("OK " if bon else "ECHEC", nom, etendue))
    if not bon: ok = False
    pb.rotation_euler = Euler((0,0,0), "XYZ")
    bpy.context.view_layer.update()
bpy.ops.object.mode_set(mode="OBJECT")

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
dire("blend sauvegarde: %s" % BLEND)

if not ok:
    dire("STOP: au moins un controle a echoue, AUCUN export")
    sys.exit(0)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=FBX, use_selection=True,
    object_types={"ARMATURE","MESH"}, add_leaf_bones=False, bake_anim=False,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
    axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE")
import os
dire("EXPORT OK: %s (%d octets)" % (FBX, os.path.getsize(FBX)))
dire("FIN")
