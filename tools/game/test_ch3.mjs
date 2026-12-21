// Chapter Ripple (id ch3) check: set the stone at each place in turn (rewind between), run fifty years, keep the last.
// Needs the storm choice to carry in (&storm=clay_pit) and tw:complete {id:'ch3', outcome} on Keep. node tools/game/test_ch3.mjs
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 320, height: 240 } }); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto('http://localhost:5173/?view=world&ch=3&storm=clay_pit&q=0.2&scatter=0');
await p.waitForFunction(() => window.__ready && window.__ch3, null, { timeout: 240000 });
const frames = async (n) => { const f0 = await p.evaluate(() => window.__frames); await p.waitForFunction((f) => window.__frames >= f, f0 + n, { timeout: 240000 }); };
await p.evaluate(() => { window.__done = null; addEventListener('tw:complete', (e) => { window.__done = e.detail; }); });
const res = [];
for (const site of ['river', 'high', 'plain']) {
  await p.evaluate((s) => { window.__ch3.choose(s); window.__ch3.finish(); }, site); await frames(3);
  for (let k = 0; k < 60 && (await p.evaluate(() => window.__ch3.pending > 0)); k++) await p.waitForTimeout(1000);   // models stream in
  res.push(await p.evaluate(() => ({ site: window.__ch3.site, phase: window.__ch3.phase, built: window.__ch3.built.length, storm: window.__ch3.storm.kind, bowls: window.__ch3.built.filter((b) => b.obj.userData.id === 'clay_bowl_fired').length })));
  if (site !== 'plain') { await p.evaluate(() => window.__ch3.rewind()); await frames(2); }
}
await p.evaluate(() => window.__ch3.keep()); await p.waitForFunction(() => window.__done, null, { timeout: 60000 }).catch(() => {});
const done = await p.evaluate(() => window.__done);
console.log(JSON.stringify({ res, done }), errs.join('; '));
await b.close();
const ok = res.every((r) => r.phase === 'result' && r.built >= 10 && r.built <= 16 && r.storm === 'clay_pit' && r.bowls === 3) && done?.id === 'ch3' && done?.outcome === 'plain' && !errs.length;
process.exit(ok ? 0 : 1);
