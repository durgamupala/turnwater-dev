// triangles along the whole walk, both ways, and what they are made of at the worst
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await (await b.newContext({viewport:{width:131,height:243}})).newPage();p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto(`http://localhost:5264/foot.html?sample&manual&shot&dpr=1&${process.env.Q||'deep&deepfar'}`);await p.waitForFunction('window.__ok===true',null,{timeout:200000});
console.log(await p.evaluate((mood)=>{const F=__foot,o=[];F.setMood(mood);const at=(s,w,t)=>{F.hero.pos.set(F.wx(s),F.hero.pos.y,F.wz(w));F.eye.yaw=Math.atan2(F.wx(t)-F.wx(s),F.wz(0)-F.wz(w));let a=0;for(let i=0;i<40;i++){F.stick.y=0;F.step(1/30,i>35);if(i>35)a=Math.max(a,F.info().tris)}return a};
for(const w of [-3.5,0,3.5]) for(const [t,ss] of [[-60,[40,50,54,58,62,66]],[140,[-7,-3,0,4]]]) for(const s of ss) o.push([Math.round(at(s,w,t)/1000),s,t<0?"back":"fwd",w]);
const top=o.slice().sort((a,b)=>b[0]-a[0]);const [,s,d]=top[0];at(s,0,d=='back'?-60:140);
const R=F.renderer??F.r, parts={};let info='';const sc=F.scene;const fr=F.cam??F.camera;
if(sc&&fr){fr.updateMatrixWorld();sc.traverseVisible(m=>{if(!m.isMesh)return;let v=m;const g=m.geometry,n=(g.index?g.index.count:(g.attributes.position?.count||0))/3*(m.isInstancedMesh?m.count:1);const nm=(m.name||m.parent?.name||'?')+(m.castShadow?'*':'');parts[nm]=(parts[nm]||0)+n})}
return o.map(x=>x.join(' ')).join(' | ')+'\nkeys '+Object.keys(F).join(',')+'\n'+Object.entries(parts).sort((a,b)=>b[1]-a[1]).slice(0,30).map(([k,v])=>k+' '+Math.round(v/1000)).join(', ')},process.argv[2]||'morning'));await b.close()})()
