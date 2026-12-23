// Plays the real arms page headless and checks its sound is driven: node tools/audio/arms_smoke.mjs [QUERY] [SECONDS] [BASE]
// e.g. node tools/audio/arms_smoke.mjs 'arms' 30   (needs cd game && npx vite --port 5196). Taps the field every 0.45 s (the first tap wakes the sound),
// with ROUND=2 it starts on round 2 (their riders); with STEP=1 it also steps the battle itself (window.__ff.step, 1/30 s at a time, STEP=N: N steps a tap, ~real time) since swiftshader draws only a frame or two a second;
// then prints window.__armsnd.calls (how often each ArmSound method ran), the AudioContext state and every console error. BOT=1: no taps after the first, see below. Exit 1 on errors or no sound calls.
import { createRequire } from 'module';
const req = createRequire(new URL('../../game/x.js', import.meta.url)); let pw; try { pw = req('playwright'); } catch { pw = createRequire('/opt/node-tools/node_modules/')('playwright'); }
const [query = 'arms', secs = '30', base = 'http://localhost:5196'] = process.argv.slice(2);
const b = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] });
const p = await (await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, hasTouch: false })).newPage(), errs = [];
p.on('pageerror', (e) => errs.push('pageerror: ' + e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
if (process.env.ROUND) await p.addInitScript((r) => { try { localStorage.setItem('ff.round', r); } catch { /* private */ } }, process.env.ROUND);   // ROUND=2: a later round (riders)
await p.goto(`${base}/firefight.html?${query}`); await p.waitForTimeout(2500);
const t0 = Date.now(); let k = 0;
while (!process.env.BOT && Date.now() - t0 < Number(secs) * 1000) { const x = 60 + ((k * 137) % 270), y = 250 + ((k * 89) % 260); await p.mouse.click(x, y); k++; if (process.env.STEP) await p.evaluate(async (n) => { for (let i = 0; i < n; i++) { globalThis.__ff.step(1 / 30); await new Promise((r) => setTimeout(r, 20)); } }, Math.max(4, Number(process.env.STEP) || 4)); else await p.waitForTimeout(450); }
if (process.env.BOT) { await p.mouse.click(200, 400); const t1 = Date.now(); k++;   // BOT=1: one tap wakes the sound, then the page is stepped a second at a time (no clicks, which wait on swiftshader's frames)
  while (Date.now() - t1 < Number(secs) * 1000) { const o = await p.evaluate(async (n) => { const f = globalThis.__ff, F = f.F; for (let i = 0; i < 30; i++) { f.step(n.dt); await new Promise((r) => setTimeout(r, 5)); }   // and fires whatever is loaded at their thickest file, as a player would
      if (n.win && F.t > n.win) for (const x of F.foes) x.up = false;   // WIN=S: their line falls S s in (a quick win: the captured-cannon moment)
      const m = F.foes.find((x) => x.up); if (m && !F.over) for (let i = 0; i < 3; i++) if (f.arms.cd[i] <= 0 && (n.k + i) % 2 === 0) f.armsFire(i, m.x, F.foeZ); return { t: F.t, over: F.over }; }, { k: k++, dt: Number(process.env.DT) || 1 / 30, win: Number(process.env.WIN) || 0 }); if (process.env.LOG) console.error(Math.round((Date.now() - t1) / 1000), o.t.toFixed(1), o.over); if (o.over && process.env.BOT !== 'keep') { await p.waitForTimeout(4000); break; } } }
const r = await p.evaluate(() => { const s = globalThis.__armsnd; const c = s && s.c; return { calls: s ? s.calls : null, state: c ? c.state : 'none', t: globalThis.__ff?.F?.t, over: globalThis.__ff?.F?.over }; });
await b.close();
console.log(JSON.stringify({ query, taps: k, battle_t: r.t, over: r.over, audio: r.state, calls: r.calls }));
if (errs.length) console.log('errors:\n' + errs.join('\n'));
process.exit(errs.length || !r.calls || !r.calls.field ? 1 : 0);
