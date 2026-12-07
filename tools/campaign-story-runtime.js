if(runtimeScene.__pauseUI?.frameBlocked)return; // Pause preserves the current owner and input state.
// Campaign story director (scene.__missionStory) for the 25 missions, data from CampaignConfig.Story
// (tools/story-config.json, Scenes['Mission<id>'] + Scenes.Epilogue). Presentation only:
//  - intro: before wave 1, the first time a mission's story is still sealed (and once per session after a defeat);
//  - comms: short non-blocking lines on wave starts and boss arrival, bottom-left, never over the boss bar;
//  - victory: after a valid win (r.validVictory -> C.complete), holds the result screen; the first win unlocks
//    Story.Unlocks[level] records (save.Story via C.storySeen). Defeat, retries and replays never write story flags;
//  - 5-5 finale (four beacons, the Heart) and the epilogue "After the Stars Fall", then THE END and credits.
// It never touches waves, gold, lives, towers or bosses: r.before() reads modal() to pause input/combat.
const scene=runtimeScene,game=scene.getGame(),C=game.__campaign,run=scene.__campaignRun,kit=game.__storyKit;
if(!C||!run||!kit||run.level.Prologue||run.disposed)return;
let M=scene.__missionStory;
if(!M){
 const story=kit.story(),level=run.level,def=story?.Scenes?.['Mission'+level.Id];
 if(!def){scene.__missionStory={modal:()=>false,holding:()=>false,bossTitle:''};return;}
 const SERIF=kit.SERIF,BODY=kit.BODY,u=game.__campaignWidgets(scene),sv=scene.getVariables();
 const sealed=!C.save.Story['Mission'+level.Id];C.introShown=C.introShown||new Set();
 M=scene.__missionStory={def,u,phase:'',lines:null,i:0,age:0,comms:[],comm:null,commAge:0,wavesSeen:new Set(),bossSeen:false,firstWin:sealed,log:[],
  bossTitle:def.BossTitle||'',released:false};
 M.root=new PIXI.Container();u.root.addChild(M.root);M.root.zIndex=50;
 M.shade=new PIXI.Graphics();M.scene=new PIXI.Container();M.fx=new PIXI.Graphics();M.root.addChild(M.shade,M.scene,M.fx);
 const txt=(size,fill,font=SERIF,bold=true,spacing=2)=>{const t=new PIXI.Text('',{fontFamily:font,fontSize:size,fill,fontWeight:bold?'bold':'normal',letterSpacing:spacing,align:'center'});t.anchor.set(.5);M.root.addChild(t);return t;};
 M.kicker=txt(12,'#b9a6dc');M.title=txt(30,'#f2dca4');M.sub=txt(13,'#d8cdb4',BODY,false,1);
 M.d=kit.dialogue(u,M.root);M.d.root.visible=false;
 // Comms strip (non-blocking): portrait, name, one line of text.
 M.c=new PIXI.Container();M.cPlate=new PIXI.Graphics();M.cPortrait=new PIXI.Sprite(PIXI.Texture.EMPTY);M.cPortrait.anchor.set(.5);
 M.cName=new PIXI.Text('',{fontFamily:SERIF,fontSize:11,fill:'#f2dca4',fontWeight:'bold',letterSpacing:2});
 M.cText=new PIXI.Text('',{fontFamily:BODY,fontSize:15,fill:'#f1ebdd',fontWeight:'600',wordWrap:true,wordWrapWidth:300,lineHeight:18});
 M.c.addChild(M.cPlate,M.cPortrait,M.cName,M.cText);u.root.addChild(M.c);M.c.visible=false;
 // Finale and epilogue art: drawn shapes, plus the Prologue house sketch.
 M.sketch=new PIXI.Sprite(PIXI.Texture.EMPTY);M.sketch.anchor.set(.5);M.scene.addChild(M.sketch);M.art=new PIXI.Graphics();M.scene.addChild(M.art);
 M.big=txt(44,'#f2dca4');M.small=txt(16,'#d8cdb4',BODY,false,1);M.credits=new PIXI.Container();M.root.addChild(M.credits);
 M.skip=u.button('story_finale_skip','SKIP',M.root);M.skip.text.style.fontFamily=SERIF;M.skip.visible=false;
 M.modal=()=>['intro','victory','finale','epilogue','end'].includes(M.phase);
 M.holding=()=>run.finished&&!M.released;
 M.say=(phase,lines)=>{M.phase=phase;M.lines=lines;M.i=0;M.age=0;M.d.root.visible=!!lines?.length;if(lines?.length)M.d.set(lines[0]);M.log.push(phase);};
 M.audio=()=>scene.__audio;
 M.unlock=()=>{for(const id of story.Unlocks?.[level.Id]||[])if(story.Scenes[id])C.storySeen(id);};
 M.release=()=>{M.phase='';M.released=true;M.d.root.visible=false;M.skip.visible=false;M.root.visible=false;};
 M.next=()=>{ // victory -> (5-5 first win) finale beacons are drawn during victory -> epilogue -> end -> result
  if(M.phase==='intro'){M.phase='';M.d.root.visible=false;M.root.visible=false;return;}
  if(M.phase==='victory'&&def.Finale&&M.firstWin){M.say('epilogue',null);M.d.root.visible=false;M.flower=0;return;}
  M.release();
 };
 for(const l of [...def.Lines,...(def.Victory||[]),...(def.Comms||[])])kit.portrait(l.Speaker,l.Expression);if(def.Finale)kit.tex(story.Art?.Sketch);
 if(sealed&&!C.introShown.has(level.Id)){C.introShown.add(level.Id);M.say('intro',def.Lines);}
 else{M.phase='card';M.age=0;M.d.root.visible=false;} // replay: a short non-blocking title card
 // Credits and epilogue beats.
 const epi=story.Scenes.Epilogue;M.epi=epi;
 M.beat=0;M.beatAge=0;
}
const {u,def,d}=M,sv=scene.getVariables(),{W,H,s,display}=u.screen(),time=scene.getTimeManager();
const real=Math.min(.1,Math.max(0,time.getElapsedTime()/1000/Math.max(.01,time.getTimeScale()>0?time.getTimeScale():1)));
const f=(n,min)=>Math.max(n*s,min/display),mapW=scene.__towerShopUI?.sidebarX||W,layer=scene.getLayer('CampaignUI');
layer.show(true);
M.age+=real;
// ---------------------------------------------------------------- comms (wave starts, boss arrival)
if(!M.modal()&&!run.finished&&!sv.get('DefeatActive').getAsBoolean()){
 const w=sv.get('Wave').getAsNumber();
 if(run.started.has(w)&&!M.wavesSeen.has(w)){M.wavesSeen.add(w);M.comms.push(...(def.Comms||[]).filter(c=>c.Wave===w));}
 if(run.boss&&!M.bossSeen){M.bossSeen=true;M.comms.push(...(def.Comms||[]).filter(c=>c.Boss));}
}
if(run.finished||sv.get('DefeatActive').getAsBoolean()){M.comms.length=0;M.comm=null;}
if(!M.comm&&M.comms.length){M.comm=M.comms.shift();M.commAge=0;}
M.c.visible=!!M.comm&&!M.modal();
if(M.comm){
 M.commAge+=real;const life=Math.min(7.5,3.4+M.comm.Text.length*.045),k=Math.min(1,M.commAge/.25,(life-M.commAge)/.4);
 if(M.commAge>=life)M.comm=null;
 else{
  const sp=kit.story().Speakers[M.comm.Speaker]||{},tex=kit.portrait(M.comm.Speaker,M.comm.Expression),pw=tex?46*s:0,w=Math.min(380*s,mapW*.46),x=12*s,
   textW=w-pw-30*s;M.cText.style.fontSize=f(14,10);M.cText.style.lineHeight=f(14,10)*1.2;M.cText.style.wordWrapWidth=Math.max(60,textW);
   M.cText.text=M.comm.Text.slice(0,Math.ceil(M.commAge*60));M.cName.text=(sp.Name||M.comm.Speaker)+'  -  COMMS';M.cName.style.fill=sp.Color||'#f2dca4';M.cName.style.fontSize=f(10,8);
  const full=PIXI.TextMetrics.measureText(M.comm.Text,M.cText.style),h=Math.max(pw+14*s,full.height+34*s),y=H-h-14*s;
  M.cPlate.clear().beginFill(0x07050f,.86).lineStyle(1*s,0xc9a45e,.8).drawRoundedRect(x,y,w,h,6*s).endFill();
  M.cPortrait.visible=!!tex;if(tex){M.cPortrait.texture=tex;M.cPortrait.scale.set((pw)/tex.height);M.cPortrait.position.set(x+8*s+pw/2,y+h/2);}
  M.cName.position.set(x+pw+18*s,y+8*s);M.cText.position.set(x+pw+18*s,y+24*s);M.c.alpha=Math.max(0,k);
 }
}
// ---------------------------------------------------------------- victory trigger (after C.complete)
if(run.finished&&!M.released&&!['victory','epilogue','end'].includes(M.phase)){
 if(M.firstWin){M.unlock();M.say('victory',def.Victory);M.root.visible=true;scene.__audio?.play('StoryChime');}
 else M.release();
}
// ---------------------------------------------------------------- drawing
M.root.visible=!!M.phase;
const hideText=()=>{for(const t of [M.kicker,M.title,M.sub,M.big,M.small])t.visible=false;M.sketch.visible=false;M.art.clear();M.credits.visible=false;M.fx.clear();};
hideText();M.shade.clear();
if(M.phase){
 M.root.visible=true;
 const panelW=Math.min(860*s,mapW-32*s),panelH=Math.max(150*s,110/display),px=(mapW-panelW)/2,py=H-panelH-22*s;
 if(M.phase==='card'||M.phase==='intro'){
  const a=M.phase==='card'?Math.max(0,Math.min(1,M.age/.4,(3.4-M.age)/.6)):Math.min(1,M.age/.4);
  if(M.phase==='card'&&M.age>3.4){M.phase='';M.root.visible=false;}
  // Vignette bands only: the battlefield stays visible.
  if(M.phase==='intro'){for(let n=0;n<8;n++)M.shade.beginFill(0x040310,.5*a*(1-n/8)).drawRect(0,n*H*.025,W,H*.025).endFill();M.shade.beginFill(0x040310,.45*a).drawRect(0,py-14*s,W,H-py+14*s).endFill();}
  M.kicker.visible=M.title.visible=M.sub.visible=true;M.kicker.text='MISSION '+run.level.Id+'   /   '+def.Category.toUpperCase();M.title.text=def.Title;M.sub.text=def.Subtitle;
  M.kicker.style.fontSize=f(11,8);M.title.style.fontSize=f(30,16);M.sub.style.fontSize=f(14,10);
  const cy=H*.085;M.kicker.position.set(mapW/2,cy-24*s);M.title.position.set(mapW/2,cy+4*s);M.sub.position.set(mapW/2,cy+32*s);
  for(const t of [M.kicker,M.title,M.sub])t.alpha=a;
 }
 if(M.phase==='victory'){
  const finale=def.Finale&&M.firstWin;M.shade.beginFill(0x040310,finale?Math.min(1,M.age/1.5):.84).drawRect(0,0,W,H).endFill();
  M.kicker.visible=M.title.visible=true;M.kicker.text=finale?'THE FINAL NEXUS':'MISSION '+run.level.Id+'  COMPLETE';M.title.text=finale?'THE LAST BLOOM':def.Title;
  M.kicker.style.fontSize=f(11,8);M.title.style.fontSize=f(28,16);const ty=finale?H*.09:H*.3;M.kicker.position.set(W/2,ty);M.title.position.set(W/2,ty+28*s);
  if(finale){
   // Four beacons light in sequence around the Heart, then the Heart takes the light.
   const g=M.art,cx=W/2,cy=H*.4,R=Math.min(W,H)*.24,cols=[0xff7a3d,0x4fd7e8,0x8be07a,0x9fc6ff],names=def.Finale.Beacons,t=M.age;
   for(let n=0;n<70;n++){const x=(n*733%997)/997*W,y=(n*389%613)/613*H*.7,tw=.35+.35*Math.sin(t*1.7+n);g.beginFill(0xe8e2ff,tw*.6).drawRect(x,y,1.6*s,1.6*s).endFill();}
   const lit=Math.min(4,Math.floor(Math.max(0,t-1)/1.2)),heart=Math.max(0,Math.min(1,(t-6)/3));
   names.forEach((name,n)=>{const ang=-Math.PI/2+n*Math.PI/2+Math.PI/4,x=cx+Math.cos(ang)*R,y=cy+Math.sin(ang)*R*.6,on=n<lit;
    if(on){g.lineStyle(2*s,cols[n],.55).moveTo(x,y).lineTo(cx,cy);g.lineStyle(0).beginFill(cols[n],.18).drawCircle(x,y,26*s).endFill();}
    g.lineStyle(1.5*s,on?cols[n]:0x4b4563,.9).beginFill(on?cols[n]:0x15132a,on?.9:.8).drawCircle(x,y,9*s).endFill();
    if(!M['beaconLabel'+n]){M['beaconLabel'+n]=txt2(name);}const lb=M['beaconLabel'+n];lb.visible=true;lb.alpha=on?1:.35;lb.style.fontSize=f(10,8);lb.position.set(x,y+22*s);});
   // The Hollow Star breaks apart as the Heart fills.
   g.lineStyle(2*s,0x6d6488,1-heart).drawCircle(cx,cy,34*s*(1+heart*.4));
   g.lineStyle(0).beginFill(0xfff4d6,.15+heart*.85).drawCircle(cx,cy,(10+22*heart)*s).endFill();g.beginFill(0xffe6a8,heart*.25).drawCircle(cx,cy,(40+60*heart)*s).endFill();
   if(heart>=1&&!M.chimed){M.chimed=true;scene.__audio?.play('StoryChime');}
   scene.__audio&&(scene.__audio.duckUntil=Math.max(scene.__audio.duckUntil||0,(scene.__audio.now||0)+.5));
  }
 }else for(let n=0;n<4;n++)if(M['beaconLabel'+n])M['beaconLabel'+n].visible=false;
 if(M.phase==='epilogue'||M.phase==='end'){
  M.shade.beginFill(0x05061a,1).drawRect(0,0,W,H).endFill();scene.__audio&&(scene.__audio.duckUntil=Math.max(scene.__audio.duckUntil||0,(scene.__audio.now||0)+.5));
  M.beatAge+=real;
 }
 if(M.phase==='epilogue'){
  // Beats: 0 title, 1 the sketch on the wall, 2 the house it became, 3 two cups / one put away, 4.. lines, then the bloom.
  const epi=M.epi,lines=epi.Lines,beats=[3.2,3.6,3.2,3.6,...lines.map(()=>4.4),3.6],b=M.beat,t=M.beatAge,fade=Math.max(0,Math.min(1,t/.8,(beats[b]-t)/.8));
  const g=M.art,cx=mapW/2,cxW=W/2,gy=H*.68,k=Math.min(W/1280,H/720)*1.0;
  M.sketch.texture=kit.tex(kit.story().Art?.Sketch)||PIXI.Texture.EMPTY;
  if(b===0){M.kicker.visible=M.title.visible=M.sub.visible=true;M.kicker.text='EPILOGUE';M.title.text=epi.Title;M.sub.text=epi.Subtitle;M.kicker.position.set(cxW,H*.42);M.title.position.set(cxW,H*.48);M.sub.position.set(cxW,H*.55);M.kicker.style.fontSize=f(12,8);M.title.style.fontSize=f(30,16);M.sub.style.fontSize=f(15,10);for(const x of [M.kicker,M.title,M.sub])x.alpha=fade;}
  else if(b===1){M.sketch.visible=M.sketch.texture.width>1;M.sketch.alpha=fade;if(M.sketch.visible){const sc=Math.min(W*.42/M.sketch.texture.width,H*.42/M.sketch.texture.height);M.sketch.scale.set(sc);M.sketch.position.set(cxW,H*.45);}}
  else{
   // The house, built: big round window facing the stars, greenhouse, garden of Nebula Bloom, two chairs and cups.
   const a=b===2?Math.min(1,t/1):1;for(let n=0;n<90;n++){const x=(n*733%997)/997*W,y=(n*389%613)/613*H*.55,tw=.3+.4*Math.sin(M.age*1.3+n*1.7);g.beginFill(0xe8e2ff,tw*a).drawRect(x,y,1.5*k,1.5*k).endFill();}
   const hx=cxW+60*k,hy=gy;{const sx=W*.78,sy=H*.17,pu=1+.12*Math.sin(M.age*1.6);g.beginFill(0xb9a6ff,.08*a).drawCircle(sx,sy,46*k*pu).endFill().beginFill(0xd8c8ff,.16*a).drawCircle(sx,sy,20*k*pu).endFill();g.beginFill(0xfff6e0,.95*a).drawPolygon([sx,sy-18*k*pu,sx+3*k,sy-3*k,sx+18*k*pu,sy,sx+3*k,sy+3*k,sx,sy+18*k*pu,sx-3*k,sy+3*k,sx-18*k*pu,sy,sx-3*k,sy-3*k]).endFill();}
   g.beginFill(0x0d0b1c,a).drawRect(0,gy,W,H-gy).endFill();
   g.beginFill(0x2a2140,a).lineStyle(2*k,0x6b5a8f,a).drawPolygon([hx-120*k,hy-150*k,hx,hy-230*k,hx+120*k,hy-150*k]).drawRect(hx-110*k,hy-150*k,220*k,150*k).endFill();
   g.lineStyle(0).beginFill(0xffc66e,.08*a).drawCircle(hx+10*k,hy-85*k,70*k).endFill();g.lineStyle(3*k,0xc9a45e,a).beginFill(0xffd98a,.75*a).drawCircle(hx+10*k,hy-85*k,38*k).endFill();g.lineStyle(2*k,0x6b5a8f,a).moveTo(hx+10*k,hy-123*k).lineTo(hx+10*k,hy-47*k).moveTo(hx-28*k,hy-85*k).lineTo(hx+48*k,hy-85*k);
   g.lineStyle(2*k,0x6b5a8f,a).beginFill(0x1d1630,a).drawRect(hx-90*k,hy-70*k,30*k,70*k).endFill();
   const gx=hx-260*k;g.lineStyle(2*k,0x8fb5c9,.8*a).beginFill(0x6fa7c0,.14*a).drawPolygon([gx,hy,gx,hy-70*k,gx+50*k,hy-105*k,gx+100*k,hy-70*k,gx+100*k,hy]).endFill();for(let n=1;n<4;n++)g.moveTo(gx+25*k*n,hy).lineTo(gx+25*k*n,hy-70*k-(n===2?35:17)*k);
   for(let n=0;n<9;n++){const fx=cxW-330*k+n*44*k+(n>3?220*k:0),fy=gy+26*k;g.lineStyle(2*k,0x4f7a4a,a).moveTo(fx,fy).lineTo(fx,fy-14*k);g.lineStyle(0).beginFill(0x8a6bc4,.8*a).drawCircle(fx,fy-16*k,3.5*k).endFill();}
   // The table on the porch: two cups, and after a moment, one is put away.
   const tx=hx+170*k,ty=hy-10*k,away=b===3?Math.min(1,Math.max(0,(t-1.6)/1.2)):b>3?1:0;
   g.lineStyle(2*k,0x6b5a8f,a).moveTo(tx-34*k,ty).lineTo(tx+34*k,ty).moveTo(tx-26*k,ty).lineTo(tx-26*k,ty+18*k).moveTo(tx+26*k,ty).lineTo(tx+26*k,ty+18*k);
   g.lineStyle(1.5*k,0xe6d6b8,a).beginFill(0xc9b089,a).drawRect(tx-20*k,ty-14*k,12*k,14*k).endFill();
   g.lineStyle(1.5*k,0xe6d6b8,a*(1-away)).beginFill(0xc9b089,a*(1-away)).drawRect(tx+8*k,ty-14*k-away*8*k,12*k,14*k).endFill();
   // The one flower that blooms, after the last line.
   const bloomBeat=4+lines.length,bloom=b>=bloomBeat?Math.min(1,t/2.2):0,bx=cxW-62*k,by=gy+34*k;
   g.lineStyle(2.5*k,0x5f9a55,a).moveTo(bx,by).lineTo(bx,by-30*k);g.lineStyle(0);
   for(let n=0;n<6;n++){const an=n*Math.PI/3+M.age*.1,r=(4+11*bloom)*k;g.beginFill(n%2?0xb48cf0:0x8fd8ff,.9*a).drawEllipse(bx+Math.cos(an)*r*.8,by-34*k+Math.sin(an)*r*.8,(3+5*bloom)*k,(3+5*bloom)*k).endFill();}
   g.beginFill(0xfff2b8,a).drawCircle(bx,by-34*k,(2.5+2*bloom)*k).endFill();if(bloom>0)g.beginFill(0xd6c2ff,.14*bloom).drawCircle(bx,by-34*k,40*k*bloom).endFill();
   if(bloom>0&&!M.bloomChime){M.bloomChime=true;scene.__audio?.play('StoryChime');}
   const li=b-4;if(li>=0&&li<lines.length){M.small.visible=true;M.small.text=lines[li].Text;M.small.style.fontSize=f(22,13);M.small.style.fontStyle='italic';M.small.position.set(cxW,H*.86);M.small.alpha=fade;}
  }
  if(t>=beats[b]){M.beat++;M.beatAge=0;if(M.beat>=beats.length){M.phase='end';M.age=0;M.beatAge=0;}}
 }
 if(M.phase==='end'){
  const t=M.age,credits=M.epi.Finale?.Credits||[];M.big.visible=true;M.big.text='STARFALL BASTION';M.big.style.fontSize=f(44,22);M.big.position.set(W/2,H*.4);M.big.alpha=Math.min(1,t/1.5);
  M.small.visible=t>2;M.small.text='THE END';M.small.style.fontStyle='normal';M.small.style.fontSize=f(20,12);M.small.position.set(W/2,H*.4+52*s);M.small.alpha=Math.min(1,(t-2)/1.2);
  // Credits roll after the title.
  M.credits.visible=t>5;if(M.credits.children.length!==credits.length*2){M.credits.removeChildren().forEach(c=>c.destroy());for(const [a,b] of credits){for(const [v,col] of [[a,'#f2dca4'],[b,'#cfc4e4']]){const tt=new PIXI.Text(v,{fontFamily:SERIF_(),fontSize:16,fill:col,letterSpacing:2,align:'center'});tt.anchor.set(.5);M.credits.addChild(tt);}}}
  M.credits.children.forEach((c,n)=>{c.style.fontSize=f(n%2?13:17,9);c.position.set(W/2,H+40*s+Math.floor(n/2)*70*s+(n%2)*24*s-(t-5)*38*s);});
  M.big.alpha*=t>5?Math.max(.0,1-(t-5)/2):1;M.small.alpha*=t>5?Math.max(0,1-(t-5)/2):1;
  if(t>5+(H+credits.length*70*s+80*s)/(38*s))M.release();
 }
 // Input: dialogue NEXT/SKIP, and a SKIP button for the cinematic beats.
 const buttons=[];
 if(M.d.root.visible&&M.lines){d.update(real);d.layout(px,py,panelW,panelH,s,display,true);buttons.push(d.next,d.skip,{id:'story_panel',hit:(x,y)=>x>=d.rect.x&&x<d.rect.x+d.rect.w&&y>=d.rect.y&&y<d.rect.y+d.rect.h});}
 M.skip.visible=M.phase==='epilogue'||M.phase==='end';if(M.skip.visible){u.place(M.skip,W-90*s,H-40*s,120*s,Math.max(32*s,22/display),f(12,9));buttons.push(M.skip);}
 const act=u.input(buttons);if(M.d.root.visible)d.paint(u.hover);if(M.skip.visible)u.paint(M.skip,u.hover===M.skip.id);
 const key=gdjs.evtTools.input.wasKeyJustPressed(scene,'Space')||gdjs.evtTools.input.wasKeyJustPressed(scene,'Return');
 if(M.d.root.visible&&M.lines){
  if(act==='story_skip')M.next();
  else if(act==='story_next'||act==='story_panel'||key){if(d.typing())d.finishTyping();else if(++M.i>=M.lines.length)M.next();else d.set(M.lines[M.i]);}
 }else if(act==='story_finale_skip')M.release();
}
function txt2(v){const t=new PIXI.Text(v,{fontFamily:kit.SERIF,fontSize:10,fill:'#e8dcc0',letterSpacing:2});t.anchor.set(.5);M.root.addChild(t);return t;}
function SERIF_(){return kit.SERIF;}
