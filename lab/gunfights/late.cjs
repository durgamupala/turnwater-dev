// like pic.cjs, but waits for the place to arrive after the state is set: node late.cjs "name|P json|job|seconds|js"
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),D=Number(process.env.D||1);const L=process.argv.slice(2);
await Promise.all(L.map(async a=>{const [n,P,job,t,ev='']=a.split('|');const c=await b.newContext({viewport:{width:+(process.env.W||390),height:+(process.env.H||844)},deviceScaleFactor:D}),p=await c.newPage();p.on('pageerror',e=>console.log(n,'ERR',e.message));p.on('console',m=>{if(!/ReadPixels/.test(m.text())&&(m.type()=="error"||m.type()=="warning"))console.log(n,m.text().slice(0,300))});
if(P)await p.addInitScript(s=>localStorage.setItem('guns.home',s),P);await p.goto('http://127.0.0.1:5201/guns.html?shot&mode=home&seed=5&day=3&dpr='+D);await p.waitForFunction('window.__g&&__g.ready',null,{timeout:120000});
if(job==='town'){await p.waitForTimeout(5000)}else if(job){await p.evaluate(j=>{const [k,f]=j.split(':');f==='plan'?__g.prepare(k):__g.startJob(k)},job);await p.waitForTimeout(5000)}
await p.evaluate(([t,ev])=>{for(let i=0;i<t*20;i++)__g.step(.05);if(ev)eval(ev);__g.render()},[+t,ev]);await p.screenshot({path:`/tmp/p_${n}.jpg`,type:'jpeg',quality:92})}));await b.close();
require('child_process').execSync(`python3 -c "
from PIL import Image
a=[Image.open('/tmp/p_'+k+'.jpg') for k in '${L.map(a=>a.split('|')[0]).join(',')}'.split(',')]
w,h=a[0].size;m=Image.new('RGB',(w*len(a),h))
for i,x in enumerate(a):m.paste(x,(i*w,0))
m.save('/tmp/m.jpg',quality=92)"`)})()
