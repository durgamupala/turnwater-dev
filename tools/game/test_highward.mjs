// The prologue the way a phone gets it (?s=highward, story card, hints, real clock and real buttons), then its last blow:
// expects the HUD to wait for the fly-in, the wave to start, STRIKE/DODGE/FREEZE to answer a touch, the fall and tw:complete.
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }); const p = await ctx.newPage(); const errs = [], t0 = Date.now(); p.on('pageerror', (e) => errs.push(e.message));
const log = (m) => console.log(((Date.now() - t0) / 1000).toFixed(0) + 's', m); const fails = []; const must = (ok, m) => { log((ok ? 'ok   ' : 'FAIL ') + m); if (!ok) fails.push(m); };
await p.goto('http://localhost:5173/?s=highward&q=0.25'); await p.waitForFunction(() => window.__ready && window.__deck, null, { timeout: 90000 }); log('loaded');
// software drawing takes seconds a frame: from here the scene runs on its real clock without being drawn (the last frame is)
await p.evaluate(async () => { const { ui } = await import('/src/ui/shell.ts'); window.__manual = true; let l = performance.now(); setInterval(() => { const n = performance.now(), dt = Math.min(0.1, (n - l) / 1000); l = n; if (!ui.paused) window.__frame.update(dt); }, 50); });
await p.evaluate(() => { window.__done = null; addEventListener('tw:complete', (e) => { window.__done = e.detail; }); });
must(await p.evaluate(() => window.__f1.t === 0), 'the fight waits behind the story card');
for (let k = 0; k < 14 && await p.evaluate(() => window.__f1.t === 0); k++) { await p.evaluate(() => { for (const id of ['.fl', '#hints']) { const o = document.querySelector(id); o?.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); o?.dispatchEvent(new PointerEvent('pointerup', { bubbles: true })); o?.click?.(); } }); await p.waitForTimeout(700); }
await p.waitForFunction(() => window.__f1.t > 0, null, { timeout: 15000 }).catch(() => {});
await p.touchscreen.tap(200, 300);
await p.waitForFunction(() => window.__f1.t > 0, null, { timeout: 8000 }).catch(() => {});
must(await p.evaluate(() => window.__f1.t > 0), 'the fight starts after card, hints and fly-in');
await p.waitForFunction(() => window.__f1.started, null, { timeout: 30000 }).catch(() => {});
const tap = async (label) => { const x = await p.locator('button', { hasText: label }).first().boundingBox(); await p.touchscreen.tap(x.x + x.width / 2, x.y + x.height / 2); };
await tap('STRIKE'); must(await p.evaluate(() => window.__f1.strikeT >= 0 || window.__f1.struckFlag), 'STRIKE answers a touch');
await p.evaluate(() => { const f = window.__f1; f.strikeT = -1; f.dodgeT = -1; f.freezeCd = 0; window.__d = 0; const o = f.dodge.bind(f); f.dodge = () => { window.__d++; o(); }; const g = f.freeze.bind(f); f.freeze = () => { window.__d += 10; g(); }; });
await tap('DODGE'); await tap('FREEZE'); must(await p.evaluate(() => window.__d) === 11, 'DODGE and FREEZE answer a touch');
await p.waitForFunction(() => window.__f1.has('t_man6.glb') && window.__deck.o.ready('bridge'), null, { timeout: 60000 });
await p.evaluate(() => { const f = window.__f1, a = window.__deck; f.between = -1; f.startWave(4, false); for (let k = 0; k < 90; k++) f.update(1 / 30); a.foeHp = 1; a.phase = 3; a.foe = 'open'; a.ft = 0; a.wound(f, false); });
await p.waitForFunction(() => window.__done, null, { timeout: 60000 }).catch(() => {});
const d = await p.evaluate(() => window.__done); must(d?.id === 'highward' && /^kept/.test(d?.outcome ?? ''), 'the fall ends in tw:complete ' + JSON.stringify(d)); must(!!(await p.$('#flEnd')), 'the end card is up');
await p.waitForTimeout(900); await p.screenshot({ path: '/tmp/s/end_card.jpg', type: 'jpeg' }).catch(() => {}); must(!errs.length, 'no page errors ' + errs.join('; ')); await b.close(); process.exit(fails.length ? 1 : 0);
