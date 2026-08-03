# Phase 0 - Modif 2 : le dome de ciel ne doit JAMAIS avoir de collision.
# Diagnostic Remote Control 2026-08-03 : les combattants marchaient sur la
# coquille interieure de la sphere (positions mesurees a r ~= 45000 = rayon du dome),
# d'ou la camera dans le ciel et le "monde vide".
import unreal

unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/Arena_Slice")

def dome_actors():
    return [a for a in unreal.EditorLevelLibrary.get_all_level_actors()
            if "dome" in a.get_actor_label().lower()]

fixed = []
for a in dome_actors():
    a.modify()
    a.set_actor_enable_collision(False)
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        c.modify()
        c.set_collision_profile_name("NoCollision")
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        c.set_editor_property("generate_overlap_events", False)
    fixed.append(a.get_actor_label())

print("AWG_P0M2 domes traites: %s" % fixed)
if not fixed:
    raise RuntimeError("AWG_P0M2 ECHEC: aucun acteur dome trouve")

unreal.EditorLevelLibrary.save_current_level()
print("AWG_P0M2 niveau sauvegarde")

# Verification par rechargement propre du niveau
unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/Arena_Slice")
for a in dome_actors():
    comps = a.get_components_by_class(unreal.StaticMeshComponent)
    etats = [str(c.get_collision_enabled()) for c in comps]
    print("AWG_P0M2 VERIF %s: acteur_collision=%s composants=%s"
          % (a.get_actor_label(), a.get_actor_enable_collision(), etats))
