const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, 'alpha-avatar3d.js'), 'utf8');
const glb = fs.readFileSync(path.join(__dirname, 'alpha-avatar.glb'));

function environment({responseOK=true, context=true}={}) {
  const matrices=[],draws=[],deleted=[];
  const methods=['shaderSource','compileShader','attachShader','linkProgram','bindBuffer','bufferData','viewport','clearColor','clear','disable','enable','useProgram','enableVertexAttribArray','vertexAttribPointer','uniform2f','uniform1f','drawArrays','disableVertexAttribArray','depthFunc','blendFunc','depthMask','cullFace','uniform4fv'];
  const gl={};for(const name of methods)gl[name]=()=>{};
  for(const name of ['Shader','Program','Buffer']){gl['create'+name]=()=>({type:name});gl['delete'+name]=(item)=>deleted.push(item);}
  gl.getShaderParameter=gl.getProgramParameter=()=>true;
  gl.getAttribLocation=(p,name)=>name==='position'?0:1;
  gl.getUniformLocation=(p,name)=>name;
  gl.getExtension=()=>({});
  gl.uniformMatrix4fv=(name,transpose,array)=>{assert.ok([...array].every(Number.isFinite));if(name==='mvp')matrices.push([...array]);};
  gl.drawElements=(mode,count)=>draws.push(count);
  const listeners=new Map();
  const canvas={clientWidth:320,clientHeight:480,width:0,height:0,getContext:()=>context?gl:null,addEventListener:(k,v)=>listeners.set(k,v),removeEventListener:(k)=>listeners.delete(k),dispatchEvent:()=>{}};
  const sandbox={URL,TextDecoder,AbortController,CustomEvent:class{constructor(type,options){this.type=type;this.detail=options.detail;}},fetch:async()=>({ok:responseOK,status:responseOK?200:404,arrayBuffer:async()=>glb.buffer.slice(glb.byteOffset,glb.byteOffset+glb.byteLength)}),devicePixelRatio:3};
  vm.runInNewContext(source,sandbox);
  return {canvas,api:sandbox.AlphaAvatar3D,matrices,draws,deleted,listeners};
}

test('real GLB loads; rotate, bounded zoom, resize, reset and destroy work without a loop', async()=>{
  const e=environment(),viewer=e.api.create(e.canvas);await viewer.ready;
  assert.equal(viewer.state.loaded,true);assert.ok(e.draws.length>20);
  assert.equal(e.canvas.width,640);assert.equal(e.canvas.height,960);
  const first=e.matrices.at(-1);viewer.rotate(Math.PI/2,.25);assert.notDeepEqual(e.matrices.at(-1),first);
  viewer.rotate(0,100);assert.equal(viewer.state.pitch,1.1);
  viewer.zoom(100);assert.equal(viewer.state.zoom,1.8);viewer.zoom(-100);viewer.zoom(-100);assert.equal(viewer.state.zoom,.6);
  viewer.reset();assert.deepEqual(e.matrices.at(-1),first);
  e.canvas.clientWidth=400;viewer.resize();assert.equal(e.canvas.width,800);
  assert.throws(()=>viewer.rotate(NaN,0));assert.throws(()=>viewer.zoom(Infinity));
  viewer.destroy();const deleted=e.deleted.length;viewer.destroy();assert.equal(e.deleted.length,deleted);assert.ok(deleted>20);assert.equal(e.listeners.size,0);
  const draws=e.draws.length;viewer.rotate(1,1);viewer.resize();assert.equal(e.draws.length,draws);
});
test('missing WebGL and failed fetch are explicit failures for PNG fallback',async()=>{
  const missing=environment({context:false});assert.throws(()=>missing.api.create(missing.canvas),/WebGL/);
  const failed=environment({responseOK:false});const viewer=failed.api.create(failed.canvas);await assert.rejects(viewer.ready,/404/);viewer.destroy();
});
