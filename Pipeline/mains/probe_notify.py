import unreal, json
from pathlib import Path
m = [x for x in dir(unreal.AnimationLibrary) if 'notif' in x.lower()]
r = {'AnimationLibrary_notify': sorted(m)}
try:
    a = unreal.load_asset('/Game/AWG/Diagnostics/BurnPanthera_V4_20260907/BPANIM_Course_UnitesV4')
except Exception:
    a = None
r['exemple_charge'] = bool(a)
out = Path(unreal.Paths.project_dir()).resolve() / 'Saved' / 'Audit'
(out / 'probe_notify.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
