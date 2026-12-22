// Step the Highward deck fight by hand (no wall clock) with the play-test bot and photograph its beats at phone size.
//   node tools/game/film_deck.mjs OUT_DIR "wave:seconds,wave:seconds,..." [extra query]     (vite dev server on 5173)
// 'wave:seconds' = seconds of play after that wave starts; 'end:seconds' = after the last blow.
import { createRequire } from 'module'; import { mkdirSync } from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [out, beats, extra = ''] = process.argv.slice(2); mkdirSync(out, { recursive: true });
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const land = /land/.test(extra); const p = await b.newPage({ viewport: land ? { width: 844, height: 390 } : { width: 390, height: 844 } }); const errs = []; p.on('pageerror', (e) => { errs.push(e.message); console.log('ERR', e.message); });
await p.addInitScript(() => { window.__manual = false; });
await p.goto('http://localhost:5173/?view=highward&nointro&nostory&fight&q=0.4' + extra);
await p.waitForFunction(() => window.__ready && window.__deck, null, { timeout: 100000 }); await p.evaluate(() => { window.__manual = true; });
await p.evaluate(() => { document.getElementById('hints')?.remove(); window.__log = [];
  // same bot as sim_fight.mjs, skill 0.8, driving the real scene; the view's own move() stays idle
  window.__play = (secs) => { const f = window.__f1, a = window.__deck, pos = f.pos, ctl = f.ctl, dt = 1 / 30;
    for (let n = 0; n < secs * 30; n++) { if (!f.done && f.started) { const live = f.units.filter((u) => !['dead', 'dying', 'spawn'].includes(u.state)), d = (o) => Math.hypot(o.x - pos.x, o.z - pos.z); live.sort((x, y) => d(x.root.position) - d(y.root.position));
        const g = a.botGoal(f), t = g?.at ?? live[0]?.root.position; window.__w = (window.__w ?? 0) - dt;
        if (t) { const w = Math.atan2(-(t.x - pos.x), -(t.z - pos.z)); ctl.yaw += Math.atan2(Math.sin(w - ctl.yaw), Math.cos(w - ctl.yaw)) * 0.3; if (d(t) > 1.8) { pos.x -= Math.sin(ctl.yaw) * 3.6 * dt; pos.z -= Math.cos(ctl.yaw) * 3.6 * dt; } if (d(t) < 2.4 && window.__w <= 0 && !g?.noStrike) { f.strike(); window.__w = 0.5; } }
        for (const w of live) if (w.state === 'windup' && w.frozen <= 0 && w.st > 0.3 && d(w.root.position) < 2.6 && Math.random() < 0.3) f.dodge();
        if (g?.dodge) f.dodge(); if (f.freezeCd <= 0 && (g?.freeze ? a.tramY < 13 || a.tram === 'held' : live.length > 1 && Math.random() < 0.05 && a.tram !== 'held')) f.freeze(); if (f.hp <= 0 && f.rewindCharge) f.rewind(); }
      f.update(dt); } for (let k = 0; k < 3; k++) window.__frame.update(1 / 30); }; window.__jump = null; });
await p.waitForFunction(() => window.__f1.has('t_man6.glb') && window.__f1.has('t_woman4.glb') && window.__deck.o.ready('tram') && window.__deck.o.ready('bridge'), null, { timeout: 60000 });
for (const bt of beats.split(',')) { const [w, s] = bt.split(':');
  // jump straight to the wave (everything streamed in first), then play into it
  const ok = await p.evaluate(async ([w, s]) => { const f = window.__f1, a = window.__deck; const n = w === 'end' ? 4 : +w; if (!f.started) { for (let k = 0; k < 90; k++) f.update(1 / 30); }
    if (f.wave !== n) { f.between = -1; f.startWave(n, false); } if (w === 'end' && !f.done) { window.__play(3.5); a.foeHp = 1; a.phase = 3; for (let k = 0; k < 40 && !f.done; k++) window.__play(1); }
    if (w === 'end') { for (let k = 0; k < +s * 30; k++) window.__frame.update(1 / 30); } else while (f.waveT < +s - 0.1 && !f.done && f.wave === n) window.__play(Math.min(1, +s - f.waveT));
    window.__frame.render(); return { wave: f.wave, t: f.waveT.toFixed(1), hp: f.hp, units: f.units.map((u) => u.state).join(), tram: a.tram, y: a.tramY.toFixed(1), foe: a.foe + a.foeHp, loops: f.loops }; }, [w, s]);
  await p.waitForTimeout(700); await p.screenshot({ path: `${out}/${w}_${s}.jpg`, type: 'jpeg', quality: 85, timeout: 60000 }); console.log(bt, JSON.stringify(ok)); }
await b.close(); process.exit(errs.length ? 1 : 0);
