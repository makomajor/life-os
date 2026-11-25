const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const code=fs.readFileSync(path.join(__dirname,'../web_workspace/server-client.js'),'utf8');
const clone=value=>JSON.parse(JSON.stringify(value));
async function failure(promise, message) { const result=await promise; assert.equal(result.ok,false); assert.equal(Object.hasOwn(result,'isError'),false); assert.equal(typeof result.error.message,'string'); if(message)assert.match(result.error.message,message); return result; }
const state=()=>({space:'local-space',generation:'local-generation',revision:4,focus:'p',projects:[{id:'p',title:'Проект',outcome:'Цель',status:'active',tasks:[{id:'t',title:'Задача',scheduled:null,done:false}]}],habits:[{id:'h',title:'Рутина'}],inbox:[{id:'i',title:'Идея',state:'new'}],days:{'2026-11-21':{entries:[{id:'h',title:'Рутина',status:'pending'}]}},reviews:{'2026-11-21':{whatworked:'Факт'}}});
const envelope=()=>({operation_id:'operation-00000001',space:'local-space',generation:'local-generation',expected_revision:4,date:'2026-11-21',commands:[{kind:'task.upsert',data:{id:'t',project:'p',title:'Обновлено',scheduled:null,done:false}}]});
function harness({hostname='127.0.0.1',protocol='http:',registry=true,route}={}){
 const tools=new Map(),calls=[],events=[],pageEvents=[];const d={dispatchEvent:event=>events.push(event)};
 if(registry)d.modelContext={registerTool(tool,options){tools.set(tool.name,{...tool,options})}};
 const context={document:d,location:{hostname,protocol},AbortController,Intl,Date,CustomEvent:class{constructor(type,options){this.type=type;Object.assign(this,options)}},addEventListener:(name,listener)=>pageEvents.push([name,listener]),fetch:async(url,options)=>{
  calls.push({url,options});let result=route?.(url,options);
  if(result instanceof Error)throw result;
  if(!result){if(url==='/api/health')result={body:{server:'workspace-v1'}};else if(url==='/auth/status')result={body:{authenticated:true,setup_required:false,csrf:'PRIVATE-CSRF'}};else if(url.startsWith('/api/v1/state'))result={body:state()};else if(url==='/api/v1/commands'){const s=state();s.revision=5;s.projects[0].tasks[0].title='Обновлено';result={body:{applied_revision:5,state:s}}}else if(url==='/api/v1/backup')result={body:{filename:'synthetic-backup.sqlite3'}};else throw Error('Unexpected route')}
  return {ok:(result.status||200)<400,status:result.status||200,json:async()=>{if(result.jsonError)throw Error('invalid JSON');return result.body}};
 }};vm.createContext(context);vm.runInContext(code,context);return {tools,calls,events,pageEvents,document:d,context,run:(name,args)=>tools.get(name).execute(args)};
}
test('feature detection, loopback-only registration and lifecycle leave ordinary pages unchanged',()=>{
 for(const options of [{registry:false},{hostname:'example.com'},{protocol:'https:'}])assert.equal(harness(options).tools.size,0);
 const h=harness();assert.deepEqual([...h.tools.keys()],['lifeos_read_state','lifeos_apply_commands','lifeos_backup']);assert.equal(h.calls.length,0);assert.equal(h.tools.get('lifeos_read_state').annotations.readOnlyHint,true);vm.runInContext(code,h.context);assert.equal(h.tools.size,3);h.pageEvents[0][1]();assert.equal(h.tools.get('lifeos_read_state').options.signal.aborted,true);
});
test('read returns selected local records and revision without credentials or unrelated sections',async()=>{
 const h=harness();const result=await h.run('lifeos_read_state',{section:'tasks',query:'задача',date:'2026-11-21'});assert.equal(result.ok,true);assert.equal(result.space,'local-space');assert.equal(result.revision,4);assert.equal(result.data.length,1);assert.equal(result.data[0].project,'p');assert.equal(JSON.stringify(result).includes('PRIVATE-CSRF'),false);assert.equal(Object.hasOwn(result,'habits'),false);for(const call of h.calls){assert.equal(call.options.credentials,'same-origin');assert.equal(call.options.redirect,'error');assert.equal(call.options.cache,'no-store')}
});
test('wrong application, unauthenticated page and protected endpoint 401 cannot read or mutate',async()=>{
 for(const route of [(url)=>url==='/api/health'?{body:{server:'other-app'}}:undefined,(url)=>url==='/auth/status'?{body:{authenticated:false,csrf:'PRIVATE-CSRF'}}:undefined]){const h=harness({route});await failure(h.run('lifeos_apply_commands',envelope()));assert.equal(h.calls.some(x=>x.options.method==='POST'),false)}
 const h=harness({route:url=>url.startsWith('/api/v1/state')?{status:401,body:{error:'private'}}:undefined});assert.equal((await failure(h.run('lifeos_read_state',{}),/401/)).error.status,401);
});
test('strict runtime arguments reject invalid envelopes, dates and nested fields before network',async()=>{
 const cases=[e=>e.url='http://example.com',e=>e.expected_revision=-1,e=>e.date='2026-02-30',e=>e.operation_id='short',e=>e.commands=[],e=>e.commands[0].kind='arbitrary.sql',e=>e.commands[0].data.password='never-accepted',e=>e.commands[0].data.done='true',e=>e.commands=[{kind:'habit.upsert',data:{id:'h',title:'X',phase:'Day',days:[0,0]}}],e=>e.commands=[{kind:'habit.order',data:{ids:['a','a']}}]];
 for(const change of cases){const h=harness(),e=envelope();change(e);await failure(h.run('lifeos_apply_commands',e));assert.equal(h.calls.length,0)}
 for(const args of [{date:'invalid'},{section:'passwords'},{query:'x'.repeat(241)},{base_url:'http://other'}]){const h=harness();await failure(h.run('lifeos_read_state',args));assert.equal(h.calls.length,0)}
});
test('native command envelope, CSRF and durable operation ID reach API unchanged; response gives touched readback',async()=>{
 const h=harness(),input=envelope();const result=await h.run('lifeos_apply_commands',input);const post=h.calls.find(c=>c.options.method==='POST');assert.equal(post.url,'/api/v1/commands');assert.equal(post.options.headers['X-LifeOS-CSRF'],'PRIVATE-CSRF');assert.deepEqual(JSON.parse(post.options.body),input);assert.equal(result.ok,true);assert.equal(result.operation_id,input.operation_id);assert.equal(result.applied_revision,5);assert.equal(result.revision,5);assert.equal(result.touched.tasks[0].title,'Обновлено');assert.equal(JSON.stringify(result).includes('PRIVATE-CSRF'),false);assert.equal(h.events.length,1);assert.equal(h.events[0].type,'lifeos:external-change');assert.equal(h.events[0].detail.revision,5);
 await h.run('lifeos_apply_commands',input);const posts=h.calls.filter(c=>c.options.method==='POST');assert.equal(posts[0].options.body,posts[1].options.body);
});
test('409 and uncertain network failure are never retried and do not emit success events',async()=>{
 for(const response of [{status:409,body:{error:'conflict'}},new Error('network')]){const h=harness({route:url=>url==='/api/v1/commands'?response:undefined});await failure(h.run('lifeos_apply_commands',envelope()),/409|unknown/);assert.equal(h.calls.filter(c=>c.options.method==='POST').length,1);assert.equal(h.events.length,0)}
});
test('backup stays on the authenticated native endpoint and rejects extra arguments',async()=>{
 const h=harness();await failure(h.run('lifeos_backup',{path:'/etc/passwd'}));assert.equal(h.calls.length,0);const result=await h.run('lifeos_backup',{});assert.equal(result.filename,'synthetic-backup.sqlite3');const post=h.calls.at(-1);assert.equal(post.url,'/api/v1/backup');assert.equal(post.options.headers['X-LifeOS-CSRF'],'PRIVATE-CSRF');assert.equal(JSON.stringify(result).includes('PRIVATE-CSRF'),false);
});

