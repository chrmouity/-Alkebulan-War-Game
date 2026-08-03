# -*- coding: utf-8 -*-
"""Etapes 2-4 du pipeline, executees par Blender headless.

    blender --background --python blender_corriger.py -- --entree x.glb --sortie d --nom N

Corrige geometrie, UV, materiaux, rig et animations, puis exporte FBX + GLB.
Chaque correction annonce son resultat sur une ligne AWG_BL pour que
l'orchestrateur puisse le journaliser sans relire le fichier .blend.
"""
import argparse
import math
import os
import sys

import bpy

BUDGET_TRIANGLES = 60000
# Convention de squelette UE5 : ce que le pipeline vise pour que le retarget
# Unreal fonctionne sans intervention.
OS_UE5 = {
    "hips": "pelvis", "spine": "spine_01", "chest": "spine_02",
    "upperchest": "spine_03", "neck": "neck_01", "head": "head",
    "leftshoulder": "clavicle_l", "leftarm": "upperarm_l",
    "leftforearm": "lowerarm_l", "lefthand": "hand_l",
    "rightshoulder": "clavicle_r", "rightarm": "upperarm_r",
    "rightforearm": "lowerarm_r", "righthand": "hand_r",
    "leftupleg": "thigh_l", "leftleg": "calf_l", "leftfoot": "foot_l",
    "rightupleg": "thigh_r", "rightleg": "calf_r", "rightfoot": "foot_r",
}


def dire(msg):
    print("AWG_BL %s" % msg)
    sys.stdout.flush()


def args_apres_double_tiret():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--entree", required=True)
    ap.add_argument("--sortie", required=True)
    ap.add_argument("--nom", required=True)
    return ap.parse_args(argv)


def scene_vide():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01  # 1 unite Blender = 1 cm UE


def importer(chemin):
    ext = os.path.splitext(chemin)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=chemin)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=chemin)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=chemin)
    else:
        raise ValueError("format non gere: %s" % ext)
    maillages = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    dire("import: %d maillages, %d objets" % (len(maillages), len(bpy.context.scene.objects)))
    return maillages


def corriger_geometrie(maillages):
    for o in maillages:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0001)
        bpy.ops.mesh.delete_loose()
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if tris > BUDGET_TRIANGLES:
            m = o.modifiers.new("AWG_Decimate", "DECIMATE")
            m.ratio = BUDGET_TRIANGLES / float(tris)
            bpy.ops.object.modifier_apply(modifier=m.name)
            dire("geometrie %s: %d -> ~%d triangles" % (o.name, tris, BUDGET_TRIANGLES))
        else:
            dire("geometrie %s: %d triangles (sous budget)" % (o.name, tris))
        o.select_set(False)


def corriger_uv(maillages):
    for o in maillages:
        if o.data.uv_layers:
            dire("UV %s: deja presentes (%d couches)" % (o.name, len(o.data.uv_layers)))
            continue
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
        o.select_set(False)
        dire("UV %s: depliage automatique applique" % o.name)


def corriger_materiaux(maillages):
    """Un materiau sans base color exploitable donne un asset noir dans Unreal.
    On garantit ici une base claire et un nommage lisible."""
    for o in maillages:
        if not o.data.materials:
            m = bpy.data.materials.new("M_%s" % o.name)
            m.use_nodes = True
            o.data.materials.append(m)
            dire("materiau %s: cree (aucun materiau importe)" % o.name)
        for m in o.data.materials:
            if not m or not m.use_nodes:
                continue
            principled = next((n for n in m.node_tree.nodes
                               if n.type == "BSDF_PRINCIPLED"), None)
            if principled is None:
                continue
            base = principled.inputs["Base Color"]
            if not base.is_linked:
                c = base.default_value
                if max(c[0], c[1], c[2]) < 0.15:
                    base.default_value = (0.55, 0.55, 0.58, 1.0)
                    dire("materiau %s: base color trop sombre -> eclaircie" % m.name)
            principled.inputs["Metallic"].default_value = 0.0
            if "Specular IOR Level" in principled.inputs:
                principled.inputs["Specular IOR Level"].default_value = 0.2


def corriger_rig():
    armatures = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if not armatures:
        dire("rig: aucun squelette (asset statique)")
        return None
    arm = armatures[0]
    renommes = 0
    for os_ in arm.data.bones:
        cible = OS_UE5.get(os_.name.lower().replace(" ", "").replace("_", ""))
        if cible and os_.name != cible:
            os_.name = cible
            renommes += 1
    dire("rig %s: %d os, %d renommes en convention UE5"
         % (arm.name, len(arm.data.bones), renommes))
    return arm


def corriger_animations():
    actions = list(bpy.data.actions)
    for a in actions:
        a.use_fake_user = True
        for fc in a.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
    dire("animations: %d actions conservees" % len(actions))
    return actions


def exporter(sortie, nom, a_squelette):
    fbx = os.path.join(sortie, "%s.fbx" % nom)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.fbx(
        filepath=fbx, use_selection=True, apply_scale_options="FBX_SCALE_ALL",
        object_types={"ARMATURE", "MESH"} if a_squelette else {"MESH"},
        add_leaf_bones=False, bake_anim=a_squelette,
        bake_anim_use_all_actions=a_squelette, mesh_smooth_type="FACE",
        axis_forward="-Z", axis_up="Y")
    glb = os.path.join(sortie, "%s.glb" % nom)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB")
    dire("export: %s (%d o) + %s" % (os.path.basename(fbx), os.path.getsize(fbx),
                                     os.path.basename(glb)))
    return fbx


def main():
    a = args_apres_double_tiret()
    scene_vide()
    maillages = importer(a.entree)
    if not maillages:
        raise RuntimeError("aucun maillage importe")
    corriger_geometrie(maillages)
    corriger_uv(maillages)
    corriger_materiaux(maillages)
    arm = corriger_rig()
    corriger_animations()
    os.makedirs(a.sortie, exist_ok=True)
    exporter(a.sortie, a.nom, arm is not None)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.sortie, "%s.blend" % a.nom))
    dire("TERMINE")


if __name__ == "__main__":
    main()
