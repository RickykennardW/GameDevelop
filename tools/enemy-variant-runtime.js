// Chapter enemy variants (user, 2026-12-10): the same gameplay enemy wears its chapter's material variant.
// Data: scene variable EnemyVariantConfig, written by tools/build-enemy-variants.py from tools/enemy-variants.json.
// * common frame enemies (Void Sentinel / Guard / Brute) switch to '<animation>_<chapter>' (void-common-runtime);
// * atlas enemies (Void Hound / Void Golem) read the chapter atlas (void-hound-runtime / void-golem-runtime);
// * every variant enemy gets chapter particles (embers, bubbles, spores, frost, astral motes), a chapter hit tint,
//   hit sparks and a chapter death burst. Purely visual: stats, paths, hitboxes, rewards and timing are untouched.
// Nova Wisp ('Basic') is permanently locked (tools/check-nova-lock.py): it never gets a suffix, atlas, tint or particle.
// Outside campaign chapters (Prologue, sandbox, endless) every enemy keeps its original look.
const scene=runtimeScene,sv=scene.getVariables();
let V=scene.__enemyVariant;
if(!V&&sv.has('EnemyVariantConfig')){
 const cfg=sv.get('EnemyVariantConfig').toJSObject();
 V=scene.__enemyVariant={cfg,parts:[],seen:new Map(),stats:{suffix:0,atlas:0,particles:0,bursts:0,sparks:0,locked:0},g:null,add:null};
 V.key=()=>{const run=scene.__campaignRun,id=run?.level?.Id;if(!run||!id||String(id).startsWith('P'))return '';return cfg.ChapterKeys[String(run.chapter?.Id??run.level.Chapter)]||'';};
 V.locked=type=>cfg.Locked.includes(type);
 V.has=type=>!V.locked(type)&&Object.prototype.hasOwnProperty.call(cfg.Types,type);
 V.chapter=()=>cfg.Chapters[V.key()]||null;
 V.suffix=type=>{if(V.locked(type)){V.stats.locked++;return '';}const k=V.key();if(!k||cfg.Types[type]!=='frames'||cfg.Chapters[k]?.Sheets===false)return '';V.stats.suffix++;return '_'+k;};
 // Variant atlases are referenced only by EnemyVariantConfig, so GDevelop does not preload them: start loading on first
 // use (and for the whole chapter at level start) and keep the original atlas until the variant texture is valid.
 const IM=scene.getGame().getImageManager();
 // Lazily loaded variant textures. Asking the image manager again while a texture is still loading logs an error and
// hands back its shared 192x192 placeholder, so: start the load once, then answer only from the loaded-texture table.
V.texture=img=>{const r=IM._getImageResource?.(img);if(!r)return null;const t=IM._loadedTextures.get(r);if(t)return t.valid&&!t.destroyed&&t.baseTexture?.valid?t:null;
 const n=IM.getOrLoadPIXITexture(img);return n&&n!==IM._invalidTexture&&n.valid&&n.baseTexture?.valid?n:null;};
V.ready=img=>!!V.texture(img);
 V.preload=()=>{const c=V.chapter();if(!c||V.preloaded===V.key())return;V.preloaded=V.key();const used=new Set((scene.__campaignRun?.level?.Waves||[]).flatMap(w=>Object.keys(w.Enemies||{})));for(const [type,t]of Object.entries(c.Atlas||{}))if(used.has(type))for(const img of Object.values(t))IM.getOrLoadPIXITexture(img);};
 V.atlas=(type,dir,fallback)=>{if(!V.has(type))return fallback;const c=V.chapter(),img=c?.Atlas?.[type]?.[dir];if(img&&V.ready(img)){const a=V.texture(img),b=fallback&&V.texture(fallback);if(!b||(a.width===b.width&&a.height===b.height)){V.stats.atlas++;return img;}V.stats.mismatch=(V.stats.mismatch||0)+1;return fallback;}if(img)V.stats.pending=(V.stats.pending||0)+1;return fallback;};
 // resource name of a chapter variant (same rule as tools/build-enemy-variants.py variant_name); Monster Index thumbnails
 V.resource=(name,key)=>'assets/enemies/variants/'+key+'/'+String(name).split('assets/').slice(1).join('assets/');
 V.hitColor=type=>V.has(type)&&V.chapter()?V.chapter().Hit:null;
 V.hitTint=type=>{const c=V.hitColor(type);if(!c)return null;const [r,g,b]=c.split(';').map(Number);return (r<<16)|(g<<8)|b;};
 const hex=s=>parseInt(String(s).replace('#',''),16);
 V.ensureGfx=()=>{
  if(V.g&&!V.g.destroyed)return;const root=scene.getLayer('').getRenderer().getRendererObject();
  V.g=new PIXI.Graphics();V.add=new PIXI.Graphics();V.add.blendMode=PIXI.BLEND_MODES.ADD;V.g.zIndex=28000;V.add.zIndex=28001;root.sortableChildren=true;root.addChild(V.g,V.add);V.dots=gdjs.__particleSprites(root,PIXI.BLEND_MODES.ADD);V.dots.root.zIndex=28001;
 };
 V.spawn=(kind,x,y,color,accent,opts={})=>{
  if(V.parts.length>420)return;const r=Math.random,a=r()*Math.PI*2;
  const p={kind,x:x+(r()-.5)*(opts.spread??18),y:y+(r()-.5)*(opts.spread??14),vx:0,vy:0,age:0,life:.9+r()*.8,size:1+r()*1.6,color:r()<.22?accent:color,seed:r()*10};
  if(kind==='ember'){p.vy=-18-r()*20;p.vx=(r()-.5)*10;}
  else if(kind==='bubble'){p.vy=-10-r()*8;p.size=1.4+r()*2;p.life=1.4+r();}
  else if(kind==='spore'){p.vy=-5-r()*6;p.vx=(r()-.5)*12;p.life=1.6+r();}
  else if(kind==='frost'){p.vy=4+r()*6;p.vx=(r()-.5)*8;p.life=1.2+r()*.8;if(r()<.25){p.kind='mist';p.size=6+r()*6;p.life=1.4;p.color=color;}}
  else if(kind==='astral'){p.orbit=8+r()*10;p.ang=a;p.cx=x;p.cy=y-6;p.life=1.4+r();}
  else if(kind==='burst'){const sp=40+r()*70;p.vx=Math.cos(a)*sp;p.vy=Math.sin(a)*sp*.7-10;p.life=.5+r()*.4;p.size=1.4+r()*2;}
  else if(kind==='spark'){const sp=30+r()*40;p.vx=Math.cos(a)*sp;p.vy=Math.sin(a)*sp*.7;p.life=.22+r()*.12;p.size=1+r();}
  else if(kind==='ring'){p.life=.45;p.size=6;}
  V.parts.push(p);V.stats.particles++;
 };
 V.tick=()=>{
  V.preload();const c=V.chapter();if(!c&&!V.parts.length)return;V.ensureGfx();
  const paused=sv.get('CampaignCombatPaused').getAsBoolean()||(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean());
  const dt=paused?0:Math.min(.05,gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene));
  if(c&&dt>0){
   const P=c.Particles,col=hex(P.Color),acc=hex(P.Accent),dcol=hex(c.Death),gcol=hex(c.Glow),live=new Set();
   for(const e of scene.getObjects('Enemy')){
    const v=e.getVariables(),type=v.get('EnemyType').getAsString();if(!V.has(type))continue;
    const id=e.getUniqueId(),h=e.getBehavior('Health'),x=e.getCenterXInScene(),y=e.getCenterYInScene();live.add(id);
    let rec=V.seen.get(id);if(!rec){rec={acc:Math.random(),hp:h.Health(),dead:false};V.seen.set(id,rec);}
    const ref=scene.__creatures?.config.Types[type]?.Reference||type,big=ref==='VoidGolem'?1.8:ref==='VoidBrute'?1.3:1;
    if(!h.IsDead()&&!v.get('PathFinished').getAsBoolean()){rec.acc+=dt*P.Rate*big;while(rec.acc>=1){rec.acc-=1;V.spawn(P.Kind,x,y-4,col,acc,{spread:16*big});}}
    const hp=h.Health();if(hp<rec.hp&&hp>0){for(let k=0;k<4;k++)V.spawn('spark',x,y-6,gcol,0xffffff,{spread:10});V.stats.sparks++;}rec.hp=hp;
    if(h.IsDead()&&!rec.dead){rec.dead=true;for(let k=0;k<Math.round(14*big);k++)V.spawn('burst',x,y-6,dcol,acc,{spread:10*big});V.spawn('ring',x,y,dcol,dcol,{spread:0});V.stats.bursts++;}
   }
   for(const id of V.seen.keys())if(!live.has(id))V.seen.delete(id);
  }
  const g=V.g,ad=V.add,dots=V.dots;g.clear();ad.clear();dots.clear();
  V.parts=V.parts.filter(p=>{p.age+=dt;if(p.age>=p.life)return false;
   const q=p.age/p.life,fade=Math.min(1,p.age/.12)*(1-q);
   if(p.kind==='astral'){p.ang+=dt*2.2;p.x=p.cx+Math.cos(p.ang)*p.orbit;p.y=p.cy+Math.sin(p.ang)*p.orbit*.45-p.age*6;}
   else{p.x+=p.vx*dt;p.y+=p.vy*dt;if(p.kind==='burst'||p.kind==='spark'){p.vx*=.9;p.vy*=.9;}if(p.kind==='bubble')p.x+=Math.sin(p.age*6+p.seed)*.3;if(p.kind==='spore')p.x+=Math.sin(p.age*3+p.seed)*.25;}
   if(p.kind==='bubble'){g.lineStyle(.8,p.color,.75*fade).drawCircle(p.x,p.y,p.size).lineStyle(0);dots.dot(p.x-p.size*.35,p.y-p.size*.35,p.size*.3,p.color,.35*fade);}
   else if(p.kind==='mist'){g.beginFill(p.color,.12*fade).drawCircle(p.x,p.y,p.size*(1+q)).endFill();}
   else if(p.kind==='ring'){ad.lineStyle(1.6,p.color,.8*(1-q)).drawEllipse(p.x,p.y,6+q*26,3+q*12).lineStyle(0);}
   else if(p.kind==='astral'){const s=p.size*1.3;dots.diamond(p.x,p.y,s*.6,s,p.color,.85*fade);}
   else{const flick=p.kind==='ember'?.7+.3*Math.sin(p.age*30+p.seed*7):1;dots.dot(p.x,p.y,p.size*(p.kind==='burst'?1-q*.5:1),p.color,.85*fade*flick);}
   return true;});
  dots.end();
 };
 V.dispose=()=>{if(V.dots&&!V.dots.root.destroyed)V.dots.root.destroy({children:true});for(const k of ['g','add'])if(V[k]&&!V[k].destroyed)V[k].destroy();V.parts.length=0;};
}
V?.tick();
