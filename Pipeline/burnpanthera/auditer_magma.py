import unreal,json,traceback
from pathlib import Path
out=Path(unreal.Paths.project_dir())/'Saved'/'BurnPantheraMagmaAudit'
out.mkdir(parents=True,exist_ok=True)
r={}
AL=unreal.AnimationLibrary
try:
 da=unreal.load_asset('/Game/Fighters/Defs/DA_Fighter_BurnPanthera')
 r['definition']={k:str(da.get_editor_property(k)) for k in ['mesh','mesh_scale','mesh_yaw_offset','mesh_z_offset','aura_overlay']}
 r['chains']={k:[a.export_text() for a in da.get_editor_property(k)] for k in ['combo_chain','power_combo','fatal_combo']}
 r['clips']={}
 for name in ['Repos','FrappeMagma1','FrappeMagma2','FrappeMagma3','EruptionFinale','Poing1','Poing2','Balayage','CoupDeGrace']:
  a=unreal.load_asset('/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_'+name)
  ev=AL.get_animation_notify_events(a)
  r['clips'][name]={'length':a.get_play_length(),'tracks':[str(x) for x in AL.get_animation_notify_track_names(a)],'events':[x.export_text() for x in ev]}
  for e in ev:
   for prop in ['notify','notify_state_class']:
    obj=e.get_editor_property(prop)
    if obj:
     vals={}
     for p in ['template','socket_name','scale','attached','destroy_at_end','location_offset','rotation_offset']:
      try: vals[p]=str(obj.get_editor_property(p))
      except: pass
     r['clips'][name].setdefault('objects',[]).append({'class':obj.get_class().get_name(),'properties':vals})
 r['fx']=[str(p) for p in unreal.EditorAssetLibrary.list_assets('/Game/AWG/VFX',recursive=False) if 'NS_AWG_FL_' in str(p)]
 r['tables']=[str(p) for p in unreal.EditorAssetLibrary.list_assets('/Game',recursive=True) if 'DT_Attacks' in str(p)]
 for p in r['tables']:
  t=unreal.load_asset(p)
  try: r.setdefault('table_json',{})[p]=unreal.DataTableFunctionLibrary.export_data_table_to_json_string(t)
  except Exception as e:r.setdefault('table_errors',[]).append(str(e))
except: r['error']=traceback.format_exc()
(out/'audit.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
unreal.log_warning('AWG_MAGMA_AUDIT '+str(out/'audit.json'))