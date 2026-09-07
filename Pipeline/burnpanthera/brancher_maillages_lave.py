"""Use native reflected names: mesh renderer has no generated Python wrapper.
Only solid lava/rock volumes; translucent shockwaves are deliberately preserved.
"""
import unreal,json,shutil,traceback
from pathlib import Path
P=Path(unreal.Paths.project_dir()).resolve();out=P/'Saved/BurnPantheraMeshOverride';out.mkdir(parents=True,exist_ok=True)
E=unreal.EditorAssetLibrary
PREFIX=('/Game/AWG/VFX/NS_AWG_FL_','/Game/VFX/BurnPanthera/','/Game/FX/NS_BurnPanthera_Magma_Base')
r={'changed':[],'already_correct':[],'skipped':[],'errors':[]}
loaded=[]
for folder in ['/Game/AWG/VFX','/Game/VFX/BurnPanthera','/Game/FX']:
 for path in E.list_assets(folder,True):
  if any(path.startswith(p) for p in PREFIX) and '/NS_' in path:loaded.append(unreal.load_asset(path))
mat=unreal.load_asset('/Game/Fighters/BurnPanthera/VFX/Auto/M_BPA_Mesh_Lave');assert mat
assert mat.get_editor_property('blend_mode')==unreal.BlendMode.BLEND_OPAQUE
assert mat.get_editor_property('shading_model')==unreal.MaterialShadingModel.MSM_UNLIT
changed=set()
for o in unreal.ObjectIterator():
 try:
  if o.get_class().get_name()!='NiagaraMeshRendererProperties':continue
  path=o.get_path_name()
  if not any(path.startswith(p) for p in PREFIX):continue
  # Nested NiagaraEmitter objects are inherited version templates recreated on load.
  if ':' not in path or path.split(':',1)[1].count('.')!=1:continue
 except:continue
 try:
  meshes=[x.get_editor_property('Mesh') for x in o.get_editor_property('Meshes')]
  names=[m.get_name() for m in meshes if m]
  # Shockwave shells, flames, cones and rings must retain transparent shaders.
  solid=bool(names) and all(any(k in n.lower() for k in ['debris','rock','icosphere','sphere_02','spike','volcan']) for n in names)
  if not solid or 'shockwave' in path.lower():r['skipped'].append({'path':path,'meshes':names});continue
  overrides=list(o.get_editor_property('OverrideMaterials'))
  if not overrides:raise RuntimeError('No existing override struct; inspect before creating')
  if o.get_editor_property('bOverrideMaterials') and all(v.get_editor_property('ExplicitMat')==mat for v in overrides):
   r['already_correct'].append(path);continue
  before=[]
  for v in overrides:
   old=v.get_editor_property('ExplicitMat')
   binding=v.get_editor_property('UserParamBinding')
   before.append({'material':old.get_path_name() if old else None,'binding':binding.export_text()})
   # A non-empty user binding would take precedence: do not silently override it.
   if 'User.' in binding.export_text():raise RuntimeError('User material binding requires inspection')
  pkg=path.split(':')[0].split('.')[0];src=P/'Content'/(pkg.removeprefix('/Game/')+'.uasset');backup=out/'backup'/src.relative_to(P)
  backup.parent.mkdir(parents=True,exist_ok=True)
  if not backup.exists():shutil.copy2(src,backup)
  for v in overrides:v.set_editor_property('ExplicitMat',mat)
  o.set_editor_property('OverrideMaterials',overrides);o.set_editor_property('bOverrideMaterials',True)
  assert all(v.get_editor_property('ExplicitMat')==mat for v in o.get_editor_property('OverrideMaterials'))
  changed.add(pkg);r['changed'].append({'path':path,'meshes':names,'before':before})
 except:r['errors'].append({'path':path,'error':traceback.format_exc()})
for pkg in sorted(changed):assert E.save_asset(pkg)
r['saved_systems']=sorted(changed);r['success']=bool(changed or r['already_correct']) and not r['errors']
(out/('verification.json' if not changed else 'integration.json')).write_text(json.dumps(r,indent=2))
unreal.log_warning('AWG_MESH_OVERRIDE '+str(len(r['changed']))+' renderers, '+str(len(r['errors']))+' errors')