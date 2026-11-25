/* ALPHA avatar viewer. No dependencies, event loop, telemetry or remote resources. */
(function (global) {
  'use strict';
  const scriptURL = global.document?.currentScript?.src;
  const defaultURL = scriptURL ? new URL('alpha-avatar.glb', scriptURL).href : 'alpha-avatar.glb';
  const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
  const identity = () => [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];
  function multiply(a,b) {
    const c = Array(16).fill(0);
    for(let j=0;j<4;j++) for(let i=0;i<4;i++) for(let k=0;k<4;k++) c[j*4+i]+=a[k*4+i]*b[j*4+k];
    return c;
  }
  function translation(x,y,z) {const m=identity();m[12]=x;m[13]=y;m[14]=z;return m;}
  function rotX(t) {const c=Math.cos(t),s=Math.sin(t);return [1,0,0,0,0,c,s,0,0,-s,c,0,0,0,0,1];}
  function rotY(t) {const c=Math.cos(t),s=Math.sin(t);return [c,0,-s,0,0,1,0,0,s,0,c,0,0,0,0,1];}
  function perspective(fov,aspect,near,far) {const f=1/Math.tan(fov/2),r=1/(near-far);return [f/aspect,0,0,0,0,f,0,0,0,0,(far+near)*r,-1,0,0,2*far*near*r,0];}
  function nodeMatrix(n) {
    if(n.matrix) return n.matrix;
    const [x,y,z,w]=n.rotation||[0,0,0,1], [sx,sy,sz]=n.scale||[1,1,1], t=n.translation||[0,0,0];
    return [(1-2*y*y-2*z*z)*sx,(2*x*y+2*z*w)*sx,(2*x*z-2*y*w)*sx,0,
      (2*x*y-2*z*w)*sy,(1-2*x*x-2*z*z)*sy,(2*y*z+2*x*w)*sy,0,
      (2*x*z+2*y*w)*sz,(2*y*z-2*x*w)*sz,(1-2*x*x-2*y*y)*sz,0,...t,1];
  }
  function transformPoint(m,p) {return [m[0]*p[0]+m[4]*p[1]+m[8]*p[2]+m[12],m[1]*p[0]+m[5]*p[1]+m[9]*p[2]+m[13],m[2]*p[0]+m[6]*p[1]+m[10]*p[2]+m[14]];}
  function normalMatrix(m) {
    const a=m[0],b=m[4],c=m[8],d=m[1],e=m[5],f=m[9],g=m[2],h=m[6],i=m[10];
    const det=a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g);
    if(Math.abs(det)<1e-12) throw new Error('Singular node transform');
    return [(e*i-f*h)/det,(f*g-d*i)/det,(d*h-e*g)/det,(c*h-b*i)/det,(a*i-c*g)/det,(b*g-a*h)/det,(b*f-c*e)/det,(c*d-a*f)/det,(a*e-b*d)/det];
  }
  function transformNormal(m,p) {
    const n=[m[0]*p[0]+m[1]*p[1]+m[2]*p[2],m[3]*p[0]+m[4]*p[1]+m[5]*p[2],m[6]*p[0]+m[7]*p[1]+m[8]*p[2]];
    const l=Math.hypot(...n)||1;return n.map(x=>x/l);
  }
  function parseGLB(arrayBuffer) {
    const view=new DataView(arrayBuffer);
    if(view.byteLength<20||view.getUint32(0,true)!==0x46546c67||view.getUint32(4,true)!==2||view.getUint32(8,true)!==view.byteLength) throw new Error('Invalid GLB 2 container');
    let json,bin;
    for(let p=12;p<view.byteLength;) {
      const size=view.getUint32(p,true),type=view.getUint32(p+4,true);p+=8;
      if(p+size>view.byteLength) throw new Error('Invalid GLB chunk');
      if(type===0x4e4f534a) json=JSON.parse(new TextDecoder().decode(new Uint8Array(arrayBuffer,p,size)));
      if(type===0x004e4942) bin=new DataView(arrayBuffer,p,size);
      p+=size;
    }
    if(!json||!bin||json.asset?.version!=='2.0') throw new Error('Missing glTF data');
    const component={5120:[1,'getInt8'],5121:[1,'getUint8'],5122:[2,'getInt16'],5123:[2,'getUint16'],5125:[4,'getUint32'],5126:[4,'getFloat32']};
    const components={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16};
    function accessor(index) {
      const a=json.accessors[index],v=json.bufferViews[a.bufferView],spec=component[a.componentType],size=components[a.type];
      if(!spec||!size||a.sparse||v.buffer!==0) throw new Error('Unsupported glTF accessor');
      const out=[],stride=v.byteStride||size*spec[0],start=(v.byteOffset||0)+(a.byteOffset||0);
      for(let i=0;i<a.count;i++) for(let j=0;j<size;j++) out.push(bin[spec[1]](start+i*stride+j*spec[0],true));
      return out;
    }
    const meshes=[],min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
    function visit(index,parent,path) {
      if(path.has(index)) throw new Error('Cyclic glTF nodes');
      const n=json.nodes[index],world=multiply(parent,nodeMatrix(n)),next=new Set([...path,index]);
      if(n.mesh!==undefined) for(const p of json.meshes[n.mesh].primitives) {
        if(p.mode!==undefined&&p.mode!==4) throw new Error('Only triangle primitives supported');
        if(p.attributes.NORMAL===undefined) throw new Error('Avatar mesh needs normals');
        const source=accessor(p.attributes.POSITION),norm=accessor(p.attributes.NORMAL),positions=[],normals=[],nm=normalMatrix(world);
        for(let i=0;i<source.length;i+=3) {
          const point=transformPoint(world,source.slice(i,i+3));positions.push(...point);normals.push(...transformNormal(nm,norm.slice(i,i+3)));
          point.forEach((v,j)=>{min[j]=Math.min(min[j],v);max[j]=Math.max(max[j],v);});
        }
        const material=json.materials?.[p.material]||{};
        meshes.push({positions,normals,indices:p.indices===undefined?Array.from({length:positions.length/3},(_,i)=>i):accessor(p.indices),color:material.pbrMetallicRoughness?.baseColorFactor||[1,1,1,1],blend:material.alphaMode==='BLEND',doubleSided:!!material.doubleSided,name:json.meshes[n.mesh].name||n.name||'mesh'});
      }
      for(const child of n.children||[]) visit(child,world,next);
    }
    for(const index of json.scenes[json.scene||0].nodes) visit(index,identity(),new Set());
    if(!meshes.length||!min.every(Number.isFinite)) throw new Error('Empty avatar geometry');
    return {meshes,min,max};
  }
  function create(canvas,options={}) {
    const gl=canvas.getContext('webgl',{alpha:false,antialias:false,powerPreference:'low-power'});
    if(!gl) throw new Error('WebGL is unavailable');
    let dead=false,lost=false,model=null,yaw=0,pitch=0,zoom=1;
    const resources=[],controller=new AbortController();
    function shader(type,source) {const s=gl.createShader(type);resources.push(['Shader',s]);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(s));return s;}
    function program(v,f) {const p=gl.createProgram();resources.push(['Program',p]);gl.attachShader(p,shader(gl.VERTEX_SHADER,v));gl.attachShader(p,shader(gl.FRAGMENT_SHADER,f));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(p));return p;}
    function buffer(target,data) {const b=gl.createBuffer();resources.push(['Buffer',b]);gl.bindBuffer(target,b);gl.bufferData(target,data,gl.STATIC_DRAW);return b;}
    const meshProgram=program(`attribute vec3 position;attribute vec3 normal;uniform mat4 mvp;uniform mat4 rotation;varying vec3 N;void main(){gl_Position=mvp*vec4(position,1.0);N=mat3(rotation)*normal;}`,
      `precision mediump float;varying vec3 N;uniform vec4 color;void main(){vec3 n=normalize(N);if(!gl_FrontFacing)n=-n;float key=max(dot(n,normalize(vec3(-0.6,0.85,1.0))),0.0);float fill=max(dot(n,normalize(vec3(0.7,0.2,-0.7))),0.0);vec3 lit=color.rgb*(0.34+0.74*key)+color.rgb*vec3(0.14,0.19,0.17)*fill;gl_FragColor=vec4(lit,color.a);}`);
    const meshLoc={position:gl.getAttribLocation(meshProgram,'position'),normal:gl.getAttribLocation(meshProgram,'normal'),mvp:gl.getUniformLocation(meshProgram,'mvp'),rotation:gl.getUniformLocation(meshProgram,'rotation'),color:gl.getUniformLocation(meshProgram,'color')};
    const gridProgram=program('attribute vec2 position;void main(){gl_Position=vec4(position,0.99,1.0);}',
      `precision mediump float;uniform vec2 resolution;uniform float dpr;void main(){vec2 p=gl_FragCoord.xy/dpr;vec2 cell=mod(p,36.0);float line=1.0-step(0.85,min(cell.x,cell.y));vec2 q=gl_FragCoord.xy/resolution;float edge=clamp(1.0-length((q-0.5)*1.2),0.25,1.0);vec3 base=vec3(0.008,0.018,0.012);gl_FragColor=vec4(base+vec3(0.015,0.12,0.048)*line*edge,1.0);}`);
    const gridLoc={position:gl.getAttribLocation(gridProgram,'position'),resolution:gl.getUniformLocation(gridProgram,'resolution'),dpr:gl.getUniformLocation(gridProgram,'dpr')};
    const gridBuffer=buffer(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,-1,1,1,-1,1,1]));
    let ratio=1;
    function dimensions() {ratio=Math.min(global.devicePixelRatio||1,2);const w=Math.max(1,Math.round(canvas.clientWidth*ratio)),h=Math.max(1,Math.round(canvas.clientHeight*ratio));if(canvas.width!==w)canvas.width=w;if(canvas.height!==h)canvas.height=h;gl.viewport(0,0,w,h);}
    function bindAttribute(b,index) {gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.enableVertexAttribArray(index);gl.vertexAttribPointer(index,3,gl.FLOAT,false,0,0);}
    function render() {
      if(dead||lost)return;
      dimensions();gl.clearColor(.008,.018,.012,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      if(options.grid!==false){gl.disable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);gl.disable(gl.BLEND);gl.useProgram(gridProgram);gl.bindBuffer(gl.ARRAY_BUFFER,gridBuffer);gl.enableVertexAttribArray(gridLoc.position);gl.vertexAttribPointer(gridLoc.position,2,gl.FLOAT,false,0,0);gl.uniform2f(gridLoc.resolution,canvas.width,canvas.height);gl.uniform1f(gridLoc.dpr,ratio);gl.drawArrays(gl.TRIANGLES,0,6);gl.disableVertexAttribArray(gridLoc.position);}
      if(!model)return;
      const center=model.min.map((v,i)=>(v+model.max[i])/2),radius=Math.hypot(...model.max.map((v,i)=>(v-model.min[i])/2));
      const aspect=canvas.width/canvas.height,fov=36*Math.PI/180,limiting=Math.min(fov,2*Math.atan(Math.tan(fov/2)*aspect));
      const distance=radius/Math.sin(limiting/2)*1.06/zoom,rotation=multiply(rotX(pitch),rotY(yaw));
      const view=multiply(translation(0,0,-distance),multiply(rotation,translation(-center[0],-center[1],-center[2])));
      const mvp=multiply(perspective(fov,aspect,Math.max(.005,distance-radius*2),distance+radius*5),view);
      gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.useProgram(meshProgram);gl.uniformMatrix4fv(meshLoc.mvp,false,new Float32Array(mvp));gl.uniformMatrix4fv(meshLoc.rotation,false,new Float32Array(rotation));
      for(const pass of [false,true]){
        if(pass){gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);}else{gl.disable(gl.BLEND);gl.depthMask(true);}
        for(const mesh of model.meshes){if(mesh.blend!==pass)continue;mesh.doubleSided?gl.disable(gl.CULL_FACE):gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);bindAttribute(mesh.positionBuffer,meshLoc.position);bindAttribute(mesh.normalBuffer,meshLoc.normal);gl.uniform4fv(meshLoc.color,mesh.color);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,mesh.indexBuffer);gl.drawElements(gl.TRIANGLES,mesh.indices.length,mesh.indexType,0);}
      }
      gl.depthMask(true);gl.disable(gl.BLEND);gl.disableVertexAttribArray(meshLoc.position);gl.disableVertexAttribArray(meshLoc.normal);
    }
    function contextLost(event){event.preventDefault();lost=true;canvas.dispatchEvent(new CustomEvent('alpha-avatar-error',{detail:{message:'WebGL context lost; recreate viewer'}}));}
    canvas.addEventListener('webglcontextlost',contextLost);
    const api={
      ready:null,
      rotate(dx,dy){if(dead)return;if(!Number.isFinite(dx)||!Number.isFinite(dy))throw new TypeError('rotate expects finite radians');yaw=(yaw+dx)%(Math.PI*2);pitch=clamp(pitch+dy,-1.1,1.1);render();},
      zoom(delta){if(dead)return;if(!Number.isFinite(delta))throw new TypeError('zoom expects a finite delta');zoom=clamp(zoom*Math.exp(clamp(delta,-2,2)),.6,1.8);render();},
      reset(){if(dead)return;yaw=0;pitch=0;zoom=1;render();},
      resize(){render();},
      destroy(){if(dead)return;dead=true;controller.abort();canvas.removeEventListener('webglcontextlost',contextLost);for(const [type,item] of resources)gl['delete'+type](item);model=null;},
      get state(){return {yaw,pitch,zoom,loaded:!!model,destroyed:dead};}
    };
    api.ready=(async()=>{
      try{
        const response=await fetch(options.url||defaultURL,{signal:controller.signal,credentials:'same-origin'});
        if(!response.ok)throw new Error('Avatar request failed: '+response.status);
        const parsed=parseGLB(await response.arrayBuffer());if(dead)return api;
        const uint32=gl.getExtension('OES_element_index_uint');
        for(const mesh of parsed.meshes){const maxIndex=mesh.indices.reduce((m,v)=>Math.max(m,v),0);if(maxIndex>65535&&!uint32)throw new Error('Avatar index buffer needs WebGL uint32 support');mesh.indexType=maxIndex>65535?gl.UNSIGNED_INT:gl.UNSIGNED_SHORT;mesh.positionBuffer=buffer(gl.ARRAY_BUFFER,new Float32Array(mesh.positions));mesh.normalBuffer=buffer(gl.ARRAY_BUFFER,new Float32Array(mesh.normals));mesh.indexBuffer=buffer(gl.ELEMENT_ARRAY_BUFFER,maxIndex>65535?new Uint32Array(mesh.indices):new Uint16Array(mesh.indices));}
        model=parsed;render();return api;
      }catch(error){if(!dead)canvas.dispatchEvent(new CustomEvent('alpha-avatar-error',{detail:{message:error.message}}));throw error;}
    })();
    render();return api;
  }
  global.AlphaAvatar3D=Object.freeze({version:'1.0.0',create});
})(typeof window!=='undefined'?window:globalThis);
