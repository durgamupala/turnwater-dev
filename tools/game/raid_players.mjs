// Phones and a plain fighter for the Echo Raids tests (test_raids.mjs, test_raids_online.mjs).
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
export const BASE = process.argv[2] ?? 'http://localhost:5173';
export let bad = 0; export const ok = (name, v, info = '') => { if (!v) bad++; console.log(v ? 'ok  ' : 'FAIL', name, info); };
export const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
export const LITE = '&scatter=0&blades=0&litter=0&reeds=0&csm=0&water=0&tribe=0';
/** a phone of its own: own storage, own fires. day = stop its clock there; api = the raids service it may use */
export async function player(day, api) {
  const c = await b.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  if (api) await c.addInitScript((u) => localStorage.setItem('tw.raidapi', u), api);
  // software GL is far too slow to play in real time: stop the draw loop once the view is up and step time by hand
  await c.addInitScript(() => { const iv = setInterval(() => { if (window.__ready && window.__ui && window.__step) { window.__ui.paused = true; clearInterval(iv); } }, 5); });
  const p = await c.newPage(); p.on('pageerror', (e) => ok('no page errors', false, e.message)); if (day) await p.clock.setFixedTime(day);
  return { p, c, go: async (q) => { await p.goto(BASE + q); await p.waitForFunction(() => window.__ready, null, { timeout: 90000, polling: 100 }); await p.waitForTimeout(700); }, save: () => p.evaluate(() => JSON.parse(localStorage.getItem('tw.raids'))) };
}
// a plain fighter: walks at the nearest, strikes, dodges some wind-ups, freezes, then carries the fire out (raids)
export const fight = (p, sure = false) => p.evaluate(async (sure) => { const f = window.__f1, dt = 1 / 30; let wait = 0;
  // the fight holds under a card: tap the hints away whenever they come up, and let the card just closed fade out
  const clear = async () => { for (let k = 0; k < 50 && document.querySelector('#hints, .fl:not(.white)'); k++) { document.getElementById('hints')?.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); await new Promise((r) => setTimeout(r, 100)); } };
  for (let n = 0; n < 30 * 240 && !f.done; n++) { const d = (o) => Math.hypot(o.x - f.pos.x, o.z - f.pos.z), live = f.units.filter((u) => !['dead', 'dying', 'spawn'].includes(u.state)).sort((x, y) => d(x.root.position) - d(y.root.position)), raid = f.A.id === 'raid';
    let to = (f.emberBy ?? live[0])?.root.position; if (raid && !live.length) to = f.ember.position; if (f.A.carrying) { const E = f.A.ember; to = { x: E.x + (f.pos.x - E.x) * 9 + 0.1, z: E.z + (f.pos.z - E.z) * 9 }; } wait -= dt;
    if (to) { f.ctl.yaw = Math.atan2(-(to.x - f.pos.x), -(to.z - f.pos.z)); if (d(to) > (live.length ? 1.8 : 0.5)) { f.pos.x -= Math.sin(f.ctl.yaw) * 3.6 * dt; f.pos.z -= Math.cos(f.ctl.yaw) * 3.6 * dt; } if (live.length && d(to) < 2.4 && wait <= 0) { f.strike(); wait = 0.45; } }
    for (const u of live) if (u.state === 'windup' && u.st > 0.3 && u.st < 0.34 && d(u.root.position) < 2.6) f.dodge();
    if (f.freezeCd <= 0 && live.some((u) => u.kind !== 'runner')) f.freeze(); if (!raid || sure) { f.hp = 100; f.A.forgiving = true; }   // the first fight only has to be won, not won well
    f.update(dt); if (n % 200 === 0) { await new Promise((r) => setTimeout(r)); if (!f.done) await clear(); } } return f.outcome; }, sure);
