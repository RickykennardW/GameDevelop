// STAGE 1-5, opening and ending (scene.__missionStory.director, def.Finale 'jack'; user 2026-12-14).
// OPENING: the defenders' small ship lies wrecked in another part of the city. Warden helps Astra up, they look around, the vertical
// portal opens, Jack steps out, names himself (name card + soundtrack), sends his hounds and walks back; then the stage starts.
// He returns through the portal as the boss of the last wave (tools/jack-runtime.js), with his HP bar, sword strike and hound summon.
// ENDING (after a verified victory): Jack is still kneeling where he fell (scene.__jack.fallen). He raises one hand, laughs, the portal
// charges and pulls Warden and Astra in; he gets up, walks in after them and it closes. Skip gives the same final state.
// Presentation only: no waves, Gold, Lives or towers are touched. Actors are cut by the portal (scene.__rift), never just faded.
const scene=runtimeScene,M=scene.__missionStory,run=scene.__campaignRun;
if(!M||M.none||!run||run.disposed||M.def?.Finale!=='jack'||!scene.__jack||!scene.__rift||!scene.__freePlacement)return;
const time=scene.getTimeManager(),real=Math.min(.1,Math.max(0,time.getElapsedTime()/1000/Math.max(.01,time.getTimeScale()>0?time.getTimeScale():1)));
if(scene.__pauseUI?.frameBlocked)return;
if(!M.director)install();
M.director.tick(real);

