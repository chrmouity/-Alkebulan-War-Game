import unreal,json,traceback,sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(P/'Pipeline/rig'))
from caler_controles import match,weight,keys
r={'ok':False,'cases':[]}
try:
 bp=unreal.EditorAssetLibrary.load_asset('/Game/Fighters/BurnPanthera/CR_BurnPantheraV2')
 for control in ['Body_FK','Arm_L_FK','Arm_R_FK','Leg_L_FK','Leg_R_FK','Arm_L_IK','Arm_R_IK','Leg_L_IK','Leg_R_IK']:
  rig=bp.create_control_rig();assert rig.execute('Forwards Solve')
  h=rig.get_hierarchy();bones=keys(h,'BONE')
  # A translated pose ensures we are not comparing two reference poses.
  t=h.get_global_transform(bones['Hips'],False);t.translation+=unreal.Vector(19,-12,7);t.rotation=unreal.Rotator(7,19,-11).quaternion()
  h.set_global_transform(bones['Hips'],t,False,True)
  match(rig,bp)
  before={n:h.get_global_transform(k,False) for n,k in bones.items()}
  weight(rig,control,1.0);assert rig.execute('Forwards Solve')
  after={n:h.get_global_transform(k,False) for n,k in bones.items()}
  loc=max((before[n].translation-after[n].translation).length() for n in bones)
  rot=max(min(sum((getattr(before[n].rotation,c)-getattr(after[n].rotation,c))**2 for c in 'xyzw'),sum((getattr(before[n].rotation,c)+getattr(after[n].rotation,c))**2 for c in 'xyzw'))**.5 for n in bones)
  r['cases'].append({'control':control,'position_error_cm':loc,'quaternion_error':rot})
 r['positive']=[]
 for label in ['Arm_L','Arm_R','Leg_L','Leg_R']:
  side='Left' if label.endswith('_L') else 'Right'
  end=side+('Hand' if label.startswith('Arm') else 'Foot')
  other=('Right' if side=='Left' else 'Left')+('Hand' if label.startswith('Arm') else 'Foot')
  measured=[]
  for amount in [0.0,0.5,1.0,2.0,-1.0]:
   rig=bp.create_control_rig();assert rig.execute('Forwards Solve')
   h=rig.get_hierarchy();bones=keys(h,'BONE');controls=keys(h,'CONTROL')
   match(rig,bp)
   start=h.get_global_transform(bones[end],False).translation
   opposite=h.get_global_transform(bones[other],False).translation
   ck=controls[end+'_IK_ctrl'];t=h.get_global_transform(ck,False)
   t.translation+=unreal.Vector(0,2,2);target=t.translation
   h.set_global_transform(ck,t,False,True)
   weight(rig,label+'_IK',amount);assert rig.execute('Forwards Solve')
   finish=h.get_global_transform(bones[end],False).translation
   measured.append({'weight':amount,'moved_cm':(finish-start).length(),'target_error_cm':(finish-target).length(),'opposite_error_cm':(h.get_global_transform(bones[other],False).translation-opposite).length()})
  r['positive'].append({'limb':label,'samples':measured})
 for x in r['positive']:
  samples=x['samples'];full=samples[2]['moved_cm']
  assert abs(samples[1]['moved_cm']-full*0.5)<0.001, 'Nonlinear position blend'
  assert abs(samples[3]['moved_cm']-full)<0.001 and samples[4]['moved_cm']<0.001, 'Clamp failed'
  assert samples[2]['target_error_cm']<0.001, 'Target missed'
 r['ok']=all(c['position_error_cm']<0.05 and c['quaternion_error']<0.001 for c in r['cases']) and all(x['samples'][2]['moved_cm']>1.0 and x['samples'][0]['moved_cm']<0.001 and max(s['opposite_error_cm'] for s in x['samples'])<0.001 for x in r['positive'])
except Exception:
 r['error']=traceback.format_exc();unreal.log_error(r['error'])
(P/'Saved/AuditRig20260909/matching.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
unreal.log_warning('AWG_MATCH '+json.dumps(r))
if not r['ok']: raise RuntimeError('Influence acceptance failed; inspect matching.json')
