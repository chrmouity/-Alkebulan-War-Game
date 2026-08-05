# -*- coding: utf-8 -*-
"""Remplace le sol gris de Arena_Slice par l'arene Tripo, sans rien casser."""
import unreal
EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def dire(m): unreal.log_warning("[AR2] " + m)

les.load_level("/Game/Maps/Arena_Slice")
sol = EAL.load_asset("/Game/AWG/Arene/SM_AR_SolCombat")
dec = EAL.load_asset("/Game/AWG/Arene/SM_AR_Decor")

for a in list(eas.get_all_level_actors()):
    lbl = a.get_actor_label()
    if lbl in ("AR_Sol", "AR_Decor"):
        eas.destroy_actor(a)

# le sol Tripo se pose PAR-DESSUS le sol gris existant, legerement au-dessus
if sol:
    s = eas.spawn_actor_from_object(sol, unreal.Vector(0, 0, 2))
    s.set_actor_label("AR_Sol")
    b = sol.get_bounds()
    # etaler le disque jouable a ~30 m de rayon
    k = 3000.0 / max(b.box_extent.x, b.box_extent.y)
    s.set_actor_scale3d(unreal.Vector(k, k, 1.0))
    s.static_mesh_component.set_collision_profile_name("BlockAll")
    dire("AR_Sol pose, echelle %.2f -> disque de ~30 m" % k)

if dec:
    d = eas.spawn_actor_from_object(dec, unreal.Vector(0, 0, 0))
    d.set_actor_label("AR_Decor")
    b = dec.get_bounds()
    k = 3400.0 / max(b.box_extent.x, b.box_extent.y)
    d.set_actor_scale3d(unreal.Vector(k, k, k))
    d.static_mesh_component.set_collision_profile_name("BlockAll")
    d.static_mesh_component.set_cast_shadow(False)
    dire("AR_Decor pose, echelle %.2f (ombre coupee, lecon de la phase 0)" % k)

les.save_current_level()
dire("carte sauvegardee")
dire("AR2 FIN")
