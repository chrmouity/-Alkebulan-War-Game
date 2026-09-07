# -*- coding: utf-8 -*-
"""Integration de BurnPanthera par la METHODE VALIDEE DE MEYO :
import GLB Meshy rigge -> nettoyage -> decimation -> CONTROLES NUMERIQUES
(echelles, longueurs d'os, distances au root, hauteur) -> TESTS DE POSE
(etendue du mesh deforme) -> export FBX aux reglages eprouves de Meyo
(FBX_SCALE_NONE + apply_unit_scale, axes -Z/Y). Export UNIQUEMENT si tous
les controles passent — exactement comme corriger_echelle.py.
Puis: recuperation des actions du GLB d'animations et export d'un FBX
d'animation par clip sur la MEME armature."""
import sys, os, math, bpy
from mathutils import Euler

def dire(m):
    print("AWG_INT " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
GLB_PERSO, GLB_ANIMS, OUT = a[0], a[1], a[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB_PERSO)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
# char1 = le personnage ; l'Icosphere parasite est supprimee
mesh = max(meshes, key=lambda m: len(m.data.vertices))
for m in meshes:
    if m is not mesh:
        dire("supprime mesh parasite : %s" % m.name)
        bpy.data.objects.remove(m, do_unlink=True)
mesh.name = "BurnPanthera"
arm.name = "SK_BurnPantheraV2"
if arm.animation_data:
    arm.animation_data_clear()

# --- decimation (1M -> 150k, comme l'auto-rig valide en taille) -------------
bpy.context.view_layer.objects.active = mesh
tris0 = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
# REMESH DOUX (autorise par Chris) : 1M de triangles = crash GPU D3D11 mesure
# sur l'Iris Xe le 13/08. Ratio 0.35 (~350k) : silhouette, pieds et UVs
# preserves — l'echec precedent venait d'un ratio 0.13 bien trop brutal.
if tris0 > 400000:
    mod = mesh.modifiers.new("dec", "DECIMATE")
    mod.ratio = 350000.0 / tris0
    bpy.ops.object.modifier_apply(modifier=mod.name)
tris1 = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
dire("remesh doux : %d -> %d tris" % (tris0, tris1))
# normales coherentes apres remesh (les incoherences rendaient des zones
# noires/translucides)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()
dire("normales recalculees coherentes")

# --- appliquer les echelles (la recette Meyo) -------------------------------
def hauteur():
    return max((mesh.matrix_world @ v.co).z for v in mesh.data.vertices) - \
           min((mesh.matrix_world @ v.co).z for v in mesh.data.vertices)

h_avant = hauteur()
poids_avant = sum(len(v.groups) for v in mesh.data.vertices)
dire("AVANT | armature echelle=(%.4f,%.4f,%.4f) mesh echelle=(%.4f,%.4f,%.4f)"
     % (arm.scale.x, arm.scale.y, arm.scale.z, mesh.scale.x, mesh.scale.y, mesh.scale.z))
dire("AVANT | hauteur perso=%.4f m | influences=%d" % (h_avant, poids_avant))
# RECETTE MEYO STRICTE : on applique UNIQUEMENT l'echelle (rotation=False).
# Appliquer la rotation -90 du glTF desynchronisait les matrices de bind
# entre mesh et armature -> mesh EXPLOSE des la pose de reference (mesure
# le 16/08, ecran rempli de polygones). L'exporteur FBX gere l'axe seul.
for o in (arm, mesh):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
dire("echelles SEULES appliquees (recette Meyo stricte)")

# --- queues d'os saines -----------------------------------------------------
# Heritage glTF : les queues sont demesurees (jusqu'a 39 m). On les raccourcit
# SANS changer leur direction : l'orientation et la matrice de repos de l'os
# restent identiques, donc le skinning n'est pas modifie. Seuls les bounds
# (la cause de l'explosion a l'ecran) redeviennent sains.
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
# D'ABORD deconnecter tous les os : sur un os CONNECTE, la tete de l'enfant
# suit la queue du parent — raccourcir les queues telescopait le squelette
# entier en un point de ~5 uu (mesure le 16/08 : tete a 1.2 uu du bassin).
for b in arm.data.edit_bones:
    b.use_connect = False
racc = 0
for b in arm.data.edit_bones:
    L = (b.tail - b.head).length
    if L > 0.40:
        d = (b.tail - b.head).normalized()
        b.tail = b.head + d * 0.22
        racc += 1
bpy.ops.object.mode_set(mode="OBJECT")
dire("os deconnectes puis queues raccourcies : %d os (tetes INTACTES)" % racc)

h_apres = hauteur()
poids_apres = sum(len(v.groups) for v in mesh.data.vertices)

# --- controles numeriques (identiques a Meyo) -------------------------------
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
controle("hauteur dans 1.50-2.00 m", 1.50 <= h_apres <= 2.00, "%.4f m" % h_apres)
controle("poids de skinning conserves", poids_avant == poids_apres,
         "%d -> %d influences" % (poids_avant, poids_apres))
long_max = max(b.length for b in arm.data.bones)
dist_max = max(b.head_local.length for b in arm.data.bones)
controle("aucun os plus long que 1 m", long_max < 1.0, "max=%.4f m" % long_max)
controle("aucun os a plus de 3 m du root", dist_max < 3.0, "max=%.4f m" % dist_max)
for n in ("Hips", "LeftUpLeg", "LeftLeg", "LeftFoot", "RightUpLeg",
          "RightLeg", "LeftArm", "Head"):
    if n in arm.data.bones:
        dire("     %-13s longueur=%.4f m  dist_root=%.4f m"
             % (n, arm.data.bones[n].length, arm.data.bones[n].head_local.length))
    else:
        dire("     %-13s ABSENT" % n)

# --- tests de pose (identiques a Meyo) --------------------------------------
dire("--- tests de pose ---")
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
tests = [("genou gauche", "LeftLeg", (math.radians(-60), 0, 0)),
         ("genou droit", "RightLeg", (math.radians(-60), 0, 0)),
         ("coude gauche", "LeftForeArm", (0, 0, math.radians(60))),
         ("coude droit", "RightForeArm", (0, 0, math.radians(60))),
         ("bassin", "Hips", (0, 0, math.radians(35))),
         ("epaule gauche", "LeftArm", (math.radians(45), 0, 0))]
for nom, os_, rot in tests:
    pb = arm.pose.bones.get(os_)
    if pb is None:
        dire("  [ECHEC] %-14s os absent" % nom); ok = False; continue
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler(rot, "XYZ")
    bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dep)
    md = ev.to_mesh()
    etendue = max((ev.matrix_world @ v.co).length for v in md.vertices)
    ev.to_mesh_clear()
    bon = etendue < 5.0
    dire("  [%s] %-14s etendue max du mesh deforme = %.3f m"
         % ("OK " if bon else "ECHEC", nom, etendue))
    if not bon: ok = False
    pb.rotation_euler = Euler((0, 0, 0), "XYZ")
    bpy.context.view_layer.update()
