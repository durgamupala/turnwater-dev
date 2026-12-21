// Era III opening (e3c1) phone playthrough: iPhone 14 portrait, player path ?s=e3c1&nostory.
// Beats: open (boat drifting), Hold, Echo (ghost ship), all three shore places found, tide turn -> choice, strip ending.
// node tools/game/test_e3c1.mjs <base> <outDir> [strip|keep]
import { createRequire } from 'module'; import fs from 'fs';
const { chromium, devices } = createRequire(import.meta.url)('playwright');
const [base = 'http://localhost:5175', out = '/tmp/e3shots', pick = 'strip'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const ctx = await b.newContext({ ...devices['iPhone 14'], deviceScaleFactor: 1 }); const p = await ctx.newPage();
const errs = [], bad = []; let bytes = 0; const per = {};
p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text().slice(0, 300)); });
p.on('pageerror', (e) => errs.push('PAGEERROR ' + e.message.slice(0, 300)));
p.on('response', async (r) => { if (r.status() >= 400) bad.push(r.status() + ' ' + r.url()); const l = +(r.headers()['content-length'] || 0); let n = l; if (!n) { try { n = (await r.body()).length; } catch {} } bytes += n; per[r.url()] = n; });
const shot = async (n) => { await p.waitForTimeout(1500); await p.screenshot({ path: `${out}/${n}.jpg`, quality: 85, timeout: 180000 }); console.log('shot', n); };
await p.goto(`${base}/?s=e3c1&nostory${process.env.XQ || ""}`, { waitUntil: 'load' });
await p.waitForFunction(() => window.__ready && window.__e3, null, { timeout: 300000 });
console.log('loaded MB', (bytes / 1e6).toFixed(1), 'without blob: (already-fetched data)', (Object.entries(per).filter(([u]) => !u.startsWith('blob:')).reduce((a, [, n]) => a + n, 0) / 1e6).toFixed(1)); fs.writeFileSync(out + '/bytes_ready.json', JSON.stringify(Object.entries(per).sort((a, b) => b[1] - a[1]), null, 0));
await shot('1_open_hints');
await p.click('#hints .ok').catch(() => {}); await p.waitForTimeout(5000); await shot('1b_open');
const st = (f, a) => p.evaluate(f, a);
await st(() => { const c = window.__e3; c.powers.holding = true; }); await p.waitForTimeout(2500); await shot('2_hold');
await st(() => window.__e3.force('echo')); await p.waitForTimeout(3000); await shot('3_echo_ship');
// walk to each place: stand 9 m from it on the side toward the start, looking at it
const visit = (i) => st((i) => { const c = window.__e3, s = window.__COAST.sites[i], S = window.__COAST.start, t = window.__terrain; c.powers.holding = false;
  const dx = S.x - s.x, dz = S.z - s.z, L = Math.hypot(dx, dz); c.walker.x = s.x + dx / L * 9; c.walker.z = s.z + dz / L * 9;
  c.ctl.yaw = Math.atan2(dx, dz); c.ctl.pitch = Math.atan2(t.heightAt(s.x, s.z) + 0.6 - (t.heightAt(c.walker.x, c.walker.z) + 1.65), 9); }, i);
await visit(1); await shot('4_place_hides'); await visit(0); await shot('5_place_trunk'); await visit(2); await shot('6_place_bronze');
await st(() => { const c = window.__e3; for (let i = 0; i < 3; i++) c.find(i); }); await p.waitForTimeout(3500);
const ph = await st(() => window.__e3.phase); console.log('after finds', ph);
await st(() => { const c = window.__e3; c.walker.x = window.__COAST.start.x; c.walker.z = window.__COAST.start.z; c.ctl.yaw = -12 * Math.PI / 180; c.ctl.pitch = -0.07; });
await p.waitForFunction(() => window.__e3.phase === 'choice', null, { timeout: 240000 }); await shot('7_choice');
await st((k) => window.__e3.choose(k), pick); await p.waitForTimeout(6000); await shot('8_' + pick);
const done = await p.waitForFunction(() => /e3c1/.test(localStorage.getItem('tw.done') || '') || document.body.innerText.includes('Era III opening complete'), null, { timeout: 300000 }).then(() => true).catch(() => false);
await shot('9_end_card');
const tw = await st(() => (window.__twErrors || []).map(String)); const ch = await st(() => localStorage.getItem('tw.choices'));
console.log(JSON.stringify({ done, choices: ch, errs, bad, tw, MB: +(bytes / 1e6).toFixed(1) }));
await b.close(); process.exit(done && !errs.length && !bad.length && !tw.length ? 0 : 1);
