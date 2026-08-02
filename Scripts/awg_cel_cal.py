# -*- coding: utf-8 -*-
import unreal
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
m = EAL.load_asset("/Game/FX/Materials/M_AWG_CelPerso")
# default param update: white-paper calibration for EV 15.8 (mid ~12300 nits)
for exp in m.get_editor_property("expressions") if hasattr(m, "get_editor_property") else []:
    pass
# simplest reliable: bump via the scalar default using MEL default setter
ok = False
try:
    unreal.MaterialEditingLibrary.set_material_default_scalar_parameter_value(m, "Nits", 30000.0)
    ok = True
except Exception as e:
    unreal.log_warning("[AWG-CAL] setter: %r" % e)
unreal.MaterialEditingLibrary.recompile_material(m)
EAL.save_loaded_asset(m)
unreal.log_warning("[AWG-CAL] CelPerso Nits -> 30000 (ok=%s)" % ok)
