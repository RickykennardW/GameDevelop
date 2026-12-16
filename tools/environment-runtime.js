// Only chapter art. Native routes, obstacle circles and tower statistics remain owners.
// Small particles as reused sprites: dots, diamonds and thin bars share three tiny textures, so hundreds of them are moved and
// tinted in one draw instead of being cut into triangles again every frame. Also used by enemy-variant-runtime.js.
if(!gdjs.__particleSprites)gdjs.__particleSprites=(parent,blendMode)=>{
 const R=14,tex=gdjs.__particleTextures||(gdjs.__particleTextures=(()=>{
  const make=draw=>{const c=document.createElement('canvas');c.width=c.height=32;const x=c.getContext('2d');x.fillStyle='#fff';x.beginPath();draw(x);x.fill();return PIXI.Texture.from(c,{scaleMode:PIXI.SCALE_MODES.LINEAR});};
  return{dot:make(x=>x.arc(16,16,R,0,Math.PI*2)),diamond:make(x=>{x.moveTo(16,16-R);x.lineTo(16+R,16);x.lineTo(16,16+R);x.lineTo(16-R,16);x.closePath();}),bar:PIXI.Texture.WHITE};})());
 const root=new PIXI.Container(),pool=[];root.interactive=false;root.interactiveChildren=false;parent.addChild(root);let n=0,shown=0;
 const put=(texture,x,y,sx,sy,color,alpha)=>{let s=pool[n];if(!s){s=new PIXI.Sprite(texture);s.anchor.set(.5);s.blendMode=blendMode;s.__color=0xffffff;pool.push(s);root.addChild(s);}n++;
  if(s.texture!==texture)s.texture=texture;if(s.__color!==color)s.tint=s.__color=color;s.visible=true;s.position.set(x,y);s.scale.set(sx,sy);s.alpha=alpha;};
 return{root,clear(){n=0;},dot(x,y,r,color,alpha){put(tex.dot,x,y,r/R,r/R,color,alpha);},diamond(x,y,rx,ry,color,alpha){put(tex.diamond,x,y,rx/R,ry/R,color,alpha);},
  bar(x,y,w,h,color,alpha){put(tex.bar,x,y,w/tex.bar.width,h/tex.bar.height,color,alpha);},end(){for(let i=n;i<shown;i++)pool[i].visible=false;shown=n;}};
};
const scene=runtimeScene,meta=scene.__chapterMap?.config,env=meta?.Environment;
// Campaign map FX: pulsing route glow, mining badges, gold sparkles, landmark pulse and
// per-kit ambient particles. Visual only: no blockers, routes or tower stats are touched.
if(meta&&meta.Baked){
 let fx=scene.__mapFx;
 if(!fx){
  const parent=scene.getLayer('').getRenderer().getRendererObject(),images=scene.getGame().getImageManager();
  fx=scene.__mapFx={disposed:false,t:0,roots:[],badges:new Map(),bursts:[],texts:[],accent:parseInt((meta.Palette.Glow||'#ffffff').slice(1),16),gold:0xffd45a};
  const layer=z=>{const c=new PIXI.Container();c.zIndex=z;c.interactive=false;c.interactiveChildren=false;parent.addChild(c);fx.roots.push(c);return c;};
  fx.glowRoot=layer(-0.5);fx.baseRoot=layer(-0.4);fx.topRoot=layer(19000);
  fx.base=new PIXI.Graphics();fx.base.blendMode=PIXI.BLEND_MODES.ADD;fx.baseRoot.addChild(fx.base);
  fx.air=new PIXI.Graphics();fx.air.blendMode=PIXI.BLEND_MODES.ADD;fx.topRoot.addChild(fx.air);fx.dots=gdjs.__particleSprites(fx.topRoot,PIXI.BLEND_MODES.ADD);
  fx.badgeRoot=new PIXI.Container();fx.topRoot.addChild(fx.badgeRoot);
  const sf=meta.Surface;
  images.loadResource(meta.Glow).then(()=>{if(fx.disposed)return;const g=new PIXI.Sprite(images.getPIXITexture(meta.Glow));
   const gr=meta.ImageRect||{x:sf.left,y:sf.top,w:sf.right-sf.left,h:sf.bottom-sf.top};g.position.set(gr.x,gr.y);g.width=gr.w;g.height=gr.h;g.blendMode=PIXI.BLEND_MODES.ADD;fx.glowRoot.addChild(g);fx.glow=g;});
  fx.badgeTex={};for(const [k,path]of Object.entries(meta.Badges||{}))images.loadResource(path).then(()=>{if(!fx.disposed)fx.badgeTex[k]=images.getPIXITexture(path);});
  // Deterministic ambient particles across the playable surface.
  let seed=meta.Chapter*977+meta.Level*131;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
  fx.particles=[];const n={embers:44,bubbles:40,fireflies:44,snow:110,stars:64}[meta.Ambient]||50;
  for(let i=0;i<n;i++)fx.particles.push({x:sf.left+rnd()*(sf.right-sf.left),y:sf.top+rnd()*(sf.bottom-sf.top),p:rnd()*6.283,s:.5+rnd(),v:rnd()});
  // Living layer: this level's baked features (lava cracks, eclipse veins, tide/ice pools) breathe, and a few
  // chapter creatures wander between open meadow spots with ground shadows. Spots come from ChapterMaps Life,
  // read from the rendered picture at build time. Visual only: no input, blockers or gameplay values.
  const life=meta.Life||{};
  fx.shade=new PIXI.Graphics();fx.baseRoot.addChildAt(fx.shade,0);
  fx.beings=new PIXI.Graphics();fx.topRoot.addChildAt(fx.beings,0);
  fx.life={kit:life.Kit,kind:life.Kind,rnd,open:life.Open||[],motes:[],rings:[],arcs:[],critters:[],
   spots:(life.Spots||[]).map(q=>({x:q[0],y:q[1],w:q[2],ph:rnd()*6.283,next:.4+rnd()*4}))};
  const crowd={emberfall:3,tidelands:2,verdant:4,frostvoid:3,nexus:3}[life.Kit]||0;
  if(fx.life.open.length>1)for(let i=0;i<crowd;i++){const o=fx.life.open[Math.floor(rnd()*fx.life.open.length)];
   fx.life.critters.push({x:o[0],y:o[1],tx:o[0],ty:o[1],ph:rnd()*6.283,v:.7+rnd()*.6,h:life.Kit==='tidelands'?46+rnd()*18:20+rnd()*20,rest:rnd()*2,c:i,trail:[]});}
  fx.burst=(x,y,reward,color)=>{
   for(let i=0;i<26;i++){const a=rnd()*6.283,sp=60+rnd()*170;fx.bursts.push({x,y,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp-120,life:0,max:.7+rnd()*.5,c:color||fx.gold,r:2+rnd()*3});}
   if(reward){const t=new PIXI.Text('+'+reward,{fontFamily:'Arial',fontWeight:'bold',fontSize:30,fill:color||fx.gold,stroke:0x2a1600,strokeThickness:5});
    t.anchor.set(.5);t.position.set(x,y-20);fx.topRoot.addChild(t);fx.texts.push({t,life:0});}
  };
  // Mining: the removed vein briefly shows its Blender 'damaged' state, then its rubble fades out.
  fx.shards=[];
  fx.shatter=o=>{
   const st=meta.PropStates?.[o.getVariables().get('Kind').getAsString()];if(!st?.damaged||!st.destroyed)return;
   o.updatePreRender(scene);const src=o.getRendererObject(),c=new PIXI.Container();c.zIndex=o.getZOrder();c.interactive=false;parent.addChild(c);fx.roots.push(c);
   const mk=res=>{const s=new PIXI.Sprite(images.getPIXITexture(res));s.anchor.copyFrom(src.anchor);s.pivot.copyFrom(src.pivot);s.position.copyFrom(src.position);s.scale.copyFrom(src.scale);s.rotation=src.rotation;c.addChild(s);return s;};
   const d=mk(st.damaged),x=mk(st.destroyed);x.visible=false;fx.shards.push({c,d,x,life:0,shake:src.position.x});
  };
  fx.dispose=()=>{if(fx.disposed)return;fx.disposed=true;for(const r of fx.roots)r.destroy({children:true,texture:false,baseTexture:false});fx.roots=[];fx.badges.clear();};
  if(!gdjs.__mapFxCleanup){gdjs.__mapFxCleanup=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__mapFx?.dispose());}
 }
 const dt=Math.min(.1,scene.getElapsedTime()/1000),t=fx.t+=dt,sf=meta.Surface,eco=scene.__chapterMap.economy||{};
 if(fx.glow)fx.glow.alpha=.34+.2*Math.sin(t*1.7)*Math.sin(t*.53+1);
 const b=fx.base,a=fx.air,p=fx.dots;b.clear();a.clear();p.clear();
 const live=new Set();
 for(const o of scene.getObjects('Ground_Decoration')){
  const v=o.getVariables(),kind=v.get('Kind').getAsString(),e=eco[kind],x=o.getCenterXInScene(),y=o.getCenterYInScene(),s=64*(v.get('LocalScale').getAsNumber()||1);
  if(kind==='Landmark'){const k=.5+.5*Math.sin(t*1.3+x*.01);for(let i=3;i>0;i--)b.beginFill(fx.accent,.035+.03*k).drawEllipse(x,y+s*.12,s*.22*i*(1+.06*k),s*.12*i*(1+.06*k)).endFill();continue;}
  if(!e||!e.Removable)continue;
  const id=o.getUniqueId();live.add(id);
  const color=e.Badge==='aether'?0xc89bff:e.Badge==='debris'?0xffc99a:fx.gold;
  // Glint sparkles orbiting the vein.
  for(let i=0;i<3;i++){const ph=t*2.2+i*2.09+id,tw=Math.max(0,Math.sin(ph*1.7)),px=x+Math.cos(ph*.6+i)*s*.26,py=y+s*.05+Math.sin(ph*.9+i*2)*s*.14,r=1.2+tw*2.6;
   if(tw>.05){p.dot(px,py,r*.55,color,.85*tw);p.bar(px,py,r*4,1.2,color,.7*tw);p.bar(px,py,1.2,r*4,color,.7*tw);}}
  b.beginFill(color,.06+.04*Math.sin(t*2+id)).drawEllipse(x,y+s*.14,s*.36,s*.2).endFill();
  let badge=fx.badges.get(id);const tex=fx.badgeTex[e.Badge];
  if(!badge&&tex){badge=new PIXI.Sprite(tex);badge.anchor.set(.5,1);fx.badgeRoot.addChild(badge);fx.badges.set(id,badge);badge.__x=x;badge.__y=y;}
  if(badge){const w=Math.max(40,Math.min(54,s*.42));badge.width=badge.height=w*(1+.05*Math.sin(t*4+id));badge.position.set(x,y-s*.1+Math.sin(t*2.6+id)*4);}
 }
 for(const [id,badge]of fx.badges)if(!live.has(id)){fx.burst(badge.__x,badge.__y,0);badge.destroy();fx.badges.delete(id);}
 // Ambient particles per kit.
 const W=sf.right-sf.left,H=sf.bottom-sf.top,wrap=q=>{if(q.y<sf.top-10)q.y+=H+20;if(q.y>sf.bottom+10)q.y-=H+20;if(q.x<sf.left-10)q.x+=W+20;if(q.x>sf.right+10)q.x-=W+20;};
 for(const q of fx.particles){
  switch(meta.Ambient){
   case 'embers':q.y-=dt*(26+40*q.v);q.x+=Math.sin(t*1.3+q.p)*dt*18;wrap(q);{const f=.45+.55*Math.abs(Math.sin(t*5*q.s+q.p));p.dot(q.x,q.y,1.2+1.6*q.s*f,q.v>.6?0xffd27a:0xff7a2a,.75*f);}break;
   case 'bubbles':q.y-=dt*(14+22*q.v);q.x+=Math.sin(t*2+q.p)*dt*10;wrap(q);a.lineStyle(1.3,0x9ff6ff,.55).beginFill(0x7fe9ff,.08).drawCircle(q.x,q.y,2+3.5*q.s).endFill().lineStyle(0);p.dot(q.x-1.2*q.s,q.y-1.2*q.s,.9*q.s,0xffffff,.6);break;
   case 'fireflies':q.x+=Math.cos(t*.7*q.s+q.p)*dt*22;q.y+=Math.sin(t*.9*q.s+q.p*1.3)*dt*16;wrap(q);{const f=Math.max(0,Math.sin(t*1.6*q.s+q.p));if(f>.02){p.dot(q.x,q.y,7*f,0xd8ff7a,.18*f);p.dot(q.x,q.y,1.8,0xf4ffb0,.9*f);}}break;
   case 'snow':q.y+=dt*(30+45*q.v);q.x+=(Math.sin(t*.8+q.p)*14+18)*dt;wrap(q);p.dot(q.x,q.y,.9+1.6*q.s,0xffffff,.45+.4*q.v);break;
   default:q.y+=dt*4*q.s;wrap(q);{const f=Math.max(0,Math.sin(t*1.1*q.s+q.p));if(f>.05){const r=1+2.2*f*q.s,c=q.v>.7?0xe7c8ff:q.v>.4?0xfff0c0:0xffffff;p.dot(q.x,q.y,r*.5,c,.85*f);p.bar(q.x,q.y,r*4.8,1,c,.5*f);p.bar(q.x,q.y,1,r*4.8,c,.5*f);}}
  }
 }
 // Living layer.
 const Lf=fx.life,sh=fx.shade,cr=fx.beings;sh.clear();cr.clear();
 if(Lf){const R=Lf.rnd,kit=Lf.kit;
  for(const q of Lf.spots){
   q.next-=dt;
   if(Lf.kind==='Hot'){
    const lava=kit==='emberfall',col=lava?0xff5a14:0xa25cff,k=.5+.5*Math.sin(t*(lava?1.3:2.1)+q.ph)*Math.sin(t*.37+q.ph*2),w=Math.min(1,.35+q.w*3);
    for(let i=3;i>0;i--){const r=(6+i*7)*(1+.18*k);b.beginFill(col,(.016+.034*Math.max(0,k))*w).drawEllipse(q.x,q.y,r,r*.58).endFill();}
    if(q.next<=0){q.next=(lava?.7:1.6)+R()*(lava?2.4:3.6);
     const m=1+Math.floor(R()*(lava?3:2));
     for(let i=0;i<m;i++)Lf.motes.push({x:q.x+(R()-.5)*14,y:q.y+(R()-.5)*8,vx:(R()-.5)*10,vy:-(lava?26:12)-R()*(lava?42:22),life:0,max:1.1+R()*1.6,
      c:lava?(R()<.35?0xffd27a:0xff7a2a):(R()<.5?0xd7b4ff:0xffe7b0),r:lava?1.1+R()*1.4:.9+R()});
     if(!lava&&R()<.5){const o=Lf.spots[Math.floor(R()*Lf.spots.length)];if(o!==q&&Math.hypot(o.x-q.x,o.y-q.y)<170)Lf.arcs.push({a:q,b:o,life:0,seed:R()*1000});}
    }
   }else if(Lf.kind==='Pool'){
    const ice=kit==='frostvoid';
    if(q.next<=0){q.next=(ice?.5:1.0)+R()*(ice?1.4:2.4);
     if(ice)Lf.motes.push({glint:true,x:q.x+(R()-.5)*46,y:q.y+(R()-.5)*26,life:0,max:.8+R()*.7,c:0xffffff,r:1.5+R()*1.8});
     else Lf.rings.push({x:q.x+(R()-.5)*30,y:q.y+(R()-.5)*16,life:0,max:2.2+R()*1.4});}
    if(!ice)b.beginFill(0x3fd8ff,.025+.02*Math.sin(t*1.1+q.ph)).drawEllipse(q.x,q.y,30,17).endFill();
   }
  }
  Lf.rings=Lf.rings.filter(q=>{q.life+=dt;if(q.life>q.max)return false;const k=q.life/q.max,r=4+k*30;
   b.lineStyle(1.4,0x8ff2ff,.42*(1-k)).drawEllipse(q.x,q.y,r,r*.55).lineStyle(1,0x8ff2ff,.22*(1-k)).drawEllipse(q.x,q.y,r*.6,r*.33).lineStyle(0);return true;});
  Lf.motes=Lf.motes.filter(q=>{q.life+=dt;if(q.life>q.max)return false;const k=q.life/q.max;
   if(q.glint){const f=Math.sin(k*Math.PI),r=q.r*f;p.dot(q.x,q.y,r*.45,q.c,.9*f);
    p.bar(q.x,q.y,r*5.2,1,0xcfefff,.7*f);p.bar(q.x,q.y,1,r*5.2,0xcfefff,.7*f);return true;}
   q.x+=(q.vx+Math.sin(t*3+q.max*7)*8)*dt;q.y+=q.vy*dt;p.dot(q.x,q.y,q.r*(1-k*.5),q.c,.85*(1-k)*Math.min(1,q.life*6));return true;});
  Lf.arcs=Lf.arcs.filter(q=>{q.life+=dt;if(q.life>.24)return false;const f=1-q.life/.24;
   a.lineStyle(2,0xc58bff,.75*f).moveTo(q.a.x,q.a.y);
   for(let i=1;i<=7;i++){const u=i/7,j=i<7?Math.sin(q.seed+i*12.9+t*40)*9:0;a.lineTo(q.a.x+(q.b.x-q.a.x)*u+j*.7,q.a.y+(q.b.y-q.a.y)*u+j*.45);}
   a.lineStyle(0);b.beginFill(0x9a5cff,.12*f).drawEllipse(q.a.x,q.a.y,26,15).drawEllipse(q.b.x,q.b.y,26,15).endFill();return true;});
  // Creatures: ember moths, sky jellies, aether butterflies, frost wisps, astral wisps.
  const speed={tidelands:14,verdant:34,emberfall:40,frostvoid:46,nexus:38}[kit]||30;
  for(const c of Lf.critters){
   const dx=c.tx-c.x,dy=c.ty-c.y,dist=Math.hypot(dx,dy);
   if(dist<6){c.rest-=dt;if(c.rest<=0){const o=Lf.open[Math.floor(R()*Lf.open.length)];c.tx=o[0]+(R()-.5)*60;c.ty=o[1]+(R()-.5)*40;c.rest=kit==='verdant'?1+R()*3:R()*1.5;}}
   else{const st=Math.min(dist,speed*c.v*dt);c.x+=dx/dist*st+Math.sin(t*2.3+c.ph)*dt*12;c.y+=dy/dist*st+Math.cos(t*1.9+c.ph)*dt*8;}
   const jelly=kit==='tidelands',bob=Math.sin(t*1.6+c.c*1.7)*(jelly?6:4),hx=c.x,hy=c.y-c.h-bob,flap=Math.abs(Math.sin(t*(kit==='verdant'?9:15)+c.ph));
   sh.beginFill(0x0b0816,jelly?.16:.22).drawEllipse(c.x,c.y,jelly?20:10+3*flap,jelly?7:4).endFill();
   const z={emberfall:1.8,verdant:1.9,tidelands:1.4,frostvoid:1.5,nexus:1.5}[kit]||1.5,E=(g,dx,dy,rx,ry)=>g.drawEllipse(hx+dx*z,hy+dy*z,rx*z,ry*z);
   if(kit==='emberfall'){
    a.beginFill(0xff6a1a,.10);E(a,0,0,11,11);a.endFill();
    cr.beginFill(0x3a1a10,.95);E(cr,-4.5*flap-1,0,4.5*flap+1.2,3.2);E(cr,4.5*flap+1,0,4.5*flap+1.2,3.2);cr.endFill();
    a.beginFill(0xff8a3a,.6);E(a,-4.5*flap-1,0,3*flap+.6,1.8);E(a,4.5*flap+1,0,3*flap+.6,1.8);a.endFill();
    cr.beginFill(0x1a0c08);E(cr,0,0,1.4,3.4);cr.endFill();
   }else if(kit==='verdant'){
    const col=[0x8f6bff,0x3fd1c4,0xffc85a,0xe86fb4][c.c%4];
    cr.beginFill(col,.92);E(cr,-5*flap-1,-1.5,5*flap+1,4);E(cr,5*flap+1,-1.5,5*flap+1,4);cr.endFill();
    cr.beginFill(col,.78);E(cr,-3.4*flap-.8,2.6,3.4*flap+.8,2.6);E(cr,3.4*flap+.8,2.6,3.4*flap+.8,2.6);cr.endFill();
    cr.beginFill(0x1c1410);E(cr,0,.5,1.1,4);cr.endFill();a.beginFill(col,.10);E(a,0,0,9,9);a.endFill();
   }else if(jelly){
    const p=1+.12*Math.sin(t*3+c.ph),w=12*p;
    cr.lineStyle(1.2,0x9ff6ff,.5);for(let i=0;i<4;i++){const x0=hx+(-6+i*4)*z;cr.moveTo(x0,hy+2*z);for(let j=1;j<=4;j++)cr.lineTo(x0+Math.sin(t*3+i+j)*2.2*z,hy+(2+j*4.5)*z);}
    cr.lineStyle(0).beginFill(0x7fe9ff,.30);E(cr,0,0,w,8/p);cr.endFill().beginFill(0x0b2630,.35).drawRect(hx-w*z,hy+.5*z,w*2*z,8*z).endFill();
    a.beginFill(0x8ff2ff,.28);E(a,0,-1,4.5,4.5);a.endFill().beginFill(0x8ff2ff,.07);E(a,0,0,16,16);a.endFill();
   }else{
    const col=kit==='frostvoid'?0xdff4ff:0xc8a2ff,tip=kit==='frostvoid'?0xffffff:0xffe0a0;
    c.trail.push([hx,hy]);if(c.trail.length>18)c.trail.shift();
    c.trail.forEach(([x,y],i)=>{const k=i/c.trail.length;p.dot(x,y,(.8+2.2*k)*z,col,.32*k);});
    a.beginFill(col,.16).drawCircle(hx,hy,10*z).endFill().beginFill(tip,.95).drawCircle(hx,hy,2.4*z).endFill();
   }
  }
 }
 fx.shards=fx.shards.filter(q=>{q.life+=dt;
  if(q.life<.16){q.d.x=q.shake+Math.sin(q.life*120)*2.5;return true;}
  q.d.visible=false;q.x.visible=true;q.c.alpha=q.life<1.4?1:Math.max(0,1-(q.life-1.4)/.9);
  if(q.life>2.3){q.c.destroy({children:true,texture:false,baseTexture:false});fx.roots.splice(fx.roots.indexOf(q.c),1);return false;}return true;});
 // Mining bursts and reward text.
 fx.bursts=fx.bursts.filter(q=>{q.life+=dt;if(q.life>q.max)return false;q.vy+=380*dt;q.x+=q.vx*dt;q.y+=q.vy*dt;const k=1-q.life/q.max;p.dot(q.x,q.y,q.r*k+.5,q.c,k);return true;});p.end();
 fx.texts=fx.texts.filter(o=>{o.life+=dt;if(o.life>1.4){o.t.destroy();return false;}o.t.y-=dt*38;o.t.alpha=Math.min(1,(1.4-o.life)*2);o.t.scale.set(1+.25*Math.max(0,.2-o.life)*5);return true;});
}
if(!env||!scene.__freePlacement||scene.__environmentLibrary)return;
const parent=scene.getLayer('').getRenderer().getRendererObject(),game=scene.getGame(),image=path=>game.getImageManager().getPIXITexture(path),surface=meta.Surface;
const e=scene.__environmentLibrary={disposed:false,roots:[],sprites:[],patches:[],islands:[],details:[]};
const container=z=>{const root=new PIXI.Container();root.zIndex=z;root.interactive=false;root.interactiveChildren=false;parent.addChild(root);e.roots.push(root);return root;};
const terrain=container(-8),distant=container(-16),details=container(-2);
const sprite=(path,x,y,w,root,alpha=1)=>{const s=new PIXI.Sprite(image(path));s.anchor.set(.5);s.position.set(x,y);s.scale.set(w/s.texture.width);s.alpha=alpha;root.addChild(s);e.sprites.push(s);return s;};
// Material patches have organic masks, so no visible 128px square tile grid.
for(let i=0;i<24;i++){
 const x=surface.left+145+(i*311)%(surface.right-surface.left-290),y=surface.top+105+(i*173)%(surface.bottom-surface.top-210),w=220+(i%3)*28;
 const s=sprite(i%3===0?env.Ground.decorative:env.Ground.variation,x,y,w,terrain,.30),mask=new PIXI.Graphics();mask.beginFill(0xffffff).drawEllipse(x,y,w*.48,w*.30).endFill();terrain.addChild(mask);s.mask=mask;e.patches.push({sprite:s,mask});
}
// Five distinct island silhouettes are kept beyond the buildable surface.
const positions=[[surface.left-75,surface.top+250,140],[surface.right+85,surface.top+180,155],[surface.left+460,surface.bottom+85,135],[surface.right-270,surface.bottom+80,120],[surface.left+690,surface.top-90,110]];
env.Islands.forEach((path,i)=>{const [x,y,w]=positions[i];const s=sprite(path,x,y,w,distant,.62);e.islands.push(s);});
// Small scenery stays inside already unavailable obstacle footprints. It never
// creates an invisible blocker or covers otherwise usable tower placement.
scene.getObjects('Ground_Decoration').filter(o=>o.getVariables().get('Blocking').getAsBoolean()).forEach((o,i)=>{
 const c=scene.__freePlacement.blockedCircle(o),path=env.Decorations[i%env.Decorations.length];
 const s=sprite(path,c.x+c.r*.45,c.y+c.r*.27,Math.min(28,c.r*.6),details,.72);e.details.push(s);
});
env.Effects.forEach((path,i)=>sprite(path,surface.left+330+i*480,surface.bottom+60,100,distant,.18));
e.dispose=()=>{if(e.disposed)return;e.disposed=true;for(const r of e.roots)r.destroy({children:true,texture:false,baseTexture:false});e.roots=[];e.sprites=[];};
if(!gdjs.__environmentLibraryCleanup){gdjs.__environmentLibraryCleanup=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__environmentLibrary?.dispose());}
