// The time-verb prototypes without drawing them (ideas thread 22 Dec): sim_fight.mjs's bot, plus the new verb.
//   node tools/game/sim_proto.mjs BASE return|sink "seed:skill:use|ignore[:f1] ..."
// skill as sim_fight.mjs (-1 = walks at the nearest and mashes STRIKE, never uses a power). use = presses the new verb as a
// person of that skill would; ignore = plays the same arena without it (return: the verb is switched off; sink: never AGEs).
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [base, proto, runs] = process.argv.slice(2);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
let bad = 0;
const one = async (r) => {
  const [seed, sk, mode = 'use', wv = 'brutes'] = r.split(':'); const p = await b.newPage({ viewport: { width: 390, height: 844 } });
  p.on('pageerror', (e) => { bad++; console.log('PAGE ERROR', e.message); });
  await p.route('**/@vite/client', (q) => q.fulfill({ contentType: 'text/javascript', body: 'export const createHotContext = () => ({ accept() {}, prune() {}, dispose() {} }); export const updateStyle = () => {}; export const removeStyle = () => {}; export const injectQuery = (u) => u;' }));
  await p.goto(base + '/?blank');
  const out = await p.evaluate(async ({ seed, sk, mode, wv, proto }) => {
    let s = seed * 7919 + 1; const rnd = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    let q = seed; const br = () => { q = (q * 16807 + 11) % 2147483647; return q / 2147483647; };
    const mash = sk < 0, skill = mash ? 0 : sk, use = mode === 'use' && !mash, dt = 1 / 60;
    const three = await import('/node_modules/.vite/deps/three.js'), { FightChapter } = await import('/src/fight/fight.ts'), { Terrain } = await import('/src/world/terrain.ts');
    const T = await Terrain.load('valley');
    const a = proto === 'return' ? (await import('/src/fight/proto_return.ts')).returnArena(T, { verb: use, waves: wv }) : (await import('/src/fight/proto_sink.ts')).sinkArena(T, { waves: wv });
    const f = await FightChapter.load(a, () => 0);
    const pos = new three.Vector3(), ctl = { yaw: 0, pitch: 0 }; f.bind(pos, ctl, new three.PerspectiveCamera(), new three.Scene()); Math.random = rnd;
    const d = (o) => Math.hypot(o.x - pos.x, o.z - pos.z), seen = new Map(); let wait = 0, n = 0, hits = 0, hp = 100, press = -1, lastBlow = null; const log = []; let lw = 0, ll = 0;
    for (; n < 60 * 600 && !f.done; n++) {
      const live = f.units.filter((u) => !['dead', 'dying', 'spawn'].includes(u.state)).sort((x, y) => d(x.root.position) - d(y.root.position));
      const u = f.emberBy ?? live[0], tgt = u?.root.position; wait -= dt;
      if (tgt) { const want = Math.atan2(-(tgt.x - pos.x), -(tgt.z - pos.z)); ctl.yaw += Math.atan2(Math.sin(want - ctl.yaw), Math.cos(want - ctl.yaw)) * (mash ? 0.15 : 0.04 + 0.16 * skill);
        const L = d(tgt); if (L > 1.8) { pos.x -= Math.sin(ctl.yaw) * 3.6 * dt; pos.z -= Math.cos(ctl.yaw) * 3.6 * dt; }
        if (L < 2.4 && wait <= 0) { f.strike(); wait = mash ? 0.4 : 0.42 + (1 - skill) * 1.1; } }
      for (const w of live) { if (w.state !== 'windup') { seen.delete(w); continue; } if (!seen.has(w)) seen.set(w, br() < skill * 0.85); if (seen.get(w) && w.frozen <= 0 && w.st > 0.25 && d(w.root.position) < 2.6) { f.dodge(); seen.set(w, false); } }
      if (!mash && f.freezeCd <= 0 && br() < skill * 0.04 && (live.length > 1 || live.some((u) => u.kind === 'brute' || u.kind === 'alpha'))) f.freeze();
      // the new verbs, as a person of this skill would use them
      if (use && proto === 'return') {
        if (a.blow && a.blow !== lastBlow) { lastBlow = a.blow; press = br() < 0.35 + 0.6 * skill ? f.t + 0.12 + (1 - skill) * 0.5 + br() * 0.12 : -1; }
        if (press > 0 && f.t >= press) { press = -1; f.rewind(); } }
      if (use && proto === 'sink' && a.cd <= 0) {
        // a brute walking at you: age the ground where it will stand when the crack gives (it walks ~2.3 m/s): lead it, by skill
        const h = live.find((x) => (x.kind === 'brute' || x.kind === 'alpha') && x.frozen <= 0 && !x.brain);
        if (h && br() < 0.05 + 0.25 * skill) { const L = d(h.root.position), want = 3.2 + 2.3 * 0.55 + (br() - 0.5) * 3 * (1 - skill); if (Math.abs(L - want) < 0.35) a.age(f); }
        else if (!h && skill > 0.4 && live.filter((x) => d(x.root.position) < 5.5 && d(x.root.position) > 2).length >= 3 && br() < 0.02 * skill) a.age(f); }
      if (f.hp <= 0 && f.rewindCharge && !mash && br() < 0.02 + skill * 0.1) f.rewind();
      f.update(dt); if (f.hp < hp - 0.5) hits++; hp = f.hp;
      if (f.wave !== lw || f.loops !== ll) { log.push(`${(n / 60).toFixed(0)}s w${f.wave} L${f.loops}`); lw = f.wave; ll = f.loops; }
      if (n % 1200 === 0) await new Promise((r) => setTimeout(r));
    }
    const o = { outcome: f.outcome || 'timeout', t: +(n / 60).toFixed(1), hits, kills: f.kills, freezes: f.freezes, rewinds: f.rewinds };
    if (proto === 'return') Object.assign(o, { blows: a.hitsTaken, returns: a.returns, late: a.late, net: Math.round(a.taken - a.sentBack), returnKills: a.returnKills });
    else Object.assign(o, { ages: a.ages, sunk: a.sunk, stumbled: a.stumbled, selfStuck: a.selfStuck, crackKills: a.crackKills });
    return { ...o, log: log.join(' ') };
  }, { seed: +seed, sk: +sk, mode, wv, proto });
  console.log(proto, r, JSON.stringify(out)); await p.close();
};
const jobs = runs.split(' '); await Promise.all([0, 1, 2].map(async () => { while (jobs.length) await one(jobs.shift()); }));
await b.close(); process.exit(bad ? 1 : 0);
