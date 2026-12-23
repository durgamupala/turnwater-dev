// plays the battle by code and, each time something hangs, checks the throw ring: on the screen, and a touch on it reaches the crowd it means
const {chromium}=require('playwright');(async()=>{const [w,h,round,out]=process.argv.slice(2);const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:+w,height:+h},hasTouch:true});p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto(`http://localhost:5202/battle.html?film&round=${round}`);await p.waitForFunction('window.__ready',null,{timeout:60000});
const r=await p.evaluate(()=>{const B=window.__b,W=innerWidth,H=innerHeight,res=[];let was='',msgs=new Set(),held=0;for(let i=0;i<30*70;i++){B.step(1/30);const b=B.b;if(b.over)break;const hg=b.hanging;
 for(const v of b.F.volleys)if(b.volleyRipe(v)&&v.t/v.dur>.7)b.catchVolley(v);for(const k of['shell','bomb'])if(b[k].on&&!b[k].frozen&&b[k].k>.75)b.catchThreat(k);
 if(hg){held++;const n0=b.left;if(held===12){const s={...B.spot},v=B.fx?0:0;res.push([hg,Math.round(s.x),Math.round(s.y),Math.round(s.c),b.F.foes.filter(m=>m.up&&Math.abs(m.x-s.c)<12).length,b.thickest().n]);window.__shot=1;const before=b.left;B.tap(s.x,s.y);for(let j=0;j<30;j++)B.step(1/30);res.at(-1).push('fell',before-B.b.left)}}else held=0;
 const m=document.body.innerText.match(/(more hits turn it away|One more turns it away|Now catch its bomb)/i);if(m)msgs.add(m[0]); if(i%50===0&&b.cd[0]<=0)b.fire(0);}
 return {res,msgs:[...msgs],over:B.b.over,W,H}});
console.log(w,h,'round',round,JSON.stringify(r));const bad=r.res.filter(q=>q[1]<70||q[1]>r.W-70);console.log(bad.length?'OFF SCREEN '+JSON.stringify(bad):'all on the screen');await b.close()})()
