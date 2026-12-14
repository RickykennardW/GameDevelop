// Stage 1-5 follows the crash, then the fallen commander's final Rift.
const scene=runtimeScene,M=scene.__missionStory,run=scene.__campaignRun;
if(!M||M.none||!run||run.disposed||M.def?.Finale!=='jack'||!scene.__jack||!scene.__rift||!scene.__freePlacement)return;
const time=scene.getTimeManager(),real=Math.min(.1,Math.max(0,time.getElapsedTime()/1000/Math.max(.01,time.getTimeScale()>0?time.getTimeScale():1)));
if(scene.__pauseUI?.frameBlocked)return;
if(!M.director)install();
M.director.tick(real);

function install(){
 const C=scene.getGame().__campaign,J=scene.__jack,R=scene.__rift,images=scene.getGame().getImageManager(),surface=scene.__chapterMap.config.Surface,world=scene.getLayer('').getRenderer().getRendererObject();
 const {Warden,Astra}=M.actors,crew=[Warden,Astra],PX=J.config.PixelScale*2,L=M.def.Layout,A=J.config.Animations;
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
 // The shield is visual. The existing finish and buildable area keep their footprints.
 M.shieldOn=false;M.shieldFade=0;scene.__freePlacement.extraBlockers=[];scene.__freePlacement.refresh();M.hub.x=posts[0].x;M.hub.y=posts[0].y;M.hub.cx=(posts[0].x+posts[1].x)/2;M.hub.cy=posts[0].y-46;
 crew.forEach((a,i)=>{a.hx=posts[i].x;a.hy=posts[i].y;snap(a,start[i]);a.caveAlpha=1;});
 Astra.down=1;Warden.face=face(Warden,Astra);
 // ---------------------------------------------------------------- phases
 const set=name=>{P.phase=name;P.age=0;P.shots.push(name);M.untitled=name!=='wakeTalk';};   // the stage title belongs to the first dialogue only
 const act=name=>{M.phase='outpostAction';M.d.root.visible=false;set(name);};
 const talk=(name,phase,a,b)=>{set(name);M.say(phase,(phase==='intro'?M.def.Lines:M.def.Cinematic).slice(a,b));};
 const quiet=()=>{const a=scene.__audio;for(const v of a?.voices||[])if(/^(Jack|Rift|Ember|Fire|Tremor|MetalCollapse|GroundRumble|StoneCrack)/.test(v.key)){v.sound?.stop();v.end=a.now;}};
 const old={line:M.onLine,modal:M.modal,release:M.release,dispose:M.dispose,next:M.next};
 M.onLine=line=>{old.line(line);if(!line)return;if(line.Voice)sound(line.Voice);else if(line.Speaker==='Warden'||line.Speaker==='Astra')sound('Ember'+line.Speaker);};
 M.modal=()=>old.modal()||M.phase==='outpostAction';
 const openPortal=(x,y,side)=>{P.portal=R.open({x,y,side,z:29560});P.portal.story=true;return P.portal;};
 const clearRift=()=>{P.portal?.destroy();P.portal=null;P.dust=[];graphic.clear();glow.clear();};
 const camera=(dt,subjects)=>{M.cameraReach=subjects?1.9:0;if(subjects)M.followOutpost(dt,subjects);else{M.caveCamera=null;scene.__cameraFocus=null;}};
 const enable=skipped=>{
  if(D.ready)return;
  quiet();Astra.down=0;
  crew.forEach((a,i)=>{if(skipped)snap(a,posts[i]);a.face=i?'Left':'Right';a.caveAlpha=1;});
  M.shieldOn=true;M.shieldFade=0;sound('ShieldActivate');
  D.ready=true;M.phase='';M.lines=null;M.d.root.visible=false;set('play');camera();M.afterIntro();
 };
 const expireJack=()=>{
  if(P.jackDead)return;
  const j=P.jack;
  j.portal=null;j.heat=0;j.parts=[];j.tint=0x72717f;j.unlit=true;
  j.play('Defeat',true);j.frame=A.Defeat.Frames-1;j.draw();
  P.jackDead=true;
 };
 const finish=()=>{
  if(M.released)return;
  quiet();expireJack();clearRift();P.closed=true;P.flash=0;
  for(const a of crew){snap(a,P.gate||{x:P.jack.x,y:P.jack.y});a.gone=true;a.caveAlpha=0;a.sprite.visible=false;a.shadow.clear();}
  D.music=false;M.comms.length=0;M.comm=null;camera();
  if(C.complete(run)){
   M.unlock();
   if(!C.save.JackDiedInEmberfall||!C.save.EmberfallDefendersInRift){
    C.save.JackDiedInEmberfall=true;C.save.EmberfallDefendersInRift=true;C.persist();
   }
  }
  old.release();
 };
 D.skip=()=>{M.stats.skipped=true;if(run.finished)finish();else enable(true);};
 M.startJack=()=>{
  M.stats.cinematic=true;M.audioDuck(.4);nav=M.outpostNavigation();
  const fallen=J.fallen,at=fallen||{x:run.boss.enemy.getCenterXInScene(),y:run.boss.enemy.getCenterYInScene()};
  P.jack=fallen?.pup||J.puppet({x:at.x,y:at.y,dir:'Down'});
  J.fallen=null;P.jack.z=29570;P.jack.play('Kneel');P.jack.portal=null;
  talk('fallenLook','cinematic',0,2);
 };
 const approach=()=>{
  const j=P.jack,s=j.x<(surface.left+surface.right)/2?1:-1;
  const goals=[];
  for(const [i,dx] of [[0,100],[1,150]])goals.push(nearest({x:j.x+s*dx,y:j.y+(i?38:12)},goals));
  crew.forEach((a,i)=>{a.path=nav.route(a,goals[i]);a.delay=i*.3;a.caveAlpha=1;});act('gather');
 };
 const lastRift=()=>{
  const mid={x:(Warden.x+Astra.x)/2,y:(Warden.y+Astra.y)/2};
  const j=P.jack,side=mid.x>j.x?1:-1;
  const x=Math.min(surface.right-100,Math.max(surface.left+100,mid.x+side*145));
  P.gate={x,y:Math.min(surface.bottom-24,Math.max(surface.top+260,mid.y+30))};
  act('cast');j.dir=x>j.x?'Right':'Left';j.play('PortalCast',true);sound('RiftCharge');
 };
 M.next=()=>{
  switch(P.phase){
   case 'wakeTalk':act('lookAround');break;
   case 'ruinTalk':act('armDefense');sound('StoryChime');break;
   case 'fallenLook':approach();break;
   case 'fallenTalk':lastRift();break;
   case 'struggleTalk':act('grip');break;
   case 'lastWords':act('die');break;
   case 'farewell':act('suction');break;
   default:old.next();
  }
 };
 M.dispose=()=>{quiet();clearRift();P.jack?.destroy();for(const s of decor)s.destroy();graphic.destroy();glow.destroy();smokeG.destroy();old.dispose();};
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
 const handhold=()=>{
  const a=Warden,b=Astra,x=(a.x+b.x)/2,y=(a.y+b.y)/2-32,skin=0xffd6b1;
  graphic.lineStyle(5,0x332741,.9).moveTo(a.x,y+3).lineTo(x,y).lineTo(b.x,y+3)
   .lineStyle(3,skin,1).moveTo(a.x,y+3).lineTo(x,y).lineTo(b.x,y+3).lineStyle(0);
  graphic.beginFill(skin).drawRect(Math.round(x)-3,Math.round(y)-2,6,4).endFill();
 };
 // ---------------------------------------------------------------- one frame
 D.tick=dt=>{
  if(M.released)return;D.clock+=dt;P.age+=dt;const t=P.age;graphic.clear();glow.clear();drawSmoke(dt);
  if(run.bossKilled)D.music=false;   // "The Fallen Commander" fades out with him
  const j=P.jack,look=q=>{for(const a of crew)a.face=face(a,q);};
  switch(P.phase){
   case 'wake':   // Warden reaches Astra and helps her up
    if(t<1.1)Warden.face=face(Warden,Astra);else if(!P.helped){P.helped=true;const q=nearest({x:Astra.x+(Warden.x<Astra.x?-38:38),y:Astra.y+2},[Astra]);Warden.path=nav.route(Warden,q);}
    walk(Warden,dt,92);if(t>1.1&&!Warden.path.length){P.lift=(P.lift||0)+dt;Warden.face=face(Warden,Astra);Astra.down=1-smooth(span(P.lift,.35,1.25));if(P.lift>1.7){Astra.face=face(Astra,Warden);talk('wakeTalk','intro',0,3);}}
    camera(dt,[ship,...crew]);break;
   case 'wakeTalk':camera(dt,[ship,...crew]);break;
   case 'lookAround':{
    const k=Math.floor(t/.62);Warden.face=['Left','Up','Right','Right'][Math.min(3,k)];Astra.face=['Right','Down','Left','Up'][Math.min(3,k)];
    camera(dt,t<.5||t>2.5?[ship,...crew]:[{x:L.Look[0],y:L.Look[1]},{x:L.Look[2],y:L.Look[3]}]);
    if(t>3.1)talk('ruinTalk','intro',3,10);break;}
   case 'ruinTalk':look(M.i<2?ship:{x:L.Look[2],y:L.Look[3]});camera(dt,[ship,...crew]);break;
   case 'armDefense':{
    const x=Astra.x+19,y=Astra.y-32,k=span(t,.04,.75);
    glow.beginFill(0x6acbf8,.7).drawRect(x-3,y-3,6,6).endFill()
     .lineStyle(2,0xb584ff,.7*(1-k)).drawCircle(x,y,6+k*54).lineStyle(0);
    camera(dt,crew);
    if(t>.8){crew.forEach((a,i)=>{a.path=nav.route(a,posts[i]);a.delay=i*.3;});act('posts');}
    break;}
   case 'posts':{
    const moving=crew.map(a=>walk(a,dt,165));camera(dt,crew);
    if(!moving.some(Boolean))enable(crew.some((a,i)=>dist(a,posts[i])>1));break;}
   case 'play':
    if(J.intro){D.music=true;P.entrance=true;camera(dt,[J.intro.e.__jackState.pup]);}
    else if(P.entrance){P.entrance=false;camera();}
    break;
   case 'fallenLook':look(j);camera(dt,[j,...crew]);break;
   case 'gather':{
    const moving=crew.map(a=>walk(a,dt,220));camera(dt,[j,...crew]);
    if(!moving.some(Boolean)){look(j);talk('fallenTalk','cinematic',2,7);}break;}
   case 'fallenTalk':j.heat=.15+j.clock%1*.18;look(j);camera(dt,[j,...crew]);break;
   case 'cast':
    if(t>.65&&!P.portal){
     openPortal(P.gate.x,P.gate.y,P.gate.x>Warden.x?-1:1);sound('GroundRumble');sound('StoneCrack');
    }
    j.heat=1-span(t,.7,2.8);
    if(P.portal){dust(dt,.45);look(P.gate);}
    camera(dt,[...crew,{x:P.gate.x,y:P.gate.y-60}]);
    if(t>1.7){P.portal.suction();sound('RiftSuction');for(const a of crew){a.from={x:a.x,y:a.y};a.hop=.42;}talk('struggleTalk','cinematic',7,9);}
    break;
   case 'struggleTalk':
    dust(dt,.7);pull(Astra,.14+Math.sin(D.clock*7)*.025);camera(dt,[...crew,{x:P.gate.x,y:P.gate.y-60}]);break;
   case 'grip':{
    dust(dt,.76);
    const q=smooth(span(t,0,.85)),s=P.portal.side;
    Warden.x=Warden.tx=Warden.from.x+(Astra.x+s*24-Warden.from.x)*q;
    Warden.y=Warden.ty=Warden.from.y+(Astra.y-Warden.from.y)*q;
    pull(Astra,.19);handhold();camera(dt,[...crew,{x:P.gate.x,y:P.gate.y-60}]);
    if(t>1){P.gripped=true;for(const a of crew)a.from={x:a.x,y:a.y};j.play('Kneel');talk('farewell','cinematic',9,11);}break;}
   case 'lastWords':
    dust(dt,.3);camera(dt,[j]);break;
   case 'die':
    dust(dt,.25);camera(dt,[j]);
    if(!P.laughed){P.laughed=true;sound('JackLaughSinister');}
    if(t>.8&&!P.exhale){P.exhale=true;j.play('Defeat',true);sound('JackDeath');}
    j.dyingGlow=1-span(t,.8,.8+A.Defeat.Duration);j.heat=.3*j.dyingGlow;
    if(t>=.8+A.Defeat.Duration){
     expireJack();sound('JackIdleBreath');P.flash=1;sound('RiftPass');P.portal.close();act('collapse');
    }
    break;
   case 'farewell':
    dust(dt,.8);pull(Astra,.15);pull(Warden,.15);handhold();camera(dt,[...crew,{x:P.gate.x,y:P.gate.y-60}]);break;
   case 'suction':{
    dust(dt,1);pull(Astra,span(t,-.45,2.55));pull(Warden,span(t,-.42,2.7));
    if(!Astra.gone&&!Warden.gone)handhold();
    camera(dt,[...crew,{x:P.gate.x,y:P.gate.y-60}]);
    if(Astra.gone&&Warden.gone){
     for(const a of crew)P.portal.leave(a.name);
     P.portal.idle();act('afterAbsorption');
    }
    break;}
   case 'afterAbsorption':
    dust(dt,.32);j.dir=P.gate.x>j.x?'Right':'Left';j.heat=.08;camera(dt,[j]);
    if(t>.9)talk('lastWords','cinematic',11,12);break;
   case 'collapse':
    P.flash=Math.max(0,1-t*2);if(!P.portal.done)dust(dt,.38);
    camera(dt,[j,{x:P.gate.x,y:P.gate.y-60}]);
    if(P.portal.done&&t>2.1){P.closed=true;act('fade');}
    break;
   case 'fade':camera(dt,[j]);if(t>1.35)finish();break;
  }
  // Astra lying on the ground beside the wreck (the same sprite, turned), then helped upright
  Astra.sprite.rotation=-1.45*(Astra.down||0);if(Astra.down)Astra.sprite.position.set(Astra.x+18*Astra.down,Astra.y-8*Astra.down);
  if(!D.ready||run.finished)for(const a of crew)if(a.sprite.visible)a.sprite.zIndex=29540+Math.round((a.y-surface.top)/60);
  if(P.portal&&!P.portal.done)P.portal.tick(dt);if(P.jack&&!P.jackDead){P.jack.tick(dt);P.jack.draw();}
 };
 // plays every time, like 1-3 and 1-4; Skip is always offered
 M.lines=null;M.i=0;M.d.root.visible=false;M.startCard=false;act('wake');sound('MetalCollapse');
}
