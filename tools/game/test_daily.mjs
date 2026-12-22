// The daily loop end to end: first fight -> Archive opens -> Daily Rift -> timeline -> the next raid arrives -> a missed raid.
//   node tools/game/test_daily.mjs [http://localhost:5173]      (dev server; ~45 s, exits 1 on a failure)
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const BASE = process.argv[2] ?? 'http://localhost:5173', D0 = 20809, at = (d, h) => new Date((d * 24 + 18 + h) * 3600e3);
let bad = 0; const ok = (name, v, info = '') => { if (!v) bad++; console.log(v ? 'ok  ' : 'FAIL', name, info); };
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const c = await b.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
// stop the draw loop once the view is up: software GL is far too slow to play in real time, so time is stepped by hand
await c.addInitScript(() => { const iv = setInterval(() => { if (window.__ready && window.__ui && window.__step) { window.__ui.paused = true; clearInterval(iv); } }, 5); });
const p = await c.newPage(); p.on('pageerror', (e) => ok('no page errors', false, e.message));
const LITE = '&nostory&scatter=0&blades=0&litter=0&reeds=0&csm=0&water=0&tribe=0';
const ready = () => p.waitForFunction(() => window.__ready, null, { timeout: 90000, polling: 100 });
const win = () => p.evaluate(async () => { const f = window.__f1, clear = async () => { for (let k = 0; k < 50 && document.querySelector('#hints, .fl:not(.white)'); k++) { document.getElementById('hints')?.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); await new Promise((r) => setTimeout(r, 100)); } };   // the fight holds under a card
  for (let n = 0; n < 60 * 200 && !f.done; n++) { if (n % 30 === 0) for (const u of f.units) if (u.state === 'chase') { f.kill(u, n % 60 === 0, false); break; } f.update(1 / 30); if (n % 200 === 0) { await new Promise((r) => setTimeout(r)); if (!f.done) await clear(); } } return f.outcome; });
const state = () => p.evaluate(() => JSON.parse(localStorage.getItem('tw.rift')));

const T = await p.goto(BASE + '/?blank').then(() => p.evaluate(async () => { const D = await import('/src/fight/daily.ts'); let bad = 0, prev = '';
  for (let k = 20000; k < 22000; k++) { const W = D.dailyWaves(k), f = W.flat(), n = (x) => f.filter((s) => s.k === x).length, id = D.nightOf(k).id; if (id === prev || W.length !== 3 || n('brute') > 2 || n('snatcher') > 2 || f.some((s) => !s.k || s.side < 0 || s.side > 2) || W.some((w) => w.some((s, i) => i && s.at < w[i - 1].at)) || JSON.stringify(W) !== JSON.stringify(D.dailyWaves(k))) bad++; prev = id; } return bad; }));
ok('2000 days of fair, repeatable waves', T === 0, `${T} bad`);
await p.clock.setFixedTime(at(D0, 4));
await p.goto(`${BASE}/?s=f1${LITE}`); await ready(); await p.waitForTimeout(900); ok('first fight won', /^kept/.test(await win()));
await p.waitForSelector('#flEnd', { timeout: 30000 }); let s = await state(); ok('Archive opens with the hand axe', s.archive.join() === 'hand_axe'); ok('end card leads to the timeline', await p.$('#flEnd a[href="?s=timeline"]'));
await p.goto(`${BASE}/?s=daily${LITE}`); await ready(); await p.waitForTimeout(900);
ok('the fight runs the day\u2019s waves', await p.evaluate(async () => { const D = await import('/src/fight/daily.ts'); return JSON.stringify(window.__f1.A.waves) === JSON.stringify(D.dailyWaves(D.runDay)); }));
ok('daily won', /^kept/.test(await win())); await p.waitForSelector('#flEnd .sc', { timeout: 30000 }); s = await state();
ok('prize, streak and score kept', s.archive.length === 2 && s.streak === 1 && s.best > 2000 && s.held === D0, JSON.stringify([s.archive, s.streak, s.best]));
await p.waitForFunction(() => window.__shareFile, null, { timeout: 15000 }); ok('share picture made', await p.evaluate(() => window.__shareFile.size > 30000));
await p.click('text=Your timeline'); await p.waitForURL(/timeline/); await ready(); await p.evaluate(() => window.__step(0.05, 40)); ok('timeline counts to the next raid', (await p.textContent('.tm')) === '20:00:00' && /Next raid/.test(await p.textContent('.pan .st')));
await p.clock.setFixedTime(at(D0 + 1, 0.01)); await p.waitForFunction(() => /raiding/.test(document.querySelector('.pan .st').textContent), null, { timeout: 5000, polling: 100 }).catch(() => {}); ok('at zero the raid arrives, page still open', /Defend your fire/.test(await p.textContent('.go')));
await p.goto('about:blank'); await p.clock.setFixedTime(at(D0 + 2, 1)); await p.goto(BASE + '/'); await p.waitForFunction(() => window.__ready); ok('title shows the raid', /raiding/.test(await p.textContent('#tRaid')));
s = await state(); ok('a missed raid costs one thing and the streak', s.taken.length === 1 && s.archive.length === 1 && s.streak === 0);
await p.goto(`${BASE}/?s=timeline`); await ready(); { const w = await p.textContent('.wh'); ok('and the timeline says so', /took your bone flute/.test(w), w); }
await b.close(); process.exit(bad ? 1 : 0);