test('no document is a safe no-op for shared server-client test environments',()=>{assert.doesNotThrow(()=>vm.runInNewContext(code,{}))});
test('past occurrence and review readback use command dates; order returns persisted order',async()=>{
 const older='2026-10-01';const h=harness({route:(url)=>{
  if(url==='/api/v1/commands'){const s=state();s.revision=5;s.reviews[older]={whatworked:'Раньше'};return {body:{applied_revision:5,state:s}}}
  if(url==='/api/v1/state?date='+older){const s=state();s.revision=5;s.days={[older]:{entries:[{id:'h',title:'Рутина',status:'done'},{id:'unrelated',status:'pending'}]}};return {body:s}}
 }});const e=envelope();e.commands=[{kind:'occurrence.mark',data:{id:'h',date:older,status:'done'}},{kind:'review.save',data:{date:older,whatworked:'Раньше'}},{kind:'habit.order',data:{ids:['h']}}];const result=await h.run('lifeos_apply_commands',e);assert.equal(result.touched.day[older].entries[0].status,'done');assert.equal(result.touched.day[older].entries.length,1);assert.equal(Object.hasOwn(result.touched.day,e.date),false);assert.equal(result.touched.reviews[older].whatworked,'Раньше');assert.deepEqual(clone(result.touched.habit_order),['h']);assert.equal(h.calls.filter(c=>c.url==='/api/v1/state?date='+older).length,1);
});
test('failed dated readback reports known write receipt without retrying the write',async()=>{
 const h=harness({route:url=>url==='/api/v1/state?date=2026-10-01'?{status:503,body:{}}:undefined});const e=envelope();e.commands=[{kind:'occurrence.mark',data:{id:'h',date:'2026-10-01',status:'done'}}];const result=await h.run('lifeos_apply_commands',e);assert.equal(result.applied_revision,5);assert.equal(result.verification_errors[0].date,'2026-10-01');assert.equal(h.calls.filter(c=>c.options.method==='POST').length,1);assert.equal(h.events.length,1);
});

