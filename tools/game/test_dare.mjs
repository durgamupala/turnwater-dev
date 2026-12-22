// The dare on every won fight's end card (f1, daily, Highward), on a small phone, a normal one and one held sideways: there, whole, on the screen, and
// it hands over a link that opens your camp. A lost fight has none.   node tools/game/test_dare.mjs   (dev server; SHOTS=dir keeps pictures)
import { BASE, b, bad, ok } from './raid_players.mjs';
const SHOTS = process.env.SHOTS;
for (const [w, h] of [[375, 667], [390, 844], [844, 390]]) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true, isMobile: true }), p = await c.newPage(); p.on('pageerror', (e) => ok('no page errors', false, e.message));
  await p.addInitScript(() => { navigator.share = async (d) => { window.__shared = d; }; });
  // the cards alone, over the light timeline view: the fights themselves are played by the other tests
  for (const [id, outcome] of [['f1', 'kept-0-98-3'], ['daily', 'kept-1-108'], ['highward', 'kept-2-125'], ['daily', 'lost-3-60']]) {
    await p.goto(`${BASE}/?s=timeline`); await p.evaluate(async () => { const X = await import('/src/fight/raids.ts'), r = X.raids(); r.roster = X.PRACTICE[2].guards.map((g, i) => ({ id: i + 1, life: g.life, level: 1 })); r.guard = r.roster.map((e) => e.id); localStorage.setItem('tw.raids', JSON.stringify(r)); });
    await p.waitForFunction(() => window.__ready, null, { timeout: 60000 });
    await p.evaluate(async ({ id, outcome }) => { const { current } = await import('/src/fight/learn.ts'), X = await import('/src/fight/raids.ts'); current.rec = { life: () => X.PRACTICE[4].guards[0].life }; dispatchEvent(new CustomEvent('tw:complete', { detail: { id, outcome } })); }, { id, outcome });
    await p.waitForSelector('#flEnd .b'); await p.waitForTimeout(1500); const won = outcome.startsWith('kept'), name = `${w}x${h} ${id} ${won ? 'won' : 'lost'}`;
    if (SHOTS) await p.screenshot({ path: `${SHOTS}/dare_${w}_${id}_${won ? 'won' : 'lost'}.jpg`, type: 'jpeg', timeout: 60000 });
    if (!won) { ok(`${name}: no dare`, !(await p.$('.dr'))); continue; }
    const off = await p.evaluate(() => [...document.querySelectorAll('#flEnd h2, #flEnd .ec, #flEnd .b a, #flEnd .b button')].filter((e) => { const r = e.getBoundingClientRect(); return r.top < 0 || r.bottom > innerHeight; }).map((e) => e.textContent)); ok(`${name}: everything is on the screen`, !off.length, off.join(' | '));
    await p.tap('.dr'); const link = await p.evaluate(async () => { const X = await import('/src/fight/raids.ts'), u = new URL(window.__shared?.url ?? location.href); return { url: u.search, camp: X.target(u.searchParams)?.kind, n: X.target(u.searchParams)?.camp.guards.length }; }); ok(`${name}: the link opens your camp`, link.camp === 'friend' && link.n === 3, link.url.slice(0, 40));
  }
  await c.close();
}
await b.close(); process.exit(bad ? 1 : 0);
