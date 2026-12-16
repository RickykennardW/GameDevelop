// Nonverbal voices of QUEEN, KING, ACE and JOKER (cues: tools/compose-saga-audio.py; Jack keeps his own calls). Watches what each
// boss is doing and answers the moment, never a timer alone: entrance, first step into the fight, casts, rage, pain, a leak,
// defeat. One throat per boss: a new cue waits for the last one unless it matters more, pain and idle sounds have long cooldowns,
// and nothing sounds while the game is paused or a story scene holds it. No words, no speech.
const scene=runtimeScene,sv=scene.getVariables(),audio=scene.__audio;
if(!audio||scene.__pauseUI?.frameBlocked)return;
const BV=scene.__bossVoice||(scene.__bossVoice={actors:new Map(),now:0,lives:null,log:[],kinds:{
 Queen:{key:'__queenState',owner:'__queen',enter:'QueenHum',fight:'QueenLaughCold',cast:['QueenResonance'],release:['QueenAttackVocal'],rage:'QueenShriek',hurt:'QueenHurt',idle:['QueenHum','QueenLaughCold'],leak:['QueenLaughCold'],death:'QueenDefeatGasp'},
 King:{key:'__kingState',owner:'__king',enter:'KingGrowl',fight:'KingForestRoar',cast:['KingRootGrunt'],release:['KingAttackVocal'],swing:'KingCommand',rage:'KingRage',hurt:'KingHurt',idle:['KingGrowl','KingCommand'],leak:['KingForestRoar'],death:'KingDefeatGroan'},
 Ace:{key:'__aceState',owner:'__ace',enter:'AceBreath',fight:'AceRoar',cast:['AceHum'],release:['AceGrunt'],swing:'AceGrunt',rage:'AceRage',hurt:'AceHurt',idle:['AceBreath','AceHum'],leak:['AceHum'],death:'AceDefeatGroan'},
 Joker:{key:'__jokerState',owner:'__joker',enter:'JokerLaughSinister',fight:'JokerLaughMedium',select:['JokerChuckle','JokerGiggle','JokerScoff','JokerLaughShort'],cast:['JokerCastGrunt'],release:['JokerAttackGrunt','JokerLaughShort'],rage:'JokerPhaseVoice',fury:'JokerFuriousRoar',
  hurt:'JokerDamageGrunt',idle:['JokerGiggle','JokerChuckle','JokerLaughMedium','JokerClapLaugh'],angry:['JokerGrowl','JokerAngryRoar','JokerLaughManiac'],leak:['JokerLaughManiac','JokerLaughLong'],death:'JokerDefeatGroan'}}});
BV.now+=audio.dt||0;
const lives=sv.get('Lives').getAsNumber(),leaked=BV.lives!==null&&lives<BV.lives&&lives>0;BV.lives=lives;
const held=!!scene.__missionStory?.modal?.()||sv.get('CampaignCombatPaused').getAsBoolean();
for(const e of scene.getObjects('Enemy')){
 const type=e.getVariables().get('EnemyType').getAsString(),K=BV.kinds[type];if(!K)continue;
 const st=e[K.key],owner=scene[K.owner],id=e.getUniqueId();if(!st||!owner)continue;
 let v=BV.actors.get(id);
 if(!v||v.st!==st){v={st,until:0,rank:0,hurtAt:0,idleAt:0,picks:{},phase:st.phase,empowered:!!st.empowered,stage:st.stage||0,ratio:1,entered:false,fighting:false,dead:false,mode:st.mode};BV.actors.set(id,v);}
 // rank: 0 idle, 1 pain, 2 a skill, 3 story beats of the fight (entrance, rage, defeat)
 const say=(cue,rank)=>{if(!cue)return false;if(Array.isArray(cue)){const n=v.picks[cue[0]]=(v.picks[cue[0]]??-1)+1;cue=cue[n%cue.length];}
  if(BV.now<v.until&&rank<=v.rank)return false;if(!audio.play(cue))return false;v.until=BV.now+(audio.config.SFX[cue]?.Duration||1)+.5;v.rank=rank;v.idleAt=BV.now+13+(id*7+v.ratio*31)%9;BV.log.push({cue,at:BV.now});if(BV.log.length>60)BV.log.shift();return true;};
 const intro=owner.now<(st.introUntil||0)||!!owner.intro;
 if(st.dying){if(!v.dead){v.dead=true;say(K.death,4);}continue;}
 if(!v.entered){v.entered=true;say(K.enter,3);}
 if(intro||held)continue;
 if(!v.fighting){v.fighting=true;say(K.fight,3);}
 const h=e.getBehavior('Health'),ratio=h.Health()/Math.max(1,h.MaxHealth());
 if((st.stage||0)>v.stage){v.stage=st.stage;say(v.stage>=2?K.fury:K.rage,3);}
 if(st.empowered&&!v.empowered){v.empowered=true;say(K.rage,3);}
 if(leaked)say(K.leak,2);
 if(st.phase!==v.phase){v.phase=st.phase;if(st.phase==='select')say(K.select,2);else if(/prep/i.test(st.phase))say(K.cast,2);else if(/cast/i.test(st.phase))say(K.release,2);}
 if(st.mode!==v.mode){v.mode=st.mode;if(/Attack|Slam/.test(st.mode))say(K.swing,2);}
 if(v.ratio-ratio>=.045&&BV.now>=v.hurtAt){if(say(K.hurt,1))v.hurtAt=BV.now+4;v.ratio=ratio;}else if(ratio>v.ratio)v.ratio=ratio;
 if(!v.idleAt)v.idleAt=BV.now+12;else if(BV.now>=v.idleAt)say(K.angry&&v.stage>=2?K.angry:K.idle,0)||(v.idleAt=BV.now+3);
}
for(const [id,v] of BV.actors)if(v.dead&&BV.now>v.until+5)BV.actors.delete(id);
