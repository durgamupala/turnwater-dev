// The Highward fight must never wait for a download: play it with the tram, bridge, crowd and Unturner files hanging, missing, or landing in the middle of their wave.
//   node tools/game/test_stream.mjs [hang|missing|late ...] [shots=DIR]     (vite dev server on 5173; one browser per case, run at most two at once)
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
const args = process.argv.slice(2), out = args.find((a) => a.startsWith('shots='))?.slice(6), cases = args.filter((a) => !a.startsWith('shots=')); let bad = 0;
const HELD = /skytram|glass_bridge|bridge_lite|t_man6\.glb|t_woman\d\.glb/;
for (const how of cases.length ? cases : ['hang', 'missing', 'late']) {
  const ok = (c, t) => { if (!c) bad++; console.log(how, c ? 'ok  ' : 'FAIL', t); };
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage({ viewport: { width: 390, height: 844 } }); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
  const held = []; let seen = 0; await p.route(HELD, (r) => { seen++; if (how === 'missing') return r.fulfill({ status: 404, body: '' }); held.push(r); });
  await p.addInitScript(() => { window.__manual = false; });
  await p.goto('http://localhost:5173/?view=highward&nointro&nostory&fight&q=0.4'); await p.waitForFunction(() => window.__ready && window.__deck, null, { timeout: 100000 });
  const shot = async (n) => { if (!out) return; await p.evaluate(() => { window.__frame.update(1 / 60); window.__frame.render(); }); await p.waitForTimeout(400); await p.screenshot({ path: `${out}/${how}_${n}.jpg`, type: 'jpeg', quality: 85, timeout: 60000 }); };
  // clear the wave at once and count the fight's own seconds to the next one
  const next = () => p.evaluate(() => { const f = window.__f1, w = f.wave; let s = 0; for (; f.wave === w && s < 60; s += 1 / 30) { f.hp = 100; for (const u of f.units) if (!['dead', 'dying', 'spawn'].includes(u.state)) f.kill(u, true, false); if (window.__deck.tram === 'held' || window.__deck.tram === 'fall') { f.freezeCd = 0; f.freeze(); } if (window.__deck.tram === 'clear') f.freeze(); f.update(1 / 30); } return { wave: f.wave, s: +s.toFixed(1) }; });
  await p.evaluate(() => { window.__manual = true; document.getElementById('hints')?.remove(); const f = window.__f1; for (let k = 0; k < 200 && !f.started; k++) f.update(1 / 30); f.startWave(2, false); });
  const last = await p.evaluate(() => Math.max(...window.__deck.waves[1].map((s) => s.at)));
  const to3 = await next(); ok(to3.wave === 3 && to3.s < last + 5, `tram wave starts ${(to3.s - last).toFixed(1)} s after wave 2's last Hollow arrives`);
  await p.evaluate(() => { const f = window.__f1; for (let k = 0; k < 60; k++) f.update(1 / 30); window.__frame.update(1 / 30); });
  const w3 = await p.evaluate(() => { const a = window.__deck; return { crowd: a.crowd.length, tram: a.tram, node: !!a.tramNode?.visible && a.tramNode.children.length }; });
  ok(w3.crowd >= 7 && w3.tram === 'fall' && w3.node === 1, `a tram falls on a crowd ${JSON.stringify(w3)}`); await shot('tram');
  if (how === 'late') { await Promise.all(held.splice(0).map((r) => r.continue())); await p.waitForFunction(() => window.__streamed(), null, { timeout: 60000 });
    const n = await p.evaluate(() => { window.__frame.update(1 / 30); let lod = 0; window.__deck.tramNode.traverse((o) => { if (o.isLOD) lod++; }); return [window.__deck.tramNode.children.length, lod > 0]; }); ok(n[0] === 1 && n[1], 'the real cabin takes over in mid-fall'); await shot('swapped'); }
  const to4 = await next(); ok(to4.wave === 4, `the bridge duel starts (${to4.s} s of play)`);
  const w4 = await p.evaluate(() => { const f = window.__f1, a = window.__deck; for (let k = 0; k < 75; k++) f.update(1 / 30); window.__frame.update(1 / 30); return { foe: a.foe, body: !!a.foeUnit?.root.visible }; }); ok(w4.body, `he is there ${JSON.stringify(w4)}`); await shot('bridge');
  await p.evaluate(() => { const f = window.__f1, a = window.__deck; a.foeHp = 1; a.phase = 3; a.foe = 'open'; a.ft = 0; f.units.forEach((u) => { u.hp = 0; }); f.hp = 100; const u = a.foeUnit.root.position; f.pos.x = u.x - 1.5; f.pos.z = u.z; f.ctl.yaw = -Math.PI / 2; f.strike(); for (let k = 0; k < 20; k++) f.update(1 / 60); });
  ok(await p.evaluate(() => window.__f1.done), 'the last blow ends the fight'); ok(seen >= 6, `${seen} files were held back`); ok(!errs.length, 'no page errors ' + errs.join(' | ')); await b.close();
}
process.exit(bad ? 1 : 0);
