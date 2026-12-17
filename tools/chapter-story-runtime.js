// Chapters 2 to 5 and the epilogue: the cutscene player (scene.__missionStory.director) for scenes with Finale 'chapter'.
// Data: CampaignConfig.Story.Scenes['Mission<id>'].Script, written by tools/build-saga-story.py (the list of steps is there).
//   Opening -> play -> Event (once, in the break before wave Event.Before) -> Closing -> result screen.
// Presentation only: no wave, Gold, Lives, tower, price or reward is touched. While a scene runs M.modal() holds the game
// (campaign-game-runtime.js) and D.holds() keeps the next wave from being called. SKIP always ends in finish()/enable():
// every sprite, sound and camera change is cleared there and the story flags are written once.
// Every step has a time limit, so a blocked road can never leave the player stuck.
const scene=runtimeScene,M=scene.__missionStory,run=scene.__campaignRun;
if(!M||M.none||!run||run.disposed||M.def?.Finale!=='chapter'||!scene.__rift||!scene.__freePlacement)return;
const time=scene.getTimeManager(),real=Math.min(.1,Math.max(0,time.getElapsedTime()/1000/Math.max(.01,time.getTimeScale()>0?time.getTimeScale():1)));
if(scene.__pauseUI?.frameBlocked)return;
if(!M.director)install();
M.director.tick(real);

