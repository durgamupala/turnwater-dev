// e4 play-through at phone size (390x844 touch): node tools/game/test_e4.mjs past|future [outprefix] [extraQuery] [w h]; vite on :5173 (PORT env to change). Taps the real pins, prints state per beat, counts page+console errors.
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [choice = 'past', out = '/tmp/e4/p', extra = '', W = '390', H = '844'] = process.argv.slice(2); const mob = +W < +H;
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const ctx = await b.newContext({ viewport: { width: +W, height: +H }, deviceScaleFactor: 1, isMobile: mob, hasTouch: mob });
const p = await ctx.newPage(); const errs = [];
p.on('pageerror', (e) => errs.push('PAGE ' + e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text()); });
await p.goto('http://localhost:' + (process.env.PORT ?? '5173') + '/?s=e4&nostory' + extra);
await p.waitForFunction(() => window.__ready && window.__e4, null, { timeout: 400000 });
console.log('loadedMB', await p.evaluate(() => ((window.__loadedAtReady ?? 0) / 1e6).toFixed(1))); await p.evaluate(() => { window.__done = null; addEventListener('tw:complete', (e) => { window.__done = e.detail; }); });
const snap = async (n) => { await p.screenshot({ path: `${out}_${n}.png`, timeout: 300000 }); const st = await p.evaluate(() => { const e = window.__e4; return { t: +e.t.toFixed(1), front: +e.front.toFixed(1), train: +e.trainS.toFixed(1), contact: e.contact, unT: +(e.unT ?? 0).toFixed(2), found: e.found, aim: e.aim, hidden: e.hidden }; }); console.log(n, JSON.stringify(st)); };
await p.waitForTimeout(1500); await snap('1start'); await p.waitForTimeout(1200); await snap('1b');
await p.waitForFunction(() => window.__e4.unT >= 0.23, null, { timeout: 300000 }); await p.waitForTimeout(800); await snap('2stall');
await p.evaluate(() => { window.__e4.powers.holding = true; }); await p.waitForFunction(() => window.__e4.powers.scale < 0.05); await snap('3held');
const tapPin = async (k) => { const r = await p.evaluate((k) => { const pin = window.__e4.pins.find((x) => x.kind === k).el; const b = pin.getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2, pin.style.display]; }, k); console.log('tap', k, JSON.stringify(r)); await p.touchscreen.tap(r[0], r[1]); await p.waitForTimeout(300); console.log('after tap holding', await p.evaluate(() => window.__e4.powers.holding)); };
await tapPin('idea'); await p.waitForTimeout(1500); await snap('4found');
await tapPin(choice); await p.waitForTimeout(800); await snap('5aim');
await p.evaluate(() => { window.__e4.powers.holding = false; });
await p.waitForFunction(() => window.__e4.hidden, null, { timeout: 60000 }); await p.waitForTimeout(2500); await snap('6after');
await p.waitForTimeout(3000); await snap('7after');
if (choice === 'past') { await p.waitForFunction(() => window.__e4.landT > 0.5, null, { timeout: 120000 }).catch(() => {}); await snap('7ripple'); }
await p.waitForFunction(() => window.__done, null, { timeout: 300000 }).catch(() => errs.push('NO tw:complete'));
await p.waitForTimeout(1500); await snap('8end');
console.log('done', JSON.stringify(await p.evaluate(() => window.__done)), 'errors', errs.length, errs.slice(0, 5).join(' | '));
await b.close();
