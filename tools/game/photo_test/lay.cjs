// lay.cjs OUT PIC : the picture laid back onto the kitchen's shapes from the camera it was made for; then seen from a step aside
const {chromium}=require('/opt/node22/lib/node_modules/playwright'),fs=require('fs');(async()=>{const [,,out,pic]=process.argv;
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await (await b.newContext({viewport:{width:390,height:720},deviceScaleFactor:2})).newPage();p.on('pageerror',e=>console.log('ERR',e.message.slice(0,200)));p.on('console',m=>{if(m.type()=='error')console.log(m.text().slice(0,500))});
await p.goto(`http://127.0.0.1:5193/foot.html?sample&manual&shot&dpr=2`);await p.waitForFunction('window.__ok===true',null,{timeout:200000});
const J=JSON.parse(fs.readFileSync('/tmp/w9/k/info.json')),u='data:image/png;base64,'+fs.readFileSync(pic).toString('base64');
const r=await p.evaluate(async([J,u])=>{const T=await import(performance.getEntriesByType('resource').map(e=>e.name).find(n=>/deps\/three\.js/.test(n)));
 const F=__foot,c=F.cam,r=F.cine.renderer;__foot.start1.beat='none';F.setMood('morning');F.place(F.HOME.x-1.2,F.HOME.z-1.5,0);for(let i=0;i<80;i++){F.stick.x=F.stick.y=0;F.step(1/30,false)}F.hero.o.visible=false;
 const put=(s,f,t)=>{c.position.set(F.HOME.x-1.2+s,J.pos[1],F.HOME.z-1.5+f);c.up.set(0,1,0);c.lookAt(F.HOME.x-3.6+t,J.home[1]+.9,F.HOME.z+4);c.fov=60;c.near=.05;c.updateProjectionMatrix();c.updateMatrixWorld(true)};
 const im=new Image();im.src=u;await im.decode();const tp=new T.Texture(im);tp.colorSpace='';tp.generateMipmaps=false;tp.minFilter=T.LinearFilter;tp.needsUpdate=true;
 const w=r.domElement.width,h=r.domElement.height,rt=new T.WebGLRenderTarget(w,h,{type:T.FloatType,minFilter:T.NearestFilter,magFilter:T.NearestFilter});
 put(0,0,0);const U={uPass:{value:0},uPV:{value:new T.Matrix4().multiplyMatrices(c.projectionMatrix,c.matrixWorldInverse)},uAt:{value:c.position.clone()},uInv:{value:new T.Matrix4()},uPic:{value:tp},uFar:{value:null}},seen=new Set(),dummy=new T.DataTexture(new Uint8Array(4),1,1);dummy.needsUpdate=true;U.uFar.value=dummy;
 F.scene.traverse(o=>{if(!o.material)return;const ms=Array.isArray(o.material)?o.material:[o.material];if(o.visible&&ms[0].transparent&&!ms[0].alphaTest)o.visible=false;for(const m of ms){if(seen.has(m)||!m.onBeforeCompile)continue;seen.add(m);const std=m.isMeshStandardMaterial||m.isMeshLambertMaterial;if(!std)continue;const was=m.onBeforeCompile,key=m.customProgramCacheKey;
  m.onBeforeCompile=function(s,x){was.call(m,s,x);if(s.fragmentShader.includes('uniform mat4 uPV'))return;Object.assign(s.uniforms,U);const f=s.fragmentShader,e=f.lastIndexOf('}');
   s.fragmentShader='uniform int uPass;uniform mat4 uPV,uInv;uniform vec3 uAt;uniform sampler2D uPic,uFar;\n'+f.slice(0,e)+`
   { vec3 W=(uInv*vec4(-vViewPosition,1.0)).xyz; float d=distance(W,uAt); if(uPass==0) gl_FragColor=vec4(d,0.0,0.0,1.0); else { vec4 q=uPV*vec4(W,1.0); vec2 v=q.xy/q.w*0.5+0.5; float seen=0.0; vec2 px=vec2(1.0/780.0,1.0/1440.0);
     for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++) seen=max(seen,step(d,texture2D(uFar,v+px*vec2(i,j)).r*1.004+0.006)); if(q.w<0.0||any(lessThan(v,vec2(0.0)))||any(greaterThan(v,vec2(1.0)))) seen=0.0;
     vec3 own=pow(clamp(diffuseColor.rgb*0.42,0.0,1.0),vec3(1.0/2.2)); gl_FragColor=vec4(mix(own,texture2D(uPic,v).rgb,seen),1.0); } }\n}`};const k0=key?key.call(m):'';m.customProgramCacheKey=()=>k0+'|lay';m.needsUpdate=true}});
 F.scene.fog=null;F.scene.background=null;r.toneMapping=0;r.outputColorSpace='srgb-linear';r.shadowMap.autoUpdate=false;r.autoClear=true;
 U.uInv.value.copy(c.matrixWorld);r.setRenderTarget(rt);r.clear();r.render(F.scene,c);r.setRenderTarget(null);U.uFar.value=rt.texture;U.uPass.value=1;const o=[];
 for(const v of [[0,0,0],[.45,.1,.1],[-.5,.35,-.2]]){put(...v);U.uInv.value.copy(c.matrixWorld);r.clear();r.render(F.scene,c);o.push(r.domElement.toDataURL('image/png'))}return o},[J,u]);
r.forEach((x,i)=>fs.writeFileSync(`${out}/v${i}.png`,Buffer.from(x.split(',')[1],'base64')));await b.close()})()
