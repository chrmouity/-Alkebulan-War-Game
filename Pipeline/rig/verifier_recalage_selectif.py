"""Acceptance: selective matching, pole stability, rejection without partial writes."""
import sys,json,traceback
from pathlib import Path
import unreal
sys.dont_write_bytecode=True
P=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(P/'Pipeline/rig'))
from caler_controles import match,keys,pole_position
r={'ok':False,'selections':[],'rejections':[]}
try:
 bp=unreal.EditorAssetLibrary.load_asset('/Game/Fighters/BurnPanthera/CR_BurnPantheraV2')
 def new():
  rig=bp.create_control_rig();assert rig.execute('Forwards Solve')
  return rig,rig.get_hierarchy()
 def capture(h):
  result={}
  for name,key in keys(h,'CONTROL').items():
   t=h.get_global_transform(key,False)
   result[name]=[t.translation.x,t.translation.y,t.translation.z,t.rotation.x,t.rotation.y,t.rotation.z,t.rotation.w,t.scale3d.x,t.scale3d.y,t.scale3d.z]
  return result
 for group in ['Body','Arm_L','Arm_R','Leg_L','Leg_R']:
  for mode in ['FK','IK']:
   if group=='Body' and mode=='IK':continue
   rig,h=new();controls=keys(h,'CONTROL')
   # Sentinels distinguish untouched controls from controls recentered by accident.
   for name,key in controls.items():
    if name.endswith(('_FK','_IK')):continue
    t=h.get_global_transform(key,False);t.translation+=unreal.Vector(3,-2,4)
    h.set_global_transform(key,t,False,False)
   before=capture(h)
   matched=match(rig,bp,group,mode)
   after=capture(h)
   selected=set()
   for row in matched:
    selected.add(row['control'])
    if 'pole' in row:selected.add(row['pole'])
   changed={n for n in before if max(abs(a-b) for a,b in zip(before[n],after[n]))>1e-6}
   assert changed and changed.issubset(selected),(group,mode,changed-selected)
   assert len(selected)==(2 if mode=='IK' else 6 if group=='Body' else 4 if group.startswith('Arm') else 3)
   r['selections'].append({'group':group,'mode':mode,'selected':len(selected),'changed':len(changed),'unselected_changed':len(changed-selected)})
 # Stable bend direction from a previous pole even at exact extension.
 r['poles']=[]
 for offset in [0.0,1e-6,-1e-6]:
  p,source=pole_position(unreal.Vector(0,0,0),unreal.Vector(5,offset,0),unreal.Vector(10,0,0),unreal.Vector(5,4,0))
  assert source=='previous_pole' and p.y>5.9 and abs(p.z)<1e-8
  r['poles'].append({'offset':offset,'source':source,'y':p.y})
 rig,h=new();bones=keys(h,'BONE')
 # The last leg is invalid; earlier groups must not already be matched.
 t=h.get_global_transform(bones['RightUpLeg'],False)
 h.set_global_transform(bones['RightFoot'],t,False,False)
 before=capture(h)
 try:
  match(rig,bp)
  raise AssertionError('Expected collapsed-chain rejection')
 except ValueError as error:
  assert capture(h)==before,'Partial control changes on failure'
  r['rejections'].append(str(error))
 for selection,mode in [('unknown','IK'),('Body','IK')]:
  before=capture(h)
  try:
   match(rig,bp,selection,mode)
   raise AssertionError('Expected selection rejection')
  except ValueError as error:
   assert capture(h)==before
   r['rejections'].append(str(error))
 r['ok']=True
except Exception:
 r['error']=traceback.format_exc();unreal.log_error(r['error'])
(P/'Saved/AuditRig20260909/selective_matching.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
unreal.log_warning('AWG_SELECTIVE '+json.dumps(r))
if not r['ok']:raise RuntimeError('Selective matching failed')
# Regression coverage for neutral and fully active rigs.
for filename in ['verifier_neutralite.py','verifier_influences.py']:
 exec(compile((P/'Pipeline/rig'/filename).read_text(encoding='utf-8'),filename,'exec'),{'__name__':'__main__'})