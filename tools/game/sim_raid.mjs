// Echo Raids without drawing them: a seeded bot fights, its Echoes are recorded, then bots raid the camp they make.
//   node tools/game/sim_raid.mjs BASE record "seed:skill:arena ..."            one packed life per line (arena f1 | daily:<day>)
//   node tools/game/sim_raid.mjs BASE raid CAMP "seed:skill[:dash] ..."        raid that camp, SENTRIES=1 with its empty places filled; dash = go for the fire, ignore the guards
// skill as in sim_fight.mjs (0..1, -1 = walks at the nearest and mashes STRIKE).
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [base, mode, ...rest] = process.argv.slice(2), camp = mode === 'raid' ? rest[0] : '', runs = (mode === 'raid' ? rest[1] : rest[0]).split(' ');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
let bad = 0;
const one = async (r) => {
  const [seed, sk, ...x] = r.split(':'), p = await b.newPage({ viewport: { width: 390, height: 844 } });
  p.on('pageerror', (e) => { bad++; console.log('PAGE ERROR', e.message); }); await p.route('**/@vite/client', (q) => q.fulfill({ contentType: 'text/javascript', body: 'export const createHotContext = () => ({ accept() {}, prune() {}, dispose() {} }); export const updateStyle = () => {}; export const removeStyle = () => {}; export const injectQuery = (u) => u;' })); await p.goto(base + '/?blank');
  const out = await p.evaluate(async ({ seed, sk, extra, camp, full }) => {
    let s = seed * 7919 + 1; const rnd = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    let q = seed; const br = () => { q = (q * 16807 + 11) % 2147483647; return q / 2147483647; };
    const mash = sk < 0, skill = mash ? 0 : sk, dash = extra[0] === 'dash', dt = 1 / 60;
    const three = await import('/node_modules/.vite/deps/three.js'), { FightChapter } = await import('/src/fight/fight.ts'), { Terrain } = await import('/src/world/terrain.ts'), E = await import('/src/fight/echoes.ts');
    const T = await Terrain.load('valley'); let a;
    if (camp) a = new (await import('/src/fight/raidArena.ts')).RaidArena(T, E.unpack(camp), [], full ? (await import('/src/fight/raids.ts')).target(new URLSearchParams({ c: camp })).sentries : []);
    else if (extra[0] === 'daily') a = (await import('/src/fight/dailyArena.ts')).dailyArena(T, Number(extra[1])); else a = (await import('/src/fight/arena.ts')).valleyArena(T);
    const rec = camp ? null : new E.Recorder().watch(a), f = await FightChapter.load(a, () => 0);
    const pos = new three.Vector3(), ctl = { yaw: 0, pitch: 0 }; f.bind(pos, ctl, new three.PerspectiveCamera(), new three.Scene()); Math.random = rnd;
    const d = (o) => Math.hypot(o.x - pos.x, o.z - pos.z), seen = new Map(); let wait = 0, n = 0, hits = 0, hp = 100, drops = 0, took = 0, had = false;
    for (; n < 60 * 600 && !f.done; n++) {
      const live = f.units.filter((u) => !['dead', 'dying', 'spawn'].includes(u.state)).sort((x, y) => d(x.root.position) - d(y.root.position));
      const u = live[0]; let to = u?.root.position, fight = !!u; wait -= dt;
      if (camp) { const E0 = a.ember, L = Math.hypot(pos.x - E0.x, pos.z - E0.z) || 1;
        if (a.carrying) { to = { x: E0.x + (pos.x - E0.x) / L * 30, z: E0.z + (pos.z - E0.z) / L * 30 }; fight = false; }
        else if (dash || !u) { to = f.ember.position; fight = false; } }
      if (to) { const want = Math.atan2(-(to.x - pos.x), -(to.z - pos.z)); ctl.yaw += Math.atan2(Math.sin(want - ctl.yaw), Math.cos(want - ctl.yaw)) * (mash ? 0.15 : 0.04 + 0.16 * skill);
        if (d(to) > (fight ? 1.8 : 0.6)) { pos.x -= Math.sin(ctl.yaw) * 3.6 * dt; pos.z -= Math.cos(ctl.yaw) * 3.6 * dt; }
        if (u && d(u.root.position) < 2.4 && wait <= 0 && (fight || dash) && !a.carrying) { f.strike(); wait = mash ? 0.4 : 0.42 + (1 - skill) * 1.1; } }
      for (const w of live) { if (w.state !== 'windup') { seen.delete(w); continue; } if (!seen.has(w)) seen.set(w, br() < skill * 0.85); if (seen.get(w) && w.frozen <= 0 && w.st > 0.25 && d(w.root.position) < 2.6) { f.dodge(); seen.set(w, false); } }
      if (f.freezeCd <= 0 && br() < skill * 0.04 && live.length && d(u.root.position) < 6) f.freeze();
      if (f.hp <= 0 && f.rewindCharge && br() < 0.02 + skill * 0.1) f.rewind();
      f.update(dt); if (f.hp < hp) hits++; hp = f.hp;
      if (camp) { if (a.carrying && !had) took++; if (had && !a.carrying) drops++; had = a.carrying; }
      if (n % 1200 === 0) await new Promise((r) => setTimeout(r));
    }
    const o = { outcome: f.outcome || 'timeout', t: +(n / 60).toFixed(1), hits, freezes: f.freezes, rewinds: f.rewinds };
    if (camp) return { ...o, took, drops };
    const life = rec.life(); return { ...o, style: life && E.style(life).name, life };
  }, { seed: +seed, sk: +sk, extra: x, camp, full: !!process.env.SENTRIES });
  console.log(r, JSON.stringify(out)); await p.close();
};
const jobs = [...runs]; await Promise.all([0, 1, 2, 3].map(async () => { while (jobs.length) await one(jobs.shift()); }));
await b.close(); process.exit(bad ? 1 : 0);
