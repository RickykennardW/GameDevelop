// WAVE CONTROL (scene.__waveControl): the one owner of what the player chose: Auto on/off, game speed, and whether the
// next wave may be started now. The shop draws the buttons, tools/nova-wave-manager.js starts the waves.
// `WaveMode` stays the variable other systems read. It is derived here, and a value written by another owner is adopted.
const scene=runtimeScene,game=scene.getGame(),sv=scene.getVariables();
if(!scene.__waveControl){
 const yes=n=>sv.get(n).getAsBoolean(),num=n=>sv.get(n).getAsNumber();
 const w=scene.__waveControl={
  // Tunable: pause before an automatic start (game seconds), guard after every start (real seconds), waves at once.
  config:{AutoDelay:1,CallCooldown:1,MaxActiveWaves:3,Speeds:[1,2,4]},
  auto:false,speed:1,cooldown:0,mode:'Waiting',stats:{called:0}};
 const level=()=>scene.__campaignRun?.level;
 // The Prologue and the timed evacuation (1-4) own their progress: no early calls and no Auto there.
 w.normal=()=>!level()?.Prologue&&!level()?.Survival;
 w.ended=()=>yes('GameOver')||num('Lives')<=0||!!scene.__campaignRun?.finished;
 w.scripted=()=>{const m=scene.__missionStory;return!!m&&(!!m.modal?.()||!!m.talk&&!!m.d?.root.visible);};
 // Waves that were started and are not resolved yet.
 w.active=()=>{const m=scene.__waveManager;return!m||!yes('WaveActive')?0:m.earlier.length+(m.done?0:1);};
 // What the Play button is right now: {id, enabled}. Ids: play, next, limit, boss, story, final, survival, ended.
 w.state=()=>{
  const run=scene.__campaignRun,L=level(),wave=num('Wave'),max=num('MaximumWave')||45,state=(id,enabled=false)=>({id,enabled});
  if(yes('GameOver')||num('Lives')<=0)return state('ended');
  if(L?.Prologue)return state('play',!yes('WaveActive')&&wave<max);
  if(L?.Survival)return wave<1?state('play',run.canStart(1)):state('survival');
  if(wave>=max)return state('final');
  if(!yes('WaveActive'))return state('play',!run||run.canStart(wave+1));
  if(L?.Waves[wave]?.Boss)return state('boss');          // a boss enters a cleared field, so his scripted arrival stays intact
  if(w.scripted()||run&&!run.canStart(wave+1))return state('story');
  if(w.active()>=w.config.MaxActiveWaves)return state('limit');
  return state('next',w.cooldown<=0);
 };
 w.sync=()=>{
  if(scene.__pauseUI?.frameBlocked)return;
  const mode=sv.get('WaveMode').getAsString();
  if(mode!==w.mode){w.auto=mode==='Auto'||mode==='AutoFast';w.speed=mode==='ManualFast'||mode==='AutoFast'?2:1;}
  if(w.auto&&(w.ended()||!w.normal()))w.auto=false;
  w.mode=w.auto?w.speed>1?'AutoFast':'Auto':w.speed>1?'ManualFast':yes('WaveActive')?'Manual':'Waiting';
  if(mode!==w.mode)sv.get('WaveMode').setString(w.mode);
  const time=scene.getTimeManager(),scale=scene.__resolveSimulationSpeed();
  if(time.getTimeScale()!==scale)time.setTimeScale(scale);
 };
 const clicked=()=>{w.sync();const a=scene.__audio;if(a){a.play('UIClick');a.last.mode=w.mode;}return true;};
 w.setSpeed=value=>{if(!w.config.Speeds.includes(value))return false;if(scene.__devCheats)scene.__devCheats.speed=null;w.speed=value;return clicked();};
 w.cycleSpeed=()=>{const s=w.config.Speeds;return w.setSpeed(s[(s.indexOf(w.speed)+1)%s.length]);};
 w.setAuto=value=>{if(w.ended()||!w.normal())return false;w.auto=!!value;return clicked();};
 // Fusion, dialogue and the Developer panel override the chosen speed only while they last.
 scene.__resolveSimulationSpeed=()=>{
  const story=scene.__missionStory,d=scene.__devCheats;
  if(d&&d.speed!==null&&!d.enabled())d.speed=null;
  if(story?.modal()||story?.d?.root.visible||scene.__prologue?.modal?.()||yes('GameOver'))return 1;
  if(scene.__fusion?.active)return scene.__fusion.config.FusionTimeScale;
  return d?.speed??w.speed;
 };
 // 4x runs as two regular updates per drawn frame, each as long as one 2x update, so shots and collisions keep the
 // precision of 2x. The Developer speeds (5x, 10x) keep their finer steps.
 const nativeStep=scene.renderAndStep;
 scene.renderAndStep=function(elapsed,options){
  const time=this.getTimeManager(),pause=this.__pauseUI,blocked=()=>pause?.active||pause?.frameBlocked,speed=this.__resolveSimulationSpeed();
  if(!blocked())time.setTimeScale(speed);
  if(speed<4||blocked()||!Number.isFinite(elapsed)||elapsed<=0)return nativeStep.call(this,elapsed,options);
  // Like TimeManager, cap catch-up to the project minimum framerate.
  let remaining=Math.min(elapsed,1000/game.getMinimalFramerate());
  const even=remaining/Math.ceil(remaining*speed/33.4);
  while(remaining>1e-7){
   const next=this.__resolveSimulationSpeed();
   if(!blocked())time.setTimeScale(next);
   const limit=blocked()||next<4?remaining:next>=5?1000/(60*next):even*speed/next;
   const part=Math.min(remaining,limit+1e-9);
   remaining-=part;
   const last=remaining<=1e-7;
   if(nativeStep.call(this,part,last?options:{...options,skipDrawing:true})){
    if(!last&&!options?.skipDrawing)this.render(options);
    return true;
   }
   if(!last)game.getInputManager().onFrameEnded();
  }
  return false;
 };
}
scene.__waveControl.sync();
