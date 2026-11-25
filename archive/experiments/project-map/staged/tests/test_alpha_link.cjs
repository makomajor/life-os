const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const THREAD='01a1fac3-22e2-7f82-8baf-11691b1c70cb';
const message=(id,body=id)=>({id,body,role:'assistant',status:'done',blocks:[],created_at:''});
async function harness(){
  const elements=new Map(),drafts=new Map(),calls=[],copied=[],intervals=[];
  const element=()=>({value:'',textContent:'',hidden:false,disabled:false,checked:false,dataset:{},children:[],classList:{toggle(){},add(){},remove(){}},append(...nodes){this.children.push(...nodes)},replaceChildren(...nodes){this.children=nodes},focus(){},click(){},scrollHeight:0,scrollTop:0,clientHeight:1});
  const get=id=>{if(!elements.has(id))elements.set(id,element());return elements.get(id)};
  const linked={thread_id:THREAD,open_url:'codex://threads/'+THREAD};
  let now=10000,page={thread_id:THREAD,title:'New voice chat',messages:[message('new')],next_cursor:'p1',synced_at:'2026-11-20T20:00:00Z'};
  const doc={hidden:false,documentElement:{},body:get('body'),getElementById:get,querySelector:get,querySelectorAll:()=>[],createElement:element,addEventListener(){}};
  class Clock extends Date{static now(){return now}}
  const context=vm.createContext({document:doc,location:{search:'?lang=ru',pathname:'/alpha'},URLSearchParams,URL,Blob,Date:Clock,Intl,console,
    window:{},localStorage:{getItem:k=>drafts.get(k),setItem:(k,v)=>drafts.set(k,v),removeItem:k=>drafts.delete(k)},navigator:{clipboard:{writeText:async text=>copied.push(text)}},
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
  return {get,drafts,calls,copied,settle,refresh:async()=>{now+=6000;await intervals[0]();await settle()},setPage:value=>{page={...page,...value}},ids:()=>get('messages').children.map(n=>n.dataset.messageId)};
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
