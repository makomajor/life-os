const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const THREAD='01a1fac3-22e2-7f82-8baf-11691b1c70cb';
const message=(id,body=id)=>({id,body,role:'assistant',status:'done',blocks:[],created_at:''});
async function harness(pathname="/alpha",speech=null,renderer=null){
  const elements=new Map(),drafts=new Map(),calls=[],copied=[],intervals=[],listeners=new Map(),windowListeners=new Map();
  const element=()=>({value:'',textContent:'',hidden:false,disabled:false,checked:false,dataset:{},children:[],classList:{toggle(){},add(){},remove(){}},append(...nodes){this.children.push(...nodes)},replaceChildren(...nodes){this.children=nodes},focus(){this.focused=true},click(){},setAttribute(k,v){this[k]=v},addEventListener(name,fn){(this.events??={})[name]=fn},setPointerCapture(){},scrollHeight:0,scrollTop:0,clientHeight:1});
  const get=id=>{if(!elements.has(id))elements.set(id,element());return elements.get(id)};
  const linked={thread_id:THREAD,open_url:'codex://threads/'+THREAD};
  let now=10000,page={thread_id:THREAD,title:'New voice chat',messages:[message('new')],next_cursor:'p1',synced_at:'2026-11-20T20:00:00Z'};
  const doc={hidden:false,documentElement:{},body:get('body'),getElementById:get,querySelector:s=>s==="dialog[open]"?null:get(s),querySelectorAll:()=>[],createElement:element,addEventListener:(name,fn)=>listeners.set(name,fn)};
  class Clock extends Date{static now(){return now}}
  const context=vm.createContext({document:doc,location:{search:'?lang=ru',pathname},URLSearchParams,URL,Blob,Date:Clock,Intl,console,
    SpeechSynthesisUtterance:class{},window:{speechSynthesis:speech||undefined,AlphaAvatar3D:renderer,addEventListener:(name,fn)=>windowListeners.set(name,fn),removeEventListener:name=>windowListeners.delete(name)},localStorage:{getItem:k=>drafts.get(k),setItem:(k,v)=>drafts.set(k,v),removeItem:k=>drafts.delete(k)},navigator:{clipboard:{writeText:async text=>copied.push(text)}},
    setInterval:fn=>intervals.push(fn),setTimeout,crypto:require('node:crypto').webcrypto,
    fetch:async(url,options={})=>{calls.push([url,options]);let data;
      if(url==='/auth/status')data={authenticated:true,csrf:'synthetic'};
      else if(url==='/api/v1/state')data={projects:[]};
      else if(url==='/api/v1/alpha/context')data={documents:[]};
      else if(url==='/api/v1/alpha/activity')data={events:[]};
      else if(url==='/api/v1/alpha/state')data={linked,messages:[message('local-only')],codex_installed:true};
      else if(url==='/api/v1/alpha/codex/history')data=page;
      else if(url.endsWith('?cursor=p1'))data={...page,messages:[message('older')],next_cursor:'p2'};
      else if(url.endsWith('?cursor=p2'))data={...page,messages:[message('oldest')],next_cursor:null};
      else throw new Error('Unexpected request: '+url);
      return {ok:true,json:async()=>structuredClone(data)};
    }});
  vm.runInContext(fs.readFileSync('web_workspace/alpha.js','utf8'),context);
  const settle=async()=>{for(let i=0;i<15;i++)await new Promise(resolve=>setImmediate(resolve));};
  await settle();
  return {get,drafts,calls,copied,settle,location:context.location,listeners,windowListeners,refresh:async()=>{now+=6000;await intervals[0]();await settle()},setPage:value=>{page={...page,...value}},ids:()=>get('messages').children.map(n=>n.dataset.messageId)};
}
test('linked composer copies only, opens exact source, and keeps independent drafts',async()=>{
  const h=await harness();
  assert.equal(h.get('open-codex').href,'codex://threads/'+THREAD);
  assert.match(h.get('send').textContent,/Скопировать/);
  h.get('message').value='Ответ в исходный чат';h.get('message').oninput();
  await h.get('composer').onsubmit({preventDefault(){}});
  assert.deepEqual(h.copied,['Ответ в исходный чат']);
  assert.equal(h.calls.filter(([,o])=>o.method==='POST').length,0);
  h.get('local-mode').onclick();await h.settle();
  assert.deepEqual(h.ids(),['local-only']);
  h.get('message').value='Отдельный черновик';h.get('message').oninput();
  h.get('codex-mode').onclick();await h.settle();
  assert.equal(h.get('message').value,'Ответ в исходный чат');
  assert.match(h.get('send').textContent,/Скопировать/);
});
test('pagination cursor survives polling and latest source text replaces cached text',async()=>{
  const h=await harness();
  await h.get('older-source').onclick();
  assert.deepEqual(h.ids(),['older','new']);
  h.setPage({messages:[message('new','Updated source'),message('newer')],next_cursor:'different-new-page'});
  await h.refresh();
  assert.deepEqual(h.ids(),['older','new','newer']);
  assert.equal(h.get('messages').children[1].children[1].textContent,'Updated source');
  await h.get('older-source').onclick();
  assert.deepEqual(h.ids(),['oldest','older','new','newer']);
  assert.equal(h.get('older-source').hidden,true);
  assert.ok(h.calls.some(([url])=>url.endsWith('?cursor=p2')));
});

