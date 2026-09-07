"""Rendered PIE check of authored magma notifies plus the real fatal chain."""
import unreal,time,json,traceback,math
from pathlib import Path
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
out=Path(unreal.Paths.project_dir()).resolve()/'Saved'/'BurnPantheraMagmaAudit';out.mkdir(exist_ok=True)
r={'stage':'starting','samples':[],'dt':[]};started=time.monotonic();since=started;selected=False;fighter=None;opponent=None;index=0;last=0;captured=False
# Le ralenti sert a photographier le bon instant, mais le notify
# dilate le temps de l'effet avec la cadence : a 0,3 les emetteurs
# ne crachaient qu'UNE particule (dump Niagara du 07/09). On mesure
# donc aussi a cadence reelle.
VITESSE=float(__import__('os').environ.get('AWG_VITESSE','0.3'))
names=['Poing1','Poing2','Balayage','CoupDeGrace','FrappeMagma1','FrappeMagma2','FrappeMagma3','EruptionFinale']
les=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
def write():(out/'pie.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
def end(reason):
 global since
 r['reason']=reason;r['stage']='ending';since=time.monotonic();write();les.editor_request_end_play()
def tick(dt):
 global since,selected,fighter,opponent,index,last,captured
 try:
  now=time.monotonic()
  # Cout image par image : on mesure avant de juger un reglage de rendu.
  if r['stage'] in ('clip','combat') and dt>0:r['dt'].append(dt)
  if r['stage']=='ending':
   if now-since>2:unreal.unregister_slate_post_tick_callback(handle);unreal.SystemLibrary.quit_editor()
   return
  if now-started>210:end('timeout');return
  w=unreal.EditorLevelLibrary.get_game_world()
  if not w:return
  if r['stage']=='starting':
   gm=unreal.GameplayStatics.get_game_mode(w)
   if not gm:return
   if not selected:
    roster=[str(x) for x in gm.get_editor_property('roster_names')];i=next(i for i,n in enumerate(roster) if 'burn' in n.lower())
    gm.move_selection(i-gm.get_editor_property('select_index'));selected=True;since=now
   if now-since>3:gm.confirm_selection();r['stage']='spawn';since=now
   return
  if r['stage']=='spawn':
   actors=unreal.GameplayStatics.get_all_actors_of_class(w,unreal.load_class(None,'/Script/Alkebulan_War_Game.AWGFighterCharacter'))
   for a in actors:
    d=a.get_editor_property('def')
    if d and d.get_name()=='DA_Fighter_BurnPanthera':fighter=a
    else:opponent=a
   if not fighter or not opponent:return
   c=opponent.get_controller()
   if c:c.set_actor_tick_enabled(False)
   opponent.set_actor_tick_enabled(False)
   if now-since<5:return
   fighter.set_actor_tick_enabled(False)
   comp=fighter.get_component_by_class(unreal.SkeletalMeshComponent)
   comp.set_editor_property('visibility_based_anim_tick_option',unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
   r['stage']='clip_start'
  comp=fighter.get_component_by_class(unreal.SkeletalMeshComponent)
  if r['stage']=='clip_start':
   a=unreal.load_asset('/Game/AWG/Diagnostics/BurnPanthera_Kicks_20260907/BPANIM_'+names[index])
   comp.play_animation(a,False);comp.set_play_rate(VITESSE);since=now;captured=False;r['stage']='clip';r['current']=names[index]
   return
  if r['stage'] in ['clip','combat']:
   # La trainee n'est plus ATTACHEE au combattant : elle est posee libre dans
   # le monde et suit le socket (c'est ce qui la fait cracher). Elle appartient
   # donc a WorldSettings, pas au personnage — la chercher sur le combattant
   # seul ne trouvait plus rien.
   cs=list(fighter.get_components_by_class(unreal.NiagaraComponent))
   ws=unreal.GameplayStatics.get_actor_of_class(w,unreal.WorldSettings)
   if ws:cs+=list(ws.get_components_by_class(unreal.NiagaraComponent))
   trails=[]
   for c in cs:
    a=c.get_editor_property('asset')
    if a and 'MagmaLimbTrail' in a.get_name():
     socket=str(c.get_attach_socket_name());p=c.get_world_location()
     # trainee libre : on compare a l'os SUIVI, donne par le notify
     b=comp.get_socket_location(socket) if socket and socket!='None' else p
     # was_recently_rendered repond a la vraie question : est-ce DESSINE ?
     # Un composant actif et bien attache peut n'emettre aucune particule.
     d={'socket':socket,'active':c.is_active(),'attachment_error_cm':(p-b).length(),'scale':str(c.get_world_scale())}
     for cle,appel in (('visible',c.is_visible),('rendu',lambda:c.was_recently_rendered(0.2))):
      try:d[cle]=bool(appel())
      except Exception as e:d[cle]='ERR '+repr(e)[:40]
     try:d['bounds_fixes']=str(c.get_system_fixed_bounds())[:90]
     except Exception:pass
     trails.append(d)
   if now-last>.03:
    h=comp.get_socket_location('Head');hip=comp.get_socket_location('Hips')
    anim=comp.get_editor_property('animation_data').get_editor_property('anim_to_play')
    r['samples'].append({'stage':r['stage'],'clip':r.get('current') if r['stage']=='clip' else 'fatal_chain','animation_position':comp.get_position(),'time':now-since,'trails':trails,'head_hips_cm':(h-hip).length(),'opponent_health':opponent.get_health_pct()});last=now
   # HighResShot rend l'image une a deux frames APRES la commande : a
   # cadence reelle cela suffit a rater le coup. On declenche deux images
   # avant l'impact pour photographier le geste, pas sa fin.
   if trails and not captured and r['stage']=='clip' and comp.get_position()>(({'Balayage':8,'CoupDeGrace':8,'EruptionFinale':11}.get(names[index],6)-2)/30.0):
    path=str(out/('magma_'+names[index]+'.png')).replace('\\','/')
    unreal.SystemLibrary.execute_console_command(w,'HighResShot 960x540 filename="'+path+'"')
    # HighResShot re-rend la scene dans une passe a part et OMET souvent les
    # particules GPU : c'est peut-etre l'outil de mesure qui ment depuis le
    # debut. On prend la meme image par la voie NORMALE pour trancher.
    unreal.SystemLibrary.execute_console_command(w,'Shot showui')
    unreal.SystemLibrary.execute_console_command(w,'fx.Niagara.DumpComponents')
    captured=True
   if r['stage']=='clip' and now-since>4:
    index+=1;write()
    if index<len(names):r['stage']='clip_start'
    else:
     fighter.set_actor_tick_enabled(True);r['stage']='combat';since=now
     r['health_before']=opponent.get_health_pct()
     # Put the existing opponent in range for the real contact check.
     opponent.set_actor_location(fighter.get_actor_location()+fighter.get_actor_forward_vector()*100,False,False)
    return
   if r['stage']=='combat':
    fighter.do_fatal_combo()
    # La chaine fatale est le VRAI chemin de jeu : c'est la que StartAttack
    # pose la lame de lave. On la photographie, c'est ce que Chris voit.
    # Une seule image peut tomber ENTRE deux coups : on en prend une serie
    # etalee sur la sequence, pour ne pas conclure sur un instantane.
    k=int((now-since)/1.1)
    if 0<k<=5 and r.get('photo_combat',0)<k:
     p=str(out/('combat_%d.png'%k)).replace('\\','/')
     unreal.SystemLibrary.execute_console_command(w,'HighResShot 960x540 filename="'+p+'"')
     r['photo_combat']=k
    if now-since>7:
     r['health_after']=opponent.get_health_pct()
     d=sorted(r['dt'])
     if d:
      r['fps_moyen']=round(len(d)/sum(d),1)
      r['fps_median']=round(1.0/d[len(d)//2],1)
      r['fps_bas_5pc']=round(1.0/d[int(len(d)*0.95)],1)
      r['images_mesurees']=len(d)
     r['dt']=[]
     end('complete')
 except:r['error']=traceback.format_exc();end('exception')
unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Arena_Beach')
handle=unreal.register_slate_post_tick_callback(tick)
les.editor_request_begin_play()
write()