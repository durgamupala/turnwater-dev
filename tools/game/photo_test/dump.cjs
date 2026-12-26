// dump.cjs OUT kit|street : the game's own frame, its bare colours, normals, roughness, and all shapes near by
const {chromium}=require('/opt/node22/lib/node_modules/playwright'),fs=require('fs');(async()=>{const [,,out,what]=process.argv;
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await (await b.newContext({viewport:{width:390,height:720},deviceScaleFactor:2})).newPage();p.on('pageerror',e=>console.log('ERR',e.message.slice(0,200)));p.on('console',m=>{if(m.type()=='error')console.log(m.text().slice(0,700))});
await p.goto(`http://127.0.0.1:${process.env.PORT||5193}/foot.html?sample&manual&shot&dpr=2`);await p.waitForFunction('window.__ok===true',null,{timeout:200000});
await p.evaluate(()=>{__foot.start1.beat='none';for(const e of document.querySelectorAll('body *:not(canvas)'))e.style.opacity=0;});
const save=(n,u)=>fs.writeFileSync(`${out}/${n}`,Buffer.from(u.split(',')[1],'base64'));
const info=await p.evaluate(([what,A])=>{const F=__foot,c=F.cam;F.setMood('morning');
 if(what==='kit'){F.place(F.HOME.x+A[0],F.HOME.z+A[2],0);for(let i=0;i<80;i++){F.stick.x=F.stick.y=0;F.step(1/30,false)}const y=F.hero.o.position.y;c.position.set(F.HOME.x+A[0],y+A[1],F.HOME.z+A[2]);c.up.set(0,1,0);c.lookAt(F.HOME.x+A[3],y+A[4],F.HOME.z+A[5]);c.fov=A[6];c.near=.05;}
 else{const [s,w,ts,tw]=A;F.hero.pos.set(F.wx(s),F.hero.pos.y,F.wz(w));F.eye.yaw=Math.atan2(F.wx(ts)-F.wx(s),F.wz(tw)-F.wz(w));for(let i=0;i<50;i++){F.stick.x=F.stick.y=0;F.step(1/30,false)}const y=F.hero.o.position.y;c.position.set(F.wx(s),y+1.6,F.wz(w));c.up.set(0,1,0);c.lookAt(F.wx(ts),y+1.9,F.wz(tw));c.fov=60;}
 c.updateProjectionMatrix();c.updateMatrixWorld(true);try{F.weigh(c.position)}catch{};F.hero.o.visible=false;F.cine.renderer.shadowMap.needsUpdate=true;F.cine.render(F.scene,c);
 window.__shot=F.cine.renderer.domElement.toDataURL('image/png');F.hero.o.visible=false;return {pos:c.position.toArray(),m:c.matrixWorld.elements.slice(),fov:c.fov,aspect:c.aspect,home:[F.HOME.x,F.hero.o.position.y,F.HOME.z],w:F.cine.renderer.domElement.width,h:F.cine.renderer.domElement.height}},[what,what==='kit'?[-1.2,1.6,-1.5,-3.6,0.9,4,60]:[2,0,40,0]]);
save('game.png',await p.evaluate('__shot'));console.log('game',info.w,info.h);
// shapes
const R=what==='kit'?7:(+process.env.R||60);const meta=await p.evaluate(([what,R])=>{const F=__foot,c=F.cam,out=[],V=c.position.constructor,v=new V(),n=new V(),M0=c.matrixWorld.constructor;F.scene.updateMatrixWorld(true);const bufs=[];let off=0;const mats=new Set();
 F.scene.traverseVisible(o=>{if(!o.isMesh)return;const ms=Array.isArray(o.material)?o.material:[o.material];const g=o.geometry,P=g.attributes.position;if(!P||!P.count)return;if(ms[0].transparent&&!ms[0].alphaTest){return}
  const N=o.isInstancedMesh?o.count:1,I=g.index,full=(I?I.count:P.count),st=g.drawRange.start,ct=Math.min(full-st,g.drawRange.count===Infinity?full:g.drawRange.count);
  for(let k=0;k<N;k++){const M=new M0().copy(o.matrixWorld);if(o.isInstancedMesh){const q=new M0();o.getMatrixAt(k,q);M.multiply(q)}
   const T=[];const pt=i=>{const j=I?I.getX(i):i;v.fromBufferAttribute(P,j).applyMatrix4(M);return [v.x,v.y,v.z]};
   for(let i=st;i<st+ct-2;i+=3){const a=pt(i),b=pt(i+1),d=pt(i+2);const cx=(a[0]+b[0]+d[0])/3,cy=(a[1]+b[1]+d[1])/3,cz=(a[2]+b[2]+d[2])/3;
     if(what==='kit'){if(Math.abs(cx-F.HOME.x)>6.6||Math.abs(cz-F.HOME.z)>5.2)continue}else if(Math.hypot(cx-c.position.x,cz-c.position.z)>R)continue;T.push(...a,...b,...d)}
   if(T.length){const f=new Float32Array(T);out.push({n:o.name||o.parent?.name||'',m:ms[0].type,mn:ms[0].name,key:(ms[0].customProgramCacheKey?.()||'').slice(0,40),at:ms[0].alphaTest,n3:T.length/9});bufs.push(f);off+=f.length}}});
 const all=new Float32Array(off);let q=0;for(const f of bufs){all.set(f,q);q+=f.length}window.__geo=new Blob([all]);return out},[what,R]);
const u=await p.evaluate(()=>new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result);f.readAsDataURL(__geo)}));fs.writeFileSync(out+'/geo.bin',Buffer.from(u.split(',')[1],'base64'));console.log('meshes',meta.length,'tris',meta.reduce((a,x)=>a+x.n3,0));
// bare passes
const passes=await p.evaluate((what)=>{const F=__foot,r=F.cine.renderer,c=F.cam,U={value:0},seen=new Set(),hid=[];
 F.scene.traverse(o=>{if(!o.material)return;const ms=Array.isArray(o.material)?o.material:[o.material];if(o.visible&&ms[0].transparent&&!ms[0].alphaTest){o.visible=false;hid.push(o)}
  for(const m of ms){if(seen.has(m)||!m.onBeforeCompile)continue;seen.add(m);const was=m.onBeforeCompile,key=m.customProgramCacheKey,std=m.isMeshStandardMaterial,lam=m.isMeshLambertMaterial;
   m.onBeforeCompile=function(s,x){was.call(m,s,x);s.uniforms.uPass=U;if(s.fragmentShader.includes('uniform int uPass'))return;const f=s.fragmentShader,e=f.lastIndexOf('}');const D=std||lam;
    s.fragmentShader='uniform int uPass;\n'+f.slice(0,e)+(D?`\n if(uPass==0) gl_FragColor=vec4(sqrt(clamp(diffuseColor.rgb,0.0,1.0)),1.0); else if(uPass==1) gl_FragColor=vec4(normalize((vec4(normal,0.0)*viewMatrix).xyz)*0.5+0.5,1.0); else if(uPass==2) gl_FragColor=vec4(${std?'roughnessFactor,metalnessFactor':'0.9,0.0'},0.0,1.0); else gl_FragColor=vec4(sqrt(clamp(totalEmissiveRadiance,0.0,1.0)),1.0);\n}`:`\n if(uPass==0) gl_FragColor=vec4(sqrt(clamp(gl_FragColor.rgb,0.0,1.0)),1.0); else if(uPass==1) gl_FragColor=vec4(0.5,0.5,1.0,1.0); else if(uPass==2) gl_FragColor=vec4(1.0,0.0,1.0,1.0); else gl_FragColor=vec4(sqrt(clamp(gl_FragColor.rgb,0.0,1.0)),1.0);\n}`)};
   const k0=key?key.call(m):'';m.customProgramCacheKey=()=>k0+'|pass';m.needsUpdate=true}});
 F.scene.fog=null;r.setRenderTarget(null);r.toneMapping=0;r.outputColorSpace='srgb-linear';r.shadowMap.autoUpdate=false;r.autoClear=true;
 const o={};const go=(n,cam,list)=>{for(const i of list){U.value=i;r.clear();r.render(F.scene,cam);o[n+i]=r.domElement.toDataURL('image/png')}};go('p',c,[0,1,2,3]);
 // six ways round, for what the light bounces off
 const q=c.clone();q.fov=90;q.aspect=1;q.near=.05;q.updateProjectionMatrix();if(what==='kit')q.position.set(F.HOME.x-2.0,F.hero.o.position.y+1.5,F.HOME.z+0.2);const V=q.position.constructor;
 r.setPixelRatio(1);r.setSize(256,256,false);const D=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];o.cube=[];D.forEach((d,i)=>{q.up.set(0,Math.abs(d[1])?0:1,Math.abs(d[1])?1:0);q.lookAt(q.position.x+d[0],q.position.y+d[1],q.position.z+d[2]);q.updateMatrixWorld(true);go('c'+i+'_',q,[0]);o.cube.push(q.matrixWorld.elements.slice())});
 return o},what);
for(const k of Object.keys(passes))if(k!=='cube')save(k+'.png',passes[k]);fs.writeFileSync(out+'/info.json',JSON.stringify({...info,meta,cube:passes.cube}));await b.close();console.log('done')})()
