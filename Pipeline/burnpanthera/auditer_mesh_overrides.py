"""Read mesh material overrides through native UE property names."""
import unreal,json
from pathlib import Path
E=unreal.EditorAssetLibrary
prefix=('/Game/AWG/VFX/NS_AWG_FL_','/Game/VFX/BurnPanthera/','/Game/FX/NS_BurnPanthera_Magma_Base')
r={'renderers':[],'errors':[]};loaded=[]
for folder in ['/Game/AWG/VFX','/Game/VFX/BurnPanthera','/Game/FX']:
 for path in E.list_assets(folder,True):
  if any(path.startswith(p) for p in prefix) and '/NS_' in path:loaded.append(unreal.load_asset(path))
for o in unreal.ObjectIterator():
 try:
  if o.get_class().get_name()!='NiagaraMeshRendererProperties':continue
  p=o.get_path_name()
  if not any(p.startswith(x) for x in prefix):continue
 except:continue
 try:
  entries=[]
  for v in o.get_editor_property('OverrideMaterials'):
   m=v.get_editor_property('ExplicitMat')
   entries.append({'material':m.get_path_name() if m else None,'binding':v.get_editor_property('UserParamBinding').export_text()})
  meshes=[x.get_editor_property('Mesh') for x in o.get_editor_property('Meshes')]
  r['renderers'].append({'path':p,'override_enabled':o.get_editor_property('bOverrideMaterials'),'overrides':entries,'meshes':[m.get_path_name() for m in meshes if m]})
 except Exception as e:r['errors'].append({'path':p,'error':str(e)})
out=Path(unreal.Paths.project_dir()).resolve()/'Saved/BurnPantheraMeshOverride';out.mkdir(parents=True,exist_ok=True)
(out/'audit_current.json').write_text(json.dumps(r,indent=2))