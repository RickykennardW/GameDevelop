// Living scenery of Chapters 2-5 (user, 2026-12-15): water, machines, plants, ice and astral parts move at the anchor
// points their Blender models carry (tools/ambience/*.json -> scene variable MapAmbience, tools/build-map-ambience.py).
// Visual only: nothing here is an object, a blocker, a target or a timer of the game. Chapter 1 has no anchors, so this
// file leaves at once on its maps. Cost: four small shared textures, pooled sprites, a fixed particle ceiling.
const scene=runtimeScene,map=scene.__chapterMap?.config;
if(!map||map.Chapter<2||map.Chapter>5||!scene.getVariables().has('MapAmbience'))return;
let A=scene.__mapAmbience;
if(!A){
 const decos=scene.getObjects('Ground_Decoration');
 if(!decos.length||!scene.__worldStyle)return;
 const cfg=scene.getVariables().get('MapAmbience').toJSObject(),images=scene.getGame().getImageManager(),world=scene.getLayer('').getRenderer().getRendererObject();
 const shared=gdjs.__mapAmbienceTex||=(()=>{
  const make=(w,h,draw)=>{const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'));return PIXI.Texture.from(c);};
  const radial=(g,x,y,r,stops)=>{const q=g.createRadialGradient(x,y,0,x,y,r);for(const [o,a]of stops)q.addColorStop(o,`rgba(255,255,255,${a})`);g.fillStyle=q;g.fillRect(x-r,y-r,r*2,r*2);};
  return{glow:make(64,64,g=>radial(g,32,32,32,[[0,1],[.18,.62],[.5,.17],[1,0]])),dot:make(16,16,g=>radial(g,8,8,8,[[0,1],[.45,.95],[1,0]])),
   ring:make(64,64,g=>{g.strokeStyle='rgba(255,255,255,.9)';g.lineWidth=2.5;g.beginPath();g.arc(32,32,27,0,6.3);g.stroke();g.strokeStyle='rgba(255,255,255,.3)';g.lineWidth=5;g.stroke();}),
   bubble:make(24,24,g=>{g.strokeStyle='rgba(255,255,255,.85)';g.lineWidth=2;g.beginPath();g.arc(12,12,8.5,0,6.3);g.stroke();g.fillStyle='rgba(255,255,255,.9)';g.beginPath();g.arc(9,9,2,0,6.3);g.fill();}),
   leaf:make(16,10,g=>{g.fillStyle='#fff';g.beginPath();g.moveTo(0,5);g.quadraticCurveTo(7,-2,16,5);g.quadraticCurveTo(7,12,0,5);g.fill();}),
   star:make(48,48,g=>{radial(g,24,24,12,[[0,1],[1,0]]);g.globalAlpha=.8;g.fillStyle='#fff';for(const [a,b]of [[22,1],[1,22]]){g.beginPath();g.ellipse(24,24,a,b,0,0,6.3);g.fill();}})};
 })();
 A=scene.__mapAmbience={t:0,tick:0,emit:[],parts:[],free:[],sway:[],movers:[],boxes:[],roots:[],stats:{emitters:0,maxParticles:0,ms:0},limit:170,disposed:false};
 let seed=map.Chapter*7919+map.Level*104729;A.rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
 A.ch=map.Chapter;A.tint={2:0x4fe6ff,3:0xb98cff,4:0x9fd8ff,5:0xb06bff}[A.ch];
 const ADD=PIXI.BLEND_MODES.ADD;
 A.sprite=(tex,parent,add=true,tint=0xffffff)=>{const s=new PIXI.Sprite(tex);s.anchor.set(.5);s.blendMode=add?ADD:PIXI.BLEND_MODES.NORMAL;s.tint=tint;s.alpha=0;parent.addChild(s);return s;};
 A.air=new PIXI.Container();A.air.zIndex=19010;world.addChild(A.air);A.roots.push(A.air);
 // steady lights: [tint, size px per metre, base alpha, swing, speed]
 const LIGHT={pulse:[A.tint,62,.34,.22,1.3],glow:[A.tint,60,.42,.1,.8],beacon:[A.ch===3?0xffe6a0:A.ch===5?0xffd27a:A.tint,105,.5,.22,1.1],flicker:[A.ch===4?0xffc27a:A.ch===5?0xffd27a:A.tint,52,.5,.5,0],alarm:[0xff5a26,62,.7,.7,3.1],
  voidpulse:[0xa640ff,80,.42,.3,1.8],ember:[0xff9a4a,55,.4,.25,2.2],gold:[0xffc860,62,.34,.18,1],ice:[0x8fd4ff,70,.3,.2,.9],portal:[0x9a55ff,150,.42,.2,1.5]};
 // sources: [interval s, draw]
 const SRC={bubble:.55,tankbubble:.45,drip:.8,steam:.22,spark:.12,voidspark:.14,ripple:1.5,fall:.05,splash:.09,fountain:.06,flow:.28,mist:.5,glint:1.7,leaf:.9,spore:.5,seed:.8,snow:.12,icicle:4,frost:.35,energy:.16,dust:.5,crackle:.5,wisp:.4};
 for(const o of decos){
  const v=o.getVariables(),kind=v.get('Kind').getAsString(),anim=map.PropAnimations?.[kind]||'',id=anim.replace(/_default$/,''),spec=cfg[id];if(!spec)continue;
  const k=(scene.__worldStyle.props?.[kind]||1)*(v.get('LocalScale').getAsNumber()||1),w=o.getWidth()*k,h=o.getHeight()*k,x0=o.getCenterXInScene()-w/2,y0=o.getCenterYInScene()-h/2,m=w/spec.Ortho;
  const box=new PIXI.Container();box.zIndex=o.getZOrder()+.5;world.addChild(box);A.roots.push(box);A.boxes.push({o,box});
  if(spec.sway)A.sway.push({o,k:spec.sway,ph:(x0*.013+y0*.007)%6.28});
  for(const [name,list]of Object.entries(spec)){
   if(!Array.isArray(list))continue;
   for(const [fx,fy,s]of list){
    const x=x0+fx*w,y=y0+fy*h,ph=A.rnd()*6.283;
    if(LIGHT[name]){const [tint,size,base,swing,speed]=LIGHT[name],sp=A.sprite(shared.glow,box,true,tint),px=size*m*s/26;sp.position.set(x,y);sp.scale.set(px/42);A.emit.push({light:1,name,sp,base,swing,speed,ph,px:px/42,next:0,on:1});}
    else if(name==='spin'){const g=new PIXI.Container();g.position.set(x,y);box.addChild(g);for(let i=0;i<3;i++){const q=A.sprite(shared.glow,g,true,A.tint);q.scale.set(.9*m*s/26,.12*m*s/26);q.rotation=i*Math.PI/3;q.alpha=.5;}A.movers.push({g,spin:1.6});}
    else if(name.startsWith('part_')){const res=cfg.Parts?.[name.slice(5)];if(!res)continue;const g=new PIXI.Container();g.position.set(x,y);box.addChild(g);
     images.loadResource(res.File).then(()=>{if(A.disposed)return;const sp=new PIXI.Sprite(images.getPIXITexture(res.File));sp.anchor.set(.5,.5);const px=res.Ortho*m*s;sp.width=sp.height=px;g.addChild(sp);}).catch(()=>{});
     A.movers.push({g,y,x,bob:(res.Bob||0)*m,spin:res.Spin||0,squash:res.Squash||1,speed:res.Speed||.7,ph,drift:(res.Drift||0)*m});}
    else if(SRC[name])A.emit.push({name,x,y,m,s,box,every:SRC[name],next:A.rnd()*SRC[name]*2,ph});
   }
  }
 }
 A.stats.emitters=A.emit.length+A.movers.length;
 A.put=(tex,box,o)=>{if(A.parts.length>=A.limit)return null;const s=A.free.pop()||new PIXI.Sprite();s.texture=shared[tex];s.anchor.set(.5);s.blendMode=o.normal?PIXI.BLEND_MODES.NORMAL:ADD;s.tint=o.tint??A.tint;s.rotation=o.rot||0;s.alpha=0;s.visible=true;box.addChild(s);
  const p=Object.assign({s,age:0,life:1,vx:0,vy:0,g:0,a:.7,sx:.3,sy:o.sx??.3,grow:0,spin:0,wob:0},o);s.position.set(p.x,p.y);s.scale.set(p.sx,p.sy);A.parts.push(p);return p;};
 A.make={
  bubble:e=>A.put('bubble',e.box,{x:e.x+(A.rnd()-.5)*.6*e.m,y:e.y,vy:-14-A.rnd()*12,wob:5,life:1.6+A.rnd(),sx:(.14+A.rnd()*.2)*e.s,a:.75,tint:0xbff6ff}),
  tankbubble:e=>A.put('bubble',e.box,{x:e.x+(A.rnd()-.5)*.35*e.m,y:e.y,vy:-12,wob:2,life:1.5,sx:(.1+A.rnd()*.12)*e.s,a:.8,tint:0xc8fbff}),
  drip:e=>{const fall=.35+A.rnd()*.2;A.put('dot',e.box,{x:e.x,y:e.y,vy:8,g:150,life:fall,sx:.16*e.s,sy:.34*e.s,a:.9,tint:0xa8f2ff});A.put('ring',e.box,{x:e.x,y:e.y+.55*e.m,sx:.04,sy:.022,grow:.3,life:.9,delay:fall,a:.5,tint:0xa8f2ff});},
  steam:e=>A.put('glow',e.box,{x:e.x,y:e.y,vx:(A.rnd()-.3)*8,vy:-20,life:1.5,sx:.12*e.s,grow:.32*e.s,a:.2,normal:1,tint:0xdcebf0}),
  spark:e=>{if(Math.sin(A.t*1.3+e.ph)<.45)return;A.put('dot',e.box,{x:e.x,y:e.y,vx:(A.rnd()-.5)*90,vy:-30-A.rnd()*50,g:220,life:.35+A.rnd()*.2,sx:.13,a:1,tint:0xfff0b8});if(A.rnd()<.3)A.put('glow',e.box,{x:e.x,y:e.y,life:.12,sx:.5*e.s,a:.7,tint:0x9fe8ff});},
  voidspark:e=>A.put('dot',e.box,{x:e.x+(A.rnd()-.5)*e.m,y:e.y+(A.rnd()-.5)*.6*e.m,vy:-10-A.rnd()*16,wob:8,life:.9+A.rnd()*.6,sx:.14+A.rnd()*.12,a:.8,tint:0xc07cff}),
  ripple:e=>A.put('ring',e.box,{x:e.x,y:e.y,sx:.06,sy:.033,grow:.34*e.s*e.m/24,life:2.2,a:.34,tint:0xb8f4ff}),
  fall:e=>A.put('dot',e.box,{x:e.x+(A.rnd()-.5)*.3*e.m,y:e.y,vx:e.s*4,vy:26,g:120,life:.62*Math.sqrt(e.m/26),sx:.12,sy:.6,a:.75,tint:0xd2fbff}),
  splash:e=>A.put('dot',e.box,{x:e.x,y:e.y,vx:(A.rnd()-.5)*44*e.s,vy:-20-A.rnd()*26,g:130,life:.45,sx:.14,a:.8,tint:0xd2fbff}),
  fountain:e=>{const a=A.rnd()*6.283;A.put('dot',e.box,{x:e.x,y:e.y,vx:Math.cos(a)*18*e.s,vy:-34-A.rnd()*14+Math.sin(a)*8,g:88,life:.85,sx:.13,sy:.22,a:.85,tint:0xc9fbff});},
  flow:e=>A.put('glow',e.box,{x:e.x,y:e.y+(A.rnd()-.5)*.25*e.m,vx:26,life:1.5,sx:.3,sy:.07,a:.5}),
  mist:e=>A.put('glow',e.box,{x:e.x+(A.rnd()-.5)*2.2*e.m*e.s,y:e.y+(A.rnd()-.5)*.6*e.m,vx:(A.rnd()-.5)*9,life:3.2,sx:.7*e.s*e.m/26,sy:.36*e.s*e.m/26,grow:.2,a:.13,normal:1,tint:{2:0x9fd9dd,3:0xb9d3a4,4:0xe8f2ff,5:0x8c6bd0}[A.ch]}),
  glint:e=>A.put('star',e.box,{x:e.x+(A.rnd()-.5)*.8*e.m,y:e.y+(A.rnd()-.5)*.5*e.m,life:.7,sx:.34*e.s,a:1,spin:1.2,tint:0xfff3cf}),
  leaf:e=>A.put('leaf',e.box,{x:e.x+(A.rnd()-.5)*1.8*e.m,y:e.y,vx:9+A.rnd()*9,vy:13+A.rnd()*8,wob:16,life:2.6,sx:.4+A.rnd()*.25,a:.9,normal:1,spin:(A.rnd()-.5)*5,rot:A.rnd()*6,tint:[0x7d8f3a,0xa58a3c,0x566f2c,0x8a5fae][Math.floor(A.rnd()*4)]}),
  spore:e=>A.put('dot',e.box,{x:e.x+(A.rnd()-.5)*1.6*e.m*e.s,y:e.y,vx:(A.rnd()-.5)*9,vy:-7-A.rnd()*9,wob:9,life:2.4+A.rnd(),sx:.12+A.rnd()*.13,a:.75,tint:A.rnd()<.7?0xc79bff:0xd9ffa0}),
  seed:e=>A.put('star',e.box,{x:e.x+(A.rnd()-.5)*e.m,y:e.y,vx:12+A.rnd()*10,vy:-6,wob:12,life:3,sx:.15,a:.55,spin:1,normal:1,tint:0xf3f0da}),
  snow:e=>A.put('dot',e.box,{x:e.x+(A.rnd()-.5)*1.8*e.m*e.s,y:e.y,vx:26+A.rnd()*14,vy:5+A.rnd()*9,life:1.1,sx:.1+A.rnd()*.1,a:.8,normal:1,tint:0xffffff}),
  icicle:e=>{A.put('dot',e.box,{x:e.x,y:e.y,vy:10,g:260,life:.4*Math.sqrt(e.m/26),sx:.14,sy:.8,a:.95,tint:0xdff2ff});for(let i=0;i<5;i++)A.put('dot',e.box,{x:e.x,y:e.y+.95*e.m,vx:(A.rnd()-.5)*60,vy:-26*A.rnd(),g:150,life:.4,delay:.4*Math.sqrt(e.m/26),sx:.12,a:.9,tint:0xdff2ff});},
  frost:e=>A.put('glow',e.box,{x:e.x+(A.rnd()-.5)*1.4*e.m*e.s,y:e.y,vx:10+A.rnd()*10,vy:2,life:2.4,sx:.34*e.s,sy:.14*e.s,grow:.2,a:.2,normal:1,tint:0xe9f4ff}),
  energy:e=>{const a=A.rnd()*6.283,r=(.5+A.rnd()*.5)*e.m*e.s;A.put('dot',e.box,{x:e.x+Math.cos(a)*r,y:e.y+Math.sin(a)*r*.7,vx:-Math.cos(a)*r*1.2,vy:-Math.sin(a)*r*.84,life:.75,sx:.15,a:.85});},
  dust:e=>A.put('dot',e.box,{x:e.x+(A.rnd()-.5)*2*e.m*e.s,y:e.y+(A.rnd()-.5)*e.m,vy:-5-A.rnd()*6,wob:5,life:2.4,sx:.09+A.rnd()*.1,a:.75,tint:A.rnd()<.6?0xffdf9a:0xc59bff}),
  crackle:e=>{if(A.rnd()<.5)return;A.put('glow',e.box,{x:e.x+(A.rnd()-.5)*.6*e.m,y:e.y+(A.rnd()-.5)*.6*e.m,life:.14,sx:.55*e.s,a:.9});for(let i=0;i<3;i++)A.put('dot',e.box,{x:e.x,y:e.y,vx:(A.rnd()-.5)*130,vy:(A.rnd()-.5)*90,life:.22,sx:.14,a:1,tint:0xf1e2ff});},
  wisp:e=>A.put('glow',e.box,{x:e.x+(A.rnd()-.5)*e.m*e.s,y:e.y,vy:-12,wob:10,life:1.8,sx:.16*e.s,grow:.1,a:.45})
 };
 A.sound=cfg.Audio?.[A.ch];A.accents=A.sound?.Levels?.[map.Level-1]||[];A.nextAccent=5;A.sm=scene.getSoundManager();
 A.dispose=()=>{if(A.disposed)return;A.disposed=true;for(const ch of [1079,1080])A.sm.getSoundOnChannel(ch)?.stop();for(const p of A.free)p.destroy();for(const r of A.roots)r.destroy({children:true,texture:false,baseTexture:false});};
 if(!gdjs.__mapAmbienceCleanup){gdjs.__mapAmbienceCleanup=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__mapAmbience?.dispose());}
}
const started=performance.now(),tm=scene.getTimeManager(),frozen=scene.getLayer('').getTimeScale()===0||scene.getVariables().get('CampaignCombatPaused').getAsBoolean();
// Environment sound: quiet bed (channel 1079) and one soft accent at a time (1080). Follows Master, SFX and mute, steps back for
// dialogue, warnings and bosses, silent on the result screen and while paused. The soundtrack channels are never touched.
{const a=scene.__audio,set=a?.settings,sv=scene.getVariables();
 if(A.sound&&a?.unlocked&&set){
  const quiet=frozen||set.MuteSFX||sv.get('GameOver').getAsBoolean()||sv.get('DefeatActive').getAsBoolean(),boss=scene.__campaignRun?.boss?.enemy?.45:1;
  const level=quiet?0:set.Master*set.SFX/10000*(a.storyDuck??1)*(a.now<a.duckUntil?.45:1)*boss;
  A.vol=(A.vol??0)+(level-(A.vol??0))*Math.min(1,quiet?.35:.04);
  const live=A.sm.getSoundOnChannel(1079);if(!live||live.stopped())A.sm.playSoundOnChannel(A.sound.Loop,1079,true,0,1);   // also comes back after a stop-all
  A.sm.getSoundOnChannel(1079)?.setVolume(A.vol*.2);
  const one=A.sm.getSoundOnChannel(1080);if(one&&A.accentPlaying)one.setVolume(A.vol*.26);
  if(!frozen&&A.accents.length&&(A.nextAccent-=Math.min(.05,tm.getElapsedTime()/1000/Math.max(.01,tm.getTimeScale())))<=0){
   A.nextAccent=7+A.rnd()*9;let k=Math.floor(A.rnd()*A.accents.length);if(A.accents.length>1&&k===A.lastAccent)k=(k+1)%A.accents.length;A.lastAccent=k;
   if(A.vol>.02){A.sm.playSoundOnChannel(A.accents[k],1080,false,A.vol*26,.94+A.rnd()*.12);A.accentPlaying=true;A.stats.accents=(A.stats.accents||0)+1;}
  }
 }
}
if(frozen)return;   // the pause menu holds the whole battlefield still
const dt=Math.min(.05,tm.getElapsedTime()/1000/Math.max(.01,tm.getTimeScale())),t=A.t+=dt;   // real time: scenery never speeds up with the game speed
for(const q of A.boxes){const z=q.o.getZOrder()+.5;if(q.box.zIndex!==z)q.box.zIndex=z;}   // the world renderer orders scenery by its foot line
for(const e of A.emit){
 if(e.light){
  let k;if(e.name==='flicker'){e.next-=dt;if(e.next<=0){e.on=A.rnd()<.22?.12:.75+A.rnd()*.25;e.next=e.on<.3?.04+A.rnd()*.12:.1+A.rnd()*1.1;}k=e.base*e.on;}
  else if(e.name==='alarm')k=e.base*Math.max(0,Math.sin(t*e.speed+e.ph))**2;
  else k=e.base+e.swing*Math.sin(t*e.speed+e.ph);
  e.sp.alpha=k*.74;e.sp.scale.set(e.px*(1+.06*Math.sin(t*e.speed*.7+e.ph)));continue;}
 e.next-=dt;if(e.next<=0){e.next=e.every*(.7+A.rnd()*.6);A.make[e.name](e);}
}
for(const q of A.movers){if(q.spin)q.g.rotation+=q.spin*dt;if(q.bob)q.g.y=q.y+Math.sin(t*q.speed+q.ph)*q.bob;if(q.drift)q.g.x=q.x+Math.sin(t*q.speed*.6+q.ph)*q.drift;}
for(const q of A.sway){const r=q.o.getRendererObject();if(r?.skew)r.skew.x=q.k*(.028*Math.sin(t*.9+q.ph)+.012*Math.sin(t*2.1+q.ph*2));}
let n=0;
for(const p of A.parts){
 if(p.delay>0){p.delay-=dt;A.parts[n++]=p;continue;}
 p.age+=dt;if(p.age>=p.life){p.s.visible=false;p.s.parent?.removeChild(p.s);A.free.push(p.s);continue;}
 const u=p.age/p.life;p.vy+=p.g*dt;p.x+=p.vx*dt;p.y+=p.vy*dt;
 p.s.position.set(p.x+(p.wob?Math.sin(t*3+p.life*9)*p.wob*u:0),p.y);p.s.alpha=p.a*Math.min(1,u*6)*(1-u);if(p.spin)p.s.rotation+=p.spin*dt;
 if(p.grow){const g=p.grow*p.age;p.s.scale.set(p.sx+g,p.sy+g*(p.sy/p.sx));}
 A.parts[n++]=p;
}
A.parts.length=n;if(n>A.stats.maxParticles)A.stats.maxParticles=n;A.stats.ms=A.stats.ms*.98+(performance.now()-started)*.02;
