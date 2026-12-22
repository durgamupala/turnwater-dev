// Same battle, same dice, many looks: node tools/game/battle_frame.mjs PORT OUT_DIR PAGE NAME[=url flags] ...
//   PAGE firefight | snow | ash. T = seconds of battle before the picture (default 9), DPR, W, H, PRE (js run before the frame).
import { createRequire } from 'module'; import { mkdirSync, writeFileSync } from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [port, out, page, ...shots] = process.argv.slice(2), E = process.env; mkdirSync(out, { recursive: true }); const T = (E.T ?? '9').split(',').map(Number);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
for (const s of shots) {
  const i = s.indexOf('='), name = i < 0 ? s : s.slice(0, i), flags = i < 0 ? '' : s.slice(i + 1), t0 = Date.now();
  const p = await b.newPage({ viewport: { width: +(E.W ?? 390), height: +(E.H ?? 844) }, deviceScaleFactor: +(E.DPR ?? 1) });
  p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning' && /THREE|realair/.test(m.text())) console.log(m.text().slice(0, 1800)); });
  await p.addInitScript(([w]) => { let a = 7; window.__seed = (n) => { a = n; }; Math.random = () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; if (w) localStorage.setItem('deadstill.wins2', w); }, [page === 'firefight' ? '' : '1']);
  if (page === 'firefight') {
    await p.goto(`http://127.0.0.1:${port}/firefight.html?shot&noteach&dpr=${E.DPR ?? 1}&bot=0.5${flags}`);
    await p.waitForFunction(() => window.__ff?.st.scene.getObjectByProperty('isInstancedMesh', true) && window.__ff.ready?.() !== false && performance.getEntriesByType('resource').some((r) => /army\.bin/.test(r.name) && r.responseEnd > 0), null, { timeout: 240000, polling: 300 }); await p.waitForTimeout(3000);
    await p.addStyleTag({ content: 'body > *:not(canvas) { display: none !important; }' });
    let at = 0; for (const t of T) { const info = await p.evaluate(async ([n, first, pre]) => { const f = window.__ff; if (first) window.__seed(99); for (let k = 0; k < n; k++) f.step(0.05); if (pre) await eval(`(async () => { ${pre} })()`); f.render(); const r = f.cine.renderer.info; return { calls: r.render.calls, tris: r.render.triangles, tex: r.memory.textures, geo: r.memory.geometries }; }, [Math.round((t - at) / 0.05), at === 0, E.PRE ?? '']); at = t;
      const url = await p.evaluate(() => document.querySelector('canvas').toDataURL('image/png')); writeFileSync(`${out}/${name}${T.length > 1 ? '_' + t : ''}.png`, Buffer.from(url.split(',')[1], 'base64')); console.log(name, t, JSON.stringify(info), ((Date.now() - t0) / 1000).toFixed(0) + 's'); }
  } else {
    await p.goto(`http://127.0.0.1:${port}/deadstill.html?shot&manual${flags}`); await p.waitForFunction(() => window.__ready, null, { timeout: 240000, polling: 300 }); await p.addStyleTag({ content: 'body > *:not(canvas) { display: none !important; }' });
    const url = await p.evaluate(([m, n]) => { window.__seed(99); const d = window.__d; d.st.mood = m; d.run(n); d.st.mood = m; d.st.dusk(false); d.draw(); return document.querySelector('canvas').toDataURL('image/png'); }, [page === 'snow' ? 1 : page === 'ash' ? 2 : 0, T[0]]); writeFileSync(`${out}/${name}.png`, Buffer.from(url.split(',')[1], 'base64')); console.log(name, page, ((Date.now() - t0) / 1000).toFixed(0) + 's');
  }
  await p.close(); }
await b.close();
