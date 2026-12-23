// Two browsers in one live street over a slow line: node live_two.cjs <page folder made by build_guns.sh>. Pictures go to /tmp/s
const { chromium } = require('playwright'), http=require('http'), fs=require('fs'), path=require('path');
const T={'.html':'text/html','.js':'text/javascript','.json':'application/json','.webp':'image/webp','.woff2':'font/woff2','.mp3':'audio/mpeg'};
http.createServer((q,r)=>{const p=''+(process.argv[2]||'/tmp/page')+''+decodeURIComponent(q.url.split('?')[0]).replace(/\/$/,'/index.html');fs.readFile(p,(e,b)=>{r.writeHead(e?404:200,{'content-type':T[path.extname(p)]||'application/octet-stream'});r.end(b)})}).listen(8123);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 const c=await b.newContext({viewport:{width:390,height:844}}); await c.addInitScript({path:require('path').join(__dirname,'fake_room.js')});
 const P=[]; const err=[]; for(const [i,n] of ['Raju Mupala','Mia Khan'].entries()){const p=await c.newPage(); p.on('pageerror',e=>err.push(i+' '+e.stack.slice(0,300))); await p.goto('http://localhost:8123/index.html?shot&begin&dpr=1&lag=160&loss=0.05&nm='+encodeURIComponent(n)); P.push(p);}
 for(const p of P) await p.waitForFunction('window.__g&&window.__g.ready',null,{timeout:90000});
 const run=(p)=>p.evaluate(()=>{window.__loop=setInterval(()=>window.__g.step(0.033),33)}); const shot=async(p,n)=>{await p.evaluate(()=>window.__g.render());await p.screenshot({path:'/tmp/s/'+n+'.jpg',type:'jpeg',quality:85})};
 fs.mkdirSync('/tmp/s',{recursive:true}); await shot(P[0],'0_begin'); 
 await run(P[0]); await P[0].mouse.click(195,523); await P[0].waitForTimeout(4000); await shot(P[1],'1_begin_join'); await shot(P[0],'1_first');
 await run(P[1]); await P[1].mouse.click(195,523); await P[1].waitForTimeout(3500);
 const bot=(p,on)=>p.evaluate((on)=>{clearInterval(window.__b); if(!on)return; window.__b=setInterval(()=>{const G=window.__g,f=G.live&&G.live.fight; if(!f||!f.ready||f.seat<0)return; const S=f.shown; const h=S.hands[f.seat]; if(S.over||h.want)return; const e=S.foes.filter(x=>x.state!=='dead'&&x.kind!=='cart').sort((a,b)=>a.z-b.z)[0]; if(S.watch>=1&&S.foes.filter(x=>x.state==='aim').length>1){G.live.hands.stopTime();return} if(S.stopped>0){for(const b of S.bullets)G.live.hands.turn(b)} if(e){G.live.hands.press({x:e.x,z:e.z,id:e.id});setTimeout(()=>G.live.hands.release(),450)}},700)},on);
 await bot(P[0],1); await bot(P[1],1); await P[0].waitForTimeout(2500); await Promise.all([shot(P[0],'2a'),shot(P[1],'2b')]);
 const st=()=>Promise.all(P.map(p=>p.evaluate(()=>{const f=window.__g.live&&window.__g.live.fight; if(!f)return {none:1}; return {seat:f.seat,ros:f.ros.length,n:f.players,keeper:f.keeper===f.id,tick:f.tick,g:f.g,t:+f.shown.t.toFixed(1),over:f.shown.over,kills:f.shown.hands.map(h=>h.kills),stat:f.stat,sent:window.__sent,m:f.set.m}})));
 console.log(JSON.stringify(await st()));
 // Mia asks for Raju's weapon
 await bot(P[1],0); await P[1].evaluate(()=>{const f=window.__g.live.fight,S=f.shown,o=S.hands[1-f.seat];window.__g.live.hands.release();window.__g.live.hands.go(S.men[o.me].at)}); await P[0].waitForTimeout(700); await shot(P[0],'3_ask');
 await bot(P[1],1); for(let i=0;i<50;i++){await P[0].waitForTimeout(2000); const s=await st(); if(i%5==0)console.log(JSON.stringify(s.map(x=>[x.t,x.tick,x.over,x.kills,x.stat.apart]))); if(s[0].over&&s[1].over)break;}
 await P[0].waitForTimeout(1800); await shot(P[0],'4_end'); await shot(P[1],'4b_end'); console.log(JSON.stringify(await st())); console.log('errors',err); await b.close(); process.exit()})();
