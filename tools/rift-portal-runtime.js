// VERTICAL DIMENSIONAL PORTAL (scene.__rift, user 2026-12-14): one upright pixel-art portal shared by the Stage 1-4 ending,
// the Stage 1-5 opening and ending, and Jack's arrival in combat. Data: JackConfig.Rift (tools/build-jack.py, rift_pixel_art.py).
// Depth: the portal is a thin standing disc. Back sheet (void, spiral, rim) < the part of a passer that is still INSIDE
// (tinted dark, clipped to the disc) < Front sheet (near rim, rune ring) < the part that is already OUTSIDE (full colour,
// clipped to the near side of the portal plane). The plane is the disc's vertical centre line, so a character crosses it a
// few pixels at a time: he is cut, never faded, and nothing pops. side = +1 opens toward the right, -1 toward the left.
// Callers own the clock and tick each portal: combat time for Jack's arrival, real time for portals marked p.story.
const scene=runtimeScene,sv=scene.getVariables();
if(scene.__rift||!sv.has('JackConfig'))return;
const own=sv.get('JackConfig').toJSObject(),C=own.Rift;if(!C)return;
const images=scene.getGame().getImageManager(),SC=own.PixelScale,R=scene.__rift={config:C,portals:new Set(),sheets:new Map(),frames:new Map(),stats:{opened:0,closed:0,passes:0,crossed:0}};
const PX=SC*2;   // one drawn pixel in world units
const DUR={Open:1.15,Idle:1.5,Charge:.8,Suction:.7,Close:.95};
// Sheets that are not on a scene object load on first use.
R.sheet=path=>{
 if(R.sheets.has(path))return R.sheets.get(path);R.sheets.set(path,null);
 images.loadResource(path).then(()=>{const t=images.getPIXITexture(path);if(t?.baseTexture){t.baseTexture.scaleMode=PIXI.SCALE_MODES.NEAREST;t.baseTexture.update?.();}R.sheets.set(path,t);}).catch(()=>{R.sheets.delete(path);});
 return null;
};
R.frame=(path,x,y,w,h)=>{
 const base=R.sheet(path);if(!base?.valid)return null;const key=path+x+','+y;
 if(!R.frames.has(key))R.frames.set(key,new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(x*w,y*h,w,h)));return R.frames.get(key);
};
const needed=[C.Back,C.Front,C.Fireball,C.Hound,...Object.values(own.Views).map(v=>v.Glow)];   // Jack's glow sheets too, so his fire never pops in late
if(['1-4','1-5',undefined].includes(scene.__campaignRun?.level?.Id))for(const path of needed)R.sheet(path);
R.ready=()=>needed.every(p=>R.sheets.get(p)?.valid);
R.fireball=(kind,q)=>{const row={Grow:0,Fly:1,Burst:2}[kind],n=[6,6,8][row];return R.frame(C.Fireball,Math.min(n-1,Math.floor(kind==='Fly'?(q%1)*n:q*n)),row,96,96);};
R.houndRift=q=>R.frame(C.Hound,Math.max(0,Math.min(11,Math.floor(q*12))),0,112,80);
const rows=['Open','Idle','Charge','Suction','Close'];   // sheet order (rift_pixel_art.py); a scene variable lists its keys alphabetically
R.open=({x,y,side=1,z=100+Math.round(y),sound=true})=>{
 const root=scene.getLayer('').getRenderer().getRendererObject();root.sortableChildren=true;
 const box=new PIXI.Container();box.zIndex=z;root.addChild(box);
 const ground=new PIXI.Graphics(),back=new PIXI.Sprite(PIXI.Texture.EMPTY),inside=new PIXI.Container(),front=new PIXI.Sprite(PIXI.Texture.EMPTY),outside=new PIXI.Container(),edge=new PIXI.Graphics(),disc=new PIXI.Graphics(),half=new PIXI.Graphics();
 edge.blendMode=PIXI.BLEND_MODES.ADD;box.addChild(ground,back,disc,inside,front,half,outside,edge);inside.mask=disc;outside.mask=half;box.position.set(x,y);
 for(const s of [back,front]){s.anchor.set(.5,C.GroundY/C.CellHeight);s.scale.set(SC*side,SC);}
 half.beginFill(0xffffff).drawRect(side>0?0:-1200,-1200,1200,2400).endFill();
 const p={x,y,side,box,ground,back,front,inside,outside,edge,disc,state:'Open',age:0,clock:0,passers:new Map(),closing:false,done:false,openness:0,hum:0};
 const cy=-(C.GroundY-C.CentreY)*SC;p.centre={x,y:y+cy};p.rx=C.RadiusX*SC;p.ry=C.RadiusY*SC;
 const set=s=>{if(!p.closing&&p.state!==s){p.state=s;p.age=0;}};
 p.charge=()=>set('Charge');p.suction=()=>set('Suction');p.idle=()=>set('Idle');
 p.close=()=>{if(p.closing)return;p.state='Close';p.age=0;p.closing=true;R.stats.closed++;scene.__audio?.play('RiftClose');};
 p.destroy=()=>{if(box.destroyed)return;p.done=true;R.portals.delete(p);inside.mask=outside.mask=null;box.destroy({children:true,texture:false,baseTexture:false});};
 // Draw one passer for this frame. layers = [{texture,alpha,add,tint}] sharing one transform; depth01 hides him in the void (0) or not (1).
 p.pass=(id,{layers,ax,ay,px,py,scale=SC,flip=1,rotation=0,depth=1,alpha=1})=>{
  let w=p.passers.get(id);if(!w){w={a:[],b:[]};p.passers.set(id,w);R.stats.passes++;}
  for(const [list,parent] of [[w.a,inside],[w.b,outside]]){
   while(list.length<layers.length){const s=new PIXI.Sprite(PIXI.Texture.EMPTY);parent.addChild(s);list.push(s);}
   layers.forEach((l,i)=>{const s=list[i];s.texture=l.texture||PIXI.Texture.EMPTY;s.anchor.set(ax,ay);s.scale.set(scale*flip,scale);s.rotation=rotation;s.position.set(px-x,py-y);s.blendMode=l.add?PIXI.BLEND_MODES.ADD:PIXI.BLEND_MODES.NORMAL;
    s.visible=!!l.texture;s.tint=parent===inside&&!l.add?0x6a5694:l.tint??0xffffff;s.alpha=(l.alpha??1)*alpha*(parent===inside?(l.add?.8:1)*depth:1);});
  }
  w.seen=p.clock;w.x=(px-x)*side;w.y=py-y;w.h=(layers[0].texture?.height||0)*scale*ay;w.live=true;
 };
 p.leave=id=>{const w=p.passers.get(id);if(!w)return;for(const s of [...w.a,...w.b])s.destroy();p.passers.delete(id);R.stats.crossed++;};
 p.draw=()=>{
  const n=C.Rows[p.state],q=p.age/DUR[p.state],loop=p.state!=='Open'&&p.state!=='Close',col=loop?Math.floor((q%1)*n):Math.min(n-1,Math.floor(q*n)),row=rows.indexOf(p.state);
  const b=R.frame(C.Back,col,row,C.CellWidth,C.CellHeight),f=R.frame(C.Front,col,row,C.CellWidth,C.CellHeight);if(b)back.texture=b;if(f)front.texture=f;
  p.openness=p.state==='Open'?Math.max(0,Math.min(1,(q-.25)/.55)):p.state==='Close'?Math.max(0,1-q*1.2):1;const k=p.openness,t=p.clock;
  disc.clear().beginFill(0xffffff).drawEllipse(0,cy,Math.max(.01,p.rx*k*.97),Math.max(.01,p.ry*(.35+.65*k)*.98)).endFill();
  // violet light on the ground, in whole pixels
  ground.clear();const strong=p.state==='Suction'?1.25:p.state==='Charge'?1.15:1;
  for(let i=3;i>0;i--)ground.beginFill([0,0x9658ec,0x622eb2,0x301458][i],(.1+.03*Math.sin(t*5+i))*k*strong).drawEllipse(side*10,4,p.rx*(.55+.32*i),13+7*i).endFill();
  // where a body crosses the plane the surface lights up and ripples
  edge.clear();for(const w of p.passers.values())if(w.live&&Math.abs(w.x)<62&&k>.5){const a=1-Math.abs(w.x)/62;
   for(let j=0;j<w.h/PX;j+=1){const yy=w.y-j*PX;if(yy<cy-p.ry||yy>0)continue;const r=Math.sin(j*.8+t*13)+Math.sin(j*.37-t*8);if(r>-.2)edge.beginFill(r>1?0xf4e8ff:0x9658ec,(r>1?.9:.55)*a).drawRect(Math.round(r)*PX-PX/2,yy,PX*(r>1?1:2),PX).endFill();}}
 };
 p.tick=dt=>{
  p.age+=dt;p.clock+=dt;if(p.state==='Open'&&p.age>=DUR.Open){p.state='Idle';p.age=0;}
  for(const [id,w] of p.passers)if(w.seen<p.clock-dt-1e-6&&!w.keep)p.leave(id);
  if(p.closing&&p.age>=DUR.Close){p.destroy();return;}
  p.hum-=dt;if(!p.closing&&p.state!=='Open'&&p.hum<=0){p.hum=2.6;scene.__audio?.play('RiftHum');}
  p.draw();
 };
 R.portals.add(p);R.stats.opened++;if(sound)scene.__audio?.play('RiftOpen');p.draw();return p;
};
R.clear=()=>{for(const p of [...R.portals])p.destroy();};
if(!gdjs.__riftCallbacks){gdjs.__riftCallbacks=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__rift?.clear());}
