import { chromium } from 'playwright';
const [,, out, qs, w, h] = process.argv; const b = await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const p = await b.newPage({viewport:{width:+(w||390),height:+(h||700)}, deviceScaleFactor:+(process.env.DPR||1)}); p.on('console',m=>console.log('C',m.text())); p.on('pageerror',e=>console.log('E',e.message));
await p.goto('http://localhost:8765/index.html?'+(qs||'')); await p.waitForFunction('window.READY===true',{timeout:120000}); await p.waitForTimeout(3000); await p.screenshot({path:out}); await b.close();
