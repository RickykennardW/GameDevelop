// Localization (English / Bahasa Indonesia): game.__i18n, shared by every scene. Runs first in each scene.
// Data: project global variable Localization (built by tools/build-localization.py from tools/locale/en.json,
// tools/locale/id.json and the story lines of tools/story-config.json): Entries [{K key, E English, I Indonesian}]. Gameplay never branches on language; only
// what is drawn changes:
//  - I.t(key, vars): keyed text (story lines, records, menus), "{name}" placeholders filled from vars;
//  - every PIXI.Text (GDevelop text objects included) passes its English source through I.tr() when set, so
//    existing UIs translate without per-file edits. Reading .text still returns the English source, so game logic
//    and tests that compare strings keep working in both languages. A text marked __i18nRaw (typewriter bodies that
//    slice an already translated line) is drawn as given.
//  - I.tr: exact match, then the same text with numbers as {n} (filled back in order, or {n1}.. to reorder), then
//    upper-case variants, then line by line. Unknown text stays English and is listed in I.missing (QA report).
// The language is a device preference (localStorage), apart from campaign saves: Fresh Start, Prologue replay and
// campaign resets never touch it.
const game=runtimeScene.getGame();
if(!game.__i18n){
 const raw=game.getVariables().has('Localization')?game.getVariables().get('Localization').toJSObject():{};
 const I=game.__i18n={languages:raw.Languages||['en','id'],lang:'en',storageKey:raw.StorageKey||'starfallBastion.language',
  strings:{},missing:new Map(),listeners:new Set(),cache:{},stored:false};
 for(const e of raw.Entries||[])if(e&&e.K)I.strings[e.K]={en:e.E||'',id:e.I||''};
 const exact={},numbered={},upper={},upNumbered={},target=new Set();
 const NUM=/\d+(?:[.,]\d+)*/g,PH=/\{\w+\}/g;
 for(const [key,e] of Object.entries(I.strings)){
  if(!e||typeof e.en!=='string')continue;
  exact[e.en]=key;if(e.id)target.add(e.id);
  if(/\{\w+\}/.test(e.en)){const shape=e.en.replace(PH,'{n}');numbered[shape]=numbered[shape]||key;upNumbered[shape.toUpperCase()]=upNumbered[shape.toUpperCase()]||key;}
  if(!(e.en.toUpperCase() in upper))upper[e.en.toUpperCase()]=key;
 }
 try{const s=localStorage.getItem(I.storageKey);if(I.languages.includes(s)){I.lang=s;I.stored=true;}else I.lang=raw.Default||'en';}catch(e){I.lang=raw.Default||'en';}
 const fill=(s,vars)=>vars?s.replace(/\{(\w+)\}/g,(m,k)=>k in vars?String(vars[k]):m):s;
 // Keyed text. Missing translations fall back to English (and are reported).
 I.t=(key,vars)=>{const e=I.strings[key];if(!e){I.missing.set(key,'key');return fill(key,vars);}let s=e[I.lang];if(typeof s!=='string'||!s){s=e.en;if(I.lang!=='en')I.missing.set(key,'untranslated');}return fill(s,vars);};
 I.has=key=>!!I.strings[key];
 const pick=key=>{const e=I.strings[key];return e&&typeof e[I.lang]==='string'&&e[I.lang]?e[I.lang]:null;};
 // Numbers found in the displayed English text fill the translation's placeholders: by name when the English
 // template names them uniquely ({amount}, {wave}; the translation may reorder them), else in order ({n}, {n1}..).
 const fillNumbers=(key,tpl,nums)=>{const names=[...(I.strings[key].en.match(PH)||[])],unique=new Set(names).size===names.length,byName={};names.forEach((m,i)=>byName[m]=nums[i]);let i=0;
  return tpl.replace(PH,m=>{const d=/^\{n(\d+)\}$/.exec(m),v=d?nums[Number(d[1])-1]:unique&&m in byName?byName[m]:nums[i];i++;return v===undefined?m:v;});};
 const one=text=>{
  let key=exact[text];if(key)return pick(key);
  const nums=text.match(NUM);
  if(nums){const shape=text.replace(NUM,'{n}');const k2=numbered[shape];if(k2){const tpl=pick(k2);if(tpl)return fillNumbers(k2,tpl,nums);}
   const up=shape.toUpperCase(),k3=upNumbered[up];if(k3&&text===text.toUpperCase()){const tpl=pick(k3);if(tpl)return fillNumbers(k3,tpl,nums).toUpperCase();}}
  if(text===text.toUpperCase()){key=upper[text];if(key){const v=pick(key);if(v)return v.toUpperCase();}}
  return null;
 };
 // Translate an English display string into the current language (identity in English).
 I.tr=text=>{
  if(I.lang==='en'||typeof text!=='string'||!/[A-Za-z]{2}/.test(text)||target.has(text))return text;   // already in the target language
  const cache=I.cache[I.lang]||(I.cache[I.lang]=new Map());
  if(cache.has(text))return cache.get(text);
  if(cache.size>6000)cache.clear();
  let out=one(text);
  if(out===null&&text.includes('\n')){const parts=text.split('\n').map(p=>p.trim()?one(p):p);if(parts.some(p=>p!==null))out=text.split('\n').map((p,i)=>parts[i]===null?p:parts[i]).join('\n');}
  if(out===null&&/^\s|\s$/.test(text)){const core=one(text.trim());if(core!==null)out=text.replace(text.trim(),core);}
  if(out===null){out=text;if(/[a-z]{3}|[A-Z]{3}/.test(text)&&I.missing.size<4000)I.missing.set(text,'text');}
  cache.set(text,out);return out;
 };
 // Live PIXI.Text translation. The getter keeps returning the English source the code assigned.
 const proto=PIXI.Text.prototype,desc=Object.getOwnPropertyDescriptor(proto,'text');
 if(desc&&!proto.__i18nHooked){
  proto.__i18nHooked=true;I.rawSet=desc.set;
  Object.defineProperty(proto,'text',{configurable:true,enumerable:desc.enumerable,
   get(){return this.__i18nSrc!==undefined?this.__i18nSrc:desc.get.call(this);},
   set(v){const src=v===null||v===undefined?'':String(v);this.__i18nSrc=src;desc.set.call(this,game.__i18n&&!this.__i18nRaw?game.__i18n.tr(src):src);}});
 }
 // Re-render every text already on screen (menus) after a language change; later scenes build in the new language.
 I.refresh=root=>{const visit=n=>{if(!n||n.destroyed)return;if(n instanceof PIXI.Text&&!n.__i18nRaw){if(n.__i18nSrc===undefined)n.__i18nSrc=desc.get.call(n);I.rawSet.call(n,I.tr(n.__i18nSrc));}for(const c of n.children||[])visit(c);};visit(root);};
 I.set=lang=>{
  if(!I.languages.includes(lang)||lang===I.lang&&I.stored)return false;
  I.lang=lang;I.stored=true;try{localStorage.setItem(I.storageKey,lang);}catch(e){}
  for(const fn of I.listeners)try{fn(lang);}catch(e){}
  return true;
 };
 I.on=fn=>{I.listeners.add(fn);return()=>I.listeners.delete(fn);};
 I.name=lang=>({en:'English',id:'Bahasa Indonesia'})[lang]||lang;
 I.report=()=>({lang:I.lang,missing:[...I.missing.entries()].map(([text,kind])=>({text,kind}))});
}
// Text objects of the very first scene were built before the hook existed: translate them once.
if(!runtimeScene.__i18nScene){runtimeScene.__i18nScene=true;if(game.__i18n.lang!=='en')try{game.__i18n.refresh(runtimeScene.getRenderer().getRendererObject());}catch(e){}}