bpy.ops.object.mode_set(mode="OBJECT")

if not ok:
    dire("STOP: au moins un controle a echoue, AUCUN export")
    sys.exit(0)

# --- export du personnage (reglages EXACTS de Meyo) -------------------------
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
FBX = "%s/SK_BurnPantheraV2.fbx" % OUT
bpy.ops.export_scene.fbx(filepath=FBX, use_selection=True,
    object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
    axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE")
dire("EXPORT PERSO OK: %s (%d octets)" % (FBX, os.path.getsize(FBX)))

# --- animations : actions des GLB d'anims re-jouees sur NOTRE armature ------
# GLB_ANIMS peut etre un fichier unique ou un DOSSIER de clips "withSkin".
avant = set(bpy.data.actions)
avant_obj = set(bpy.context.scene.objects)
fichiers_anims = []
if os.path.isdir(GLB_ANIMS):
    for f in sorted(os.listdir(GLB_ANIMS)):
        if f.lower().endswith(".glb") and "Character_output" not in f:
            fichiers_anims.append(os.path.join(GLB_ANIMS, f))
else:
    fichiers_anims.append(GLB_ANIMS)
for fa in fichiers_anims:
    dire("import anims : %s" % os.path.basename(fa))
    bpy.ops.import_scene.gltf(filepath=fa)
for o in [x for x in bpy.context.scene.objects if x not in avant_obj]:
    bpy.data.objects.remove(o, do_unlink=True)
nouvelles = [ac for ac in bpy.data.actions if ac not in avant]
dire("actions importees : %s" % ", ".join(ac.name for ac in nouvelles))
if not arm.animation_data:
    arm.animation_data_create()
for ac in nouvelles:
    nom_court = ac.name.split("Animations")[-1].split("|")[-1] or ac.name
    nom_court = "".join(c for c in nom_court if c.isalnum() or c == "_") or "Clip"
    arm.animation_data.action = ac
    d, f = int(ac.frame_range[0]), int(max(ac.frame_range[1], ac.frame_range[0] + 1))
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = d, f
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    chemin = "%s/ANIM_BP_%s.fbx" % (OUT, nom_court)
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
        object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
        bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z", axis_up="Y")
    dire("EXPORT ANIM %s (%d octets)" % (nom_court, os.path.getsize(chemin)))
dire("FIN")
