"""Replace Basic IK per-item wrappers with transform solvers preserving both inputs."""
import unreal,json,re,traceback
from pathlib import Path
P=Path(unreal.Paths.project_dir()).resolve();r={'ok':False,'chains':[]}
try:
 bp=unreal.EditorAssetLibrary.load_asset('/Game/Fighters/BurnPanthera/CR_BurnPantheraV2');h=bp.hierarchy;hc=bp.get_hierarchy_controller()
 keymap={(str(k.type).upper().split('.')[-1],str(k.name)):k for k in h.get_all_keys()}
 def key(name,kind):return next(k for k in h.get_all_keys() if str(k.name)==name and kind in str(k.type).upper())
 def item(p):return re.search(r'Name="([^"]+)"',str(p.get_default_value())).group(1)
 for model in bp.get_all_models():
  ctrl=bp.get_controller(model);nodes=list(model.get_nodes());byname={str(n.get_node_path()):n for n in nodes}
  for old in nodes:
   oldpath=str(old.get_node_path())
   if 'TwoBoneIK' not in oldpath:continue
   pins={str(p.get_name()):p for p in old.get_pins()}
   a,b,c=[item(pins[n]) for n in ('ItemA','ItemB','EffectorItem')]
   label=('Leg' if 'Leg' in a else 'Arm')+('_L' if a.startswith('Left') else '_R')
   effsrc=str(list(pins['Effector'].get_linked_source_pins())[0].get_pin_path())
   polesrc=str(list(pins['PoleVector'].get_linked_source_pins())[0].get_pin_path())
   weightsrc=str(list(pins['Weight'].get_linked_source_pins())[0].get_pin_path())
   getter=byname[effsrc.split('.')[0]]
   ec=item(next(p for p in getter.get_pins() if str(p.get_name())=='Item'))
   ck=key(ec,'CONTROL');initial=h.get_global_transform(ck,True);current=h.get_global_transform(ck,False)
   settings=h.find_control(ck).settings
   settings.control_type=unreal.RigControlType.EULER_TRANSFORM
   assert hc.set_control_settings(ck,settings)
   h.set_global_transform(ck,initial,True,True);h.set_global_transform(ck,current,False,True)
   def unit(struct,name,x):
    n=ctrl.add_unit_node_from_struct_path('/Script/'+struct,'Execute',unreal.Vector2D(x,4200+len(r['chains'])*550),name)
    assert n,name
    return str(n.get_node_path())
   def setp(path,value):assert ctrl.set_pin_default_value(path,value,True),path
   def link(a,b):assert ctrl.add_link(a,b),(a,b)
   def getbone(name,suffix):
    n=unit('ControlRig.RigUnit_GetTransform','AWG_Input_'+label+'_'+suffix,-1200)
    setp(n+'.Item',f'(Type=Bone,Name="{name}")');setp(n+'.Space','GlobalSpace');setp(n+'.bInitial','False')
    return n+'.Transform'
   ga=getbone(a,'A');gb=getbone(b,'B')
   solver=unit('ControlRig.RigUnit_TwoBoneIKSimpleTransforms','AWG_Solve_'+label,-650)
   setp(solver+'.PrimaryAxis','(X=0.000000,Y=-1.000000,Z=0.000000)')
   setp(solver+'.SecondaryAxisWeight','0.000000')
   setp(solver+'.bEnableStretch','False')
   A,B,C=[h.get_global_transform(key(n,'BONE'),True).translation for n in (a,b,c)]
   setp(solver+'.BoneALength',str((B-A).length()));setp(solver+'.BoneBLength',str((C-B).length()))
   link(ga,solver+'.Root');link(gb,solver+'.Elbow');link(effsrc,solver+'.Effector');link(polesrc,solver+'.PoleVector')
   setters=[]
   for bone,output in [(a,'Root'),(b,'Elbow'),(c,'Effector')]:
    n=unit('ControlRig.RigUnit_SetTransform','AWG_Apply_'+label+'_'+output,0)
    setp(n+'.Item',f'(Type=Bone,Name="{bone}")');setp(n+'.Space','GlobalSpace');setp(n+'.bInitial','False');setp(n+'.bPropagateToChildren','True' if output=='Effector' else 'False')
    link(solver+'.'+output,n+'.Value');link(weightsrc,n+'.Weight');setters.append(n)
   ep=pins['ExecutePin']
   incoming=[str(p.get_pin_path()) for p in ep.get_linked_source_pins()]
   outgoing=[str(p.get_pin_path()) for p in ep.get_linked_target_pins()]
   assert len(incoming)==1 and len(outgoing)<=1,(incoming,outgoing)
   assert ctrl.remove_node(old)
   link(incoming[0],setters[0]+'.ExecutePin')
   for first,second in zip(setters,setters[1:]):link(first+'.ExecutePin',second+'.ExecutePin')
   if outgoing:link(setters[-1]+'.ExecutePin',outgoing[0])
   r['chains'].append({'label':label,'bones':[a,b,c],'effector':ec,'lengths':[(B-A).length(),(C-B).length()]})
 assert len(r['chains'])==4
 bp.recompile_vm();assert unreal.EditorAssetLibrary.save_loaded_asset(bp)
 r['ok']=True
except Exception:
 r['error']=traceback.format_exc();unreal.log_error(r['error'])
(P/'Saved/AuditRig20260909/solveurs_transform.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
if not r['ok']:raise RuntimeError(r['error'])