const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const context = vm.createContext({});
vm.runInContext(fs.readFileSync('web_workspace/server-client.js','utf8'),context);
const diff = (a,b) => JSON.parse(JSON.stringify(context.LifeOSClient.diff(a,b)));
const blank = () => ({projects:[],habits:[],inbox:[],days:{},reviews:{},focus:null});
test('new linked note and real task persist in one ordered command group',()=>{
  const before=blank(); before.projects=[{id:'p',title:'Project',outcome:'',status:'later',tasks:[]}];
  const after=structuredClone(before);
  after.projects[0].tasks.push({id:'t',title:'Action',done:false,scheduled:null});
  after.notes=[{id:'n',title:'Note',body:'  A real note\n[[Other]]\n',archived:false}];
  after.relations=[{id:'r',source_type:'note',source_id:'n',target_type:'task',target_id:'t',kind:'related'}];
  after.mapPositions=[{type:'note',id:'n',x:-50,y:120}];
  const commands=diff(before,after);
  assert.deepEqual(commands.map(c=>c.kind),['task.upsert','note.upsert','relation.upsert','map.position']);
  assert.equal(commands[1].data.body,'  A real note\n[[Other]]\n');
  assert.equal(commands[2].data.target_id,'t');
});
test('replace semantic edge removes the previous record before adding replacement',()=>{
  const before={...blank(),relations:[{id:'old',source_type:'project',source_id:'p',target_type:'note',target_id:'n',kind:'related'}]};
  const after=structuredClone(before); after.relations[0].id='new';
  assert.deepEqual(diff(before,after).map(c=>c.kind),['relation.remove','relation.upsert']);
});
test('positions preserve typed identities and unchanged notes do not write',()=>{
  const before={...blank(),notes:[{id:'same',title:'N',body:'Text',archived:false,updated_at:'yesterday'}],mapPositions:[{type:'project',id:'same',x:1,y:2},{type:'note',id:'same',x:3,y:4}]};
  const after=structuredClone(before); after.notes[0].updated_at='now';after.mapPositions[1].x=5;
  assert.deepEqual(diff(before,after),[{kind:'map.position',data:{type:'note',id:'same',x:5,y:4}}]);
});
