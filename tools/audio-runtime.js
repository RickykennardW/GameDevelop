// Original soundtrack/foley. Audio-only observers preserve native gameplay returns.
const scene=runtimeScene,sv=scene.getVariables(),game=scene.getGame(),manager=scene.getSoundManager();
let a=scene.__audio;
if(!a){
 const config=sv.get('AudioConfig').toJSObject(),defaults={Master:config.Master,Music:config.MusicVolume,SFX:config.SFXVolume,UI:config.UIVolume,MuteMusic:false,MuteSFX:false,DamageNumbers:true};
 let saved=game.__celestialAudioSettings;
 if(!saved)try{saved=JSON.parse(localStorage.getItem(config.StorageKey)||'null');}catch(e){}
 const settings={...defaults};for(const key of ['Master','Music','SFX','UI'])if(Number.isFinite(saved?.[key]))settings[key]=Math.max(0,Math.min(100,saved[key]));
 for(const key of ['MuteMusic','MuteSFX','DamageNumbers'])if(typeof saved?.[key]==='boolean')settings[key]=saved[key];
 game.__celestialAudioSettings=settings;
 a=scene.__audio={config,settings,now:0,unlocked:false,disposed:false,last:{wave:sv.get('Wave').getAsNumber(),reward:sv.get('LastRewardedWave').getAsNumber(),lives:sv.get('Lives').getAsNumber(),index:false,category:'Towers',selected:0,mode:'Waiting'},preparation:false,flow:'MENU',desired:'',fade:null,pending:null,duck:1,duckUntil:0,goldPending:0,goldStarted:0,lastGold:-10,voices:[],cooldowns:new Map(),hooks:[],objects:{},ui:{open:false,down:false,pressed:'',drag:''},stats:{requested:{},played:{},dropped:{},bgmStarts:{},maxMusic:0,maxVoices:0,baseEvents:0,casts:0,applies:0,goldBatches:0},history:[]};
 a.music=[1000,1001].map(channel=>({channel,file:'',id:'',gain:0,target:0,from:0,sound:null,prepared:null,started:false}));
 for(const [group,channels]of [['low',[1010,1011,1012,1013]],['medium',[1014,1015,1016]],['high',[1017,1018,1019]],['ui',[1020,1021]]])for(const channel of channels)a.voices.push({group,channel,end:0,key:'',sound:null,gain:0});
 const bump=(where,key)=>where[key]=(where[key]||0)+1;
 a.log=(type,key)=>{a.history.push({type,key,time:a.now});if(a.history.length>256)a.history.shift();};
 a.persist=()=>{game.__celestialAudioSettings=a.settings;try{localStorage.setItem(config.StorageKey,JSON.stringify(a.settings));a.storageOK=true;}catch(e){a.storageOK=false;}a.dirty=false;};
 // Gameplay preference, stored with the player's other settings. The damage itself never reads it.
 a.setDamageNumbers=on=>{a.settings.DamageNumbers=!!on;scene.__hitNumbers?.enable(!!on);a.persist();return a.settings.DamageNumbers;};
 a.mixVolume=(group,gain=1)=>a.settings.Master/100*(group==='ui'?a.settings.UI:a.settings.SFX)/100*gain*(a.settings.MuteSFX?0:1);
 a.applyMix=()=>{
  for(const s of a.music)if(s.sound)s.sound.setVolume(s.gain*a.settings.Master/100*a.settings.Music/100*a.duck*(a.storyDuck??1)*(a.settings.MuteMusic?0:1));
  for(const v of a.voices)if(v.sound)v.sound.setVolume(a.mixVolume(v.group,v.gain));
 };
 a.setSetting=(key,value)=>{
  if(['Master','Music','SFX','UI'].includes(key))value=Math.max(0,Math.min(100,Math.round(Number(value)||0)));
  else if(['MuteMusic','MuteSFX'].includes(key))value=!!value;else return;
  a.settings[key]=value;a.dirty=true;a.applyMix();if(key==='MuteSFX'&&value)for(const v of a.voices){v.sound?.stop();v.end=0;}
 };
 a.play=(key,rate=1)=>{
  const def=config.SFX[key];if(!def)return false;bump(a.stats.requested,key);
  if(!a.unlocked||a.disposed||a.settings.MuteSFX||a.settings.Master===0){bump(a.stats.dropped,key);return false;}
  if(a.now<(a.cooldowns.get(key)||0)){bump(a.stats.dropped,key);return false;}
  const pool=a.voices.filter(v=>v.group===def.Group);let slot=pool.find(v=>a.now>=v.end||v.sound?.stopped());
  if(!slot&&def.Group==='high')slot=pool.reduce((old,v)=>v.end<old.end?v:old);
  if(!slot){bump(a.stats.dropped,key);return false;}
  slot.sound?.stop();const pitch=rate*(def.VaryPitch?1+(((a.stats.requested[key]*17)%7)-3)*.005:1);
  manager.playSoundOnChannel(def.File,slot.channel,false,a.mixVolume(def.Group,def.Gain)*100,pitch);
  slot.sound=manager.getSoundOnChannel(slot.channel);slot.end=a.now+def.Duration/pitch;slot.key=key;slot.gain=def.Gain;
  a.cooldowns.set(key,a.now+def.Cooldown);bump(a.stats.played,key);a.log('sfx',key);
  if(def.Group==='high')a.duckUntil=Math.max(a.duckUntil,a.now+1.25);
  a.stats.maxVoices=Math.max(a.stats.maxVoices,a.voices.filter(v=>v.end>a.now).length);return true;
 };
 a.ensureLimiter=()=>{
  const ctx=typeof Howler!=='undefined'?Howler.ctx:null;
  if(!ctx||!Howler.masterGain||game.__celestialAudioLimiter?.context===ctx)return;
  game.__celestialAudioLimiter?.disconnect();
  const node=ctx.createDynamicsCompressor();node.threshold.value=-6;node.knee.value=6;node.ratio.value=12;node.attack.value=.003;node.release.value=.12;
  Howler.masterGain.disconnect();Howler.masterGain.connect(node);node.connect(ctx.destination);game.__celestialAudioLimiter=node;
 };
 a.unlock=()=>{
  if(a.disposed||a.unlocked)return;
  // Howler creates its context lazily; initialise it inside the trusted gesture.
  if(typeof Howler!=='undefined')Howler.volume();
  const ctx=typeof Howler!=='undefined'?Howler.ctx:null;
  const resume=ctx&&ctx.state!=='running'?ctx.resume():Promise.resolve();
  Promise.resolve(resume).then(()=>{if(a.disposed)return;a.unlocked=true;
   a.ensureLimiter();
  }).catch(()=>{});
 };
 a.gesture=()=>a.unlock();document.addEventListener('pointerdown',a.gesture);document.addEventListener('keydown',a.gesture);document.addEventListener('touchstart',a.gesture,{passive:true});
 a.release=s=>{s.sound?.stop();if(s.file)manager.unloadAudio(s.file,false);s.file='';s.id='';s.gain=0;s.started=false;s.prepared=null;s.sound=null;};
 a.requestMusic=id=>{
  const file=id?config.Music[id]?.File:'';if(!a.unlocked){a.desired=id;return;}
  if(a.fade&&file&&!a.music.some(s=>s.file===file)&&a.music.every(s=>s.file)){a.pending=id;return;}
  if(file&&a.music.some(s=>s.file===file&&s.target===1)){a.desired=id;return;}
  a.desired=id;a.pending=null;let target=file?a.music.find(s=>s.file===file):null;
  if(file&&!target){target=a.music.find(s=>!s.file);if(!target){a.pending=id;return;}
   target.file=file;target.id=id;target.gain=0;target.started=false;target.prepared=manager.createHowlerSound(file,false,0,true,1);
  }
  for(const s of a.music){s.from=s.gain;s.target=s===target?1:0;}
  a.fade={elapsed:0,wait:!!target&&!target.started};a.log('music',id||'FADE_OUT');
 };
 a.updateMusic=dt=>{
  if(!a.unlocked)return;
  a.ensureLimiter();
  const target=a.music.find(s=>s.target===1);
  if(target&&!target.started&&target.prepared?.isLoaded()){
   manager.playSoundOnChannel(target.file,target.channel,true,0,1);target.sound=manager.getSoundOnChannel(target.channel);target.started=true;target.prepared=null;bump(a.stats.bgmStarts,target.id);
   if(a.fade){a.fade.wait=false;a.fade.elapsed=0;}
  }
  // A track that was already fading out keeps fading while the next one loads.
  if(a.fade?.wait)for(const s of a.music)if(s.target===0&&s.from<1)s.from=s.gain=Math.max(0,s.gain-dt/config.CrossfadeSeconds);
  if(a.fade&&!a.fade.wait){a.fade.elapsed+=dt;const p=Math.min(1,a.fade.elapsed/config.CrossfadeSeconds),smooth=p*p*(3-2*p);
   for(const s of a.music)s.gain=s.from+(s.target-s.from)*smooth;
   if(p>=1){for(const s of a.music)if(s.file&&s.target===0)a.release(s);a.fade=null;if(a.pending!==null){const pending=a.pending;a.pending=null;a.requestMusic(pending);}}
  }
  const duckTarget=a.now<a.duckUntil?.68:1;a.duck+=(duckTarget-a.duck)*Math.min(1,dt/(duckTarget<1?.08:.65));
  a.applyMix();a.stats.maxMusic=Math.max(a.stats.maxMusic,a.music.filter(s=>s.started).length);
 };
 // The boss theme belongs to the fight itself: the boss stands on the battlefield, its entrance is over (played or skipped),
 // no story scene holds the game, towers can target it and it acts. '' at any other time.
 a.bossOwners={__jackState:'__jack',__queenState:'__queen',__kingState:'__king',__aceState:'__ace',__jokerState:'__joker'};
 a.bossFight=(run,flow)=>{
  const b=run?.boss,e=b?.enemy;if(!b||run.bossKilled||run.bossEscaped||run.finished||flow==='GAME_OVER'||flow==='VICTORY'||sv.get('DefeatActive').getAsBoolean()||e.getUniqueId()!==b.id||e.getBehavior('Health').IsDead()||!scene.getObjects('Enemy').includes(e))return '';
  const id=config.BossMusic?.[e.getVariables().get('EnemyType').getAsString()];if(!id||!config.Music[id])return '';
  if(b.fighting)return id;   // once the fight is on, skills, damage, pauses and game speed never restart or change it
  const key=Object.keys(a.bossOwners).find(k=>e[k]),owner=key&&scene[a.bossOwners[key]],st=key&&e[key];
  if(scene.__missionStory?.modal?.()||!owner||owner.intro||owner.now<(st.introUntil||0)||st.dying)return '';
  b.fighting=true;a.log('boss',id);return id;
 };
 a.flowState=()=>{
  if(sv.get('GameOver').getAsBoolean())return sv.get('Lives').getAsNumber()>0&&sv.get('Wave').getAsNumber()>=sv.get('MaximumWave').getAsNumber()?'VICTORY':'GAME_OVER';
  if(sv.get('WaveActive').getAsBoolean())return sv.get('WaveIsMilestone').getAsBoolean()?'MILESTONE_COMBAT':'NORMAL_COMBAT';
  return sv.get('Wave').getAsNumber()===0&&!a.preparation&&!scene.__freePlacement?.active&&!scene.__freePlacement?.towers().length?'MENU':'PREPARATION';
 };
 a.hook=(object,name,around)=>{if(!object||!object[name]||object[name].__audioObserver)return;const original=object[name];const wrapped=function(...args){return around(original,this,args);};wrapped.__audioObserver=true;object[name]=wrapped;a.hooks.push({object,name,original,wrapped});};
 a.attachEnemy=e=>{const id=e.getUniqueId();if(e.__audioOwner===a&&e.__audioEnemyId===id)return;e.__audioOwner=a;e.__audioEnemyId=id;
  const cleanup=()=>{if(!a.disposed&&e.getUniqueId()===id&&e.getVariables().get('PathFinished').getAsBoolean()&&!e.getBehavior('Health').IsDead())a.pendingBase=(a.pendingBase||0)+1;e.unregisterDestroyCallback(cleanup);};e.__audioCleanup=cleanup;e.registerDestroyCallback(cleanup);
 };
 a.noteDeath=e=>{const v=e.getVariables();if(v.get('PathFinished').getAsBoolean())return;a.play(scene.__creatures?.has(e)?scene.__creatures.deathSound(e):v.get('EnemyType').getAsString()==='VoidGolem'?'EliteEnemyDeath':'CommonEnemyDeath');if(!a.goldPending)a.goldStarted=a.now;a.goldPending+=v.get('GoldReward').getAsNumber();};
 a.install=()=>{
  const star=scene.__starCannon,g=scene.__voidGolem;
  a.hook(scene.__novaWisp,'ensure',(fn,obj,args)=>{const result=fn.apply(obj,args);a.attachEnemy(args[0]);return result;});
  for(const e of scene.getObjects('Enemy'))a.attachEnemy(e);
  a.hook(star,'upgrade',(fn,obj,args)=>{const result=fn.apply(obj,args);if(result){const level=args[0].getVariables().get(args[1]===1?'Path1Level':'Path2Level').getAsNumber();a.play(level>=3?'TowerMajorUpgrade':'TowerUpgrade');}else a.play('InvalidAction');return result;});
  a.hook(scene.__nebulaBloom,'upgrade',(fn,obj,args)=>{const result=fn.apply(obj,args);if(result){const level=args[0].getVariables().get(args[1]===1?'Path1Level':'Path2Level').getAsNumber();a.play(level>=3?'TowerMajorUpgrade':'TowerUpgrade');}else a.play('InvalidAction');return result;});
  a.hook(scene.__solarPrism,'upgrade',(fn,obj,args)=>{const result=fn.apply(obj,args);if(result){const level=args[0].getVariables().get(args[1]===1?'Path1Level':'Path2Level').getAsNumber();if(level>=3)a.play('TowerMajorUpgrade');}else a.play('InvalidAction');return result;});
  a.hook(scene.__gravitySpire,'upgrade',(fn,obj,args)=>{const result=fn.apply(obj,args);if(result){const level=args[0].getVariables().get(args[1]===1?'Path1Level':'Path2Level').getAsNumber();if(level>=3)a.play('TowerMajorUpgrade');}else a.play('InvalidAction');return result;});
  a.hook(scene.__nebulaBloom,'impact',(fn,obj,args)=>{const result=fn.apply(obj,args);a.play('ProjectileImpact');return result;});
  a.hook(star,'fire',(fn,obj,args)=>{a.firing=(a.firing||0)+1;let result;try{result=fn.apply(obj,args);}finally{a.firing--;}if(result)a.play('StarCannonFire');return result;});
  a.hook(star,'effect',(fn,obj,args)=>{const result=fn.apply(obj,args);if(!a.firing)a.play('ProjectileImpact');return result;});
  // Area attacks supply their own impact cue. Poison ticks stay silent.
  a.hook(star,'deal',(fn,obj,args)=>{const result=fn.apply(obj,args);if(!args[3]&&result>0&&!args[1].getBehavior('Health').IsDead())a.play('EnemyHit');return result;});
  a.hook(scene.__novaWisp,'death',(fn,obj,args)=>{const result=fn.apply(obj,args);a.noteDeath(args[0]);return result;});
  for(const [obj,stateKey]of [[scene.__voidHound,'__houndState'],[scene.__voidCommon,'__voidCommonState'],[g,'__golemState'],[scene.__creatures,'__creatureState']])a.hook(obj,'beginDeath',(fn,owner,args)=>{const before=args[0][stateKey]?.dying,result=fn.apply(owner,args);if(!before&&args[0][stateKey]?.dying)a.noteDeath(args[0]);return result;});
  a.hook(g,'beforeMove',(fn,obj,args)=>{const before=args[0].__golemState?.castCount||0,result=fn.apply(obj,args);if((args[0].__golemState?.castCount||0)>before){a.stats.casts++;a.play('VoidGolemSkillCast',scene.getTimeManager().getTimeScale());}return result;});
  a.hook(g?.fort,'apply',(fn,obj,args)=>{const result=fn.apply(obj,args);if(result.length){a.stats.applies++;a.play('VoidFortificationApply');}return result;});
  a.hook(scene.__obstaclePanel,'clear',(fn,obj,args)=>{const result=fn.apply(obj,args);a.play(result?'UIClick':'InvalidAction');return result;});
 };
 a.ensure=(key,name,z)=>{if(!a.objects[key]){const o=scene.createObject(name);o.setLayer('AudioUI');o.setZOrder(z);a.objects[key]=o;}return a.objects[key];};
 // Screen-space geometry. k follows the gameplay UI scale so the toggle and panel grow with the HUD; panel-local
 // layout below is authored at k=1 (308x276) and multiplied by k for both drawing and hit tests.
 a.geometry=()=>{const width=game.getGameResolutionWidth(),height=game.getGameResolutionHeight(),hud=scene.getObjects('HUDPanel')[0],k=game.__celestialViewport?.uiScale||1;const point=hud?scene.getLayer('UI').convertInverseCoords(hud.getX()+hud.getWidth(),hud.getY()+6/k,0,[0,0]):[8,16];const bw=32*k,pw=308*k,ph=276*k,x=Math.max(8,Math.min(width-bw*2-6*k-8,point[0]+8*k)),y=point[1];return{scale:k,button:{x,y,w:bw,h:bw},settings:{x:x+bw+6*k,y,w:bw,h:bw},panel:{x:Math.max(8,Math.min(width-pw-8,x)),y:Math.max(8,Math.min(height-ph-16,y+bw+8*k)),w:pw,h:ph}};};
 a.local=(p,k,x,y,w,h)=>({x:p.x+x*k,y:p.y+y*k,w:w*k,h:h*k});
 a.pre=()=>{
  if(a.disposed||scene.__pauseUI?.frameBlocked)return;const dt=scene.getTimeManager().getElapsedTime()/Math.max(.001,scene.getTimeManager().getTimeScale())/1000;a.dt=Math.min(.2,Math.max(0,dt));a.now+=a.dt;
  if(sv.get('DefeatActive').getAsBoolean()){
   a.ui.open=false;a.ui.drag='';a.ui.pressed='';a.ui.down=game.getInputManager().isMouseButtonPressed(0);a.ui.pointer=true;
   sv.get('AudioUIConsumesClick').setBoolean(true);sv.get('AudioPanelOpen').setBoolean(false);return;
  }
  const input=game.getInputManager(),down=input.isMouseButtonPressed(0),released=!down&&a.ui.down,pressed=down&&!a.ui.down;
  const geometry=a.geometry(),mx=gdjs.evtTools.input.getCursorX(scene,'AudioUI',0),my=gdjs.evtTools.input.getCursorY(scene,'AudioUI',0),inside=r=>mx>=r.x&&mx<r.x+r.w&&my>=r.y&&my<r.y+r.h;
  if(sv.get('IndexBlocksInput').getAsBoolean()||sv.get('FusionActive').getAsBoolean()){a.ui.open=false;a.ui.drag='';}
  let consume=sv.get('DevUIConsumesClick').getAsBoolean(),key='',openSettings=false;const b=geometry.button,p=geometry.panel,k=geometry.scale,at=(x,y,w,h)=>a.local(p,k,x,y,w,h);a.ui.mx=mx;a.ui.my=my;
  if(!sv.get('IndexBlocksInput').getAsBoolean()&&!sv.get('FusionActive').getAsBoolean()){
   if(inside(b))key='Speaker';if(inside(geometry.settings))key='Settings';
   if(a.ui.open){consume=true;if(inside(at(308-36,8,28,28)))key='Close';
    for(const [i,label]of ['Master','Music','SFX','UI'].entries())if(inside(at(114,51+i*37,136,26)))key=label;
    if(inside(at(18,211,132,28)))key='MuteMusic';if(inside(at(160,211,132,28)))key='MuteSFX';
    if(pressed&&!inside(p)&&key!=='Speaker'&&key!=='Settings'){a.ui.open=false;a.ui.pressed='';consume=true;}
    if((!scene.__pauseUI||scene.__pauseUI.escapeOwner==='audio')&&gdjs.evtTools.input.wasKeyJustPressed(scene,'Escape')){a.ui.open=false;a.ui.pressed='';consume=true;}
   }
   if(inside(b)||inside(geometry.settings))consume=true;
   if(pressed&&key){a.ui.pressed=key;if(['Master','Music','SFX','UI'].includes(key))a.ui.drag=key;}
   if(a.ui.drag&&down){a.setSetting(a.ui.drag,(mx-p.x-114*k)/(136*k)*100);consume=true;}
   if(released&&a.ui.pressed){consume=true;const chosen=a.ui.pressed;
    if(chosen===key){if(chosen==='Speaker')a.ui.open=!a.ui.open;else if(chosen==='Settings')openSettings=true;else if(chosen==='Close')a.ui.open=false;else if(chosen==='MuteMusic'||chosen==='MuteSFX')a.setSetting(chosen,!a.settings[chosen]);a.play('UIClick');}
    a.ui.pressed='';a.ui.drag='';if(a.dirty)a.persist();
   }
  }
  sv.get('AudioUIConsumesClick').setBoolean(consume);sv.get('AudioPanelOpen').setBoolean(a.ui.open);a.ui.pointer=consume;
  const shop=scene.__towerShopUI;
  if(released&&!consume&&shop?.pressedCard>=0&&shop.pressedCard===shop.hovered)a.play('UIClick');
  const panel=scene.__selectedPanel;
  if(released&&!consume&&panel?.pressed==='Sell'&&panel.tower&&panel.pressedTower===panel.tower.getVariables().get('TowerId').getAsNumber()){
   const x=gdjs.evtTools.input.getCursorX(scene,'SelectedTowerUI',0),y=gdjs.evtTools.input.getCursorY(scene,'SelectedTowerUI',0);if(x>=16&&x<304&&y>=614&&y<662)a.pendingSell=panel.pressedTower;
  }
  if(pressed&&!consume&&scene.__freePlacement?.active&&!scene.getObjects('TilePlacement_Indicator')[0].isHidden()){
   const p=scene.__freePlacement,[x,y]=p.cursor(),point=scene.getLayer('').convertInverseCoords(x,y,0,[0,0]),area=shop.gameArea;
   if(point[0]>=area.left&&point[0]<area.right&&point[1]>=area.top&&point[1]<area.bottom){const valid=p.validate(p.type,x,y,{ignoreGold:true});if(!valid.valid&&valid.reason!=='ui')a.play('InvalidAction');}
  }
  a.ui.down=down;a.ui.hover=key;
  if(openSettings)scene.__pauseUI?.open();
 };
 a.draw=()=>{
  const layer=scene.getLayer('AudioUI');layer.setCameraZoom(1);layer.setCameraX(game.getGameResolutionWidth()/2);layer.setCameraY(game.getGameResolutionHeight()/2);
  for(const o of Object.values(a.objects))o.hide();const visible=!sv.get('IndexBlocksInput').getAsBoolean();layer.show(visible);if(!visible)return;
  const {button:b,panel:p,scale:k}=a.geometry(),S=a.settings,mx=a.ui.mx??-1,my=a.ui.my??-1,over=r=>mx>=r.x&&mx<r.x+r.w&&my>=r.y&&my<r.y+r.h;
  // Open/close easing (real time, unaffected by game speed).
  a.ui.anim=Math.max(0,Math.min(1,(a.ui.anim||0)+(a.ui.open?1:-1)*(a.dt||.016)/.16));const t=a.ui.anim,e=t*t*(3-2*t);
  const box=(key,name,x,y,w,h,z,color='255;255;255',opacity=255)=>{const o=a.ensure(key,name,z);o.setPosition(x,y);o.setWidth(w);o.setHeight(h);o.setColor(color);o.setOpacity(opacity);o.hide(false);return o;};
  const text=(key,value,x,y,w,size,color,opacity=255,align='left')=>{const o=a.ensure(key,'AudioText',8),cs=Math.round(size*k);o.setPosition(x,y);o.setString(value);game.__typography.native(o,cs,{width:w,wrap:true});o.setColor(color);if(!o.isBold())o.setBold(true);if(o.getTextAlignment()!==align)o.setTextAlignment(align);o.setOpacity(opacity);o.hide(false);return o;};
  // Toggle: gold octagon with the speaker emblem; dimmed with a red bar while everything is silent.
  const silent=S.Master===0||S.MuteMusic&&S.MuteSFX,hot=over(b)||a.ui.open,press=a.ui.pressed==='Speaker'&&a.ui.down&&over(b);
  const bs=press?.92:hot?1.06:1,bx=b.x+b.w*(1-bs)/2,by=b.y+b.h*(1-bs)/2;
  box('speakerFrame','UIOctagon',bx,by,b.w*bs,b.h*bs,4,hot?'255;250;236':'226;220;212');
  box('speaker','AudioSpeaker',bx+b.w*bs*.22,by+b.h*bs*.22,b.w*bs*.56,b.h*bs*.56,5,silent?'150;140;150':'255;255;255',silent?150:255);
  if(silent)box('speakerMute','AudioBlock',b.x+b.w*.18,b.y+b.h*.5-k,b.w*.64,2*k,6,'224;70;79').setAngle(-35);
  // Settings gear: the same octagon, beside the speaker. It opens the pause menu.
  const c=a.geometry().settings,cHot=over(c)||!!scene.__pauseUI?.active,cPress=a.ui.pressed==='Settings'&&a.ui.down&&over(c),cs=cPress?.92:cHot?1.06:1;
  box('gearFrame','UIOctagon',c.x+c.w*(1-cs)/2,c.y+c.h*(1-cs)/2,c.w*cs,c.h*cs,4,cHot?'255;250;236':'226;220;212');
  const gear=a.gear||(a.gear=layer.getRenderer().getRendererObject().addChild(new PIXI.Graphics()));gear.zIndex=5;gear.visible=true;
  if(!gear.__drawn){gear.__drawn=true;const pts=[];for(let i=0;i<8;i++)for(const [d,r]of [[-.27,5.6],[-.17,8],[.17,8],[.27,5.6]]){const q=i*Math.PI/4+d;pts.push(Math.cos(q)*r,Math.sin(q)*r);}
   gear.beginFill(0xe9d3a0).drawPolygon(pts).beginHole().drawCircle(0,0,2.7).endHole().endFill();}
  gear.position.set(c.x+c.w/2,c.y+c.h/2);gear.scale.set(c.w/32*cs*1.02);gear.tint=cHot?0xffffff:0xe0d6c6;gear.rotation+=((cHot?Math.PI/4:0)-gear.rotation)*Math.min(1,(a.dt||.016)*10);
  if(e<=0)return;
  const o=Math.round(255*e),dy=(1-e)*-8*k,L=(x,y,w,h)=>({x:p.x+x*k,y:p.y+y*k+dy,w:w*k,h:h*k});
  const r=L(0,0,308,276);box('popup','AudioPanel',r.x,r.y,r.w,r.h,1,'255;255;255',o);
  let q=L(18,14,200,20);text('title','AUDIO',q.x,q.y,q.w,15,'241;216;150',o);
  q=L(18,40,272,1);box('rule','AudioBlock',q.x,q.y,q.w,Math.max(1,k),2,'150;118;66',Math.round(o*.8));
  const close=L(308-36,8,28,28),closeHot=over(close);box('closeFrame','UIOctagon',close.x,close.y,close.w,close.h,4,closeHot?'255;250;236':'214;206;198',o);
  q=L(308-36+8,16,12,12);box('closeIcon','AudioIcon',q.x,q.y,q.w,q.h,5,'255;255;255',o).setAnimationName('Close');
  ['Master','Music','SFX','UI'].forEach((key,i)=>{
   const y=51+i*37,value=S[key],muted=S.Master===0&&key!=='Master'||key==='Music'&&S.MuteMusic||(key==='SFX'||key==='UI')&&S.MuteSFX,hot=over(L(114,y,136,26))||a.ui.drag===key;
   q=L(18,y+4,18,18);box('icon'+key,'AudioIcon',q.x,q.y,q.w,q.h,5,muted?'140;130;140':'255;255;255',muted?Math.round(o*.6):o).setAnimationName(key);
   q=L(42,y+6,70,16);text('label'+key,key==='UI'?'INTERFACE':key.toUpperCase(),q.x,q.y,q.w,10,muted?'140;130;150':'226;214;196',o);
   q=L(114,y+11,136,4);box('track'+key,'AudioBlock',q.x,q.y,q.w,q.h,3,'34;28;44',o);
   box('trackEdge'+key,'AudioBlock',q.x,q.y+q.h,q.w,Math.max(1,k*.6),3,'120;96;58',Math.round(o*.7));
   box('fill'+key,'AudioBlock',q.x,q.y,Math.max(1,q.w*value/100),q.h,4,muted?'96;90;104':key==='Master'?'226;188;112':'176;140;228',o);
   const hs=(hot?17:15)*k;q=L(114+136*value/100,y+13,0,0);box('knob'+key,'UISliderHandle',q.x-hs*.45,q.y-hs/2,hs*.9,hs,6,muted?'150;140;150':'255;255;255',o);
   q=L(256,y+6,44,16);text('number'+key,muted?'MUTED':value+'%',q.x,q.y,q.w,muted?8:11,muted?'232;120;120':'241;226;190',o,'right');
  });
  for(const [key,label,x]of [['MuteMusic','MUSIC',18],['MuteSFX','SFX',160]]){
   const on=S[key],r2=L(x,211,132,28),hot=over(r2),press=a.ui.pressed===key&&a.ui.down&&hot;
   box(key,'AudioButtonFrame',r2.x,r2.y,r2.w,r2.h,2,press?'190;180;172':on?(hot?'255;196;190':'236;170;164'):hot?'255;250;240':'228;222;216',o);
   q=L(x,219,132,14);text('mute'+key,(on?'UNMUTE ':'MUTE ')+label,q.x,q.y,q.w,9,on?'255;156;150':'232;214;176',o,'center');
  }
  q=L(18,250,272,14);text('saved',a.storageOK===false?'Settings for this session':'Saved on this device',q.x,q.y,q.w,8,'150;138;170',Math.round(o*.9));
 };
 a.after=()=>{
  if(a.disposed)return;
  a.install();const last=a.last,wave=sv.get('Wave').getAsNumber(),reward=sv.get('LastRewardedWave').getAsNumber(),lives=sv.get('Lives').getAsNumber(),flow=a.flowState();
  if(sv.get('PlacementCommitted').getAsBoolean()){a.preparation=true;a.play('TowerPlace');if(scene.__freePlacement?.type==='SolarPrismTower')a.play('SolarPrismPlace');if(scene.__freePlacement?.type==='GravitySpireTower')a.play('GravitySpirePlace');}
  if(a.pendingSell){if(!scene.getObjects('StarCannonTower').some(t=>t.getVariables().get('TowerId').getAsNumber()===a.pendingSell))a.play('TowerSell');a.pendingSell=0;}
  const composition=scene.__waveManager?.composition;
  if(wave>last.wave&&sv.get('WaveActive').getAsBoolean()&&composition?.wave===wave)a.play(sv.get('WaveIsMilestone').getAsBoolean()?'MilestoneWave':'WaveStart');
  if(reward>last.reward&&composition?.wave===reward&&flow!=='GAME_OVER')a.play('WaveComplete');
  if(lives<last.lives){const lost=Math.min(a.pendingBase||0,Math.ceil(last.lives-lives));a.stats.baseEvents+=lost;for(let i=0;i<lost;i++)a.play('BaseDamage');}a.pendingBase=0;
  const index=sv.get('IndexOpen').getAsBoolean(),category=scene.__unitIndex?.category||'Towers',selected=sv.get('SelectedTower').getAsNumber(),mode=sv.get('WaveMode').getAsString();
  if(!sv.get('DefeatActive').getAsBoolean()&&(index!==last.index||(index&&category!==last.category)||(mode!==last.mode&&wave===last.wave)))a.play('UIClick');
  if(selected>0&&selected!==last.selected)a.play('TowerSelect');
  if(flow!==a.flow){if(flow==='GAME_OVER'||flow==='VICTORY'){for(const v of a.voices)if(v.group==='low'){v.sound?.stop();v.end=0;}if(flow!=='VICTORY'||!scene.__missionStory?.def?.Solemn)a.play(flow==='VICTORY'?'Victory':'GameOver');}a.flow=flow;}
  const mapping={MENU:'SacredVoidTemple',PREPARATION:'AncientGalaxyAmbience',NORMAL_COMBAT:'CosmicDefense',MILESTONE_COMBAT:'VoidAwakening',GAME_OVER:'',VICTORY:''};
  // A stage may own its soundtrack (AudioConfig.LevelMusic[level id]); result screens keep the existing silence/stingers.
  // A boss theme (AudioConfig.BossMusic[boss type]) never starts with the stage: see a.bossFight. Between the start of the
  // boss wave and the fight the current stage track simply goes on; the theme fades out the moment the boss falls.
  // A story scene may name its own piece (director.song: an id, or '' for silence) while it holds the screen.
  const run=scene.__campaignRun,own=config.LevelMusic?.[run?.level?.Id],story=scene.__missionStory?.director,fight=a.bossFight(run,flow);
  const stage=own&&config.Music[own]&&flow!=='GAME_OVER'&&flow!=='VICTORY'?own:mapping[flow];
  const song=typeof story?.song==='string'&&!sv.get('DefeatActive').getAsBoolean()?story.song:fight?fight:run?.bossKilled||run?.boss?.fighting?'':run?.boss&&flow!=='GAME_OVER'&&flow!=='VICTORY'?a.desired:run?.level?.Boss&&flow==='MILESTONE_COMBAT'&&run.started.has(run.level.Waves.length)?a.desired:stage;
  if(song!==a.desired||a.unlocked&&!a.music.some(s=>s.file)&&song)a.requestMusic(song);
  a.updateMusic(a.dt||0);
  if(a.goldPending&&a.now-a.goldStarted>=.35&&a.now-a.lastGold>=.8){a.play('GoldReward');a.stats.goldBatches++;a.lastGold=a.now;a.goldPending=0;}
  a.last={wave,reward,lives,index,category,selected,mode};a.draw();
 };
 a.dispose=()=>{if(a.disposed)return;a.disposed=true;for(const s of a.music)a.release(s);for(const v of a.voices)v.sound?.stop();for(const def of Object.values(config.SFX))manager.unloadAudio(def.File,false);for(const e of scene.getObjects('Enemy'))if(e.__audioOwner===a){e.unregisterDestroyCallback(e.__audioCleanup);e.__audioOwner=null;}for(const h of a.hooks)if(h.object[h.name]===h.wrapped)h.object[h.name]=h.original;document.removeEventListener('pointerdown',a.gesture);document.removeEventListener('keydown',a.gesture);document.removeEventListener('touchstart',a.gesture);};
 if(!gdjs.__celestialAudioCallbacks){gdjs.__celestialAudioCallbacks=true;gdjs.callbacksRuntimeScenePreEvents.push(s=>s.__audio?.pre());gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__audio?.dispose());}
 // The first frame predates registration; later frames use the pre-event hook.
 a.pre();
}
if(!scene.__pauseUI?.frameBlocked)a.after();
