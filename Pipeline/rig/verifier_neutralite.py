"""Execute the saved rig on non-rest poses. No asset writes."""
import unreal,json,traceback
from pathlib import Path
out=Path(unreal.Paths.project_dir()).resolve()/'Saved/AuditRig20260909'
r={'ok':False,'cases':[]}
try:
    bp=unreal.EditorAssetLibrary.load_asset('/Game/Fighters/BurnPanthera/CR_BurnPantheraV2')
    rig=bp.create_control_rig()
    assert rig and rig.can_execute(), 'Rig cannot execute'
    assert rig.execute('Forwards Solve'), 'Initial execution failed'
    h=rig.get_hierarchy()
    keys=[k for k in h.get_all_keys() if 'BONE' in str(k.type).upper()]
    assert len(keys)>=54, 'Unexpected hierarchy'
    def values(k):
        t=h.get_global_transform(k,False)
        return [t.translation.x,t.translation.y,t.translation.z,t.rotation.x,t.rotation.y,t.rotation.z,t.rotation.w,t.scale3d.x,t.scale3d.y,t.scale3d.z]
    for case in range(3):
        for k in keys:
            if str(k.name) in ('Hips','LeftHand','RightHand','LeftFoot','RightFoot','Head'):
                t=h.get_global_transform(k,False)
                t.translation=t.translation+unreal.Vector(13+case*7,-8+case*5,21+case*3)
                t.rotation=unreal.Rotator(11+case*9,17-case*3,-13+case*4).quaternion()
                h.set_global_transform(k,t,False,True)
        before={str(k.name):values(k) for k in keys}
        assert rig.execute('Forwards Solve'), 'Forward solve failed'
        after={str(k.name):values(k) for k in keys}
        error=max(abs(a-b) for n in before for a,b in zip(before[n],after[n]))
        r['cases'].append({'case':case,'bones':len(keys),'max_component_error':error})
        assert error<1e-6, 'Incoming pose overwritten'
    r['ok']=True
except Exception:
    r['error']=traceback.format_exc()
    unreal.log_error(r['error'])
(out/'neutral_execution.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
unreal.log_warning('AWG_NEUTRAL_EXEC '+json.dumps(r))
if not r['ok']: raise RuntimeError(r['error'])