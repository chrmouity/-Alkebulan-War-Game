"""Read-only skin-weight audit of source GLB versus shipping V4 FBX.
Counts distinguish any weight, significant weight, and dominant assignment.
No geometry or asset is exported or overwritten.
"""
import bpy,json,sys
from pathlib import Path
P=Path(r'C:/Dev/Unreal Projects/Alkebulan_War_Game')
sources=[P/'Pipeline/burnpanthera/officiel/SK_BurnPantheraV4.fbx',P/'Pipeline/burnpanthera/meshy16/Meshy_AI_biped/Meshy_AI_biped_Character_output.glb']
out=P/'Saved/AuditRig20260908';out.mkdir(parents=True,exist_ok=True)
r=[]
for source in sources:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 if source.suffix.lower()=='.fbx':bpy.ops.import_scene.fbx(filepath=str(source))
 else:bpy.ops.import_scene.gltf(filepath=str(source))
 arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
 data={'source':str(source),'bone_count':len(arm.data.bones),'meshes':[],'head_rest_world':list(arm.matrix_world@arm.data.bones['Head'].head_local) if 'Head' in arm.data.bones else None}
 for ob in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  names={g.index:g.name for g in ob.vertex_groups};head=next((g.index for g in ob.vertex_groups if g.name.lower()=='head'),None)
  d={'name':ob.name,'vertices':len(ob.data.vertices),'polygons':len(ob.data.polygons),'head_above_0001':0,'head_above_025':0,'head_above_050':0,'head_dominant':0,'head_weight_sum':0.0,'unweighted':0,'weight_sum_error_max':0.0,'head_dominant_bounds_world':None}
  points=[]
  for v in ob.data.vertices:
   weights=[(g.group,g.weight) for g in v.groups if g.weight>0]
   if not weights:d['unweighted']+=1;continue
   d['weight_sum_error_max']=max(d['weight_sum_error_max'],abs(sum(w for _,w in weights)-1))
   hw=next((w for i,w in weights if i==head),0)
   d['head_weight_sum']+=hw
   d['head_above_0001']+=int(hw>.001);d['head_above_025']+=int(hw>.25);d['head_above_050']+=int(hw>.5)
   if head is not None and max(weights,key=lambda t:t[1])[0]==head:
    d['head_dominant']+=1;points.append(ob.matrix_world@v.co)
  d['head_weight_mean_all_vertices']=d['head_weight_sum']/max(1,d['vertices'])
  if points:d['head_dominant_bounds_world']={'min':[min(v[i] for v in points) for i in range(3)],'max':[max(v[i] for v in points) for i in range(3)]}
  data['meshes'].append(d)
 r.append(data)
 (out/'weights_source_vs_v4.json').write_text(json.dumps(r,indent=2))
 print('AWG_RIG_AUDIT '+str(source)+' '+json.dumps(data),flush=True)