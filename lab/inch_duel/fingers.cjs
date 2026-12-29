// real fingers through the practice, then a bot-free battle: does every lesson finish, are there page errors?
const {chromium}=require('playwright');const F=process.argv[2]||'/root/out/duel.html',O=process.argv[3]||'/root/out';(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:390,height:844},hasTouch:true});let err=0;p.on('pageerror',e=>{err++;console.log('ERR',e.message)});
await p.goto('file://'+F+'?manual');const L={x:84,y:750},R={x:306,y:750};
const r=await p.evaluate(async([L,R])=>{const D=__duel,log=[];let T=0;const st=s=>{D.step(s,false);T+=s};const fl=(i,P,dx)=>{for(let k=1;k<=5;k++)D.drag(i,P.x+dx*k/5,P.y-14*k,T+k*0.012);T+=0.06;D.lift(i,T+0.001)};D.practice();
let guard=0,seen=[];const near=()=>D.m.duel.fly.filter(f=>f.to===0&&f.T-f.t<0.9).length;let id=1;
while(D.lesson>=0&&guard++<900){const l=D.lesson;if(!seen.includes(l)){seen.push(l);log.push(l+'@'+T.toFixed(1))}
 const b=D.m.duel.sides[0].bodies[0];
 if(l===0&&near()&&!b.hands[1].thing){D.press(9,R.x,R.y,T)}
 else if(l===1){if(b.hands[1].thing)fl(9,R,0);else if(near()){D.press(9,R.x,R.y,T);}}
 else if(l===2){const f=D.m.duel.fly.find(f=>f.to===0);if(f&&f.t<.2){D.press(8,L.x,L.y,T);D.drag(8,L.x+50,L.y,T+.05);D.drag(8,L.x+96,L.y,T+.1);T+=.1;D.lift(8,T)}else if(near()&&!b.hands[1].shut)D.press(id=20+guard,R.x,R.y,T)}
 else if(l===3){if(near()>1&&!b.hands[0].shut){D.press(31,L.x,L.y,T);D.press(32,R.x,R.y,T)}else if(b.hands[0].thing&&b.hands[1].thing){fl(31,L,-30);fl(32,R,30)}}
 else if(l===4){if(!b.hands[1].thing&&b.slots[1]){D.press(41,R.x,R.y,T);st(1.4);fl(41,R,0)}}
 else if(l===5){if(b.slots[0]){D.press(51,L.x,L.y,T);D.press(52,R.x,R.y,T);st(.5);fl(52,R,0)}}
 st(0.1)}
return {log,end:D.lesson,T}},[L,R]);console.log(JSON.stringify(r));
await p.evaluate(()=>{__duel.begin('B1',7);__duel.robot('x');});let n=0;while(n++<40&&await p.evaluate(()=>{__duel.step(6,false);return __duel.state==='play'}));await p.evaluate(()=>__duel.step(.1));await p.screenshot({path:O+'/end.png'});console.log('state',await p.evaluate(()=>__duel.state),'errors',err);
for(const id of ['B1','B2','B3','B4','B5','B6','B7','B8','B9'])console.log(id,await p.evaluate(id=>{__duel.begin(id,3);__duel.robot('x');let n=0;while(__duel.state==='play'&&n++<80)__duel.step(1,false);return __duel.state+' '+__duel.m.duel.t.toFixed(0)},id));
for(const [i,id] of ['B2','B5','B7','B8','B9'].entries()){await p.evaluate(id=>{__duel.begin(id,8);__duel.robot('x');__duel.step(12,false);__duel.step(.1)},id);await p.screenshot({path:O+`/b${i}.png`})}
await b.close();process.exit(err?1:0)})()
