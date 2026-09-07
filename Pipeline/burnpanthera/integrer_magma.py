"""Add authored limb trails without reimporting or changing bone tracks.
Windows are source-animation frames at 30 fps. Contact FX stay in C++.
"""
import unreal,json,shutil,traceback
from pathlib import Path
P=Path(unreal.Paths.project_dir()).resolve(); out=P/'Saved'/'BurnPantheraMagmaAudit'; backup=out/'backup'
AL=unreal.AnimationLibrary; EAL=unreal.EditorAssetLibrary
# bone, anticipation start, swing end, contact start/end, full pose liaison
PROFILES={
 'FrappeMagma1':('RightFoot',3,10,5,8,14),
 'FrappeMagma2':('LeftFoot',3,11,6,9,15),
 'FrappeMagma3':('RightFoot',4,12,7,10,17),
 'EruptionFinale':('RightFoot',4,16,10,13,22),
 'Poing1':('LeftHand',3,10,5,8,14),
 'Poing2':('RightHand',3,10,5,8,14),
 'Balayage':('RightFoot',4,12,6,11,17),
 'CoupDeGrace':('RightHand',4,13,7,10,19),
}
r={'modified':[],'checks':{},'before_chains':{}}
def save_backup(asset):
 src=P/'Content'/ (asset.get_path_name().split('.')[0].removeprefix('/Game/')+'.uasset')
 dst=backup/src.relative_to(P)
 dst.parent.mkdir(parents=True,exist_ok=True)
 if not dst.exists():shutil.copy2(src,dst)
def poses(a,mesh):
 opts=unreal.AnimPoseEvaluationOptions();opts.optional_skeletal_mesh=mesh
 return [[str(unreal.AnimPoseExtensions.get_bone_pose(unreal.AnimPoseExtensions.get_anim_pose_at_time(a,t,opts),bone,unreal.AnimPoseSpaces.WORLD)) for bone in ['Hips','Head','RightFoot','LeftFoot','RightHand','LeftHand']] for t in [0,a.get_play_length()*.5,a.get_play_length()]]
try:
 mesh=unreal.load_asset('/Game/Fighters/BP/SK_BurnPantheraV4')
 fx=unreal.load_asset('/Game/Fighters/BurnPanthera/VFX/NS_BP_MagmaLimbTrail')
 assert fx
 cls=unreal.load_class(None,'/Script/NiagaraAnimNotifies.AnimNotifyState_TimedNiagaraEffect');assert cls
 da=unreal.load_asset('/Game/Fighters/Defs/DA_Fighter_BurnPanthera');save_backup(da)
 for name,(bone,start,end,hit1,hit2,last) in PROFILES.items():
  a=unreal.load_asset('/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_'+name);assert a
  save_backup(a);before=poses(a,mesh)
  track='AWG_Magma'
  if track not in [str(n) for n in AL.get_animation_notify_track_names(a)]:AL.add_animation_notify_track(a,track)
  existing=[e for e in AL.get_animation_notify_events(a) if e.notify_state_class and e.notify_state_class.get_name().startswith('AWG_Magma_')]
  assert len(existing)<=1
  if existing:
   n=existing[0].notify_state_class
  else:
   n=unreal.new_object(cls,outer=a,name='AWG_Magma_Trail')
   AL.add_animation_notify_state_event_object(a,start/30.0,(end-start)/30.0,n,track)
  n.set_editor_property('template',fx);n.set_editor_property('socket_name',bone)
  n.set_editor_property('scale',unreal.Vector(.0022,.0022,.0022) if 'Hand' in bone else unreal.Vector(.003,.003,.003))
  n.set_editor_property('destroy_at_end',True)
  n.set_editor_property('apply_rate_scale_as_time_dilation',True)
  assert poses(a,mesh)==before,'Bone poses changed!'
  assert EAL.save_loaded_asset(a)
  r['modified'].append(a.get_path_name());r['checks'][name]={'bone_poses_unchanged':True,'socket':bone,'start_frame':start,'end_frame':end}
 for prop in ['combo_chain','power_combo','fatal_combo']:
  arr=list(da.get_editor_property(prop));r['before_chains'][prop]=[x.export_text() for x in arr]
  for atk in arr:
   a=atk.get_editor_property('anim');name=a.get_name().removeprefix('BPANIM_') if a else ''
   if name not in PROFILES:continue
   bone,start,end,hit1,hit2,last=PROFILES[name]
   frames=round(a.get_play_length()*30)
   atk.set_editor_property('hit_window_start',hit1/frames)
   atk.set_editor_property('hit_window_end',hit2/frames)
   # Preserve the measured end/start pose junction; input is buffered in C++.
   atk.set_editor_property('combo_cancel_time',1.0)
  da.set_editor_property(prop,arr)
 assert EAL.save_loaded_asset(da);r['saved']=True
except: r['error']=traceback.format_exc();unreal.log_error(r['error'])
(out/'integration.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
unreal.log_warning('AWG_MAGMA_INTEGRATION '+str(r.get('saved',False)))