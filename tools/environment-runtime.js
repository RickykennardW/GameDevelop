// Only chapter art. Native routes, obstacle circles and tower statistics remain owners.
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
  fx.air=new PIXI.Graphics();fx.air.blendMode=PIXI.BLEND_MODES.ADD;fx.topRoot.addChild(fx.air);
  fx.badgeRoot=new PIXI.Container();fx.topRoot.addChild(fx.badgeRoot);
  const sf=meta.Surface;
  images.loadResource(meta.Glow).then(()=>{if(fx.disposed)return;const g=new PIXI.Sprite(images.getPIXITexture(meta.Glow));
   const gr=meta.ImageRect||{x:sf.left,y:sf.top,w:sf.right-sf.left,h:sf.bottom-sf.top};g.position.set(gr.x,gr.y);g.width=gr.w;g.height=gr.h;g.blendMode=PIXI.BLEND_MODES.ADD;fx.glowRoot.addChild(g);fx.glow=g;});
  fx.badgeTex={};for(const [k,path]of Object.entries(meta.Badges||{}))images.loadResource(path).then(()=>{if(!fx.disposed)fx.badgeTex[k]=images.getPIXITexture(path);});
  // Deterministic ambient particles across the playable surface.
  let seed=meta.Chapter*977+meta.Level*131;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
  fx.particles=[];const n={embers:70,bubbles:46,fireflies:44,snow:110,stars:80}[meta.Ambient]||50;
  for(let i=0;i<n;i++)fx.particles.push({x:sf.left+rnd()*(sf.right-sf.left),y:sf.top+rnd()*(sf.bottom-sf.top),p:rnd()*6.283,s:.5+rnd(),v:rnd()});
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
 const b=fx.base,a=fx.air;b.clear();a.clear();
 const live=new Set();
 for(const o of scene.getObjects('Ground_Decoration')){
  const v=o.getVariables(),kind=v.get('Kind').getAsString(),e=eco[kind],x=o.getCenterXInScene(),y=o.getCenterYInScene(),s=64*(v.get('LocalScale').getAsNumber()||1);
  if(kind==='Landmark'){const k=.5+.5*Math.sin(t*1.3+x*.01);for(let i=3;i>0;i--)b.beginFill(fx.accent,.035+.03*k).drawEllipse(x,y+s*.12,s*.22*i*(1+.06*k),s*.12*i*(1+.06*k)).endFill();continue;}
  if(!e||!e.Removable)continue;
  const id=o.getUniqueId();live.add(id);
  const color=e.Badge==='aether'?0xc89bff:e.Badge==='debris'?0xffc99a:fx.gold;
  // Glint sparkles orbiting the vein.
  for(let i=0;i<3;i++){const ph=t*2.2+i*2.09+id,tw=Math.max(0,Math.sin(ph*1.7)),px=x+Math.cos(ph*.6+i)*s*.26,py=y+s*.05+Math.sin(ph*.9+i*2)*s*.14,r=1.2+tw*2.6;
   if(tw>.05){a.beginFill(color,.85*tw).drawCircle(px,py,r*.55).endFill();a.lineStyle(1.2,color,.7*tw).moveTo(px-r*2,py).lineTo(px+r*2,py).moveTo(px,py-r*2).lineTo(px,py+r*2).lineStyle(0);}}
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
   case 'embers':q.y-=dt*(26+40*q.v);q.x+=Math.sin(t*1.3+q.p)*dt*18;wrap(q);{const f=.45+.55*Math.abs(Math.sin(t*5*q.s+q.p));a.beginFill(q.v>.6?0xffd27a:0xff7a2a,.75*f).drawCircle(q.x,q.y,1.2+1.6*q.s*f).endFill();}break;
   case 'bubbles':q.y-=dt*(14+22*q.v);q.x+=Math.sin(t*2+q.p)*dt*10;wrap(q);a.lineStyle(1.3,0x9ff6ff,.55).beginFill(0x7fe9ff,.08).drawCircle(q.x,q.y,2+3.5*q.s).endFill().lineStyle(0);a.beginFill(0xffffff,.6).drawCircle(q.x-1.2*q.s,q.y-1.2*q.s,.9*q.s).endFill();break;
   case 'fireflies':q.x+=Math.cos(t*.7*q.s+q.p)*dt*22;q.y+=Math.sin(t*.9*q.s+q.p*1.3)*dt*16;wrap(q);{const f=Math.max(0,Math.sin(t*1.6*q.s+q.p));if(f>.02){a.beginFill(0xd8ff7a,.18*f).drawCircle(q.x,q.y,7*f).endFill();a.beginFill(0xf4ffb0,.9*f).drawCircle(q.x,q.y,1.8).endFill();}}break;
   case 'snow':q.y+=dt*(30+45*q.v);q.x+=(Math.sin(t*.8+q.p)*14+18)*dt;wrap(q);a.beginFill(0xffffff,.45+.4*q.v).drawCircle(q.x,q.y,.9+1.6*q.s).endFill();break;
   default:q.y+=dt*4*q.s;wrap(q);{const f=Math.max(0,Math.sin(t*1.1*q.s+q.p));if(f>.05){const r=1+2.2*f*q.s,c=q.v>.7?0xe7c8ff:q.v>.4?0xfff0c0:0xffffff;a.beginFill(c,.85*f).drawCircle(q.x,q.y,r*.5).endFill();a.lineStyle(1,c,.5*f).moveTo(q.x-r*2.4,q.y).lineTo(q.x+r*2.4,q.y).moveTo(q.x,q.y-r*2.4).lineTo(q.x,q.y+r*2.4).lineStyle(0);}}
  }
 }
 fx.shards=fx.shards.filter(q=>{q.life+=dt;
  if(q.life<.16){q.d.x=q.shake+Math.sin(q.life*120)*2.5;return true;}
  q.d.visible=false;q.x.visible=true;q.c.alpha=q.life<1.4?1:Math.max(0,1-(q.life-1.4)/.9);
  if(q.life>2.3){q.c.destroy({children:true,texture:false,baseTexture:false});fx.roots.splice(fx.roots.indexOf(q.c),1);return false;}return true;});
 // Mining bursts and reward text.
 fx.bursts=fx.bursts.filter(p=>{p.life+=dt;if(p.life>p.max)return false;p.vy+=380*dt;p.x+=p.vx*dt;p.y+=p.vy*dt;const k=1-p.life/p.max;a.beginFill(p.c,k).drawCircle(p.x,p.y,p.r*k+.5).endFill();return true;});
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
