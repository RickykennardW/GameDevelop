// JOKER, THE FINAL CONDUCTOR: Chapter 5 final boss (user, 2026-12-10). Data: scene variable JokerConfig (tools/build-joker.py
// from tools/joker-config.json); HP / armour / speed / reward come from the Chapter 5 Boss block of tools/campaign-config.json.
// Like Jack, Queen, King and Ace he is a native Enemy (route, Health, hitbox, Gold, leaks) claimed through the Void Golem owner.
// THE CONDUCTOR'S REPERTOIRE: four floating cards, one per Card Archon. Before every ability one card leaves the orbit, rises
// over his head, turns face up (its symbol and colour show) and his aura takes that colour; then he casts. The abilities are
// NOT copies: each card runs through the Archon's own runtime with that Archon's values, effects and sounds:
//  JACK  Royal Reinforcement   tools/jack-runtime.js  (portalSpot / openPortal / spawnTroop / closePortal: Vanguard Squires on
//                              the route, counted by the wave, at most MaxSummoned summoned troops alive)
//  QUEEN Sovereign Benediction tools/queen-runtime.js (pulse: heal capped at max HP, Royal Armor refreshed never stacked, no revive)
//  KING  Root Dominion         tools/king-runtime.js  (pick / erupt: roots stun towers, capped, released on time, sold = dropped)
//  ACE   Frost Catastrophe     tools/ace-runtime.js   (pick / release: Hailstorm slow or Ice Rain freeze with the five-click break)
// SCHEDULER: a shuffled deck of the four categories (every category appears once per deck), never the same category twice in
// a row, each ability on its own cooldown (scaled per phase, never under its minimum), a global recovery between sequences
// (8 / 6 / 4.5 s by phase, never removed), retries when nothing is castable. From Phase II a cast may be followed by a second,
// sequential card from a fixed list of combinations (Jack+Queen, King+Hailstorm, Jack+Ace), never simultaneous.
// HARD CONTROL: Root Binding and Ice Rain never pick a tower that is stunned or frozen, nor one released less than
// HardControlGrace s ago, and together never disable every tower on the map (King and Ace also refuse a second hard disable
// at landing time). Hailstorm only picks towers free of hard control.
// PHASES by HP: I The Orchestrator (100-70%), II The Unraveling (70-30%: corrupted sprite set, faster orbit, combos),
// III The Final Act (<30%: chest erupts, larger aura, fastest rotation). A transition never interrupts a cast: it waits for the
// current card to resolve, never resets HP, and the pending combo is dropped.
// Boss intro: silence, energy drawn in, four Archon cards appear and turn, a purple portal opens, Joker rises, the cards take
// their orbit, he raises the scepter, four colours fold into one purple shockwave, title card.
const scene=runtimeScene,sv=scene.getVariables();
let jk=scene.__joker;
if(!jk&&sv.has('JokerConfig')){
 const C=sv.get('JokerConfig').toJSObject(),P=C.Repertoire,IM=scene.getGame().getImageManager();
 const hex=s=>parseInt(String(s).replace('#',''),16),COL={purple:hex(C.Colors.Purple),magenta:hex(C.Colors.Magenta),gold:hex(C.Colors.Gold),ivory:hex(C.Colors.Ivory),deep:hex(C.Colors.Deep)};
 const CATS=['Jack','Queen','King','Ace'],CARD={};for(const k of CATS)CARD[k]={...C.Cards[k],color:hex(C.Cards[k].Color)};
 jk=scene.__joker={config:C,now:0,actors:new Map(),textures:new Map(),fx:[],parts:[],intro:null,hardSeen:new Map(),
  stats:{casts:{Jack:0,Queen:0,King:0,Hail:0,Rain:0},sequence:[],combos:0,comboPairs:[],transitions:0,stageAt:[],intros:0,sounds:{},blocked:0,summoned:0,maxSummoned:0,
   repeats:0,hardOverlap:0,allDisabled:0,lastTargets:[],selects:0,reveals:0,cancelled:0,gapViolations:0,minGap:1e9}};
 const alive=e=>scene.getObjects('Enemy').includes(e)&&!e.getBehavior('Health').IsDead()&&!e.getVariables().get('PathFinished').getAsBoolean();
 const play=key=>{jk.stats.sounds[key]=(jk.stats.sounds[key]||0)+1;scene.__audio?.play(key);};
 const center=t=>scene.__freePlacement?.center?scene.__freePlacement.center(t):[t.getCenterXInScene(),t.getCenterYInScene()];
 const J=()=>scene.__jack,Q=()=>scene.__queen,K=()=>scene.__king,A=()=>scene.__ace;
 jk.has=e=>e.getVariables().get('EnemyType').getAsString()===C.Type;
 jk.towers=()=>scene.__freePlacement?.towers?scene.__freePlacement.towers():[];
 jk.towerAlive=t=>!!t&&scene.getObjects(t.getName()).includes(t)&&!t.isHidden();
 // ---------------------------------------------------------------- hard-control bookkeeping
 jk.hard=t=>!!(K()?.stunned(t)||A()?.frozen(t));
 jk.recent=t=>jk.now-(jk.hardSeen.get(t.getUniqueId())??-1e9)<P.HardControlGrace;
 jk.disabled=()=>jk.towers().filter(t=>jk.towerAlive(t)&&jk.hard(t)).length;
 jk.stage=st=>P.Phases[st.stage];
 jk.cooldown=(st,ab)=>Math.max(P.MinimumCooldowns[ab],P.Cooldowns[ab]*jk.stage(st).CooldownScale);
 jk.ready=(st,ab)=>jk.now+1e-8>=(st.cool[ab]||0);
 // ---------------------------------------------------------------- what each card can do right now (null = not castable)
 jk.plan=(e,st,ab,avoid)=>{
  const ph=jk.stage(st),all=jk.towers().filter(jk.towerAlive).length,room=Math.max(0,all-1-jk.disabled()),skip=t=>!!avoid?.has(t.getUniqueId());
  if(ab==='Jack'){const j=J();if(!j)return null;const S=j.config.Summon,free=Math.min(P.MaxSummoned,S.MaxActive)-j.activeTroops();if(free<=0)return null;
   const n=ph.Summon[0]+Math.floor(Math.random()*(ph.Summon[1]-ph.Summon[0]+1));return{count:Math.max(1,Math.min(n,free,S.EmergeTimes.length))};}
  if(ab==='Queen'){const q=Q();if(!q)return null;const t=q.targets(e);return t.length?{targets:t}:null;}
  if(ab==='King'){const k=K();if(!k||room<=0)return null;const T=k.config.RootBinding;
   const t=k.pick(e,{radius:T.Radius*ph.RadiusScale,exclude:t=>jk.hard(t)||jk.recent(t)||skip(t),cap:room});return t.length?{targets:t}:null;}
  const a=A();if(!a)return null;const T=ab==='Rain'?a.config.IceRain:a.config.Hailstorm,RT={...T,Radius:T.Radius*ph.RadiusScale};
  if(ab==='Rain'){if(room<=0)return null;const t=a.pick(e,RT,a.lastRain,room,t=>jk.hard(t)||jk.recent(t)||skip(t));return t.length?{targets:t}:null;}
  const t=a.pick(e,RT,a.lastHail,T.MaxTowers,t=>jk.hard(t)||skip(t));return t.length?{targets:t}:null;
 };
 jk.option=(e,st,cat,avoid,only)=>{
  const order=only?[only]:cat==='Ace'?(st.aceNext==='Rain'?['Rain','Hail']:['Hail','Rain']):[cat];
  for(const ab of order){if(!jk.ready(st,ab))continue;const plan=jk.plan(e,st,ab,avoid);if(plan)return{cat,ab,...plan};}
  return null;
 };
 // the deck: each category once per shuffle, never the one just played
 jk.draw=(e,st)=>{
  const shuffle=()=>{const d=[...CATS];for(let i=d.length-1;i>0;i--){const r=Math.floor(Math.random()*(i+1));[d[i],d[r]]=[d[r],d[i]];}return d;};
  // the deck is played out first; when nothing left in it can be cast now (a Queen card with no wounded troop, say), a fresh
  // shuffled deck is dealt, so one stuck card never locks the rotation into two categories
  for(let pass=0;pass<2;pass++){
   if(!st.deck.length||pass)st.deck=shuffle();
   for(const cat of st.deck){if(cat===st.lastCat)continue;const o=jk.option(e,st,cat);if(o){st.deck=st.deck.filter(c=>c!==cat);return o;}}
  }
  return null;
 };
 jk.combo=(e,st,first)=>{
  for(const [a,b] of P.Combos){if(a!==first.cat)continue;const ace=b==='Hail'||b==='Rain',cat=ace?'Ace':b;   // a combo may name the Ace card (either ability) or one of its two abilities
   const o=jk.option(e,st,cat,new Set((first.targets||[]).map(t=>t.getUniqueId())),ace?b:null);if(o){o.combo=true;st.deck=st.deck.filter(c=>c!==cat);return o;}}
  return null;
 };
 // ---------------------------------------------------------------- native enemy owner
 jk.ensure=e=>{
  if(e.__jokerUid===e.getUniqueId())return e.__jokerState;
  const id=e.getUniqueId(),v=e.getVariables(),h=e.getBehavior('Health'),cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;
  e.setAnimationName('JokerIdle_'+(v.get('Facing').getAsString()||'Right'));e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAngle(0);e.flipX(false);e.setOpacity(0);
  const st=e.__jokerState={id,phase:'walk',phaseStart:jk.now,next:jk.now+P.FirstDelay,stage:0,pending:-1,dying:false,deathStart:0,hitUntil:0,lastHP:h.Health(),casting:false,castStart:0,
   mode:'Idle',modeStart:jk.now,direction:v.get('Facing').getAsString()||'Right',introUntil:0,introPose:0,hold:null,lastFrame:-1,deck:[],lastCat:'',aceNext:'Hail',cool:{},seq:null,queued:null,
   seed:(Math.imul(id+29,2654435761)>>>0)||1,orbit:0,flight:null,lastEnd:-1e9,lastFloat:0,banner:null,spawned:0};
  e.__jokerUid=id;jk.actors.set(id,e);
  const cleanup=()=>{jk.actors.delete(id);jk.cancel(st);e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  v.get('EnemyState').setString('Moving');v.get('IsCasting').setBoolean(false);v.get('SkillCooldown').setNumber(P.FirstDelay);v.get('SkillCastTimer').setNumber(0);
  return st;
 };
 jk.hold=(e,st)=>{const v=e.getVariables();if(!st.hold)st.hold={x:e.getX(),y:e.getY(),waypoint:v.get('Waypoint').getAsNumber(),facing:v.get('Facing').getAsString()||'Right'};
  e.setPosition(st.hold.x,st.hold.y);v.get('Waypoint').setNumber(st.hold.waypoint);v.get('Facing').setString(st.hold.facing);v.get('IsMoving').setBoolean(false);};
 jk.casterAlive=e=>alive(e)&&!e.__jokerState?.dying;
 jk.cancel=st=>{const s=st.seq;if(s?.rec?.portal&&!s.rec.portal.closing){J()?.closePortal(s.rec,true);jk.stats.cancelled++;}st.seq=null;st.queued=null;};
 // ---------------------------------------------------------------- the sequence: select -> prep -> cast -> recover (-> link -> select)
 jk.select=(e,st,o)=>{
  st.seq=o;o.start=jk.now;st.phase='select';st.phaseStart=jk.now;st.casting=true;st.castStart=jk.now;st.hold=null;jk.hold(e,st);jk.stats.selects++;
  if(st.lastEnd>-1e8&&!o.combo){const gap=jk.now-st.lastEnd;jk.stats.minGap=Math.min(jk.stats.minGap,gap);if(gap+1e-6<jk.stage(st).Recovery)jk.stats.gapViolations++;}
  const v=e.getVariables();v.get('IsCasting').setBoolean(true);v.get('EnemyState').setString('Casting');v.get('SkillAppliedThisCast').setBoolean(false);
  st.flight={cat:o.cat,start:jk.now};play('JokerCardSelect');
 };
 jk.prep=(e,st)=>{
  const o=st.seq,ph=jk.stage(st);st.phase='prep';st.phaseStart=jk.now;o.prepLen=ph.Prep*(o.combo?P.ComboPrepScale:1);jk.stats.reveals++;
  play('JokerCardReveal');play('JokerTo'+o.cat);play('JokerCharge');
  // re-check the plan at reveal: towers sold or disabled in the meantime are dropped, nothing is invented
  if(o.targets)o.targets=o.targets.filter(t=>jk.towerAlive(t)&&(o.ab==='Hail'||!jk.hard(t)));
  jk.stats.lastTargets=(o.targets||[]).map(t=>t.getUniqueId());
  if(o.ab==='Jack'){const j=J();o.rec={id:st.id,seed:st.seed,hold:{facing:st.hold?.facing||'Right'},planned:o.count,spawned:0,portal:null,spot:j.portalSpot(e)};
   j.fx.push({kind:'circle',x:o.rec.spot.x,y:o.rec.spot.y,start:j.now,life:o.prepLen+P.CastDurations.Jack,owner:-st.id});play('JackCharge');}
  else if(o.ab==='Queen'){const q=Q();q.fx.push({kind:'circle',ref:e,id:e.getUniqueId(),start:q.now,life:o.prepLen+P.CastDurations.Queen});play('QueenScepter');play('QueenCharge');}
  else if(o.ab==='King'){const k=K();k.fx.push({kind:'rune',ref:e,id:e.getUniqueId(),start:k.now,life:o.prepLen+P.CastDurations.King});play('KingCharge');play('KingSwing');}
  else{play(o.ab==='Rain'?'AceRainCharge':'AceHailCharge');play('AceSwing');}
 };
 jk.release=(e,st)=>{
  const o=st.seq,big=st.stage>=2;st.phase='cast';st.phaseStart=jk.now;jk.stats.casts[o.ab]++;jk.stats.sequence.push(o.ab);play('JokerCast');
  e.getVariables().get('SkillAppliedThisCast').setBoolean(true);if(o.ab==='Hail'||o.ab==='Rain')st.aceNext=o.ab==='Rain'?'Hail':'Rain';
  jk.fx.push({kind:'fling',cat:o.cat,x:e.getCenterXInScene(),y:e.getCenterYInScene()-150,start:jk.now,life:.5});
  if(o.ab==='Jack')J().openPortal(o.rec);
  else if(o.ab==='Queen')Q().pulse(e,{releaseCount:0,empowered:big});
  else if(o.ab==='King')K().erupt(e,{id:-st.id,targets:o.targets,empowered:big,releaseCount:0,ownerAlive:()=>jk.casterAlive(e)});
  else A().release(e,{kind:o.ab==='Rain'?'rain':'hail',targets:o.targets,empowered:big});
 };
 jk.finish=(e,st)=>{
  const o=st.seq,v=e.getVariables();st.cool[o.ab]=jk.now+jk.cooldown(st,o.ab);if(o.cat===st.lastCat)jk.stats.repeats++;st.lastCat=o.cat;st.seq=null;st.flight=null;play('JokerCardShuffle');
  const ph=jk.stage(st);let next=null;
  if(!o.combo&&st.pending<0&&ph.ComboChance>0&&Math.random()<ph.ComboChance)next=jk.combo(e,st,o);
  if(next){st.queued=next;st.phase='link';st.phaseStart=jk.now;jk.stats.combos++;jk.stats.comboPairs.push(o.ab+'+'+next.ab);return;}
  st.phase='walk';st.phaseStart=jk.now;st.casting=false;st.hold=null;st.lastEnd=jk.now;st.next=jk.now+ph.Recovery;v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Moving');
 };
 jk.transition=(e,st)=>{
  st.stage=st.pending;st.pending=-1;st.queued=null;st.phase='transition';st.phaseStart=jk.now;st.casting=true;st.hold=null;jk.hold(e,st);jk.stats.transitions++;
  const h=e.getBehavior('Health');jk.stats.stageAt.push({stage:st.stage,ratio:+(h.Health()/h.MaxHealth()).toFixed(3),hp:Math.round(h.Health())});
  play(st.stage>=2?'JokerFinalAct':'JokerPhase');st.banner={text:P.Phases[st.stage].Name,start:jk.now};
  jk.fx.push({kind:'phase',x:e.getCenterXInScene(),y:e.getCenterYInScene(),start:jk.now,life:P.TransitionDuration,stage:st.stage});
  for(let n=0;n<(st.stage>=2?60:36);n++)jk.spark(e.getCenterXInScene(),e.getCenterYInScene()-60,n%5===4?COL.gold:n%2?COL.magenta:COL.purple,160);
 };
 jk.beforeMove=e=>{
  const st=jk.ensure(e),v=e.getVariables();
  if(v.get('PathFinished').getAsBoolean()||v.get('Waypoint').getAsNumber()>=sv.get('MonsterPathPointCount').getAsNumber()){
   jk.cancel(st);st.casting=false;v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('ReachedBase');v.get('PathFinished').setBoolean(true);return false;}
  if(sv.get('GameOver').getAsBoolean()||st.dying)return false;
  if(jk.now<st.introUntil){jk.hold(e,st);return false;}
  if(st.phase==='walk'){
   st.hold=null;v.get('SkillCooldown').setNumber(Math.max(0,st.next-jk.now));
   if(st.pending>=0){jk.transition(e,st);return false;}
   if(jk.now+1e-8>=st.next){const o=jk.draw(e,st);if(o){jk.select(e,st,o);return false;}st.next=jk.now+P.RetryDelay;jk.stats.blocked++;}
   v.get('EnemyState').setString('Moving');return true;
  }
  jk.hold(e,st);v.get('SkillCastTimer').setNumber(jk.now-st.castStart);return false;
 };
 jk.update=()=>{
  for(const t of jk.towers())if(jk.towerAlive(t)&&jk.hard(t))jk.hardSeen.set(t.getUniqueId(),jk.now);
  {const all=jk.towers().filter(jk.towerAlive),d=all.filter(jk.hard).length;if(all.length>1&&d>=all.length)jk.stats.allDisabled++;for(const t of all)if(K()?.stunned(t)&&A()?.frozen(t))jk.stats.hardOverlap++;}
  for(const e of jk.actors.values()){
   const st=e.__jokerState;if(st.dying||!alive(e))continue;const age=jk.now-st.phaseStart,h=e.getBehavior('Health'),ratio=h.Health()/h.MaxHealth();
   let want=0;P.Phases.forEach((p,i)=>{if(i&&ratio<=p.Threshold+1e-9)want=i;});if(want>st.stage&&want>st.pending)st.pending=want;
   if(st.pending>=0&&st.phase==='link'){st.queued=null;st.phase='walk';st.phaseStart=jk.now;st.lastEnd=jk.now;}   // a phase change drops the pending combo
   const o=st.seq;
   if(st.phase==='select'&&age+1e-8>=P.SelectDuration)jk.prep(e,st);
   else if(st.phase==='prep'&&age+1e-8>=o.prepLen)jk.release(e,st);
   else if(st.phase==='cast'){
    if(o.ab==='Jack'){const j=J(),S=j.config.Summon,r=o.rec;while(r.spawned<r.planned&&age+1e-8>=S.EmergeTimes[r.spawned]){j.spawnTroop(r,r.spawned);r.spawned++;jk.stats.summoned++;}
     jk.stats.maxSummoned=Math.max(jk.stats.maxSummoned,j.activeTroops());}
    if(age+1e-8>=P.CastDurations[o.ab]){if(o.ab==='Jack')J().closePortal(o.rec);st.phase='recover';st.phaseStart=jk.now;}
   }
   else if(st.phase==='recover'&&age+1e-8>=P.RecoverDuration)jk.finish(e,st);
   else if(st.phase==='link'&&age+1e-8>=P.ComboGap){const q=st.queued;st.queued=null;const fresh=q&&jk.option(e,st,q.cat,new Set((q.targets||[]).filter(t=>!jk.towerAlive(t)).map(t=>t.getUniqueId())),q.ab);
    if(fresh&&fresh.ab===q.ab){fresh.combo=true;jk.select(e,st,fresh);}else{st.phase='walk';st.phaseStart=jk.now;st.casting=false;st.hold=null;st.lastEnd=jk.now;st.next=jk.now+jk.stage(st).Recovery;}}
   else if(st.phase==='transition'&&age+1e-8>=P.TransitionDuration){st.phase='walk';st.phaseStart=jk.now;st.casting=false;st.hold=null;st.lastEnd=jk.now;st.next=jk.now+jk.stage(st).Recovery*.5;
    const v=e.getVariables();v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Moving');}
  }
 };
 jk.setAnimation=(e,requested)=>{
  const st=jk.ensure(e),v=e.getVariables(),dir=st.hold?.facing||v.get('Facing').getAsString()||'Right',ab=st.seq?.ab;
  const mode=st.dying?'Death':st.phase==='transition'?'Transition':st.phase==='select'||st.phase==='link'?'Cards':st.phase==='prep'?ab+'Prep':st.phase==='cast'?'Cast':st.phase==='recover'?'Recover':
   jk.now<st.introPose?'Cast':jk.now<st.hitUntil?'Hit':(requested||'').includes('Move')?'Move':'Idle',name='Joker'+mode+'_'+dir;
  if(e.getAnimationName()!==name){const cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;e.setAnimationName(name);e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAnimationFrame(0);e.setAnimationElapsedTime(0);e.playAnimation();}
  if(st.mode!==mode){st.mode=mode;st.modeStart=jk.now;}st.direction=dir;
 };
 jk.beginDeath=e=>{
  const st=jk.ensure(e);if(st.dying)return;jk.cancel(st);st.dying=true;st.deathStart=jk.now;st.casting=false;st.hitUntil=0;st.flight=null;
  const v=e.getVariables();v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Dying');v.get('IsMoving').setBoolean(false);jk.setAnimation(e,'Death');
  const x=e.getCenterXInScene(),y=e.getCenterYInScene();jk.fx.push({kind:'scatter',x,y:y-70,start:jk.now,life:1.6,orbit:st.orbit});jk.fx.push({kind:'flash',x,y:y-40,start:jk.now,life:.9,size:150});
  for(let n=0;n<50;n++)jk.spark(x,y-50,[COL.purple,COL.magenta,CARD.Jack.color,CARD.Queen.color,CARD.King.color,CARD.Ace.color][n%6],140);play('JokerDeath');
 };
 jk.postCombat=()=>{};
 // ---------------------------------------------------------------- boss integration (tools/campaign-game-runtime.js)
 jk.bossSpawned=(e,boss)=>{const st=jk.ensure(e);st.lastHP=boss.HP;st.next=jk.now+P.FirstDelay+C.Intro.Duration;jk.startIntro(e);};
 jk.startIntro=e=>{const st=jk.ensure(e);st.introUntil=jk.now+C.Intro.Duration;jk.intro={id:st.id,e,start:jk.now,x:e.getCenterXInScene(),y:e.getCenterYInScene(),wave:false,raised:false,portal:false};jk.stats.intros++;play('JokerAppear');};
 jk.phaseName=e=>{const st=e.__jokerState;return st?P.Phases[st.stage].Name:'';};
 jk.selected=e=>{const st=e.__jokerState;return st?.seq&&st.phase!=='select'?st.seq:null;};
 const count=f=>jk.towers().filter(t=>jk.towerAlive(t)&&f(t)).length;
 jk.hint=e=>{const st=e.__jokerState;if(!st)return '';if(jk.now<st.introUntil)return 'THE FINAL CONDUCTOR TAKES THE STAGE';
  if(st.phase==='transition')return P.Phases[st.stage].Name;
  if(st.phase==='select')return 'A CARD IS DRAWN';
  if(st.seq&&['prep','cast','recover'].includes(st.phase))return CARD[st.seq.cat].Title+(st.seq.ab==='Hail'?': HAILSTORM':st.seq.ab==='Rain'?': ICE RAIN':'')+' - CASTING';
  const f=count(t=>A()?.frozen(t));if(f)return f+' FROZEN - CLICK TO BREAK ICE';const b=count(t=>K()?.stunned(t));if(b)return b+' TOWERS BOUND';
  if(st.phase==='link')return 'THE NEXT CARD FOLLOWS';
  return 'NEXT CARD IN '+Math.max(0,Math.ceil(st.next-jk.now))+' S';};
 jk.portraitTexture=()=>IM.getPIXITexture(C.Portrait);
 // ---------------------------------------------------------------- drawing
 jk.texture=(set,dir,mode,frame)=>{
  const views=set?C.ViewsCorrupt:C.Views,view=views[dir],key=set+':'+dir+':'+mode+':'+frame;if(jk.textures.has(key))return jk.textures.get(key);
  const row=C.Modes.indexOf(mode),base=set?jk.image(view.Image):IM.getPIXITexture(view.Image);if(!base||!base.valid)return set?jk.texture(0,dir,mode,frame):base;
  const t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*view.CellWidth,row*view.CellHeight,view.CellWidth,view.CellHeight));jk.textures.set(key,t);return t;
 };
 // the corrupted sheets and the card strip are not object animations: they load on first use (checked first, nothing logs)
 jk.image=img=>{const r=IM._getImageResource?.(img);if(!r)return null;const t=IM._loadedTextures.get(r);if(t)return t.valid&&!t.destroyed&&t.baseTexture?.valid?t:null;const n=IM.getOrLoadPIXITexture(img);return n&&n!==IM._invalidTexture&&n.valid&&n.baseTexture?.valid?n:null;};
 jk.card=frame=>{const key='card:'+frame;if(jk.textures.has(key))return jk.textures.get(key);const base=jk.image(C.CardStrip.Image);if(!base)return PIXI.Texture.EMPTY;
  const w=C.CardStrip.FrameWidth,h=C.CardStrip.FrameHeight,t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*w,0,w,h));jk.textures.set(key,t);return t;};
 jk.rig=e=>{
  let rig=e.__jokerRig;const id=e.getUniqueId();
  if(!rig||rig.id!==id||rig.container.destroyed){
   if(rig&&!rig.container.destroyed)rig.container.destroy({children:true,texture:false,baseTexture:false});
   const container=new PIXI.Container(),shadow=new PIXI.Graphics(),back=new PIXI.Container(),body=new PIXI.Sprite(),front=new PIXI.Container();container.addChild(shadow,back,body,front);
   rig=e.__jokerRig={id,container,body,shadow,back,front,cards:CATS.map(()=>{const s=new PIXI.Sprite();s.anchor.set(.5);return s;})};
   const cleanup=()=>{if(!container.destroyed)container.destroy({children:true,texture:false,baseTexture:false});e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  }
  const layer=scene.getLayer(e.getLayer()).getRenderer().getRendererObject();if(rig.container.parent!==layer){layer.sortableChildren=true;layer.addChild(rig.container);}
  rig.container.zIndex=e.getZOrder()+.25;rig.container.position.set(e.getCenterXInScene(),e.getCenterYInScene());rig.container.scale.set(scene.__worldStyle?.enemyVisualMultiplier||1);rig.container.visible=!e.isHidden();return rig;
 };
 jk.spark=(x,y,color,speed)=>{const q=Math.random()*Math.PI*2,sp=speed*(.35+Math.random()*.65);jk.parts.push({x,y,vx:Math.cos(q)*sp,vy:Math.sin(q)*sp*.6-speed*.25,age:0,life:.4+Math.random()*.55,size:1+Math.random()*2,color});};
 jk.gfx=()=>{jk.image(C.CardStrip.Image);if(C.ViewsCorrupt)for(const d in C.ViewsCorrupt)jk.image(C.ViewsCorrupt[d].Image);
  if(jk.g&&!jk.g.destroyed)return;const root=scene.getLayer('').getRenderer().getRendererObject();root.sortableChildren=true;
  jk.ground=new PIXI.Graphics();jk.ground.zIndex=6;jk.g=new PIXI.Graphics();jk.g.zIndex=28500;jk.add=new PIXI.Graphics();jk.add.blendMode=PIXI.BLEND_MODES.ADD;jk.add.zIndex=28501;
  jk.shade=new PIXI.Graphics();jk.shade.zIndex=29000;jk.over=new PIXI.Container();jk.over.zIndex=29550;jk.top=new PIXI.Graphics();jk.top.blendMode=PIXI.BLEND_MODES.ADD;jk.top.zIndex=29600;
  root.addChild(jk.ground,jk.g,jk.add,jk.shade,jk.over,jk.top);jk.pool=[];
 };
 const diamond=(g,x,y,w,h,color,alpha)=>g.beginFill(color,alpha).drawPolygon([x,y-h,x+w,y,x,y+h,x-w,y]).endFill();
 const dashed=(g,x,y,rx,ry,color,alpha,width,spin)=>{g.lineStyle(width,color,alpha);const n=44;for(let i=0;i<n;i+=2){const a0=spin+i/n*Math.PI*2,a1=spin+(i+1)/n*Math.PI*2;g.moveTo(x+Math.cos(a0)*rx,y+Math.sin(a0)*ry).lineTo(x+Math.cos(a1)*rx,y+Math.sin(a1)*ry);}g.lineStyle(0);};
 const circle=(g,x,y,r,spin,a,col)=>{ // royal magic circle: gold ring, purple ring, card diamonds, the colour of the drawn card
  g.lineStyle(2,COL.gold,.75*a).drawEllipse(x,y,r,r*.5).lineStyle(1.4,COL.purple,.8*a).drawEllipse(x,y,r*.78,r*.39).lineStyle(1,col,.7*a).drawEllipse(x,y,r*.56,r*.28).lineStyle(0);
  for(let i=0;i<8;i++){const t=spin+i*Math.PI/4;diamond(g,x+Math.cos(t)*r*.9,y+Math.sin(t)*r*.45,3,5,i%2?COL.gold:col,.75*a);}
  g.beginFill(COL.deep,.25*a).drawEllipse(x,y,r*.7,r*.35).endFill();
 };
 jk.sprite=(tex,x,y,sx,sy,alpha,rot=0,tint=0xffffff)=>{let s=jk.pool[jk.poolUsed++];if(!s){s=new PIXI.Sprite();s.anchor.set(.5);jk.pool.push(s);jk.over.addChild(s);}s.visible=true;s.texture=tex;s.position.set(x,y);s.scale.set(sx,sy);s.alpha=alpha;s.rotation=rot;s.tint=tint;return s;};
 jk.render=()=>{
  jk.gfx();const dt=Math.min(.05,gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene)),paused=sv.get('CampaignCombatPaused').getAsBoolean()||(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean()),fdt=paused?0:dt;
  const g=jk.g,ad=jk.add,gr=jk.ground,top=jk.top;g.clear();ad.clear();gr.clear();jk.shade.clear();top.clear();jk.poolUsed=0;
  const CS=C.CardStrip,cardScale=.2;
  for(const e of jk.actors.values()){
   const st=e.__jokerState,h=e.getBehavior('Health'),hp=h.Health();
   if(hp<st.lastHP&&hp>0){st.hitUntil=jk.now+C.HitDuration;play('JokerHit');}st.lastHP=hp;
   if(st.dying&&jk.now-st.deathStart+1e-8>=C.DeathDuration){e.deleteFromScene();continue;}
   if(!st.dying)jk.setAnimation(e,e.getVariables().get('IsMoving').getAsBoolean()?'Move':'Idle');
   const mode=st.mode,o=st.seq,period={Idle:C.IdleDuration,Move:C.MoveDuration,Cards:.8,Cast:.6,Transition:.8,Recover:P.RecoverDuration,Hit:C.HitDuration,Death:C.DeathDuration}[mode]??(o?.prepLen||1.3);
   const age=mode==='Death'?jk.now-st.deathStart:mode.endsWith('Prep')||mode==='Recover'?jk.now-st.phaseStart:jk.now-st.modeStart;
   const frame=Math.min(C.Views.Down.Columns-1,Math.floor((['Idle','Move','Cards','Cast','Transition'].includes(mode)?age%period:Math.max(0,age))/period*C.Views.Down.Columns));e.setAnimationFrame(frame);e.setOpacity(0);
   if(mode==='Move'&&jk.now-st.lastFloat>2.6){st.lastFloat=jk.now;play('JokerFloat');}
   const rig=jk.rig(e),set=st.stage>=1&&!!C.ViewsCorrupt?1:0,view=(set?C.ViewsCorrupt:C.Views)[st.direction]||C.Views.Right,cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),bob=st.dying?0:2.5*Math.sin(jk.now*1.7+st.id);
   rig.body.texture=jk.texture(set,st.direction,mode,frame);rig.body.anchor.set(view.Anchor[0],view.Anchor[1]);rig.body.scale.set(C.PixelScale/(scene.__worldStyle?.enemyVisualMultiplier||1));
   rig.shadow.clear().beginFill(0x000000,.26).drawEllipse(0,14,30-bob,10).endFill();
   let tint=jk.now<st.hitUntil?0xf0d8ff:0xffffff,alpha=st.dying?Math.max(0,1-Math.max(0,jk.now-st.deathStart-C.DeathDuration*.55)/(C.DeathDuration*.45)):1,rise=0,cardsShown=!st.dying;
   const I=jk.intro&&jk.intro.id===st.id?jk.intro:null;
   if(I){const p=(jk.now-I.start)/C.Intro.Duration;if(p<1){rig.container.zIndex=29500;const em=Math.max(0,Math.min(1,(p-.45)/.17)),lit=Math.max(0,Math.min(1,(p-.58)/.14));
    alpha*=em;rise=(1-em)*40;const v=Math.round(255*(.2+.8*lit));tint=(v<<16)|(Math.round(v*.9)<<8)|v;cardsShown=p>=.75;
    if(p>.7&&!I.raised){I.raised=true;st.introPose=jk.now+C.Intro.Duration*.16;st.modeStart=jk.now;}}}
   rig.body.tint=tint;rig.body.alpha=alpha;rig.body.position.set(0,14+rise+bob);rig.shadow.alpha=alpha;
   // the four cards orbit him (back half behind the body, front half before it); the drawn card leaves the orbit
   const ph=P.Phases[st.stage];st.orbit+=fdt*ph.Orbit*(st.phase==='transition'?3:1);
   const flying=st.flight?.cat||(o&&['prep','cast'].includes(st.phase)?o.cat:'');
   rig.back.removeChildren();rig.front.removeChildren();
   if(cardsShown)CATS.forEach((cat,i)=>{
    if(cat===flying)return;const s=rig.cards[i],q=st.orbit+i*Math.PI/2,R=st.stage>=2?78:71,x=Math.cos(q)*R,y=-88+Math.sin(q)*R*.32+2*Math.sin(jk.now*2+i)+bob,d=Math.sin(q);
    s.texture=jk.card(CARD[cat].Frame);const flip=Math.cos(jk.now*.9+i*1.7);s.scale.set(cardScale*(.8+.2*d)*(.35+.65*Math.abs(flip)),cardScale*(.8+.2*d));s.position.set(x,y);s.rotation=.15*Math.sin(q);
    s.alpha=(.75+.25*d)*alpha;s.tint=st.stage>=2?0xffffff:0xe6dcf5;(d<0?rig.back:rig.front).addChild(s);
    if(d>0)ad.beginFill(CARD[cat].color,(st.stage>=2?.18:.08)*alpha).drawCircle(cx+x,cy+y,8).endFill();});
   if(st.dying)continue;
   // aura by phase: controlled royal aura; the Unraveling burns stronger; the Final Act erupts from the chest
   const p=.5+.5*Math.sin(jk.now*2.2),aura=[.07,.12,.2][st.stage],col=o&&['prep','cast'].includes(st.phase)?CARD[o.cat].color:COL.purple;
   gr.beginFill(COL.deep,.3).drawEllipse(cx,cy+14,40+st.stage*8,15+st.stage*3).endFill();
   ad.beginFill(COL.purple,aura+.04*p).drawEllipse(cx,cy-72,46+st.stage*10,88+st.stage*10).endFill();
   ad.lineStyle(1.4+st.stage*.6,col,.3+.15*st.stage+.2*p).drawEllipse(cx,cy+14,46+st.stage*10+4*p,18+st.stage*3).lineStyle(0);
   if(st.stage>=1&&!paused&&Math.random()<.3+.3*st.stage)jk.parts.push({x:cx+(Math.random()-.5)*60,y:cy+(Math.random()-.5)*20-20,vx:(Math.random()-.5)*8,vy:-26-Math.random()*24,age:0,life:1,size:1+Math.random()*1.4,color:Math.random()<.5?COL.purple:COL.magenta});
   if(st.stage>=2){ad.beginFill(COL.magenta,.25+.2*p).drawCircle(cx,cy-76+bob,7+4*p).endFill();ad.beginFill(COL.ivory,.35+.2*p).drawCircle(cx,cy-76+bob,2.5+1.5*p).endFill();
    ad.beginFill(COL.magenta,.5).drawCircle(cx-8.6,cy-120+bob,2.2).drawCircle(cx+8.6,cy-120+bob,2.2).endFill();   // eyes burn
    if(!paused&&Math.random()<.5){const q=Math.random()*Math.PI*2;jk.parts.push({x:cx,y:cy-76,vx:Math.cos(q)*60,vy:Math.sin(q)*40-30,age:0,life:.6,size:1.4,color:Math.random()<.5?COL.magenta:COL.gold});}}
   // the drawn card: rises from its orbit slot to above his head, turns face up, glows in its colour, then is flung at the cast
   if(flying||st.phase==='recover'){
    const cat=flying||o?.cat,i=CATS.indexOf(cat),q0=st.orbit+i*Math.PI/2,sx=cx+Math.cos(q0)*64,sy=cy-80+Math.sin(q0)*20,tx=cx,ty=cy-222+bob;
    if(cat){const k=st.phase==='select'?Math.min(1,(jk.now-st.phaseStart)/P.SelectDuration):1,e2=1-(1-k)*(1-k),x=sx+(tx-sx)*e2,y=sy+(ty-sy)*e2;
     const turn=st.phase==='select'?Math.cos(Math.PI*Math.min(1,k*1.4)):1,lit=st.phase==='select'?k:1,scale=cardScale*(1+1.1*e2);
     if(st.phase!=='recover'){const glow=.5+.5*Math.sin(jk.now*9);top.beginFill(CARD[cat].color,(.18+.2*glow)*lit).drawEllipse(x,y,26*scale/cardScale*.5,34*scale/cardScale*.5).endFill();
      jk.sprite(jk.card(turn<0?0:CARD[cat].Frame),x,y,scale*Math.max(.05,Math.abs(turn)),scale,1,0);
      if(lit>.5){top.lineStyle(2,CARD[cat].color,.5*lit).drawEllipse(cx,cy+12,54+6*glow,21+2*glow).lineStyle(1.2,COL.purple,.5*lit).drawEllipse(cx,cy+12,62+6*glow,24+2*glow).lineStyle(0);}
      if(!paused&&Math.random()<.6){const a=Math.random()*Math.PI*2,d=30+Math.random()*20;jk.parts.push({x:x+Math.cos(a)*d,y:y+Math.sin(a)*d,tx:x,ty:y,age:0,life:.4,size:1.2+Math.random(),color:Math.random()<.5?CARD[cat].color:COL.purple,seek:true});}}}}
   // prep warnings for the drawn card (the Archon effects themselves are drawn by their own runtimes)
   if(st.phase==='prep'&&o){const k=Math.min(1,(jk.now-st.phaseStart)/o.prepLen),c=CARD[o.cat].color,R2=ph.RadiusScale;
    if(o.ab==='Jack'&&o.rec?.spot){g.lineStyle(1.4,c,.25+.3*k).moveTo(cx,cy+12).lineTo(o.rec.spot.x,o.rec.spot.y+10).lineStyle(0);circle(gr,o.rec.spot.x,o.rec.spot.y+10,30,jk.now,.6*k,c);}
    else if(o.ab==='Queen')dashed(gr,cx,cy+8,Q().config.RoyalTide.Radius,Q().config.RoyalTide.Radius*.5,c,.4+.3*k,2,jk.now*.8);
    else{const T=o.ab==='King'?K().config.RootBinding:o.ab==='Rain'?A().config.IceRain:A().config.Hailstorm;dashed(gr,cx,cy+8,T.Radius*R2,T.Radius*R2*.5,c,.35+.3*k,2,jk.now*.7);
     if(o.ab==='Rain')jk.shade.beginFill(0x020814,.2*Math.min(1,k*2)).drawRect(-20000,-20000,40000,40000).endFill();
     for(const t of o.targets||[]){if(!jk.towerAlive(t))continue;const [tx,ty]=center(t),q=.5+.5*Math.sin(jk.now*14),r=(o.ab==='Rain'?46:32)-10*k;
      top.lineStyle(o.ab==='Rain'?3:2,c,.55+.4*q).drawEllipse(tx,ty+10,r,r*.5).lineStyle(1.2,COL.purple,.5).drawEllipse(tx,ty+10,r+6,(r+6)*.5).lineStyle(0);
      for(let n=0;n<4;n++){const a=n*Math.PI/2+jk.now*2;diamond(top,tx+Math.cos(a)*(r+8),ty+10+Math.sin(a)*(r+8)*.5,2.5,4,c,.85);}
      if(o.ab==='Rain'){top.beginFill(c,.2*k).drawEllipse(tx,ty-150,40*k,11).endFill();top.lineStyle(1.4,c,.3+.4*k);for(let n=0;n<5;n++){const lx=tx+(n-2)*13;top.moveTo(lx,ty-140).lineTo(lx,ty-140+120*k);}top.lineStyle(0);}
      g.lineStyle(1.2,c,.2+.25*k).moveTo(cx,cy+12).lineTo(tx,ty+10).lineStyle(0);}}
    circle(gr,cx,cy+14,58*(.7+.3*k)*(st.stage>=2?1.15:1),jk.now*1.3,Math.min(1,k*3),c);}
  }
  jk.fx=jk.fx.filter(f=>{
   const age=jk.now-f.start;if(age>=f.life)return false;const p=age/f.life;
   if(f.kind==='fling'){const c=CARD[f.cat].color;top.beginFill(c,.6*(1-p)).drawCircle(f.x,f.y,10+30*p).endFill();top.lineStyle(2,COL.purple,.7*(1-p)).drawCircle(f.x,f.y,16+40*p).lineStyle(0);
    for(let n=0;n<6;n++){const a=n*Math.PI/3+p*2;diamond(top,f.x+Math.cos(a)*(14+40*p),f.y+Math.sin(a)*(14+40*p),3,5,n%2?c:COL.gold,.8*(1-p));}}
   else if(f.kind==='phase'){const big=f.stage>=2?1.4:1,r=180*big*Math.min(1,p*1.6),a=1-p;
    top.lineStyle(5,COL.magenta,.8*a).drawEllipse(f.x,f.y+10,r,r*.5).lineStyle(2.5,COL.gold,.6*a).drawEllipse(f.x,f.y+10,r*.85,r*.42).lineStyle(0);
    [CARD.Jack.color,CARD.Queen.color,CARD.King.color,CARD.Ace.color].forEach((c,i)=>{const rr=(1-Math.min(1,p*2))*140*big+20;top.lineStyle(2,c,.7*a).drawEllipse(f.x,f.y+10,rr+i*6,(rr+i*6)*.5).lineStyle(0);});
    if(p<.5)top.beginFill(COL.purple,.35*(1-p*2)).drawEllipse(f.x,f.y-60,30+60*p,90+60*p).endFill();
    if(f.stage>=2&&p<.7){top.beginFill(COL.magenta,.4*(1-p/.7)).drawRect(f.x-6-10*p,f.y-400,12+20*p,340).endFill();}}
   else if(f.kind==='combine'){const a=1-p,big=f.size||1;
    [CARD.Jack.color,CARD.Queen.color,CARD.King.color,CARD.Ace.color].forEach((c,i)=>{const r=Math.max(4,(1-p*2.2)*(150+i*14)*big);if(p<.45)top.lineStyle(3,c,.85*a).drawEllipse(f.x,f.y,r,r*.5).lineStyle(0);});
    if(p>.3){const q=(p-.3)/.7,r=360*q*big;top.lineStyle(6,COL.purple,.9*(1-q)).drawEllipse(f.x,f.y,r,r*.5).lineStyle(2.5,COL.magenta,.7*(1-q)).drawEllipse(f.x,f.y,r*.9,r*.45).lineStyle(0);
     gr.beginFill(COL.purple,.18*(1-q)).drawEllipse(f.x,f.y,r*.9,r*.45).endFill();}}
   else if(f.kind==='flash'){ad.beginFill(COL.magenta,.6*(1-p)).drawCircle(f.x,f.y,f.size*.22*(1+p)).endFill();ad.lineStyle(2,COL.gold,.7*(1-p)).drawEllipse(f.x,f.y+30,f.size*(.3+p),f.size*(.15+p*.5)).lineStyle(0);}
   else if(f.kind==='scatter'){CATS.forEach((cat,i)=>{const a=f.orbit+i*Math.PI/2,d=50+160*p,x=f.x+Math.cos(a)*d,y=f.y+Math.sin(a)*d*.5+120*p*p;jk.sprite(jk.card(CARD[cat].Frame),x,y,cardScale*(1-.4*p),cardScale*(1-.4*p),1-p,p*6*(i%2?1:-1));});}
   return true;});
  for(let i=jk.poolUsed;i<jk.pool.length;i++)jk.pool[i].visible=false;
  // intro: silence and darkness, energy drawn in, four Archon cards appear and turn, a purple portal, the four colours fold into one wave
  const I=jk.intro;
  if(I){const p=(jk.now-I.start)/C.Intro.Duration,R=scene.__campaignRun,x=I.x,y=I.y;
   if(p>=1){jk.intro=null;if(jk.title){jk.title.destroy({children:true});jk.title=null;}}
   else{const dark=C.Intro.Darken*Math.min(1,p/.12)*(p>.8?Math.max(0,1-(p-.8)/.18):1);jk.shade.beginFill(0x05010c,dark).drawRect(-20000,-20000,40000,40000).endFill();
    if(p<.5&&!paused&&Math.random()<.9){const a=Math.random()*Math.PI*2,d=260+Math.random()*200;jk.parts.push({x:x+Math.cos(a)*d,y:y-60+Math.sin(a)*d*.6,tx:x,ty:y-90,age:0,life:.9,size:1.2+Math.random(),color:[COL.purple,CARD.Jack.color,CARD.Queen.color,CARD.King.color,CARD.Ace.color][Math.floor(Math.random()*5)],seek:true,over:true,slow:true});}
    if(p<.78)CATS.forEach((cat,i)=>{const at=.12+.07*i;if(p<at)return;const k=Math.min(1,(p-at)/.06),spin=jk.now*1.4+i*Math.PI/2,toOrbit=Math.max(0,Math.min(1,(p-.62)/.14)),
      cxA=x+Math.cos(spin)*80,cyA=y-120+Math.sin(spin)*24,cxB=x+Math.cos(spin)*64,cyB=y-80+Math.sin(spin)*20,px=cxA+(cxB-cxA)*toOrbit,py=cyA+(cyB-cyA)*toOrbit,sc=cardScale*(1.6-.6*toOrbit)*k;
     if(k<1)top.beginFill(CARD[cat].color,.7*(1-k)).drawCircle(px,py,30*k+6).endFill();top.beginFill(CARD[cat].color,.2).drawEllipse(px,py,14*sc/cardScale,18*sc/cardScale).endFill();
     jk.sprite(jk.card(CARD[cat].Frame),px,py,sc*Math.max(.1,Math.abs(Math.cos(spin*.5))),sc,k,0);});
    for(let i=jk.poolUsed;i<jk.pool.length;i++)jk.pool[i].visible=false;
    if(p>.38&&p<.9){const k=Math.min(1,(p-.38)/.1)*(p>.8?Math.max(0,(.9-p)/.1):1);
     top.beginFill(COL.deep,.6*k).drawEllipse(x,y+12,80*k,30*k).endFill();for(let n=0;n<4;n++){const rr=(jk.now*.8+n/4)%1;top.lineStyle(2.2,n%2?COL.magenta:COL.purple,.8*k*(1-rr)).drawEllipse(x,y+12,24+70*rr*k,(24+70*rr*k)*.42).lineStyle(0);}
     circle(top,x,y+12,90*k,jk.now*.9,.8*k,COL.magenta);if(!I.portal){I.portal=true;for(let n=0;n<30;n++)jk.spark(x,y,n%2?COL.purple:COL.magenta,120);}}
    if(p>.78&&!I.wave){I.wave=true;jk.fx.push({kind:'combine',x,y:y+12,start:jk.now,life:1.1,size:1});}
    if(R&&!jk.title){const t=jk.title=new PIXI.Container();R.root.addChild(t);t.name_=R.text(C.Intro.Title,56,0xf4eaff,true,t);t.sub=R.text(C.Intro.Subtitle,20,0xc98cff,true,t);t.chap=R.text(C.Intro.Chapter,13,0xd8c8a0,false,t);t.line=new PIXI.Graphics();t.addChild(t.line);
     for(const n of [t.name_,t.sub,t.chap]){n.style.letterSpacing=n===t.name_?16:4;n.style.dropShadow=true;n.style.dropShadowColor=0x000000;n.style.dropShadowBlur=6;n.style.dropShadowDistance=0;}}
    if(jk.title&&R){const {W,H,s}=R.screen(),t=jk.title,al=Math.min(1,Math.max(0,(p-.4)/.12))*(p>.86?Math.max(0,1-(p-.86)/.12):1);t.alpha=al;t.visible=al>0;
     t.name_.style.fontSize=Math.max(32,56*s);t.sub.style.fontSize=Math.max(13,20*s);t.chap.style.fontSize=Math.max(10,13*s);const yy=H*.3;
     t.name_.position.set(W/2,yy);t.sub.position.set(W/2,yy+46*s);t.chap.position.set(W/2,yy+76*s);const L=170*s*Math.min(1,(p-.4)*4);
     t.line.clear().lineStyle(1,COL.gold,.85).moveTo(W/2-L,yy+61*s).lineTo(W/2+L,yy+61*s).lineStyle(0);for(const [dx,cat] of [[-L,'Jack'],[-L/3,'Queen'],[L/3,'King'],[L,'Ace']])t.line.beginFill(CARD[cat].color,.9).drawPolygon([W/2+dx,yy+57*s,W/2+dx+4*s,yy+61*s,W/2+dx,yy+65*s,W/2+dx-4*s,yy+61*s]).endFill();}}}
  // phase banner: small, centred under the boss bar, never over the placement field for long
  const R=scene.__campaignRun;let banner=null;for(const e of jk.actors.values())if(e.__jokerState.banner&&jk.now-e.__jokerState.banner.start<P.TransitionDuration+.6)banner=e.__jokerState.banner;
  if(banner&&R){if(!jk.bannerText){jk.bannerText=R.text('',22,0xf0dcff,true,R.root);jk.bannerText.style.letterSpacing=5;jk.bannerText.style.dropShadow=true;jk.bannerText.style.dropShadowColor=0x000000;jk.bannerText.style.dropShadowBlur=6;jk.bannerText.style.dropShadowDistance=0;}
   const {W,H,s}=R.screen(),q=(jk.now-banner.start)/(P.TransitionDuration+.6);jk.bannerText.text=banner.text;jk.bannerText.style.fontSize=Math.max(14,22*s);jk.bannerText.position.set(W/2,H*.24);
   jk.bannerText.alpha=Math.min(1,q*6)*(q>.75?Math.max(0,(1-q)/.25):1);jk.bannerText.visible=true;}
  else if(jk.bannerText)jk.bannerText.visible=false;
  jk.parts=jk.parts.filter(o=>{o.age+=fdt;if(o.age>=o.life)return false;const p=o.age/o.life;
   if(o.seek){const k=Math.min(1,fdt*(o.slow?3:7));o.x+=(o.tx-o.x)*k;o.y+=(o.ty-o.y)*k;}else{o.x+=o.vx*fdt;o.y+=o.vy*fdt;o.vx*=.94;o.vy*=.96;}
   (o.over?top:ad).beginFill(o.color,.85*(1-p)).drawCircle(o.x,o.y,o.size*(1-p*.4)).endFill();return true;});
 };
 jk.dispose=()=>{for(const e of jk.actors.values())jk.cancel(e.__jokerState);for(const n of ['ground','g','add','shade','over','top'])if(jk[n]&&!jk[n].destroyed)jk[n].destroy({children:true});
  if(jk.title&&!jk.title.destroyed)jk.title.destroy({children:true});if(jk.bannerText&&!jk.bannerText.destroyed)jk.bannerText.destroy();};
 if(!gdjs.__celestialJokerUnload){gdjs.__celestialJokerUnload=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__joker?.dispose());}
}
if(jk&&!(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean())&&!sv.get('CampaignCombatPaused').getAsBoolean()){jk.now+=gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene);jk.update();}