function install(){
 const C=scene.getGame().__campaign,J=scene.__jack,R=scene.__rift,images=scene.getGame().getImageManager(),surface=scene.__chapterMap.config.Surface,world=scene.getLayer('').getRenderer().getRendererObject();
 const {Warden,Astra}=M.actors,crew=[Warden,Astra],SC=J.config.PixelScale,PX=SC*2,L=M.def.Layout,A=J.config.Animations;
 const D=M.director={plan:{phase:'',age:0,shots:[]},ready:false,music:false,clock:0},P=D.plan;
 const sound=key=>scene.__audio?.play(key),clamp=v=>Math.max(0,Math.min(1,v)),span=(t,a,b)=>clamp((t-a)/(b-a)),smooth=q=>q*q*(3-2*q),dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
 const face=(a,b)=>Math.abs(b.x-a.x)>Math.abs(b.y-a.y)?b.x<a.x?'Left':'Right':b.y<a.y?'Up':'Down';
 const snap=(a,p)=>{a.x=a.tx=p.x;a.y=a.ty=p.y;a.path=[];a.delay=0;};
 const graphic=new PIXI.Graphics(),glow=new PIXI.Graphics();graphic.zIndex=29600;glow.zIndex=29601;glow.blendMode=PIXI.BLEND_MODES.ADD;world.addChild(graphic,glow);
 let nav=M.outpostNavigation();
 const nearest=(p,taken=[])=>{let best=null,d=Infinity;for(let y=surface.top+18;y<=surface.bottom-18;y+=14)for(let x=surface.left+18;x<=surface.right-18;x+=14){const q={x,y},n=dist(q,p);if(n<d&&nav.safe(x,y)&&taken.every(t=>dist(t,q)>=34)){best=q;d=n;}}return best||p;};
 const walk=(a,dt,speed)=>{if((a.delay||0)>0){a.delay-=dt;return true;}const p=a.path?.[0];if(!p)return false;a.tx=p.x;a.ty=p.y;a.face=face(a,p);const d=dist(a,p),q=d?Math.min(1,dt*speed/d):1;a.x+=(p.x-a.x)*q;a.y+=(p.y-a.y)*q;if(q===1){a.path.shift();a.tx=a.x;a.ty=a.y;}return true;};
 // ---------------------------------------------------------------- the crash site: drawn on the ground, never a placement blocker
 const decor=[];for(const d of L.Decor){const s=new PIXI.Sprite(PIXI.Texture.EMPTY);s.anchor.set(.5,d.Anchor??.6);s.position.set(d.X,d.Y);s.rotation=d.Rotation||0;s.zIndex=d.Z??92;s.tint=parseInt((d.Tint||'#ffffff').slice(1),16);world.addChild(s);decor.push(s);
  images.loadResource(d.Image).then(()=>{const t=images.getPIXITexture(d.Image);if(s.destroyed||!t?.valid)return;s.texture=t;s.width=d.Width;s.scale.y=s.scale.x;}).catch(()=>{});}
 const ship={x:L.Decor[0].X,y:L.Decor[0].Y};let smoke=[],emit=0;const smokeG=new PIXI.Graphics();smokeG.zIndex=100+ship.y+20;world.addChild(smokeG);
 const posts=[];for(const q of L.Posts)posts.push(nearest({x:q[0],y:q[1]},posts));
 const start=[];for(const q of L.Start)start.push(nearest({x:q[0],y:q[1]},start));
 // these two stand beside the finish gate of the map: no dome and no extra placement blocker on this stage
 M.shieldOn=false;M.shieldFade=0;scene.__freePlacement.extraBlockers=[];scene.__freePlacement.refresh();M.hub.x=posts[0].x;M.hub.y=posts[0].y;M.hub.cx=(posts[0].x+posts[1].x)/2;M.hub.cy=posts[0].y-46;
 crew.forEach((a,i)=>{a.hx=posts[i].x;a.hy=posts[i].y;snap(a,start[i]);a.caveAlpha=1;});
 Astra.down=1;Warden.face=face(Warden,Astra);
 // ---------------------------------------------------------------- phases
 const set=name=>{P.phase=name;P.age=0;P.shots.push(name);M.untitled=name!=='wakeTalk';};   // the stage title belongs to the first dialogue only
 const act=name=>{M.phase='outpostAction';M.d.root.visible=false;set(name);};
 const talk=(name,phase,a,b)=>{set(name);M.say(phase,(phase==='intro'?M.def.Lines:M.def.Cinematic).slice(a,b));};
 const cues=()=>new Set([...Object.keys(scene.__audio?.voices?{}:{}),...(scene.__audio?.voices||[]).map(v=>v.key).filter(k=>/^(Jack|Rift|Ember|Fire|Tremor|MetalCollapse|GroundRumble|StoneCrack)/.test(k))]);
 const quiet=()=>{const a=scene.__audio,own=cues();for(const v of a?.voices||[])if(own.has(v.key)){v.sound?.stop();v.end=a.now;}};
 const old={line:M.onLine,modal:M.modal,release:M.release,dispose:M.dispose,next:M.next};
 M.onLine=line=>{old.line(line);if(!line)return;if(line.Voice)sound(line.Voice);else if(line.Speaker==='Warden'||line.Speaker==='Astra')sound('Ember'+line.Speaker);};
 M.modal=()=>old.modal()||M.phase==='outpostAction';
 const card=()=>{P.card=0;D.music=true;};
 const jackAt=(x,y,dir)=>{if(!P.jack||P.jack.dead)P.jack=J.puppet({x,y,dir,z:29570});return P.jack;};
 const openPortal=(x,y,side)=>{P.portal=R.open({x,y,side,z:29560});P.portal.story=true;return P.portal;};
 const clearRift=()=>{if(P.portal&&!P.portal.done)P.portal.destroy();P.portal=null;if(P.jack&&!P.jack.dead)P.jack.destroy();P.jack=null;graphic.clear();glow.clear();};
 const camera=(dt,subjects)=>{M.cameraReach=subjects?1.9:0;if(subjects)M.followOutpost(dt,subjects);else{M.caveCamera=null;scene.__cameraFocus=null;}};
 const enable=skipped=>{
  if(D.ready)return;quiet();clearRift();Astra.down=0;crew.forEach((a,i)=>{if(skipped)snap(a,posts[i]);a.face=i?'Left':'Right';a.caveAlpha=1;});
  J.dropTitle();P.card=null;D.music=true;D.ready=true;M.phase='';M.lines=null;M.d.root.visible=false;set('play');camera();M.afterIntro();if(M.phase==='card')M.age=0;
 };
 const finish=()=>{
  if(M.released)return;quiet();clearRift();if(J.fallen){J.fallen.pup.destroy();J.fallen=null;}
  for(const a of crew){a.path=[];a.caveAlpha=0;a.sprite.visible=false;a.shadow.clear();}
  D.music=false;M.comms.length=0;M.comm=null;camera();if(C.complete(run))M.unlock();old.release();
 };
 D.skip=()=>{M.stats.skipped=true;if(run.finished)finish();else enable(true);};
 M.startJack=()=>{   // verified victory: the ending scene
  M.stats.cinematic=true;M.audioDuck(1);nav=M.outpostNavigation();const f=J.fallen,at=f||{x:(surface.left+surface.right)/2,y:(surface.top+surface.bottom)/2};if(f)f.story=true;
  P.jack=f?f.pup:J.puppet({x:at.x,y:at.y,dir:'Down',z:29570});P.jack.z=29570;P.jack.play('Kneel');P.jack.portal=null;J.fallen=null;
  P.dir=at.x<(surface.left+surface.right)/2?1:-1;P.gate={x:at.x+P.dir*240,y:Math.max(surface.top+275,Math.min(surface.bottom-20,at.y+14))};   // the whole disc stays on the map
  const goals=[];for(const [i,dx] of [[0,98],[1,142]])goals.push(nearest({x:at.x+P.dir*dx,y:at.y+(i?32:6)},goals));
  crew.forEach((a,i)=>{const from=nearest({x:goals[i].x+P.dir*190,y:goals[i].y+60});if(dist(a,goals[i])>520)snap(a,from);a.path=nav.route(a,goals[i]);a.goal=goals[i];a.delay=i*.25;a.caveAlpha=1;});act('gather');
 };
 M.next=()=>{
  switch(P.phase){
   case 'wakeTalk':act('lookAround');sound('DistantExplosion');break;
   case 'ruinTalk':act('rift');sound('RiftCharge');sound('GroundRumble');break;
   case 'jackTalk':act('reveal');P.jack.play('Phase',true);sound('JackAngryRoar');card();break;
   case 'jackLeave':act('withdraw');break;
   case 'vow':crew.forEach((a,i)=>{a.path=nav.route(a,posts[i]);a.delay=i*.3;});act('posts');break;
   case 'fallenTalk':act('cast');P.jack.play('PortalCast',true);sound('JackPortalLaugh');break;
   case 'shock':act('suction');sound('RiftSuction');P.portal?.suction();break;
   default:old.next();
  }
 };
 M.dispose=()=>{quiet();clearRift();for(const s of decor)s.destroy();graphic.destroy();glow.destroy();smokeG.destroy();old.dispose();};
 // ---------------------------------------------------------------- drawing helpers
 const drawSmoke=dt=>{   // the wreck burns while the opening plays, then only smoulders
  emit+=dt*(D.ready?2.2:9);while(emit>1){emit--;smoke.push({x:ship.x+(Math.random()-.4)*70,y:ship.y-18-Math.random()*24,age:0,life:1.4+Math.random()*1.5,hot:Math.random()<(D.ready?.12:.4),r:2+Math.floor(Math.random()*3)});}
  smokeG.clear();smoke=smoke.filter(q=>{q.age+=dt;const k=q.age/q.life;if(k>=1)return false;q.y-=dt*(q.hot?46:30);q.x+=dt*9;const r=(q.hot?1:q.r*(1+k*1.6))*PX,c=q.hot?(k<.4?0xffc24a:0xe8521c):k<.3?0x4b4148:0x2b2730;smokeG.beginFill(c,(q.hot?.95:.5)*(1-k)).drawRect(Math.round(q.x/PX)*PX,Math.round(q.y/PX)*PX,Math.round(r/PX)*PX,Math.round(r/PX)*PX).endFill();return true;});
 };
 const dust=(dt,strength)=>{   // dust and small stones dragged along the ground into the disc
  const c=P.portal.centre;P.dust=P.dust||[];P.dustN=(P.dustN||0)+dt*95*strength;while(P.dustN>1){P.dustN--;const a=Math.random()*Math.PI*2,r=110+Math.random()*190;P.dust.push({x:c.x-P.portal.side*-1*Math.abs(Math.cos(a))*r,y:P.portal.y+Math.sin(a)*r*.4,v:30,stone:Math.random()<.22,age:0});}
  P.dust=P.dust.filter(q=>{q.age+=dt;const dx=c.x-q.x,dy=c.y-q.y,d=Math.hypot(dx,dy);q.v+=dt*420*strength;const s=q.v*dt/Math.max(1,d);q.x+=dx*s-dy*s*.35;q.y+=dy*s+dx*s*.12;if(d<26||q.age>3)return false;const n=q.stone?2:1;graphic.beginFill(q.stone?0x5b505c:q.age%.3<.15?0x9a86a8:0x6e5f7c,q.stone?1:.75).drawRect(Math.round(q.x/PX)*PX,Math.round(q.y/PX)*PX,PX*n,PX*n).endFill();return true;});
  for(let k=0;k<14;k++){const q=(D.clock*1.7+k*.37)%1,a=k*2.399,r=(1-q)*230;glow.beginFill(k%3?0x622eb2:0xc896ff,.7*q*strength).drawRect(Math.round((c.x+P.portal.side*Math.abs(Math.cos(a))*r)/PX)*PX,Math.round((c.y+Math.sin(a)*r*.7)/PX)*PX,PX*(q>.6?3:2),PX).endFill();}
 };
 const pull=(a,q)=>{   // one hero: loses footing, slides, is lifted and drawn through the disc
  const c=P.portal.centre,f=a.from,s=P.portal.side,slip=span(q,0,.4),fly=span(q,.4,1),e=fly*fly,tx=c.x-s*64,x=f.x+(c.x+s*46-f.x)*slip*.3,y=f.y+Math.sin(slip*9)*3;
  const px=x+(tx-x)*e,py=y+(c.y+34-y)*Math.min(1,e*1.5);a.face=s>0?'Left':'Right';
  const rot=-s*(slip*.32+Math.sin(slip*15)*.09*(1-fly)+fly*fly*2.5),t=a.sprite.texture;a.sprite.visible=false;a.shadow.clear();a.gone=q>=1;if(a.gone)a.caveAlpha=0;
  if(!a.gone){P.portal.pass(a.name,{layers:[{texture:t}],ax:.5,ay:.94,px,py,scale:1.35*(1-.28*e),rotation:rot,depth:clamp(1-((c.x-px)*s)/64)});
   if(!fly)for(let k=0;k<3;k++)graphic.beginFill(0x8a7c88,.8).drawRect(Math.round((px+s*(8+k*9)+Math.sin(D.clock*30+k)*4)/PX)*PX,Math.round(py/PX)*PX,PX*2,PX).endFill();}
  a.x=a.tx=px;a.y=a.ty=py;
 };
 // Jack crosses the disc: q 0 = fully inside the void, 1 = clear of it
 const cross=(q,inward)=>{const p=P.jack,s=P.portal.side;p.portal=P.portal;p.x=P.portal.x+s*(-88+176*q);p.y=P.portal.y-6+4*q;p.depth=clamp(q*2.6);p.dir=(inward?-s:s)>0?'Right':'Left';p.play('Move');};
 // ---------------------------------------------------------------- one frame
 D.tick=dt=>{
  if(M.released)return;D.clock+=dt;P.age+=dt;const t=P.age;graphic.clear();glow.clear();drawSmoke(dt);
  if(run.bossKilled)D.music=false;   // "The Fallen Commander" fades out with him
  if(P.card!=null){P.card+=dt/3.6;J.nameCard(P.card);if(P.card>=1)P.card=null;}
  const j=P.jack,look=q=>{for(const a of crew)a.face=face(a,q);};
  switch(P.phase){
   case 'wake':   // Warden reaches Astra and helps her up
    if(t<1.1)Warden.face=face(Warden,Astra);else if(!P.helped){P.helped=true;Warden.path=[{x:Astra.x+(Warden.x<Astra.x?-38:38),y:Astra.y+2}];}
    walk(Warden,dt,92);if(t>1.1&&!Warden.path.length){P.lift=(P.lift||0)+dt;Warden.face=face(Warden,Astra);Astra.down=1-smooth(span(P.lift,.35,1.25));if(P.lift>1.7){Astra.face=face(Astra,Warden);talk('wakeTalk','intro',0,3);}}
    camera(dt,[ship,...crew]);break;
   case 'wakeTalk':camera(dt,[ship,...crew]);break;
   case 'lookAround':{const k=Math.floor(t/.62);Warden.face=['Left','Up','Right','Right'][Math.min(3,k)];Astra.face=['Right','Down','Left','Up'][Math.min(3,k)];camera(dt,t<.5||t>2.5?[ship,...crew]:[{x:L.Look[0],y:L.Look[1]},{x:L.Look[2],y:L.Look[3]}]);if(t>3.1)talk('ruinTalk','intro',3,5);break;}
   case 'ruinTalk':camera(dt,crew);break;
   case 'rift':{const g=L.Portal,s=g[2];if(!P.portal&&t>.7)openPortal(g[0],g[1],s);look({x:g[0],y:g[1]});
    if(t>2.1){if(!P.jack)jackAt(g[0],g[1],s>0?'Right':'Left');const q=span(t,2.1,4.0);if(q<1)cross(q,false);else{P.jack.portal=null;P.jack.x=g[0]+s*88;P.jack.y=g[1]-2;}if(!P.passed&&q>.35){P.passed=true;sound('RiftPass');sound('JackStep');for(const a of crew)a.hop=.6;}
     if(q>=1&&!P.rose){P.rose=true;P.jack.play('Entrance',true);sound('JackLowGrowl');}P.jack.heat=q>=1?.8:.2;if(P.rose&&t>4.0+A.Entrance.Duration)talk('jackTalk','intro',5,8);}
    camera(dt,[{x:g[0],y:g[1]-60},...(P.jack?[P.jack]:[]),...(t<1.6?crew:[])]);break;}
   case 'jackTalk':j.heat=.3;camera(dt,[j,...crew]);break;
   case 'reveal':j.heat=1;camera(dt,[{x:j.x,y:j.y-42}]);if(t>2.9){j.play('Idle');talk('jackLeave','intro',8,9);}break;
   case 'jackLeave':j.heat=.3;camera(dt,[j,...crew]);break;
   case 'withdraw':{const q=span(t,.2,2.1);if(t<.2)j.play('Idle');else if(q<1)cross(1-q,true);else if(!P.closed){P.closed=true;j.visible=false;j.portal=null;P.portal.close();}
    if(!P.back&&q>.4){P.back=true;sound('RiftPass');}camera(dt,[{x:P.portal?.x??L.Portal[0],y:(P.portal?.y??L.Portal[1])-50},...crew]);if(P.closed&&P.portal?.done){clearRift();P.closed=P.passed=P.back=false;look({x:L.Portal[0],y:L.Portal[1]});talk('vow','intro',9,11);}break;}
   case 'vow':camera(dt,crew);break;
   case 'posts':{const moving=crew.map(a=>walk(a,dt,165));camera(dt,crew);if(!moving.some(Boolean)||t>7)enable(true);break;}
   case 'gather':{const moving=crew.map(a=>walk(a,dt,185));j.play('Kneel');camera(dt,[j,...crew]);if(!moving.some(Boolean)||t>5){crew.forEach(a=>snap(a,a.goal));look(j);talk('fallenTalk','cinematic',0,3);}break;}
   case 'fallenTalk':look(j);camera(dt,[j,...crew]);break;
   case 'cast':{j.heat=span(t,.2,1.2);j.dir=P.dir>0?'Right':'Left';if(!P.portal&&t>1.15){openPortal(P.gate.x,P.gate.y,-P.dir);sound('GroundRumble');}if(P.portal&&t>2.6&&!P.charged){P.charged=true;P.portal.charge();sound('RiftCharge');}if(t>1.5)look(P.gate);
    camera(dt,t<1.1?[j,...crew]:[j,{x:P.gate.x,y:P.gate.y-60}]);if(t>3.8){for(const a of crew)a.hop=.8;talk('shock','cinematic',3,5);}break;}
   case 'shock':j.heat=1;dust(dt,.35);camera(dt,[j,{x:P.gate.x,y:P.gate.y-60}]);break;
   case 'suction':{if(!P.from){P.from=true;for(const a of crew)a.from={x:a.x,y:a.y};}j.heat=1;dust(dt,t<3.4?1:.3);pull(Astra,span(t,.2,2.6));pull(Warden,span(t,.7,3.2));if(!P.in1&&Astra.gone){P.in1=true;sound('RiftPass');}if(!P.in2&&Warden.gone){P.in2=true;sound('RiftPass');}
    camera(dt,[j,{x:P.gate.x,y:P.gate.y-60}]);if(t>3.9){P.portal.idle();sound('JackLaughSinister');act('rise');j.play('Rise',true);}break;}
   case 'rise':{j.heat=.6;const go=A.Rise.Duration+.25,s=P.portal.side,x0=P.x0??=j.x,y0=P.y0??=j.y,x1=P.portal.x+s*88,d=Math.abs(x1-x0),w=d/95,q=span(t,go,go+w);
    if(q>0&&q<1){j.play('Move');j.dir=-s>0?'Right':'Left';j.x=x0+(x1-x0)*q;j.y=y0+(P.portal.y-2-y0)*q;}else if(q>=1){const k=span(t,go+w,go+w+1.8);if(k<1)cross(1-k,true);else if(!P.closed){P.closed=true;j.visible=false;j.portal=null;P.portal.close();}if(!P.back&&k>.4){P.back=true;sound('RiftPass');}}
    camera(dt,[...(j.visible?[j]:[]),{x:P.gate.x,y:P.gate.y-60}]);if(P.closed&&P.portal.done)act('fade');break;}
   case 'fade':camera(dt,[{x:P.gate.x,y:P.gate.y-60}]);if(t>1.35)finish();break;
  }
  // Astra lying on the ground beside the wreck (the same sprite, turned), then helped upright
  Astra.sprite.rotation=-1.45*(Astra.down||0);if(Astra.down)Astra.sprite.position.set(Astra.x+18*Astra.down,Astra.y-8*Astra.down);
  if(!D.ready||run.finished)for(const a of crew)if(a.sprite.visible)a.sprite.zIndex=29540+Math.round((a.y-surface.top)/60);
  if(P.portal&&!P.portal.done)P.portal.tick(dt);if(P.jack&&!P.jack.dead){P.jack.tick(dt);P.jack.draw();}
 };
 // plays every time, like 1-3 and 1-4; Skip is always offered
 M.lines=null;M.i=0;M.d.root.visible=false;M.startCard=false;act('wake');sound('MetalCollapse');
}
