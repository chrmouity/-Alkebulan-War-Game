"""Compare V5/V6 bind matrices and hierarchy before any Unreal import."""
import bpy,json
from pathlib import Path
P=Path(__file__).resolve().parents[2];out=P/'Saved/AuditRig20260909'
results=[]
for name in ['SK_BurnPantheraV5_mains.fbx','SK_BurnPantheraV6_corps.fbx']:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath=str(P/'Pipeline/mains/out'/name))
 arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
 bones={b.name:{'parent':b.parent.name if b.parent else None,'matrix':[list(row) for row in b.matrix_local],'head':list(b.head_local),'tail':list(b.tail_local)} for b in arm.data.bones}
 meshes=[]
 for ob in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  sums=[sum(g.weight for g in v.groups) for v in ob.data.vertices]
  meshes.append({'name':ob.name,'vertices':len(ob.data.vertices),'polygons':len(ob.data.polygons),'unweighted':sum(x<=1e-8 for x in sums),'weight_error_max':max(abs(x-1) for x in sums),'modifiers':[m.type for m in ob.modifiers]})
 results.append({'source':name,'bones':bones,'meshes':meshes,'constraints':sum(len(b.constraints) for b in arm.pose.bones),'drivers':len(arm.animation_data.drivers) if arm.animation_data else 0})
a,b=results
missing=sorted(set(a['bones'])-set(b['bones']))
changed=[]
for name,old in a['bones'].items():
 if name not in b['bones']:continue
 new=b['bones'][name]
 err=max(abs(old['matrix'][i][j]-new['matrix'][i][j]) for i in range(4) for j in range(4))
 if old['parent']!=new['parent'] or err>1e-6:changed.append({'bone':name,'matrix_error':err,'parent_before':old['parent'],'parent_after':new['parent']})
r={'sources':results,'missing':missing,'changed_original_bones':changed,'added':sorted(set(b['bones'])-set(a['bones'])),'bind_compatible':not missing and not changed}
(out/'v5_v6_bind.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
print('AWG_V6_BIND '+json.dumps({k:v for k,v in r.items() if k!='sources'}),flush=True)