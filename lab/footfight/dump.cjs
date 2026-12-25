// the walls of the town for the bots: node dump.cjs, with the dev server on 5179
const { chromium } = require('playwright'), fs=require('fs');
(async()=>{ const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),p=await b.newPage({viewport:{width:844,height:390}}); p.on('pageerror',e=>console.log('ERR',e.message)); console.time('load'); await p.goto('http://127.0.0.1:5179/foot.html?manual&shot'); await p.waitForFunction('window.__ok',null,{timeout:180000}); console.timeEnd('load');
 const L=await p.evaluate(()=>{const F=__foot; return {list:F.solids.list, o:[F.wx(0),F.wz(0)], g:F.solids.ground(F.wx(30),F.wz(0)), pav:F.solids.ground(F.wx(40),F.wz(6)), hero:F.hero.speeds, h:F.hero.pos.toArray()}}); fs.writeFileSync(__dirname+'/walls.json',JSON.stringify(L.list.map(s=>[s.x-L.o[0],L.o[1]-s.z,s.hx,s.hz,s.turn,s.y1-L.g].map(v=>+v.toFixed(2)).concat(s.thin?1:0)))+'\n'); console.log(L.list.length,L.o,L.g,L.pav,L.hero,L.h);

 await b.close(); })();
