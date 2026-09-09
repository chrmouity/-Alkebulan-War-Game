"""Add independent, zero-default FK/IK influences to the authoring rig.
No gameplay binding. Existing input links are never replaced silently.
"""
import unreal,json,re,traceback
from pathlib import Path
P=Path(unreal.Paths.project_dir()).resolve()
OUT=P/'Saved/AuditRig20260909'
ASSET='/Game/Fighters/BurnPanthera/CR_BurnPantheraV2'
r={'ok':False,'bindings':[]}
try:
 bp=unreal.EditorAssetLibrary.load_asset(ASSET);h=bp.hierarchy;hc=bp.get_hierarchy_controller()
 assert sum('TwoBoneIK' in str(n.get_node_path()) for m in bp.get_all_models() for n in m.get_nodes())==4, 'One-time migration: expected four legacy IK wrappers; do not replay on the migrated graph'
 controls={str(k.name):k for k in h.get_all_keys() if 'CONTROL' in str(k.type).upper()}
 names=['Body_FK']+[f'{part}_{side}_{mode}' for part in ('Arm','Leg') for side in ('L','R') for mode in ('FK','IK')]
 for name in names:
  if name in controls:continue
  settings=unreal.RigControlSettings()
  settings.control_type=unreal.RigControlType.FLOAT
  settings.display_name=unreal.Name(name)
  settings.shape_visible=False
  settings.minimum_value=unreal.RigHierarchy.make_control_value_from_float(0.0)
  settings.maximum_value=unreal.RigHierarchy.make_control_value_from_float(1.0)
  key=hc.add_control(name,unreal.RigElementKey(),settings,unreal.RigHierarchy.make_control_value_from_float(0.0))
  assert str(key.name)==name,name
  controls[name]=key
 for model in bp.get_all_models():
  ctrl=bp.get_controller(model)
  nodes=list(model.get_nodes());existing={str(n.get_node_path()):n for n in nodes}
  readers={}
  for node in nodes:
   path=str(node.get_node_path());ik='TwoBoneIK' in path
   if not ik and str(node.get_node_title())!='Set Transform':continue
   pins={str(p.get_name()):p for p in node.get_pins()}
   bone=re.search(r'Name="([^"]+)"',str(pins['ItemA' if ik else 'Item'].get_default_value())).group(1)
   side='L' if bone.startswith('Left') else 'R'
   limb='Leg' if any(t in bone for t in ('Leg','Foot')) else 'Arm'
   name=f'{limb}_{side}_{"IK" if ik else "FK"}' if bone.startswith(('Left','Right')) else 'Body_FK'
   if name not in readers:
    readername='AWG_Read_'+name
    reader=existing.get(readername) or ctrl.add_unit_node_from_struct_path('/Script/ControlRig.RigUnit_GetControlFloat','Execute',unreal.Vector2D(-2100,len(readers)*170),readername)
    assert reader,readername
    rp=str(reader.get_node_path())
    cp=next(p for p in reader.get_pins() if str(p.get_name())=='Control')
    if str(cp.get_default_value())!=name: assert ctrl.set_pin_default_value(rp+'.Control',name,True)
    clampname='AWG_Clamp_'+name
    clamp=existing.get(clampname) or ctrl.add_unit_node_from_struct_path('/Script/RigVM.RigVMFunction_MathFloatClamp','Execute',unreal.Vector2D(-1650,len(readers)*170),clampname)
    assert clamp,clampname
    clp=str(clamp.get_node_path())
    for pin,value in [('Minimum','0.000000'),('Maximum','1.000000')]:
     pp=next(p for p in clamp.get_pins() if str(p.get_name())==pin)
     if float(pp.get_default_value())!=float(value):assert ctrl.set_pin_default_value(clp+'.'+pin,value,True)
    vp=next(p for p in clamp.get_pins() if str(p.get_name())=='Value')
    src=[str(p.get_pin_path()) for p in vp.get_linked_source_pins()]
    if not src:assert ctrl.add_link(rp+'.FloatValue',clp+'.Value')
    else:assert src==[rp+'.FloatValue'],src
    readers[name]=clp+'.Result'
   wp=pins['Weight'];src=[str(p.get_pin_path()) for p in wp.get_linked_source_pins()]
   if src:assert src==[readers[name]],src
   else:assert ctrl.add_link(readers[name],str(wp.get_pin_path()))
   r['bindings'].append({'node':path,'bone':bone,'control':name,'weight_source':readers[name]})
 assert len(r['bindings'])==24,len(r['bindings'])
 bp.recompile_vm()
 assert unreal.EditorAssetLibrary.save_loaded_asset(bp),'Save failed'
 r['ok']=True
except Exception:
 r['error']=traceback.format_exc();unreal.log_error(r['error'])
(OUT/'influences.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
unreal.log_warning('AWG_INFLUENCES '+json.dumps(r))
if not r['ok']:raise RuntimeError(r['error'])