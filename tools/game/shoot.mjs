// persistent phone page: node shoot.mjs PORT  ; POST js -> runs in page, returns JSON; GET /shot?path= -> screenshot
import { createRequire } from 'module'; import http from 'http';
const { chromium } = createRequire('/home/user/turnwater-dev/game/x.js')('playwright');
const [port, url, w = '390', h = '844', dsf = '1'] = process.argv.slice(2);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +dsf }); const logs = [];
p.on('pageerror', (e) => logs.push('ERR ' + e.message)); p.on('console', (m) => { if (/error|warn/.test(m.type())) logs.push(m.type() + ' ' + m.text().slice(0, 300)); });
const init = async () => { await p.goto(url); };
http.createServer((q, r) => { let s = ''; q.on('data', (d) => s += d); q.on('end', async () => { const t = Date.now(); try { let o;
  if (q.url.startsWith('/reload')) { await init(); o = 'ok'; } else if (q.url.startsWith('/shot')) { const f = decodeURIComponent(q.url.split('=')[1]); await p.screenshot({ path: f, type: 'jpeg', quality: 88, timeout: 90000 }); o = f; }
  else if (q.url.startsWith('/logs')) o = logs.splice(0); else if (q.url.startsWith('/quit')) { r.end('bye'); await b.close(); process.exit(); } else o = await p.evaluate(s);
  r.end(JSON.stringify(o) + ` (${Date.now() - t} ms)\n`); } catch (e) { r.end('FAIL ' + e.message.slice(0, 600) + '\n'); } }); }).listen(+port);
await init();