test('native-error-readable: conflicts resolve to serializable JSON, not a hidden native exception',async()=>{
 const h=harness({route:url=>url==='/api/v1/commands'?{status:409,body:{error:'conflict'}}:undefined});
 // This simulates the native transport that replaces thrown messages with OperationError.
 const nativeCall=async()=>{try{return clone(await h.run('lifeos_apply_commands',envelope()))}catch{return {generic:'OperationError: Tool execution failed'}}};
 const result=await nativeCall();assert.equal(result.generic,undefined);assert.equal(result.ok,false);assert.equal(result.error.status,409);assert.match(result.error.message,/read fresh state/);assert.equal(result.error.outcome,'not-confirmed');assert.equal(JSON.stringify(result).includes('PRIVATE-CSRF'),false);assert.equal(h.calls.filter(c=>c.options.method==='POST').length,1);
});
test('readable failures distinguish rejected requests from unknown write/network/JSON outcomes',async()=>{
 for(const status of [401,403,409,422]){const h=harness({route:url=>url==='/api/v1/commands'?{status,body:{}}:undefined});const result=await failure(h.run('lifeos_apply_commands',envelope()));assert.equal(result.error.status,status);assert.equal(result.error.outcome,'not-confirmed')}
 for(const response of [new Error('network secret PRIVATE-CSRF'),{jsonError:true},{status:503,body:{}}]){const h=harness({route:url=>url==='/api/v1/commands'?response:undefined});const result=await failure(h.run('lifeos_apply_commands',envelope()));assert.equal(result.error.outcome,'unknown');assert.equal(h.calls.filter(c=>c.options.method==='POST').length,1);assert.equal(JSON.stringify(result).includes('PRIVATE-CSRF'),false)}
 const read=harness({route:url=>url.startsWith('/api/v1/state')?new Error('network'):undefined});const result=await failure(read.run('lifeos_read_state',{}));assert.equal(result.error.outcome,'not-confirmed');assert.equal(read.calls.some(c=>c.options.method==='POST'),false);
 const invalid=harness({route:url=>url==='/api/v1/commands'?{body:{ok:true}}:undefined});const badReceipt=await failure(invalid.run('lifeos_apply_commands',envelope()));assert.equal(badReceipt.error.outcome,'unknown');assert.match(badReceipt.error.message,/operation_id/);
});