function install(){
 const game=scene.getGame(),C=game.__campaign,kit=game.__storyKit,sv=scene.getVariables(),R=scene.__rift,J=scene.__jack,map=scene.__chapterMap.config,surface=map.Surface,world=scene.getLayer('').getRenderer().getRendererObject(),story=kit.story(),art=story.Art;
 const {Warden,Astra}=M.actors,crew=[Warden,Astra],def=M.def,script=def.Script||{},PX=2.7,K=1.35,TOP=29540,ADD=PIXI.BLEND_MODES.ADD;
 const D=M.director={plan:{phase:'',age:0,flash:0},ready:false,clock:0,phase:'',cam:null,q:[],now:null,bg:[],props:new Map(),holos:new Map(),vortex:new Map(),lights:new Map(),pups:new Map(),mobs:new Map(),parts:[],motes:null,
  duo:null,veil:{v:0,to:0,speed:1,color:0x000000},flash:{a:0,color:0xffffff},card:null,quake:{s:0,t:0},known:new Map(),stats:{steps:0,missing:[],late:[],blocked:0,masks:[]}};
 const clamp=v=>Math.max(0,Math.min(1,v)),smooth=q=>q*q*(3-2*q),dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y),lerp=(a,b,q)=>a+(b-a)*q,hex=s=>parseInt(String(s).replace('#',''),16),tr=t=>game.__i18n?game.__i18n.tr(t):t;
 const sound=key=>{if(key&&!D.mute)scene.__audio?.play(key);},snapPx=v=>Math.round(v/PX)*PX,depth=y=>TOP+Math.round((y-surface.top)/20);
 // ---------------------------------------------------------------- layers
 const ground=new PIXI.Graphics(),over=new PIXI.Graphics(),glow=new PIXI.Graphics(),low=new PIXI.Graphics(),pit=new PIXI.Graphics(),ui=new PIXI.Graphics();ground.zIndex=TOP-2;over.zIndex=29660;glow.zIndex=29661;glow.blendMode=ADD;low.zIndex=TOP-1;pit.zIndex=TOP-1.5;low.blendMode=ADD;world.addChild(ground,pit,low,over,glow);   // low: light on the ground, so faces keep their colours
 const text=(size,fill,spacing)=>{const t=new PIXI.Text('',{fontFamily:kit.SERIF,fontSize:size,fill,fontWeight:'bold',letterSpacing:spacing,align:'center',wordWrap:true,wordWrapWidth:900,dropShadow:true,dropShadowBlur:8,dropShadowAlpha:.9,dropShadowDistance:2});t.anchor.set(.5);t.visible=false;return t;};
 const cardTitle=text(44,'#f2dca4',5),cardSub=text(18,'#e8dcc0',3),label=text(15,'#cfeaff',2);label.zIndex=29662;world.addChild(label);
 M.root.addChildAt(ui,M.root.getChildIndex(M.fx));M.root.addChildAt(cardTitle,M.root.getChildIndex(M.fx));M.root.addChildAt(cardSub,M.root.getChildIndex(M.fx));
 const cells=new Map(),cell=(path,x,y,w,h)=>{const base=kit.tex(path);if(!base?.baseTexture)return null;const key=path+x+','+y+','+w;let t=cells.get(key);if(!t)cells.set(key,t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(x,y,w,h)));return t;};
 const sprite=(parent=world)=>{const s=new PIXI.Sprite(PIXI.Texture.EMPTY);s.anchor.set(.5);parent.addChild(s);return s;};
 for(const f of art.StoryFiles)kit.tex(f);
 // ---------------------------------------------------------------- places
 let nav=M.outpostNavigation();
 const points=map.Points,first=points[0],last=points[points.length-1],decos=scene.getObjects('Ground_Decoration');
 const along=q=>{const L=[];let sum=0;for(let i=1;i<points.length;i++){const d=Math.hypot(points[i].X-points[i-1].X,points[i].Y-points[i-1].Y);L.push(d);sum+=d;}let left=q*sum;for(let i=0;i<L.length;i++){if(left<=L[i]||i===L.length-1){const k=clamp(left/L[i]);return{x:lerp(points[i].X,points[i+1].X,k),y:lerp(points[i].Y,points[i+1].Y,k)};}left-=L[i];}};
 // the ground that hangs together: a pocket behind a building or the base is nobody's goal
 // (same 22-unit grid and swept check as nav.route, so every place chosen here can really be walked to)
 const GX=Math.ceil((surface.right-surface.left)/22),GY=Math.ceil((surface.bottom-surface.top)/22);let open=null,openOf=null;
 const clear=(a,b)=>{const n=Math.max(1,Math.ceil(dist(a,b)/4));for(let i=0;i<=n;i++)if(!nav.safe(lerp(a.x,b.x,i/n),lerp(a.y,b.y,i/n)))return false;return true;};
 const ground2=()=>{if(openOf===nav)return open;openOf=nav;const P=i=>({x:surface.left+(i%GX+.5)*22,y:surface.top+(Math.floor(i/GX)+.5)*22}),n=GX*GY,id=new Int32Array(n).fill(-1);for(let i=0;i<n;i++){const p=P(i);if(nav.safe(p.x,p.y))id[i]=0;}let best=0,size=0,next=0;
  for(let i=0;i<n;i++)if(id[i]===0){next++;const q=[i];id[i]=next;for(let k=0;k<q.length;k++){const c=q[k],x=c%GX;for(const m of [x?c-1:-1,x<GX-1?c+1:-1,c-GX,c+GX])if(m>=0&&m<n&&id[m]===0&&clear(P(c),P(m))){id[m]=next;q.push(m);}}if(q.length>size){size=q.length;best=next;}}
  open=[];for(let i=0;i<n;i++)if(id[i]===best){const p=P(i);open.push(p);for(const [dx,dy]of [[11,0],[0,11]]){const q={x:p.x+dx,y:p.y+dy};if(clear(p,q))open.push(q);}}return open;};
 const nearest=(p,taken=[])=>{let best=null,d=Infinity;for(const q of ground2()){const n=Math.hypot(q.x-p.x,q.y-p.y);if(n<d&&taken.every(t=>Math.hypot(t.x-q.x,t.y-q.y)>=40)){best=q;d=n;}}return best?{x:best.x,y:best.y}:{x:p.x,y:p.y};};
 const actor=n=>n==='W'||n==='Warden'?Warden:n==='A'||n==='Astra'?Astra:null;
 // a name: W, A, mid, post0, post1, hub, start, end, path:0.6, @x,y, a prop / puppet / mob id, or a map decoration (Kind or Kind#2); +dx,dy moves it
 const at=ref=>{
  if(typeof ref==='object')return ref;if(ref[0]==='@'){const [x,y]=ref.slice(1).split(',').map(Number);return{x,y};}
  const [name,off]=ref.split('+'),[dx,dy]=off?off.split(',').map(Number):[0,0];let p=actor(name);
  if(!p)p=name==='fallen'?nearest((q=>({x:Math.max(300,Math.min(1560,q.x)),y:Math.max(330,Math.min(900,q.y))}))(D.fallen||along(.62))):name==='mid'?{x:(Warden.x+Astra.x)/2,y:(Warden.y+Astra.y)/2}:name==='hub'?{x:M.hub.cx,y:M.hub.cy+46}:/^post\d$/.test(name)?posts[+name[4]]:name==='start'?{x:first.X,y:first.Y}:name==='end'?{x:last.X,y:last.Y}:name.startsWith('path:')?along(+name.slice(5)):D.pups.get(name)||D.mobs.get(name)||D.props.get(name)||D.vortex.get(name)||D.holos.get(name);
  if(!p){const [kind,n]=name.split('#'),o=decos.filter(o=>o.getVariables().get('Kind').getAsString()===kind)[(n||1)-1];if(o)p={x:o.getCenterXInScene(),y:o.getCenterYInScene()};}
  if(!p)p=D.known.get(name);   // a thing that has just left the stage keeps its last place (lights and camera ease out there)
  if(!p){D.stats.missing.push(ref);console.warn('[chapter story] unknown place '+ref);p=posts[0];}
  else if(name[0]!=='@')D.known.set(name,{x:p.x,y:p.y});
  return dx||dy?{x:p.x+dx,y:p.y+dy}:p;
 };
 const posts=[];{const h=M.hub;posts.push(nearest({x:h.x-25,y:h.y},posts));posts.push(nearest({x:h.x+25,y:h.y},posts));
  // a building on the finish can split them to its two sides, with the shield on neither: then both keep to the side nearer the road
  if(dist(...posts)>90){const keep=dist(posts[0],{x:last.X,y:last.Y})<=dist(posts[1],{x:last.X,y:last.Y})?posts[0]:posts[1],a=nearest({x:keep.x-50,y:keep.y},[keep]),b=nearest({x:keep.x+50,y:keep.y},[keep]);posts.splice(0,2,keep,dist(a,keep)<dist(b,keep)?a:b);}}
 if(posts[0].x>posts[1].x)posts.reverse();
 // The shield is drawn over the two; the finish and the buildable area keep their own footprints.
 M.shieldOn=false;M.shieldFade=0;scene.__freePlacement.extraBlockers=[];scene.__freePlacement.refresh();M.hub.x=posts[0].x;M.hub.y=posts[0].y;M.hub.cx=(posts[0].x+posts[1].x)/2;M.hub.cy=(posts[0].y+posts[1].y)/2-46;
 crew.forEach((a,i)=>{a.hx=posts[i].x;a.hy=posts[i].y;});
 const snap=(a,p)=>{a.x=a.tx=p.x;a.y=a.ty=p.y;a.path=[];a.pose=null;a.air=0;a.rot=0;};
 const toward=(a,b)=>Math.abs(b.x-a.x)>=Math.abs(b.y-a.y)*.8?b.x<a.x?'Left':'Right':b.y<a.y?'Up':'Down';
 const face=(a,to)=>{a.face=['Left','Right','Up','Down'].includes(to)?to:toward(a,at(to));if(a.face==='Left'||a.face==='Right')a.side=a.face;};
 const step=(a,dt,speed)=>{const p=a.path?.[0];if(!p)return false;a.tx=p.x;a.ty=p.y;face(a,p);const d=dist(a,p),q=d?Math.min(1,dt*speed/d):1;a.x+=(p.x-a.x)*q;a.y+=(p.y-a.y)*q;if(q===1){a.path.shift();a.tx=a.x;a.ty=a.y;}return a.path.length>0;};
 // ---------------------------------------------------------------- Warden and Astra: the story poses on top of the walking sheets
 const LOOPS={Shiver:.12,Laugh:.16,Fall:.1,Cry:.4,Cast:0,CastUp:0},frame=M.frame;
 M.frame=(a,dt)=>{
  const p=a.pose;a.sprite.scale.set(K,K);if(!p){frame(a,dt);return;}
  p.age+=dt;const loop=LOOPS[p.name],col=p.fix!=null?p.fix:loop?Math.floor(p.age/loop)%4:p.age<.48?Math.floor(p.age/.16):2+Math.floor((p.age-.48)/.55)%2,t=cell('assets/story/'+a.name.toLowerCase()+'_story.png',Math.min(3,col)*96,art.Poses.indexOf(p.name)*80,96,80);
  if(t){a.sprite.texture=t;if((a.side||a.face)==='Left')a.sprite.scale.x=-K;}
 };
 const pose=(a,name,fix)=>{a.pose=name?{name,age:0,fix}:null;};
 // ---------------------------------------------------------------- bosses as actors (their battle sheets and tools/build-saga-art.py)
 const cfgs={},config=n=>cfgs[n]||(cfgs[n]=sv.get(n+'Config').toJSObject());
 const LOOP={Idle:2,Move:1.3,Throne:2.2,Speak:1.3,Wounded:1.9,Clap:.62,Laugh:.9,LongLaugh:1,Mock:1.6,Smirk:2,Angry:.6,Prep:1.4,Cast:.8},ONCE={Rise:1.8,Command:1.1,Bow:2.8,Rage:1.1,Vanish:1.1,Collapse:2.6};
 const puppet=(name,x,y)=>{
  if(name==='Jack')return jackEcho(x,y);
  const body=sprite(),echo=sprite(),shadow=new PIXI.Graphics();echo.blendMode=ADD;world.addChildAt(shadow,0);
  const p={name,x,y,dir:'Down',mode:'Idle',rest:'Idle',age:0,alpha:1,fade:1,scale:1,ghost:0,clock:Math.random()*9,body,echo,shadow};
  p.play=(mode,rest)=>{p.mode=mode;p.age=0;if(rest)p.rest=rest;};
  p.draw=dt=>{
   p.age+=dt;p.clock+=dt;p.alpha+=Math.sign(p.fade-p.alpha)*Math.min(Math.abs(p.fade-p.alpha),dt*2.2);
   const st=art.BossStory[p.name],own=st.Modes.includes(p.mode),cfg=own?null:config(p.name),side=p.dir==='Left'||p.dir==='Right',view=own?st.Views[side?'Left':'Down']:cfg.Views[p.dir],row=own?st.Modes.indexOf(p.mode):Math.max(0,cfg.Modes.indexOf(p.mode)),once=ONCE[p.mode];
   const col=once?Math.min(7,Math.floor(p.age/once*8)):Math.floor(p.age/(LOOP[p.mode]||1.4)*8)%8,t=cell(view.Image,col*view.CellWidth,row*view.CellHeight,view.CellWidth,view.CellHeight),flip=own&&p.dir==='Right'?-1:1;
   const wave=p.ghost?.62+.2*Math.sin(p.clock*5)+(Math.sin(p.clock*31)>.93?-.3:0):1,jit=p.ghost?Math.round(Math.sin(p.clock*13)*1.4)*PX:0;
   for(const s of [body,echo]){if(t)s.texture=t;s.visible=!!t;s.anchor.set(view.Anchor[0],view.Anchor[1]);s.scale.set(K*p.scale*flip,K*p.scale);s.position.set(p.x+(s===echo?jit+PX:0),p.y);s.zIndex=p.z??depth(p.y);}
   body.alpha=p.alpha*wave;body.tint=p.ghost||0xffffff;echo.visible=!!t&&!!p.ghost;echo.tint=0x7a4bff;echo.alpha=.5*p.alpha;
   shadow.zIndex=(p.z??depth(p.y))-1;shadow.clear();if(!p.ghost)shadow.beginFill(0x000000,.34*p.alpha*(p.mode==='Vanish'||p.mode==='Collapse'?1-clamp(p.age/1.6):1)).drawEllipse(p.x,p.y+1,44*p.scale,12*p.scale).endFill();
  };
  p.destroy=()=>{for(const s of [body,echo,shadow])if(!s.destroyed)s.destroy();};
  return p;
 };
 // Jack has his own rig (jack-boss-runtime.js); after Chapter 1 he is only ever an echo
 const jackEcho=(x,y)=>{const j=J.puppet({x,y,dir:'Down'}),p={name:'Jack',x,y,dir:'Down',mode:'Idle',rest:'Idle',age:0,alpha:1,fade:1,play(m){p.mode=m;},draw(dt){p.age+=dt;p.alpha+=Math.sign(p.fade-p.alpha)*Math.min(Math.abs(p.fade-p.alpha),dt*2.2);j.x=p.x;j.y=p.y;j.z=p.z??depth(p.y);j.dir=p.dir;j.unlit=true;j.tint=0xffb8e0;j.heat=0;j.alpha=p.alpha*(.8+.16*Math.sin(p.age*5));j.tick(dt);j.draw();},destroy(){j.destroy();}};return p;};
 // Chapter monsters walking in a scene (drawn from their own battle sheets; never an Enemy object).
 const mobTex=(type,dir,mode,f)=>scene.__creatures?.texture(type,dir,mode,f);
 const mob=(type,x,y)=>{const s=sprite(),cfg=scene.__creatures?.config.Types[type];return{type,x,y,s,cfg,age:Math.random(),alpha:0,fade:1,dir:'Right',path:null,speed:110,draw(dt){this.age+=dt;this.alpha+=Math.sign(this.fade-this.alpha)*Math.min(Math.abs(this.fade-this.alpha),dt*1.8);const going=this.path&&dist(this,this.path)>3;if(going){const d=dist(this,this.path),q=Math.min(1,dt*this.speed/d);this.dir=toward(this,this.path);this.x+=(this.path.x-this.x)*q;this.y+=(this.path.y-this.y)*q;}
   if(!cfg)return;const mode=going?'Move':'Idle',n=cfg.Frames[mode],t=mobTex(type,this.dir,mode,Math.floor(this.age/cfg.Durations[mode]*n)%n);s.visible=!!t;if(t){const v=cfg.Views[this.dir]||cfg.Views.Right;s.texture=t;s.anchor.set(v.Anchor[0],v.Anchor[1]);s.scale.set(1/scene.__creatures.config.SheetScale*1.6);s.position.set(this.x,this.y+cfg.Ground);s.alpha=this.alpha;s.zIndex=29664;}},destroy(){s.destroy();}};};
 // ---------------------------------------------------------------- props, light, vortices, holograms, particles
 const spark=(x,y,o={})=>{if(D.parts.length<260)D.parts.push(Object.assign({x,y,vx:0,vy:-30,g:0,age:0,life:1,c:0xf6e2a8,n:1,add:true},o));};
 const burst=(p,n,o={})=>{for(let i=0;i<n;i++){const a=Math.random()*6.283,v=(o.v||90)*(.3+Math.random()*.7);spark(p.x,p.y,{...o,vx:Math.cos(a)*v,vy:Math.sin(a)*v*.6-(o.up||0),life:(o.life||.8)*(.5+Math.random()*.6)});}};
 const block=(g,x,y,w,h,c,a)=>g.beginFill(c,clamp(a)).drawRect(snapPx(x),snapPx(y),Math.max(PX,snapPx(w)),Math.max(PX,snapPx(h))).endFill();
 const pline=(g,a,b,c,al,w=1)=>{const n=Math.max(1,Math.ceil(Math.hypot(b.x-a.x,b.y-a.y)/(PX*1.6)));for(let i=0;i<=n;i++)block(g,lerp(a.x,b.x,i/n),lerp(a.y,b.y,i/n),PX*w,PX*w,c,al);};
 const pring=(g,x,y,rx,ry,c,a,n=44,turn=0,gap=0)=>{for(let i=0;i<n;i++){if(gap&&i%gap===0)continue;const t=i/n*6.283+turn;block(g,x+Math.cos(t)*rx,y+Math.sin(t)*ry,PX,PX,c,a);}};
 const drawProp=(p,dt)=>{
  p.age+=dt;p.alpha+=Math.sign(p.fade-p.alpha)*Math.min(Math.abs(p.fade-p.alpha),dt*2.4);let name=p.art;
  if(p.opening!=null){p.opening=Math.min(1,p.opening+dt/1.5);name='Door'+Math.floor(p.opening*4);}
  if(p.on){const a=actor(p.on)||D.pups.get(p.on);p.x=a.x+((a.side||a.face)==='Left'?-1:1)*(p.dx??22);p.y=a.y-(a.air||0)+(p.dy??-24);}
  const i=art.Props.indexOf(name),t=cell('assets/story/saga_props.png',i%8*128,Math.floor(i/8)*128,128,128);if(!t)return;
  p.s.texture=t;p.s.anchor.set(.5,p.on||p.hang?.56:.906);p.s.scale.set(K*(p.scale||1));const bob=p.bob?Math.sin(p.age*2.2)*4:0;p.s.position.set(p.x,p.y+bob-(1-smooth(clamp(p.age/.7)))*(p.rise||0)*-1);p.s.alpha=p.alpha;p.s.zIndex=p.z??(p.on?depth(p.y+60)+1:depth(p.y));
  if(p.glow){const k=p.alpha*(.5+.2*Math.sin(p.age*3));for(let r=3;r>0;r--)glow.beginFill(p.glow,.07*k).drawEllipse(p.x,p.y+bob-(p.on||p.hang?0:34),r*22*(p.scale||1),r*19*(p.scale||1)).endFill();}
 };
 const drawLight=(l,dt)=>{l.age+=dt;l.a+=Math.sign(l.to-l.a)*Math.min(Math.abs(l.to-l.a),dt/(l.t||1));const p=typeof l.ref==='string'?at(l.ref):l.ref,r=l.r*(.94+.06*Math.sin(l.age*3));l.x=p.x;l.y=p.y;for(let i=5;i>0;i--)low.beginFill(l.c,.1*l.a).drawEllipse(p.x,p.y-(l.up??30),r*i/5,r*i/5*(l.flat||.8)).endFill();glow.beginFill(l.c,.045*l.a).drawEllipse(p.x,p.y-(l.up??30),r*.7,r*.56).endFill();};
 // a gate drawn from turning blocks: void (violet) or star (white-gold)
 const VC={void:[0x120620,0x3b1668,0x7a3bd0,0xc79bff],gold:[0x2a1a44,0x8a5cd0,0xf0c86a,0xfff6dc]};
 const drawVortex=(v,dt)=>{
  v.age+=dt;v.r+=(v.to-v.r)*Math.min(1,dt*(v.rate||1.6));const r=v.r,c=VC[v.kind]||VC.void,cx=v.x,cy=v.y;if(r<4)return;
  pit.beginFill(c[0],.94).drawEllipse(cx,cy,r*.92,r*v.flat*.92).endFill();pit.beginFill(c[1],.5).drawEllipse(cx,cy,r*.62,r*v.flat*.62).endFill();
  for(let a=0;a<5;a++)for(let i=0;i<22;i++){const q=i/22,t=a*1.2566+q*4.2-v.age*(1.9+(v.wild||0)),rr=r*(.14+.84*q);block(pit,cx+Math.cos(t)*rr,cy+Math.sin(t)*rr*v.flat,PX*(1+q*1.6),PX*(1+q),q>.75?c[3]:c[2],.35+.6*q);}
  pring(low,cx,cy,r,r*v.flat,c[2],.85,Math.max(24,Math.floor(r*.8)),v.age*.8);pring(low,cx,cy,r*1.07,r*v.flat*1.07,c[3],.4,Math.max(16,Math.floor(r*.4)),-v.age*.5);
  for(let i=3;i>0;i--)low.beginFill(c[2],.035).drawEllipse(cx,cy,r*(1+i*.2),r*v.flat*(1+i*.2)).endFill();
  if(Math.random()<dt*26){const t=Math.random()*6.283,q=r*(1.2+Math.random()*.5);spark(cx+Math.cos(t)*q,cy+Math.sin(t)*q*v.flat,{vx:-Math.cos(t)*q*.9,vy:-Math.sin(t)*q*v.flat*.9,life:.8,c:c[3]});}
 };
 const HOLO={
  // an old recording: a robed figure holding a light, behind running scanlines
  record(h,k,x,y){cone(h,k);const f=Math.sin(h.age*17)>.9?.4:1;for(let i=0;i<15;i++){const w=i<4?5+Math.min(i,2)*2:6+(i-4)*1.7;block(glow,x-w*PX/2,y-62+i*5.2+Math.sin(h.age*9+i)*.8,w*PX,PX*1.2,0x8fe6ff,.5*k*f*(.6+.4*((i+Math.floor(h.age*8))%3?1:0)));}const s=.6+.4*Math.sin(h.age*4);for(const [dx,dy,n]of [[0,0,3],[-9,0,1],[9,0,1],[0,-9,1],[0,9,1]])block(glow,x+26+dx,y-34+dy,PX*n,PX*n,0xfff2c0,k*s);pring(glow,x+26,y-34,22,22,0xf0c86a,.55*k,26,h.age);},
  // a family tree: names that end in one last line, and that line goes to Astra
  tree(h,k,x,y){cone(h,k);const q=clamp(h.age/2.6),N=[[0,-104,0],[-46,-74,.2],[46,-74,.25],[-74,-40,.45],[-22,-40,.5],[26,-40,.55],[74,-40,.6],[2,-6,.85]],E=[[0,1],[0,2],[1,3],[1,4],[2,5],[2,6],[4,7],[5,7]];for(const [a,b]of E){const s=clamp((q-N[b][2]+.18)/.18);if(s>0)pline(glow,{x:x+N[a][0],y:y+N[a][1]},{x:x+lerp(N[a][0],N[b][0],s),y:y+lerp(N[a][1],N[b][1],s)},0x6fd8a0,.6*k);}for(const [dx,dy,t]of N)if(q>t){block(glow,x+dx-8,y+dy-8,16,16,0xbff6c8,.75*k);block(glow,x+dx-3,y+dy-3,6,6,0xfff2c0,k);}if(h.age>2.7){const s=clamp((h.age-2.7)/1);pline(glow,{x:x+2,y:y-2},{x:lerp(x+2,Astra.x,s),y:lerp(y-2,Astra.y-38,s)},0xf0c86a,.9*k);if(s===1)pring(glow,Astra.x,Astra.y-34,30+3*Math.sin(h.age*4),38,0xf0c86a,.7*k,30,h.age);}},
  // every gate of the Nexus, tied to one core
  gates(h,k,x,y){cone(h,k);const r=78;pring(glow,x,y-50,18,18,0xfff2c0,k,20,h.age);for(let i=0;i<7;i++){const a=i/7*6.283+h.age*.16,gx=x+Math.cos(a)*r*1.35,gy=y-50+Math.sin(a)*r*.62,s=clamp(h.age*1.4-i*.3);if(s<=0)continue;pline(glow,{x,y:y-50},{x:lerp(x,gx,s),y:lerp(y-50,gy,s)},0x8a5cd0,.5*k);pring(glow,gx,gy,13,17,h.red?0xff6a7a:0xc79bff,.9*k,18,-h.age*2);block(glow,gx-3,gy-3,6,6,0xffffff,.6*k*(.5+.5*Math.sin(h.age*3+i)));}},
  // the Celestial seal; h.crack 0..1 breaks it
  seal(h,k,x,y){const r=84,c=h.crack?0xffb0a0:0xf0c86a;h.break=Math.min(1,(h.break||0)+(h.crack?.012:0));pring(glow,x,y-50,r,r*.7,c,.85*k,90,h.age*.1,h.crack?5:0);pring(glow,x,y-50,r*.72,r*.5,0x8fe6ff,.6*k,60,-h.age*.14,h.crack?4:0);for(let i=0;i<8;i++){const a=i/8*6.283+h.age*.1,o=h.break*18*(i%3);pline(glow,{x:x+Math.cos(a)*(r*.2+o),y:y-50+Math.sin(a)*(r*.14+o*.6)},{x:x+Math.cos(a)*(r*.66+o),y:y-50+Math.sin(a)*(r*.46+o*.6)},c,.55*k);}if(h.crack&&Math.random()<.4)spark(x+(Math.random()-.5)*r*2,y-50+(Math.random()-.5)*r,{vy:60,g:120,life:.7,c:0xffc9a8});},
  // two towers, one light: the Fusion idea
  fusion(h,k,x,y){cone(h,k);const q=clamp((h.age-1.2)/2.6),m=smooth(q),gap=lerp(74,0,m),T=h.towers;T.forEach((s,i)=>{const t=s.path&&kit.tex(s.path);if(!t){s.s.visible=false;return;}s.s.visible=true;s.s.texture=t;const size=i===2?92:70;s.s.scale.set(size/Math.max(t.width,t.height));s.s.anchor.set(.5);s.s.position.set(i===2?x:x+(i?gap:-gap),y-54+Math.sin(h.age*2+i)*2);s.s.zIndex=29659;s.s.tint=i===2?0xffffff:0xa8e8ff;s.s.alpha=k*(i===2?clamp((h.age-3.8)/.5):.85*(1-clamp((h.age-3.5)/.4)));});
   if(q>0&&q<1)for(let i=0;i<5;i++){let px=x-gap,py=y-54;for(let j=1;j<=6;j++){const nx=x-gap+gap*2*j/6,ny=y-54+(j<6?(Math.random()-.5)*34:0);pline(glow,{x:px,y:py},{x:nx,y:ny},i%2?0xc79bff:0x8fe6ff,.5*k);px=nx;py=ny;}}
   if(h.age>3.6&&!h.done){h.done=true;sound('FusionReaction');burst({x,y:y-54},60,{v:240,c:0xfff2c0,life:1});D.flash={a:.5,color:0xcfeaff};D.quake={s:.4,t:.4};}if(h.age>3.6){const r=30+((h.age-3.6)*60)%70;pring(glow,x,y-54,r,r*.8,0xf0c86a,.6*k*(1-(r-30)/70),40);}},
  // portraits joined by light to the one they report to
  web(h,k,x,y){cone(h,k);const n=h.ring.length;h.ring.forEach((s,i)=>{const a=-Math.PI+Math.PI*(i+.5)/n,gx=x+Math.cos(a)*104,gy=y-44+Math.sin(a)*70,q=clamp(h.age*1.1-i*.35);face2(s,gx,gy,k*q,0x9fe4ff,44);if(q>.4)for(let j=0;j<6;j++){const u=(h.age*.5+j/6+i*.13)%1;block(glow,lerp(gx,x,u),lerp(gy,y-36,u),PX*1.4,PX*1.4,0xf0c86a,.8*k);}});const c=clamp(h.age-.5-n*.35);face2(h.mid,x,y-36,k*c,h.tint||0xbfd8ff,62);}
 };
 const cone=(h,k)=>low.beginFill(0x6fc8ff,.12*k).drawPolygon([h.x-9,h.y+4,h.x+9,h.y+4,h.x+92,h.y-70-h.lift,h.x-92,h.y-70-h.lift]).endFill();
 const face2=(s,x,y,a,tint,size)=>{const t=s.path&&kit.tex(s.path);if(!t){s.s.visible=false;return;}s.s.visible=a>0;s.s.texture=t;s.s.scale.set(size/Math.max(t.width,t.height));s.s.position.set(x,y);s.s.tint=tint;s.s.alpha=.85*a*(Math.sin(D.clock*19+x)>.94?.4:1);s.s.zIndex=29659;pring(glow,x,y,size*.58,size*.58,tint,.6*a,30,D.clock*.6);};
 const MOTE={bloom:[0xe9b8ff,0xffd9f6,0xc79bff],gold:[0xf6e2a8,0xfff6dc,0xf0c86a],snow:[0xffffff,0xd6ecff,0xbfe0ff],void:[0xc79bff,0x7a3bd0,0xf0c86a],sea:[0x8fe6ff,0xd2fbff,0x5fc9e8],leaf:[0x9fe08a,0xe6f2a0,0x6fb870]};
 const drawMotes=dt=>{const m=D.motes;if(!m)return;const c=scene.__cameraFocus||{x:960,y:560},w=520,h=330;while(m.list.length<m.n)m.list.push({x:c.x+(Math.random()-.5)*2*w,y:c.y+(Math.random()-.5)*2*h,a:Math.random()*6,s:.4+Math.random()*.8,c:MOTE[m.kind][Math.floor(Math.random()*3)]});
  for(const p of m.list){p.a+=dt;const snow=m.kind==='snow',fall=m.kind==='leaf';p.x+=dt*(snow?-150*p.s-60:Math.sin(p.a*1.3)*16+(fall?22:0));p.y+=dt*(snow?70*p.s:fall?26*p.s:-20*p.s);if(p.x<c.x-w)p.x+=2*w;if(p.x>c.x+w)p.x-=2*w;if(p.y<c.y-h)p.y+=2*h;if(p.y>c.y+h)p.y-=2*h;const a=(snow?.8:.35+.4*Math.sin(p.a*2.4))*m.a;block(snow||fall?over:glow,p.x,p.y,snow?PX*(1+p.s*1.4):PX,PX,p.c,a);}m.a=Math.min(1,m.a+dt);};
 // ---------------------------------------------------------------- the epilogue's garden: a picture of its own over the whole screen
 const E={on:false};
 const garden=()=>{
  const root=E.root=new PIXI.Container(),land=E.land=new PIXI.Container();land.sortableChildren=true;M.root.addChildAt(root,0);E.sky=new PIXI.Graphics();E.far=new PIXI.Graphics();E.far.blendMode=ADD;root.addChild(E.sky,land);E.on=true;E.age=0;E.cam={x:470,y:400,z:1.35};E.to={...E.cam};E.rate=1;E.petals=[];E.star=0;
  const add=(path,x,y,o={})=>{const s=new PIXI.Sprite(PIXI.Texture.EMPTY);s.anchor.set(.5,o.ay??.5);s.position.set(x,y);s.zIndex=o.z??y;s.tint=o.tint??0xffffff;land.addChild(s);const it={s,path,...o,x,y};E.items.push(it);return it;};E.items=[];
  add('assets/map/campaign/emberfall/level_P-1.png',896,584,{z:-2000,tint:0x6a74b4,w:1792});
  E.grass=new PIXI.Graphics();E.grass.zIndex=-1500;land.addChild(E.grass);
  let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647,hash=(x,y)=>{const n=Math.sin(x*12.9898+y*78.233)*43758.5453;return n-Math.floor(n);};
  // the garden has grown over the old lava cracks: a moonlit meadow, a worn path to the grave, beds of small flowers
  const BEDS=[[1120,430,620,330],[540,480,420,230],[1180,820,600,230],[440,820,420,210],[900,630,800,170]],U=PX*3,patch=(x,y)=>{const a=Math.floor(x/74),b=Math.floor(y/52),u=x/74-a,v=y/52-b,f=k=>k*k*(3-2*k);return lerp(lerp(hash(a,b),hash(a+1,b),f(u)),lerp(hash(a,b+1),hash(a+1,b+1),f(u)),f(v));},GREEN=[0x16302f,0x1b3a36,0x21463d,0x285244,0x30604c];
  const way=(x,y)=>Math.min(Math.abs(y-612-Math.sin(x*.012)*7)+(x<470?470-x:0)+(x>1150?x-1150:0),Math.hypot((x-1148)*.9,Math.max(0,Math.abs(y-560)-46)));
  for(let y=70;y<1050;y+=U)for(let x=90;x<1740;x+=U){const d=Math.min(...BEDS.map(([cx,cy,rx,ry])=>Math.hypot((x-cx)/rx,(y-cy)/ry))),n=hash(x,y);if(d>.9&&n<(d-.9)*7)continue;const k=patch(x,y),w=way(x,y);const c=w<15+n*9?[0x4a4658,0x524d62,0x433f52][Math.floor(n*3)]:GREEN[Math.max(0,Math.min(4,Math.floor(k*5+n*1.3-.4)))];E.grass.beginFill(c,1).drawRect(snapPx(x),snapPx(y),U+.5,U+.5).endFill();}
  for(let i=0;i<900;i++){const x=130+rnd()*1570,y=110+rnd()*900;if(way(x,y)<34||!BEDS.some(([cx,cy,rx,ry])=>Math.hypot((x-cx)/rx,(y-cy)/ry)<.9))continue;E.grass.beginFill([0x3c7258,0x4a8566][i%2],.75).drawRect(snapPx(x),snapPx(y),PX,PX*(2+i%2)).drawRect(snapPx(x)+PX*2,snapPx(y)+PX,PX,PX*2).endFill();}
  for(let i=0;i<46;i++){const cx=180+rnd()*1460,cy=170+rnd()*800,c=[0xa884e0,0xd8a8d8,0x8fa8e8,0xe0d0b0][i%4];for(let f=0;f<9;f++){const x=cx+(rnd()-.5)*74,y=cy+(rnd()-.5)*40;if(way(x,y)<36||Math.hypot(x-1180,y-500)<60||Math.hypot(x-512,y-380)<190)continue;E.grass.beginFill(0x3f7a5a,1).drawRect(snapPx(x),snapPx(y)+PX,PX,PX*2).endFill().beginFill(c,.9).drawRect(snapPx(x)-PX,snapPx(y),PX*3,PX).drawRect(snapPx(x),snapPx(y)-PX,PX,PX*3).endFill().beginFill(0xfff2c0,.9).drawRect(snapPx(x),snapPx(y),PX,PX).endFill();}}
  add('assets/environment/chapter01/C01_ENV_PROLOGUE_HOUSE_001/C01_ENV_PROLOGUE_HOUSE_001_default.png',512,338,{w:416,tint:0xaeb4e6,z:420});
  for(const [x,y,k,w]of [[800,350,0,250],[985,290,1,280],[1390,300,2,280],[1560,420,0,250],[900,900,1,290],[1480,880,2,300],[690,960,0,260],[1190,1010,1,300],[1660,690,2,260],[1170,250,2,300],[280,900,1,270],[1080,740,0,0]])if(w)add('assets/story/bloom_trees.png',x,y,{ay:.985,tree:k,w,ph:rnd()*6});
  E.grave=add('assets/story/saga_props.png',1180,470,{prop:'Grave',ay:.906,scale:1.45});E.flowers=null;
  E.glow=new PIXI.Graphics();E.glow.blendMode=ADD;E.glow.zIndex=5000;land.addChild(E.glow);E.front=new PIXI.Graphics();E.front.zIndex=5001;land.addChild(E.front);
  E.man={x:560,y:612,face:'Right',path:[],pose:null,anim:0,bouquet:true,s:new PIXI.Sprite(PIXI.Texture.EMPTY),sh:new PIXI.Graphics()};E.man.s.anchor.set(.5,.94);land.addChild(E.man.s,E.man.sh);
  E.hand=new PIXI.Sprite(PIXI.Texture.EMPTY);E.hand.anchor.set(.5,.75);land.addChild(E.hand);
  E.stars=[];for(let i=0;i<260;i++)E.stars.push({x:rnd(),y:rnd(),s:1+Math.floor(rnd()*2.3),p:rnd()*6});
 };
 const propCell=name=>{const i=art.Props.indexOf(name);return cell('assets/story/saga_props.png',i%8*128,Math.floor(i/8)*128,128,128);};
 const drawGarden=(dt,W,H)=>{
  E.age+=dt;const c=E.cam,q=Math.min(1,dt*E.rate);for(const k of ['x','y','z'])c[k]+=(E.to[k]-c[k])*q;
  const base=Math.max(W/1500,H/900),z=base*c.z,vw=W/z,vh=H/z,x=Math.max(vw/2+30,Math.min(1762-vw/2,c.x)),y=Math.min(1040-vh/2,c.y);E.land.scale.set(z);E.land.position.set(W/2-x*z,H/2-y*z);
  // the night sky goes up from behind the garden
  const horizon=H/2+(40-y)*z,g=E.sky.clear();g.beginFill(0x070a22).drawRect(0,0,W,H).endFill();for(let i=0;i<10;i++)g.beginFill([0x0a0e2c,0x0e1236,0x131742,0x1a1c4e,0x23225a,0x2c2765,0x372d70,0x43347a,0x503c84,0x5d458c][i],.55).drawRect(0,horizon-(10-i)*H*.1,W,H*.1+1).endFill();
  const bright=clamp(E.star);for(const s of E.stars){const sy=horizon-40-s.y*H*1.7,a=.35+.5*Math.sin(E.age*1.4+s.p);if(sy>-10&&sy<horizon)g.beginFill(s.s>2?0xfff2d0:0xcdd8ff,clamp(a)).drawRect(Math.round(s.x*W),Math.round(sy),s.s,s.s).endFill();}
  {const sx=W*.5,sy=horizon-H*.98,r=2+3*bright,p=.85+.15*Math.sin(E.age*2);if(sy>-200){g.beginFill(0xfff6dc,.5+.5*bright).drawRect(sx-r/2,sy-r/2,r,r).endFill();for(let i=1;i<=9;i++){const a=bright*p*(1-i/10);g.beginFill(0xfff2c0,a*.8).drawRect(sx-i*r*1.6,sy-1,i*r*3.2,2).drawRect(sx-1,sy-i*r*2.2,2,i*r*4.4).endFill().beginFill(0xbfa8ff,.03*bright).drawCircle(sx,sy,i*r*3).endFill();}}}
  for(const it of E.items){const t=it.tree!=null?cell(it.path,it.tree*224,0,224,256):it.prop?propCell(it.prop):kit.tex(it.path);if(!t)continue;it.s.texture=t;it.s.scale.set(it.scale||it.w/t.width);if(it.tree!=null){it.s.skew.x=Math.sin(E.age*.8+it.ph)*.022;it.s.tint=0xdcd4ff;}}
  const gl=E.glow.clear(),fr=E.front.clear();for(const it of E.items)if(it.tree!=null){const cy=it.y-it.w*.74,p=.8+.2*Math.sin(E.age*1.1+it.ph);for(let i=4;i>0;i--)gl.beginFill(0xb98cff,.035*p).drawEllipse(it.x,cy,it.w*.2*i,it.w*.16*i).endFill();gl.beginFill(0xc79bff,.05).drawEllipse(it.x,it.y-4,it.w*.42,it.w*.12).endFill();}
  const lamp=[[452,420],[585,428]];for(const [lx,ly]of lamp)for(let i=3;i>0;i--)gl.beginFill(0xffc97a,.06).drawCircle(lx,ly,i*20).endFill();
  if(E.petals.length<70&&Math.random()<dt*30){const T=E.items.filter(i=>i.tree!=null),t=T[Math.floor(Math.random()*T.length)];E.petals.push({x:t.x+(Math.random()-.5)*t.w*.8,y:t.y-t.w*.75,f:t.y+10+Math.random()*30,a:Math.random()*6,c:[0xe9b8ff,0xffd9f6,0xfff2c0][Math.floor(Math.random()*3)]});}
  E.petals=E.petals.filter(p=>{p.a+=dt;p.x+=dt*(26+Math.sin(p.a*2)*22);p.y+=dt*(24+Math.sin(p.a*3)*8);fr.beginFill(p.c,.9).drawRect(snapPx(p.x),snapPx(p.y),PX*(Math.sin(p.a*4)>0?2:1),PX).endFill();return p.y<p.f;});
  for(let i=0;i<16;i++){const a=i*2.4+E.age*.25,px=1180+Math.cos(a)*(90+i*9),py=440+Math.sin(a*1.3)*70-((E.age*9+i*13)%60);gl.beginFill(0xfff2c0,.35+.35*Math.sin(E.age*2+i)).drawRect(snapPx(px),snapPx(py),PX,PX).endFill();}
  const m=E.man,moving=step(m,dt,78);m.anim+=dt;const talk=M.d.root.visible&&M.d.typing();
  if(m.pose){m.pose.age+=dt;const n=m.pose.age<.64?Math.floor(m.pose.age/.16):2+Math.floor((m.pose.age-.64)/.7)%2,t=cell('assets/story/warden_older_story.png',Math.min(3,n)*96,art.Poses.indexOf(m.pose.name)*80,96,80);if(t)m.s.texture=t;m.s.scale.set((m.side||m.face)==='Left'?-K:K,K);}
  else{const col=moving?2+Math.floor(m.anim/.17)%4:talk?6+Math.floor(m.anim/.18)%2:Math.floor(m.anim/.7)%2,t=cell('assets/story/warden_older_sheet.png',col*64,({Down:0,Left:1,Right:2,Up:3})[m.face]*80,64,80);if(t)m.s.texture=t;m.s.scale.set(K);}
  m.s.position.set(m.x,m.y);m.s.zIndex=m.y;m.sh.zIndex=m.y-1;m.sh.clear().beginFill(0x000000,.34).drawEllipse(m.x,m.y-1,19,6.5).endFill();
  const b=propCell('Bouquet');E.hand.visible=!!b&&m.bouquet;if(b){E.hand.texture=b;E.hand.scale.set(.9);E.hand.position.set(m.x+((m.side||m.face)==='Left'?-17:17),m.y-18);E.hand.zIndex=m.face==='Up'?m.y-2:m.y+1;}
  // pictures on the cover of the world: nothing of the battlefield may show through
  scene.__cameraFocus=null;
 };
 const endGarden=()=>{if(!E.on)return;E.on=false;E.root.destroy({children:true,texture:false,baseTexture:false});};
 // ---------------------------------------------------------------- the steps. A step may return an updater (dt) => finished.
 const hold=t=>{let left=t;return dt=>(left-=dt)<=0;};
 const gone=a=>a.gone=true,back=a=>{a.gone=false;a.caveAlpha=1;};
 const limit=(f,s)=>{f.limit=s;return f;};
 const walkTo=(a,p,speed)=>{back(a);pose(a);D.duo=null;const other=a===Warden?Astra:Warden,goal=nearest(p,[other.goal||other]);a.goal=goal;a.path=nav.safe(a.x,a.y)?nav.route(a,goal):(()=>{const q=nearest(a);return[q,...nav.route(q,goal)];})();const far=a.path.length?dist(a.path.at(-1),goal):dist(a,goal);if(far>60){D.stats.blocked++;(D.stats.blockedAt||(D.stats.blockedAt=[])).push(D.step+' from '+Math.round(a.x)+','+Math.round(a.y)+' to '+Math.round(goal.x)+','+Math.round(goal.y));a.path=[];}return limit(dt=>{const on=step(a,dt,speed);if(!on)a.goal=null;return!on;},14);};
 const OPS={
  wait:t=>hold(+t),join:()=>()=>!D.bg.length,mark:()=>{},
  walk:(a,p,o)=>walkTo(actor(a),at(p),+o.v||125),
  put:(a,p,o)=>{const q=at(p);a=actor(a);back(a);snap(a,o.free?{x:q.x,y:q.y}:nearest(q,[a===Warden?Astra:Warden].filter(x=>!x.gone)));},
  hide:a=>gone(actor(a)),show:a=>back(actor(a)),
  face:(a,to)=>face(actor(a),to),look:to=>{for(const a of crew)face(a,to);},
  pose:(a,name,to,o)=>{a=actor(a);back(a);if(to)face(a,to);pose(a,name,o?.f!=null?+o.f:null);sound(o?.s);return o?.t?hold(+o.t):undefined;},
  hop:a=>{actor(a).hop=.5;},
  // down out of the sky, landing hard
  fall:(a,p,o)=>{a=actor(a);back(a);const q=nearest(at(p),[a===Warden?Astra:Warden].filter(x=>!x.gone)),T=+o.t||1.2,H=+o.air||430,dx=+o.dx||0;let t=0;snap(a,{x:q.x+dx,y:q.y});pose(a,'Fall');a.air=H;sound(a.name+'Surprise');return dt=>{t+=dt;const k=clamp(t/T);a.x=a.tx=q.x+dx*(1-k);a.air=H*(1-k*k);a.rot=(1-k)*(dx>0?-1:1)*2.2;if(k<1)return false;a.rot=0;a.air=0;pose(a,'Lie',0);a.side=dx>0?'Left':'Right';sound('BodyFall');sound(a.name+'Hurt');D.quake={s:.5,t:.3};for(let i=0;i<26;i++)spark(a.x+(Math.random()-.5)*50,a.y,{vx:(Math.random()-.5)*150,vy:-30-Math.random()*70,g:190,life:.5+Math.random()*.4,c:hex(o.dust||'d8c49a'),add:false,n:2});return true;};},
  down:a=>pose(actor(a),'Lie',0),
  rise:a=>{a=actor(a);let t=0;pose(a,'Lie',2);return dt=>{t+=dt;a.pose&&(a.pose.fix=t<.5?2:3);if(t<1.05)return false;pose(a);return true;};},
  // the two step to each other: Warden left, Astra right
  meet:(o={})=>{const gap=+o.gap||70,c={x:(Warden.x+Astra.x)/2,y:(Warden.y+Astra.y)/2};let L={x:c.x-gap/2,y:c.y},Q={x:c.x+gap/2,y:c.y};pose(Warden);pose(Astra);if(Warden.x>Astra.x&&dist(Warden,Astra)>30){const n=nearest({x:Warden.x+gap,y:Warden.y});Q=n;L={x:n.x-gap,y:n.y};}for(const [a,p]of [[Warden,L],[Astra,Q]]){a.path=dist(a,p)>90?nav.route(a,nearest(p)).concat([p]):[p];}return limit(dt=>{const m=crew.map(a=>step(a,dt,95));if(m.some(Boolean))return false;face(Warden,'Right');face(Astra,'Left');return true;},9);},
  duo:(name,o)=>{if(!name||name==='off'){D.duo=null;for(const a of crew)pose(a);return;}const c=D.duo||{x:(Warden.x+Astra.x)/2,y:(Warden.y+Astra.y)/2,age:0};D.duo={...c,name,age:0};const gap={BothHands:35,Hug:21,HugTight:16}[name]||24;Warden.x=Warden.tx=c.x-gap;Astra.x=Astra.tx=c.x+gap;Warden.y=Warden.ty=Astra.y=Astra.ty=c.y;face(Warden,'Right');face(Astra,'Left');return o?.t?hold(+o.t):undefined;},
  say:n=>{const lines=D.lines.slice(D.li,D.li+ +n);D.li+= +n;D.said=false;M.untitled=D.titled;D.titled=true;M.say(D.talk,lines);return limit(()=>D.said,Infinity);},
  cam:(...refs)=>{const o=refs.at(-1)&&typeof refs.at(-1)==='object'?refs.pop():{};D.cam=refs[0]==='off'?null:{refs,reach:+o.reach||1.9};},
  snd:key=>sound(key),song:id=>{D.song=id==='none'?'':id==='off'?undefined:id;},duck:v=>M.audioDuck(+v),
  prop:(id,name,p,o)=>{let q=D.props.get(id);if(q&&!p){q.art=name;return;}q?.s.destroy();const on=p.startsWith('on:')?p.slice(3):null,w=on?{x:0,y:0}:o.snap?nearest(at(p)):at(p);q={id,art:name,x:w.x,y:w.y,on,s:sprite(),age:0,alpha:o.now?1:0,fade:1,scale:+o.scale||1,bob:!!o.bob,hang:!!o.hang,glow:o.glow?hex(o.glow):0,rise:+o.rise||0,dx:o.dx!=null?+o.dx:undefined,dy:o.dy!=null?+o.dy:undefined,keep:!!o.keep,z:o.z?+o.z:undefined};D.props.set(id,q);},
  unprop:id=>{const q=D.props.get(id);if(q){q.fade=0;q.dead=true;}},
  open:id=>{const q=D.props.get(id);q.opening=0;sound('StoneDoor');D.quake={s:.25,t:1.2};return hold(1.6);},
  light:(id,ref,o)=>{D.lights.set(id,{ref:/^[@]/.test(ref)?at(ref):ref,c:hex(o.c||'fff2c0'),r:+o.r||120,a:0,to:+o.a||1,t:+o.t||1,up:o.up!=null?+o.up:undefined,flat:+o.flat||0,age:0});},
  unlight:(id,o)=>{const l=D.lights.get(id);if(l){l.to=0;l.t=+o?.t||.6;l.dead=true;}},
  vortex:(id,p,o)=>{const q=at(p);D.vortex.set(id,{x:q.x,y:q.y,r:+o.from||4,to:+o.r||90,flat:+o.flat||1,kind:o.kind||'void',rate:+o.rate||0,wild:+o.wild||0,age:0});sound(o.s??'RiftOpen');},
  size:(id,r,o)=>{const v=D.vortex.get(id);if(v){v.to=+r;v.rate=+o?.rate||1.2;if(o?.wild)v.wild=+o.wild;}},
  unvortex:(id,o)=>{const v=D.vortex.get(id);if(v){v.to=0;v.rate=+o?.rate||2.2;v.dead=true;sound(o?.s??'RiftClose');}},
  holo:(id,kind,p,o)=>{const q=at(p),h={x:q.x,y:q.y,kind,lift:p.startsWith('machine')?58:0,age:0,a:0,crack:+o.crack||0,red:!!o.red,tint:o.tint?hex(o.tint):0,own:[]},pic=path=>{const it={path,s:sprite()};h.own.push(it.s);return it;};if(kind==='fusion')h.towers=[towerImage(o.a),towerImage(o.b),'assets/towers/fusion/'+o.c+'/index/e1_portrait.png'].map(pic);if(kind==='web'){h.ring=o.ring.split(',').map(n=>pic(story.Speakers[n].Portraits.neutral));h.mid=pic(story.Speakers[o.mid].Portraits.neutral);}D.holos.set(id,h);sound(o.s||'HologramOn');},
  crack:id=>{const h=D.holos.get(id);if(h)h.crack=1;sound('SealCrack');D.quake={s:.5,t:.7};},
  unholo:id=>{const h=D.holos.get(id);if(h)h.dead=true;},
  boss:(name,p,o)=>{const id=o.id||name,q=at(p),b=puppet(name,q.x,q.y);D.pups.get(id)?.destroy();b.alpha=o.now?1:0;b.dir=o.dir||'Down';b.mode=o.mode||'Idle';b.rest=LOOP[b.mode]?b.mode:'Idle';b.ghost=o.ghost?hex(o.ghost):0;b.scale=+o.scale||1;b.z=o.z?+o.z:undefined;D.pups.set(id,b);},
  act:(id,mode,o)=>{const b=D.pups.get(id);b.play(mode,o?.rest||(LOOP[mode]?mode:null));sound(o?.s);return o?.t?hold(+o.t):undefined;},
  turn:(id,dir)=>{D.pups.get(id).dir=dir;},
  go:(id,p,o)=>{const b=D.pups.get(id),q=at(p);b.mode='Move';b.rest='Idle';const v=+o.v||70;return limit(dt=>{const d=dist(b,q);if(d<3){b.play('Idle');if(o.dir)b.dir=o.dir;return true;}b.dir=toward(b,q);const k=Math.min(1,dt*v/d);b.x+=(q.x-b.x)*k;b.y+=(q.y-b.y)*k;return false;},12);},
  unboss:(id,o)=>{const b=D.pups.get(id);if(b){b.fade=0;b.dead=true;if(o?.now){b.destroy();D.pups.delete(id);}}},
  mob:(id,type,from,to,o)=>{const a=at(from),m=mob(type,a.x,a.y);m.speed=+o.v||95;m.path=to==='-'?null:at(to);D.mobs.set(id,m);},
  mobs:(to,o)=>{for(const m of D.mobs.values()){if(to==='off')m.dead=true;else m.path=at(to);if(to==='off')m.fade=0;}return o?.t?hold(+o.t):undefined;},
  burst:(p,o)=>{const q=at(p);burst({x:q.x,y:q.y-(o.up!=null?+o.up:30)},+o.n||36,{c:hex(o.c||'fff2c0'),v:+o.v||150,life:+o.life||.9});sound(o.s);},
  motes:(kind,o)=>{D.motes=kind==='off'?null:{kind,n:+o?.n||46,a:0,list:[]};},
  flash:(a,o)=>{D.flash={a:+a,color:hex(o?.c||'ffffff'),rate:+o?.rate||1.6};},
  fade:(v,o)=>{D.veil.to=+v;D.veil.speed=1/(+o?.t||1.2);D.veil.color=hex(o?.c||'000000');if(o?.now)D.veil.v=+v;const t=o?.now?0:+o?.t||1.2;return hold(t);},
  shake:(s,t)=>{D.quake={s:+s,t:+t};},
  card:(title,sub,o)=>{const T=+o?.t||3.2;D.card={title:def[title]||'',sub:sub&&sub!=='-'?def[sub]||'':'',age:0,life:T};return hold(T);},
  flag:name=>setFlag(name,true),
  // the last push: Astra's light carries Warden away
  carry:(a,p,o)=>{a=actor(a);const q=at(p),f={x:a.x,y:a.y},T=+o.t||1.8;let t=0;pose(a,'Fall');return dt=>{t+=dt;const k=smooth(clamp(t/T));a.x=a.tx=lerp(f.x,q.x,k);a.y=a.ty=lerp(f.y,q.y,k);a.air=Math.sin(k*Math.PI)*70;if(Math.random()<.8)spark(a.x+(Math.random()-.5)*34,a.y-a.air-30+(Math.random()-.5)*50,{vy:-12,life:.9,c:0xfff2c0});if(k<1)return false;a.air=0;pose(a);return true;};},
  // out through a gate, or in through one
  into:(a,p,o)=>{a=actor(a);const q=at(p),f={x:a.x,y:a.y},T=+o.t||1.1;let t=0;pose(a);face(a,q);return dt=>{t+=dt;const k=clamp(t/T);a.x=lerp(f.x,q.x,k);a.y=lerp(f.y,q.y,k);a.tx=a.x+(k<1?9*Math.sign(q.x-f.x||1):0);a.ty=a.y;a.caveAlpha=1-clamp((k-.45)/.55);if(k<1)return false;gone(a);sound('RiftPass');return true;};},
  from:(a,p,to,o)=>{a=actor(a);const f=at(p),q=nearest(at(to),[a===Warden?Astra:Warden].filter(x=>!x.gone)),T=+o.t||1.2;let t=0;back(a);snap(a,f);a.caveAlpha=0;face(a,q);sound('RiftPass');return dt=>{t+=dt;const k=clamp(t/T);a.x=lerp(f.x,q.x,k);a.y=lerp(f.y,q.y,k);a.tx=a.x+(k<1?9*Math.sign(q.x-f.x||1):0);a.ty=a.y;a.caveAlpha=clamp(k*2.2);return k>=1;};},
  // the epilogue
  garden:()=>garden(),
  gcam:(x,y,z,o)=>{E.to={x:+x,y:+y,z:+z};E.rate=+o?.rate||.5;if(o?.now)E.cam={...E.to};return o?.t?hold(+o.t):undefined;},
  gwalk:(x,y)=>{const m=E.man;m.pose=null;m.path=[{x:+x,y:+y}];return limit(()=>!m.path.length,24);},
  gface:d=>{E.man.face=d;if(d==='Left'||d==='Right')E.man.side=d;},
  gpose:(name,o)=>{E.man.pose=name==='off'?null:{name,age:0};return o?.t?hold(+o.t):undefined;},
  glay:()=>{E.man.bouquet=false;const s=new PIXI.Sprite(PIXI.Texture.EMPTY);s.anchor.set(.5,.906);s.position.set(1180,492);s.zIndex=492;E.land.addChild(s);E.items.push({s,prop:'BouquetLaid',scale:1.2,x:1180,y:492});sound('FlowerRest');},
  gstar:t=>{let a=0;return dt=>{a+=dt/ +t;E.star=smooth(clamp(a));return a>=1;};}
 };
 const towerImage=name=>game.getSceneAndExtensionsData(scene.getName()).sceneData.objects.find(o=>o.name===name)?.animations?.[0]?.directions?.[0]?.sprites?.[0]?.image||'';
 const parse=s=>{const a=s.trim().split(/\s+/),args=[],o={};for(const w of a.slice(1)){const i=w.indexOf('=');if(i>0)o[w.slice(0,i)]=w.slice(i+1);else args.push(w);}return{op:a[0],args,o};};
 const exec=s=>{const {op,args,o}=parse(s),f=OPS[op];D.stats.steps++;D.step=s;if(!f)throw new Error('[chapter story] unknown step '+s);const want={walk:3,put:3,pose:4,fall:3,duo:2,prop:4,light:3,unlight:2,vortex:3,size:3,unvortex:2,holo:4,boss:3,act:3,go:3,unboss:2,mob:5,mobs:2,burst:2,motes:2,flash:2,fade:2,card:3,carry:3,into:3,from:4,gcam:4,gpose:2,meet:1}[op];if(want){while(args.length<want-1)args.push(undefined);args[want-1]=o;}else if(op==='cam')args.push(o);return f(...args);};
 const setFlag=(k,v)=>{if(C.save[k]!==v){C.save[k]=v;C.persist();}};
 const applyFlags=list=>{for(const k of list||[])setFlag(k,true);};
 const run2=(steps,talk,lines,done)=>{D.q=[...steps];D.now=null;D.bg=[];D.talk=talk;D.lines=lines;D.li=0;D.done=done;M.phase='outpostAction';M.lines=null;M.d.root.visible=false;};
 const pump=dt=>{
  D.bg=D.bg.filter(b=>{b.age+=dt;return !b.f(dt)&&b.age<(b.f.limit||16);});
  if(D.now){D.now.age+=dt;if(!D.now.f(dt)){if(D.now.age<(D.now.f.limit||16))return;D.stats.late.push(D.now.s);}D.now=null;}
  let n=0;while(!D.now&&D.q.length&&n++<60){const s=D.q.shift(),bg=s[0]==='&',f=exec(bg?s.slice(1):s);if(typeof f!=='function')continue;if(bg)D.bg.push({f,age:0});else D.now={f,age:0,s};}
  if(!D.now&&!D.q.length&&D.done){const d=D.done;D.done=null;d();}
 };
 const clearStage=()=>{
  for(const p of D.pups.values())p.destroy();for(const m of D.mobs.values())m.destroy();for(const [k,p]of [...D.props])if(!p.keep){p.s.destroy();D.props.delete(k);}for(const h of D.holos.values())for(const s of h.own)s.destroy();
  for(const k of ['pups','mobs','holos','vortex','lights'])D[k].clear();R.clear();D.parts=[];D.motes=null;D.duo=null;D.card=null;D.quake={s:0,t:0};D.flash={a:0,color:0xffffff};for(const a of crew){a.pose=null;a.air=0;a.rot=0;a.goal=null;a.path=[];a.sprite.rotation=0;}
 };
 const quiet=()=>{const a=scene.__audio;for(const v of a?.voices||[])if(D.stageSounds.test(v.key)){v.sound?.stop();v.end=a.now;}};
 D.stageSounds=/^(Rift|Queen(Hum|Laugh)|King(Growl|Command)|Ace(Breath|Hum)|Joker(Laugh|Chuckle|Giggle|Clap|Scoff)|SlowClap|StoneDoor|WaterSurge|WaveWash|RootsGrow|IceBreak|HologramOn|FusionReaction|GateOpen|Celestial|GateImplode|SealCrack|Teleport|GardenWind|BlizzardGust|Ember|Warden|Astra|BodyFall)/;
 // ---------------------------------------------------------------- the story owner's hooks
 const old={line:M.onLine,modal:M.modal,release:M.release,dispose:M.dispose,next:M.next};
 M.modal=()=>old.modal()||M.phase==='outpostAction';
 M.onLine=line=>{old.line(line);if(!line)return;for(const p of D.pups.values())if(p.mode==='Speak')p.play(p.rest);const b=D.pups.get(line.Speaker);if(b&&!line.Still){if(LOOP[b.mode]&&b.mode!=='Speak')b.rest=b.mode;b.play('Speak');}if(line.Voice)sound(line.Voice);else if(line.Speaker==='Warden'||line.Speaker==='Astra')sound('Ember'+line.Speaker);};
 M.next=()=>{D.said=true;M.phase='outpostAction';M.lines=null;M.d.root.visible=false;for(const p of D.pups.values())if(p.mode==='Speak')p.play(p.rest);};
 const atPosts=()=>crew.forEach((a,i)=>{snap(a,posts[i]);back(a);a.goal=null;a.face=a.side=i?'Left':'Right';});
 const toPlay=()=>{clearStage();D.veil.v=D.veil.to=0;D.song=undefined;M.audioDuck(1);atPosts();D.ready=true;D.phase='play';M.phase='';M.lines=null;M.d.root.visible=false;D.cam=null;M.cameraReach=0;M.caveCamera=null;scene.__cameraFocus=null;};
 const enable=()=>{if(D.ready)return;quiet();M.shieldOn=true;M.shieldFade=0;sound('ShieldActivate');toPlay();M.afterIntro();};
 const seen=C.save.StoryCutscenes==='first'&&!!C.save.Story['Mission'+run.level.Id];   // tools/balance-browser.py: test runs go straight to the battle
 const event=script.Event;D.eventDone=!event||seen||!!(event.Flag&&C.save[event.Flag]);
 D.holds=wave=>!D.ready||D.phase!=='play'||!D.eventDone&&wave===event.Before;
 const endEvent=()=>{quiet();applyFlags([event.Flag]);D.eventDone=true;toPlay();D.recall=null;};
 const finish=()=>{
  if(M.released)return;quiet();clearStage();endGarden();M.comms.length=0;M.comm=null;D.phase='over';D.cam=null;M.cameraReach=0;M.caveCamera=null;
  C.complete(run);M.unlock();applyFlags(def.Flags);if(def.Reveal)C.revealSecret();
  D.song=undefined;D.veil.v=D.veil.to=0;atPosts();old.release();
 };
 D.skip=()=>{
  M.stats.skipped=true;const k=D.q.indexOf('mark');
  if(k>=0){quiet();clearStage();D.li=D.lines.length-D.q.slice(k).reduce((n,s)=>n+(s.startsWith('say ')?+s.slice(4):0),0);D.q=D.q.slice(k+1);D.now=null;D.bg=[];D.said=true;M.phase='outpostAction';M.lines=null;M.d.root.visible=false;return;}
  D.q=[];D.now=null;D.bg=[];D.done=null;
  if(D.phase==='closing')finish();else if(D.phase==='event')endEvent();else enable();
 };
 M.startChapter=()=>{
  if(seen){finish();return;}
  M.stats.cinematic=true;D.phase='closing';nav=M.outpostNavigation();M.audioDuck(1);D.song=script.Closing.slice(0,2).includes('song none')?'':def.EndSong||'AncientGalaxyAmbience';D.titled=true;run2(['wait 2.3',...script.Closing],'cinematic',def.Cinematic,finish);
 };
 M.dispose=()=>{quiet();clearStage();endGarden();for(const p of D.props.values())p.s.destroy();D.props.clear();for(const m of D.masks||[])m.drop();for(const t of cells.values())t.destroy(false);cells.clear();for(const g of [ground,pit,low,over,glow,label])if(!g.destroyed)g.destroy();old.dispose();};
 // ---------------------------------------------------------------- 5-4: Rift echoes of the fallen bosses, worn by the strongest enemy of a wave
 // Same enemy, same numbers: only its picture changes, and a name plate says what it is.
 D.masks=[];const MASK={Jack:0xb06a8a,Queen:0x8fd0ff,King:0xa8e0a0,Ace:0xb8c8ff};
 const masks=dt=>{
  if(!def.Echoes)return;const wave=sv.get('Wave').getAsNumber(),who=def.Echoes['W'+wave];
  if(who&&run.started.has(wave)&&!D.stats.masks.includes(who)){
   const list=scene.getObjects('Enemy').filter(e=>e.__creatureRig&&!e.__echo&&!e.__creatureState?.dying),e=list.sort((a,b)=>b.getBehavior('Health').MaxHealth()-a.getBehavior('Health').MaxHealth())[0],top=Math.max(0,...Object.keys(run.level.Waves[wave-1]?.Enemies||{}).map(t=>sv.get('EnemyTypes').getChild(t).getChild('HP').getAsNumber()));
   if(e&&(sv.get('EnemyTypes').getChild(e.getVariables().get('EnemyType').getAsString()).getChild('HP').getAsNumber()>=top)){
    D.stats.masks.push(who);e.__echo=who;const id=e.getUniqueId(),name=text(13,'#e7c6ff',2);name.text=tr('RIFT ECHO')+'  -  '+who.toUpperCase();name.zIndex=28900;world.addChild(name);
    const m={e,id,who,name,age:0,left:null,drop(){if(m.gone)return;m.gone=true;m.p?.destroy();if(!name.destroyed)name.destroy();}};
    m.p=who==='Jack'?J.puppet({x:e.getCenterXInScene(),y:e.getCenterYInScene(),dir:'Right'}):puppet(who,e.getCenterXInScene(),e.getCenterYInScene());
    if(who==='Jack'){m.p.unlit=true;m.p.tint=MASK.Jack;m.p.alpha=.75;}else{m.p.ghost=MASK[who];m.p.scale=.92;}
    D.masks.push(m);sound('JokerLaughShort');sound('RiftOpen');D.flash={a:.35,color:0xb06cf0,rate:1.4};burst({x:m.p.x,y:m.p.y-20},40,{v:170,c:0xc79bff});
   }
  }
  for(const m of [...D.masks]){
   m.age+=dt;const e=m.e,p=m.p,alive=e.getUniqueId()===m.id&&scene.getObjects('Enemy').includes(e)&&!e.__creatureState?.dying&&!e.getBehavior('Health').IsDead();
   if(alive){p.x=e.getCenterXInScene();p.y=e.getCenterYInScene()+(e.__creatureState?.cfg.Ground||0)+8;p.z=100+Math.round(p.y);const d=e.__creatureState?.direction||'Right';p.dir=d;const rig=e.__creatureRig;if(rig&&!rig.container.destroyed)rig.container.renderable=false;}
   else if(m.left==null){m.left=1;e.__echo=null;if(e.__creatureRig&&!e.__creatureRig.container.destroyed)e.__creatureRig.container.renderable=false;burst({x:p.x,y:p.y-40},56,{v:190,c:0xc79bff,life:1.1});sound('SignalCorruption');}
   if(m.left!=null){m.left-=dt*1.3;if(m.left<=0){m.drop();D.masks.splice(D.masks.indexOf(m),1);continue;}}
   const a=m.left??1;
   if(m.who==='Jack'){if(m.left==null)p.play('Move');p.alpha=.75*a;p.heat=0;p.tick(dt);p.draw();}
   else{if(m.left==null&&p.mode!=='Move')p.play('Move');p.fade=p.alpha=a;p.draw(dt);}
   m.name.position.set(p.x,p.y-132);m.name.alpha=a*(.75+.25*Math.sin(m.age*4));m.name.visible=true;
  }
 };
 // ---------------------------------------------------------------- one frame
 const drawObjective=dt=>{   // 2-3, 4-2, 5-3: the machine Astra is working on fills up as the waves are held
  const p=def.Objective&&D.phase==='play'&&!run.finished?D.props.get('machine'):null;label.visible=!!p;if(!p)return;
  const n=run.level.Waves.length,w=sv.get('Wave').getAsNumber(),active=sv.get('WaveActive').getAsBoolean(),goal=clamp((w-(active?.5:0))/n);D.progress=(D.progress||0)+(goal-(D.progress||0))*Math.min(1,dt*1.2);
  const bw=118,x=p.x-bw/2,y=p.y-98;label.style.fontSize=13;label.text=tr(def.Objective)+'  '+Math.round(D.progress*100)+'%';label.position.set(p.x,y-13);over.beginFill(0x07050f,.86).lineStyle(1.5,0xc9a45e,.8).drawRect(x-3,y-3,bw+6,13).endFill().lineStyle(0).beginFill(0x1b1233).drawRect(x,y,bw,7).endFill().beginFill(0x55c8f0).drawRect(x,y,bw*D.progress,7).endFill().beginFill(0xd2fbff,.85).drawRect(x,y,bw*D.progress,2).endFill();
  const q=(D.clock*.6)%1;glow.beginFill(0xffffff,.35).drawRect(x+bw*D.progress*q,y,Math.min(8,bw*D.progress),7).endFill();
 };
 D.tick=dt=>{
  {const b=run.boss,e=b?.enemy;if(b&&!run.finished&&e.getUniqueId()===b.id&&scene.getObjects('Enemy').includes(e))D.fallen={x:e.getCenterXInScene(),y:e.getCenterYInScene()+30};}
  if(M.released){if(D.clean)return;D.clean=true;for(const g of [ground,pit,low,over,glow])g.clear();ui.clear();cardTitle.visible=cardSub.visible=label.visible=false;return;}
  D.clock+=dt;for(const g of [ground,pit,low,over,glow])g.clear();ui.clear();
  const {W,H,s,display}=M.u.screen();
  if(sv.get('DefeatActive').getAsBoolean()){for(const m of [...D.masks])m.drop();D.masks=[];return;}
  if(D.ready&&D.phase==='play'&&!D.eventDone&&!run.finished){const w=sv.get('Wave').getAsNumber();if(w===event.Before-1&&!sv.get('WaveActive').getAsBoolean()&&!sv.get('IndexOpen').getAsBoolean()&&!sv.get('FusionActive').getAsBoolean()){D.phase='event';nav=M.outpostNavigation();D.titled=true;M.talk=null;run2(event.Steps,'intro',def.Lines.slice(event.From),endEvent);}}
  if(['opening','closing','event'].includes(D.phase))pump(dt);
  if(M.released)return;
  // actors
  const stage=D.phase!=='play';
  for(const a of crew){const on=!a.gone&&!D.duo&&!E.on;a.sprite.visible=on&&(a.caveAlpha??1)>0;a.sprite.rotation=a.rot||0;if(a.rot)a.sprite.anchor.set(.5,.5);else a.sprite.anchor.set(.5,.94);a.sprite.position.y-=(a.air||0)+(a.rot?38:0);if(!on)a.shadow.clear();if(stage){a.sprite.zIndex=depth(a.y);a.shadow.zIndex=depth(a.y)-1;}}
  if(D.duo){const d=D.duo;d.age+=dt;d.s=D.duoS||(D.duoS=sprite());const t=cell('assets/story/duo_story.png',Math.floor(d.age/.55)%4*128,art.Duo.indexOf(d.name)*80,128,80);d.s.visible=!!t;if(t)d.s.texture=t;d.s.anchor.set(.5,.94);d.s.scale.set(K);d.s.position.set(d.x,d.y);d.s.zIndex=depth(d.y);ground.beginFill(0x000000,.28).drawEllipse(d.x,d.y-1,42,9).endFill();}else if(D.duoS)D.duoS.visible=false;
  for(const [k,p]of [...D.props]){drawProp(p,dt);if(p.dead&&p.alpha<=0){p.s.destroy();D.props.delete(k);}}
  for(const [k,p]of [...D.pups]){if(ONCE[p.mode]&&p.age>=ONCE[p.mode]&&!['Vanish','Collapse','Command','Rage'].includes(p.mode))p.play(p.rest);p.draw(dt);if(p.dead&&p.alpha<=0){p.destroy();D.pups.delete(k);}}
  for(const [k,m]of [...D.mobs]){m.draw(dt);if(m.dead&&m.alpha<=0){m.destroy();D.mobs.delete(k);}}
  for(const [k,v]of [...D.vortex]){drawVortex(v,dt);if(v.dead&&v.r<6)D.vortex.delete(k);}
  for(const [k,h]of [...D.holos]){h.age+=dt;h.a=clamp(h.a+(h.dead?-dt*1.8:dt*1.6));HOLO[h.kind](h,h.a,h.x,h.y-18-h.lift);if(h.dead&&h.a<=0){for(const q of h.own)q.destroy();D.holos.delete(k);}}
  for(const [k,l]of [...D.lights]){drawLight(l,dt);if(l.dead&&l.a<=0)D.lights.delete(k);}
  drawMotes(dt);masks(dt);
  D.parts=D.parts.filter(p=>{p.age+=dt;p.vy+=p.g*dt;p.x+=p.vx*dt;p.y+=p.vy*dt;const q=1-p.age/p.life;if(q<=0)return false;block(p.add?glow:over,p.x,p.y,PX*p.n,PX*p.n,p.c,q);return true;});
  drawObjective(dt);
  // camera: smooth, never past the edge of the island picture (responsive-map-runtime.js, cave focus)
  if(E.on)drawGarden(dt,W,H);
  else if(stage&&D.cam){M.cameraReach=D.cam.reach;M.followOutpost(dt,D.cam.refs.map(at).map(p=>({x:p.x,y:p.y})));if(D.quake.t>0){D.quake.t-=dt;const f=scene.__cameraFocus,q=D.quake.s*Math.min(1,D.quake.t*3)*11;if(f){f.shakeX=Math.sin(D.clock*83)*q;f.shakeY=Math.cos(D.clock*71)*q;}}}
  else if(stage){M.caveCamera=null;scene.__cameraFocus=null;}
  // the screen itself: flash, fade, title card
  const v=D.veil;v.v+=Math.sign(v.to-v.v)*Math.min(Math.abs(v.to-v.v),dt*v.speed);if(v.v>0)ui.beginFill(v.color,v.v).drawRect(0,0,W,H).endFill();
  if(D.flash.a>0){ui.beginFill(D.flash.color,clamp(D.flash.a)).drawRect(0,0,W,H).endFill();D.flash.a-=dt*(D.flash.rate||1.6)*Math.max(.25,D.flash.a);if(D.flash.a<.02)D.flash.a=0;}
  if(D.phase==='play'&&(D.flash.a>0||v.v>0))M.root.visible=true;
  const c=D.card;cardTitle.visible=cardSub.visible=false;
  if(c){c.age+=dt;const a=clamp(Math.min(c.age/.9,(c.life-c.age)/.7)),f=(n,m)=>Math.max(n*s,m/display);if(c.age>=c.life)D.card=null;else{cardTitle.visible=true;cardSub.visible=!!c.sub;cardTitle.text=tr(c.title);cardSub.text=tr(c.sub);for(const [t,n,m]of [[cardTitle,42,21],[cardSub,18,12]]){t.style.fontSize=f(n,m);t.style.wordWrapWidth=W-50*s;t.alpha=a;}const gap=cardTitle.height/2+16*s;cardTitle.position.set(W/2,H*.42);cardSub.position.set(W/2,H*.42+gap+cardSub.height/2);if(!E.on||v.v<.5)ui.beginFill(0x040310,.5*a).drawRect(0,H*.42-cardTitle.height/2-26*s,W,cardTitle.height+(c.sub?cardSub.height+16*s:0)+52*s).endFill();}}
 };
 // ---------------------------------------------------------------- start
 M.lines=null;M.i=0;M.d.root.visible=false;M.startCard=false;M.talk=null;atPosts();
 if(seen||!script.Opening?.length){M.shieldOn=true;M.shieldFade=1;toPlay();M.phase='card';M.age=0;}
 else{D.phase='opening';D.titled=false;run2(script.Opening,'intro',def.Lines,enable);}
}