test('companion focuses its composer, keeps copy-only semantics and returns with Escape',async()=>{
  const h=await harness('/alpha-companion');
  assert.equal(h.get('message').focused,true);
  assert.equal(h.get('companion-link').href,'/alpha?lang=ru');
  h.get('message').value='Companion draft';
  await h.get('composer').onsubmit({preventDefault(){}});
  assert.deepEqual(h.copied,['Companion draft']);
  assert.equal(h.calls.filter(([,o])=>o.method==='POST').length,0);
  let prevented=false;
  h.listeners.get('keydown')({key:'Escape',defaultPrevented:false,preventDefault(){prevented=true}});
  assert.equal(prevented,true);
  assert.equal(h.location.href,'/alpha?lang=ru');
});

test('actual speech remains indicated through history polling and ends with the source state',async()=>{
  let utterance;
  const speech={getVoices:()=>[],addEventListener(){},cancel(){},speak:u=>{utterance=u;u.onstart()}};
  const h=await harness('/alpha-companion',speech);
  h.get('test-speech').onclick();
  assert.equal(h.get('avatar-state').textContent,'ALPHA говорит');
  await h.refresh();
  assert.equal(h.get('avatar-state').textContent,'ALPHA говорит');
  utterance.onend();
  assert.match(h.get('avatar-state').textContent,/исходном разговоре Codex/);
});

test('3D viewport rotates real renderer, supports pinch/wheel/keys/reset and leaves chat copy-only',async()=>{
  const moves=[];const model={rotate:(...v)=>moves.push(['rotate',...v]),zoom:v=>moves.push(['zoom',v]),reset:()=>moves.push(['reset']),resize(){},destroy(){}};
  const h=await harness('/alpha-companion',null,{create:()=>model});const canvas=h.get('avatar-canvas');
  assert.equal(canvas.hidden,false);assert.equal(h.get('avatar').hidden,true);
  const pointer=(id,x,y)=>({pointerId:id,clientX:x,clientY:y,pointerType:'touch',cancelable:true,preventDefault(){}});
  canvas.events.pointerdown(pointer(1,10,10));canvas.events.pointermove(pointer(1,30,12));
  assert.equal(moves[0][0],'rotate');
  canvas.events.pointerdown(pointer(2,50,12));canvas.events.pointermove(pointer(2,80,12));
  assert.ok(moves.some(m=>m[0]==='zoom'&&m[1]>0));
  canvas.events.pointerup(pointer(2,80,12));canvas.events.pointercancel(pointer(1,30,12));
  let prevented=false;canvas.events.wheel({deltaY:100,preventDefault(){prevented=true}});assert.equal(prevented,true);
  canvas.events.keydown({key:'Home',preventDefault(){}});assert.deepEqual(moves.at(-1),['reset']);
  h.get('avatar-zoom-in').onclick();assert.deepEqual(moves.at(-1),['zoom',.12]);
  h.get('message').value='From 3D viewport';await h.get('composer').onsubmit({preventDefault(){}});
  assert.deepEqual(h.copied,['From 3D viewport']);assert.equal(h.calls.filter(([,o])=>o.method==='POST').length,0);
});
test('3D loading failure preserves the labelled static portrait without fake geometry',async()=>{
  const h=await harness('/alpha-companion',null,{create(){throw new Error('renderer unavailable')}});
  assert.equal(h.get('avatar-canvas').hidden,true);assert.equal(h.get('avatar').hidden,false);
  assert.equal(h.get('avatar-tools').hidden,true);assert.match(h.get('avatar-model-status').textContent,/статичный портрет V3/);
});

test('asynchronous GLB failure falls back and keeps the conversation usable',async()=>{
  const renderer={create:()=>({ready:Promise.reject(new Error('fetch failure')),rotate(){},zoom(){},reset(){},resize(){},destroy(){}})};
  const h=await harness('/alpha-companion',null,renderer);
  assert.equal(h.get('avatar-canvas').hidden,true);assert.equal(h.get('avatar').hidden,false);
  h.get('message').value='Fallback keeps chat';await h.get('composer').onsubmit({preventDefault(){}});
  assert.deepEqual(h.copied,['Fallback keeps chat']);
});

test('BFCache pagehide preserves renderer for Back and final unload destroys it',async()=>{
  let destroyed=0;const renderer={create:()=>({rotate(){},zoom(){},reset(){},resize(){},destroy(){destroyed++}})};
  const h=await harness('/alpha-companion',null,renderer);
  h.windowListeners.get('pagehide')({persisted:true});assert.equal(destroyed,0);
  h.windowListeners.get('pagehide')({persisted:false});assert.equal(destroyed,1);
});
