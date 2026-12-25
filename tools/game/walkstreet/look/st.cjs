// st.cjs OUT flags mood 'name:s,y,w,toS,toY,toW,fov;...'  : photos in the game's street. s along, w across (your row w<0), y above the road
const {chromium}=require('playwright');const fs=require('fs');(async()=>{const [,,out,fl,mood,cams,W,H]=process.argv;fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await(await b.newContext({viewport:{width:+(W||390),height:+(H||780)},hasTouch:true,deviceScaleFactor:2})).newPage();
p.on('pageerror',e=>console.log('ERR',e.message.slice(0,300)));p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,200))});
await p.goto('http://127.0.0.1:5192/foot.html?manual&shot&dpr=2&calm&peace'+fl+(mood==='day'?'':'&mood='+mood));await p.waitForFunction(()=>window.__foot&&!document.querySelector('.ld'),null,{timeout:200000});await p.waitForTimeout(2500);
await p.evaluate(()=>{for(let i=0;i<20;i++)__foot.step(1/30,false)});
for(const c of cams.split(';')){const [n,v]=c.split(':'),a=v.split(',').map(Number);
 console.log(n,await p.evaluate(a=>{const F=__foot,Y=F.town.root?0:0,g=F.goals;F.hero.o.visible=false;F.hero.pos.x=F.wx(33);F.hero.pos.z=F.wz(-2.5);for(let i=0;i<8;i++)F.step(1/30,false);const y0=F.hero.pos.y;F.cam.position.set(F.wx(a[0]),y0+a[1]-(window.fl0??=0),F.wz(a[2]));F.cam.up.set(0,1,0);F.cam.lookAt(F.wx(a[3]),y0+a[4],F.wz(a[5]));F.cam.fov=a[6]||55;F.cam.updateProjectionMatrix();F.cam.updateMatrixWorld(true);F.cine.render(F.scene,F.cam);return JSON.stringify(F.info())},a));
 await p.evaluate(()=>{for(const e of document.querySelectorAll('body *'))if(e.tagName!=='CANVAS'&&!e.querySelector('canvas'))e.style.visibility='hidden'});
 await p.screenshot({path:`${out}/${n}.jpg`,type:'jpeg',quality:90,timeout:60000})}
await b.close()})()
