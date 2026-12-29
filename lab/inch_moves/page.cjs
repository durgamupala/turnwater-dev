// A page with one body in it, for bake.cjs and the checks. Needs the dev server: from game/ `npx vite --host 127.0.0.1 --port 5196 --strictPort`
// open({ FIGURE: 'a.glb', FITS: 'a.bin' }) -> { p, close }: what lies on disk stands at /fig/<key>
const { chromium } = require('playwright'), fs = require('fs'), URL0 = process.env.URL || 'http://127.0.0.1:5196';
module.exports = async (files = {}) => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 64, height: 64 } });
  p.on('pageerror', (e) => console.error('ERR', e.message)); p.on('console', (m) => { const t = m.text(); if (m.type() === 'error' && !/404|WebSocket/.test(t)) console.error(t.slice(0, 400)); if (t.startsWith('>')) console.error(t); });
  for (const [k, f] of Object.entries(files)) await p.route('**/fig/' + k, (r) => r.fulfill({ body: fs.readFileSync(f), contentType: 'application/octet-stream' }));
  await p.route('**/fig.html', (r) => r.fulfill({ body: '<!doctype html><body>', contentType: 'text/html' })); await p.goto(URL0 + '/fig.html'); p.setDefaultTimeout(0);
  await p.evaluate(async () => { const src = await (await fetch('/src/foot/woman.ts')).text(); window.T = await import(src.match(/"(\/node_modules\/\.vite\/deps\/three\.js[^"]*)"/)[1]); });
  return { p, close: () => b.close() }; };
