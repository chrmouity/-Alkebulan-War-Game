# -*- coding: utf-8 -*-
import unreal
EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/Maps/Arena_Slice")
grey = EAL.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Slice_Sol" and grey:
        a.static_mesh_component.set_material(0, grey)
        unreal.log_warning("[AWG-PREF] sol gris clair restaure (etat prefere)")
les.save_current_level()
unreal.log_warning("[AWG-PREF] DONE")
