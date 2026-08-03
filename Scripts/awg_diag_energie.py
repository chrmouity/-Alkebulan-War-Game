# Diagnostic factuel du materiau d'energie utilise par les cartes VFX.
import unreal
EAL = unreal.EditorAssetLibrary
for p in ["/Game/FX/Materials/M_AWG_EnergyLitV2",
          "/Game/FX/Materials/M_AWG_EnergyLit",
          "/Game/FX/Materials/M_AWG_EnergyV3",
          "/Game/FX/Materials/M_AWG_EnergyV2",
          "/Game/FX/Materials/M_AWG_Energy"]:
    if not EAL.does_asset_exist(p):
        continue
    m = EAL.load_asset(p)
    print("AWG_DIAG %s | blend=%s | shading=%s | twosided=%s"
          % (p.split("/")[-1],
             m.get_editor_property("blend_mode"),
             m.get_editor_property("shading_model"),
             m.get_editor_property("two_sided")))
    ok_op = unreal.MaterialEditingLibrary.get_material_property_input_node(
        m, unreal.MaterialProperty.MP_OPACITY)
    ok_mask = unreal.MaterialEditingLibrary.get_material_property_input_node(
        m, unreal.MaterialProperty.MP_OPACITY_MASK)
    print("AWG_DIAG   opacite_branchee=%s  masque_branche=%s"
          % (ok_op is not None, ok_mask is not None))
    for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(m):
        print("AWG_DIAG   scalaire: %s" % n)
    break
