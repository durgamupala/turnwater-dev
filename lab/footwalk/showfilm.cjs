/* A film of the hero himself, as the game moves him. node showfilm.cjs OUT PORT PART [STEP]: face (eyes and lids by themselves), walk, feet, run ; STEP n = only every n-th picture */
const {chromium}=require('playwright'),fs=require('fs');const [,,OUT,PORT,WHAT,EV='1']=process.argv;fs.mkdirSync(OUT,{recursive:true});
const LEN={face:7,walk:6,feet:5,run:4}[WHAT]*24;
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:432,height:768},deviceScaleFactor:1.25});p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto(`http://127.0.0.1:${PORT}/foot.html?sample&manual&shot&dpr=1.25`);await p.waitForFunction(()=>window.__ok,null,{timeout:400000});
await p.evaluate(w=>{const F=__foot;window.__draw=F.cine.render.bind(F.cine);F.cine.render=()=>{};F.start1.beat='none';F.place(F.wx(w==='run'?4:12),F.wz(0),1.57);F.eye.yaw=1.57;F.eye.snap();for(let i=0;i<30;i++)F.step(1/30,true);F.stick.y=w==='face'?0:w==='run'?1:.5;for(let i=0;i<(w==='face'?24:36);i++)F.step(1/24,true)},WHAT);
for(let i=0;i<LEN;i++){const d=await p.evaluate(([w,i,n,skip])=>{const F=__foot,T=F.THREE,H=F.hero;F.step(1/24,true);if(skip)return null;const u=i/n,c=new T.PerspectiveCamera(w==='face'?17:w==='feet'?26:32,432/768,.05,300),P=H.pos;let a=.35,d=1.75,h=1.64,t=1.6;
if(w==='face'){a=.45-.6*u;const q=new T.Vector3();H.bones.Head.getWorldPosition(q);t=q.y-P.y+.045;h=t+.02}else if(w==='walk'){a=.55+1.3*u;d=3.7;h=1.35;t=.93}else if(w==='feet'){a=1.35;d=2.1;h=.42;t=.3}else{a=2.5-1.2*u;d=4;h=1.4;t=.93}
c.position.set(P.x+Math.sin(H.yaw+a)*d,P.y+h,P.z+Math.cos(H.yaw+a)*d);c.lookAt(P.x,P.y+t,P.z);c.updateMatrixWorld();window.__draw(F.scene,c);return F.cine.renderer.domElement.toDataURL('image/jpeg',.93)},[WHAT,i,LEN,i%+EV!==0]);if(d)fs.writeFileSync(`${OUT}/${WHAT}_${String(i).padStart(4,'0')}.jpg`,Buffer.from(d.split(',')[1],'base64'))}
await b.close()})()
