"""BurnPanthera-only ribbon variant. Original pack stays unchanged.
Source is lit translucent with black base colour and emission 10/20 at EV12.
Retain the pack's animated lava graph; use additive emission for a light trail.
"""
import unreal,json,traceback
from pathlib import Path
E=unreal.EditorAssetLibrary;M=unreal.MaterialEditingLibrary
D='/Game/Fighters/BurnPanthera/VFX';r={}
try:
 mp=D+'/M_BP_MagmaLimbTrail';sp=D+'/NS_BP_MagmaLimbTrail'
 created=not E.does_asset_exist(mp)
 mat=E.load_asset(mp) if not created else E.duplicate_asset('/Game/FireAndLava_VFXPack/Materials/M_SwordTrail_Lava',mp)
 assert mat
 if created:
  prop=unreal.MaterialProperty.MP_EMISSIVE_COLOR
  source=M.get_material_property_input_node(mat,prop);outname=M.get_material_property_input_node_output_name(mat,prop);assert source
  mul=M.create_material_expression(mat,unreal.MaterialExpressionMultiply,900,0)
  gain=M.create_material_expression(mat,unreal.MaterialExpressionScalarParameter,700,180)
  gain.set_editor_property('parameter_name','AWG_EmissionGain');gain.set_editor_property('default_value',256.0)
  assert M.connect_material_expressions(source,outname,mul,'A')
  assert M.connect_material_expressions(gain,'',mul,'B')
  assert M.connect_material_property(mul,'',prop)
 mat.set_editor_property('blend_mode',unreal.BlendMode.BLEND_ADDITIVE)
 mat.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_UNLIT)
 M.recompile_material(mat);assert E.save_loaded_asset(mat)
 sys=E.load_asset(sp) if E.does_asset_exist(sp) else E.duplicate_asset('/Game/AWG/VFX/NS_AWG_FL_Fire_SwordTrail',sp)
 assert sys
 changed=[]
 for o in unreal.ObjectIterator():
  try:
   if sp not in o.get_path_name() or 'NiagaraRibbonRendererProperties' != o.get_class().get_name():continue
   o.set_editor_property('material',mat);changed.append(o.get_path_name())
  except:continue
 assert len(changed)==1,changed
 assert E.save_loaded_asset(sys)
 r={'saved':True,'material':mp,'system':sp,'renderers':changed}
except:r['error']=traceback.format_exc();unreal.log_error(r['error'])
(Path(unreal.Paths.project_dir())/'Saved/BurnPantheraMagmaAudit/shader_fix.json').write_text(json.dumps(r,indent=2))