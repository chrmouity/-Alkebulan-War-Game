"""Neutral default for the existing authoring rig. Does not connect it to gameplay.
Run again to verify persisted defaults. Refuses linked weights or unexpected graphs.
"""
import unreal, json, shutil, traceback
from pathlib import Path
P = Path(unreal.Paths.project_dir()).resolve()
OUT = P/'Saved/AuditRig20260909'; OUT.mkdir(parents=True, exist_ok=True)
ASSET = '/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'
r = {'asset': ASSET, 'ok': False, 'writes': []}
try:
    src = P/'Content/Fighters/BurnPanthera/CR_BurnPantheraV2.uasset'
    backup = OUT/'CR_BurnPantheraV2_before_neutral.uasset'
    if not backup.exists(): shutil.copy2(src, backup)
    bp = unreal.EditorAssetLibrary.load_asset(ASSET)
    assert bp, 'Missing rig'
    models = bp.get_all_models()
    targets = []
    for model in models:
        for node in model.get_nodes():
            name = str(node.get_node_path())
            title = str(node.get_node_title())
            kind = 'IK' if 'TwoBoneIK' in name else 'FK' if title == 'Set Transform' else None
            if not kind: continue
            pin = next((p for p in node.get_pins() if str(p.get_name()) == 'Weight'), None)
            assert pin, 'Missing Weight: ' + name
            links = [str(p.get_pin_path()) for p in pin.get_linked_source_pins()]
            assert not links, 'Driven weight requires explicit review: ' + name
            targets.append((model, pin, kind))
    assert sum(k == 'IK' for _,_,k in targets) == 4, 'Expected four IK units'
    assert sum(k == 'FK' for _,_,k in targets) == 20, 'Expected twenty FK setters'
    for model, pin, kind in targets:
        before = str(pin.get_default_value())
        path = str(pin.get_pin_path())
        changed = abs(float(before)) > 1e-8
        if changed:
            assert bp.get_controller(model).set_pin_default_value(path, '0.000000', True), path
        after = str(pin.get_default_value())
        assert float(after) == 0, path
        r['writes'].append({'pin':path, 'kind':kind, 'before':before, 'after':after, 'changed':changed})
    bp.recompile_vm()
    r['compile_requested'] = True  # Blueprint.Status is protected in UE 5.7; inspect RigVM log.
    r['evaluation_api'] = [x for x in dir(bp) if any(t in x for t in ('create_control', 'debug', 'generated_class'))]
    if any(x['changed'] for x in r['writes']):
        assert unreal.EditorAssetLibrary.save_loaded_asset(bp), 'Save failed'
    r['changed_count'] = sum(x['changed'] for x in r['writes'])
    r['ok'] = True
except Exception:
    r['error'] = traceback.format_exc()
    unreal.log_error(r['error'])
(OUT/'neutral_defaults.json').write_text(json.dumps(r, indent=2), encoding='utf-8')
unreal.log_warning('AWG_NEUTRAL ' + json.dumps(r))
if not r['ok']: raise RuntimeError(r['error'])