// The echo_social prototypes without drawing them (ideas thread): a friend's recorded run inside your fight.
//   node tools/game/sim_social.mjs BASE friend OUT.json "seed:skill"           play f1 and keep the run a friend link would carry
//   node tools/game/sim_social.mjs BASE base|lifeline|tag FRIEND.json "seed:skill[:ig] ..."   ig = the bot ignores the new verb
// skill as in sim_fight.mjs (0..1, -1 = walks at the nearest and mashes STRIKE). Lifeline: the bot goes for the Hunters first. Tag: it tags out of a blow it sees coming, or when low and crowded.
import { createRequire } from 'module';
import { readFileSync, writeFileSync } from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [base, mode, file, runs] = process.argv.slice(2);
const friend = mode === 'friend' ? null : JSON.parse(readFileSync(file, 'utf8'));
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
let bad = 0;
const one = async (r) => {
  const [seed, sk, x] = r.split(':'), p = await b.newPage({ viewport: { width: 390, height: 844 } });
  p.on('pageerror', (e) => { bad++; console.log('PAGE ERROR', e.message); });
  await p.route('**/@vite/client', (q) => q.fulfill({ contentType: 'text/javascript', body: 'export const createHotContext = () => ({ accept() {}, prune() {}, dispose() {} }); export const updateStyle = () => {}; export const removeStyle = () => {}; export const injectQuery = (u) => u;' }));
  await p.goto(base + '/?blank');
  const out = await p.evaluate(async ({ seed, sk, ig, mode, friend }) => {
    let s = seed * 7919 + 1; const rnd = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    let q = seed; const br = () => { q = (q * 16807 + 11) % 2147483647; return q / 2147483647; };
    const mash = sk < 0, skill = mash ? 0 : sk, dt = 1 / 60;
    const three = await import('/node_modules/.vite/deps/three.js'), { FightChapter } = await import('/src/fight/fight.ts'), { Terrain } = await import('/src/world/terrain.ts');
    const T = await Terrain.load('valley'); let a, rec = null;
    if (mode === 'lifeline') a = (await import('/src/fight/proto_lifeline.ts')).lifelineArena(T, friend);
    else if (mode === 'tag') a = (await import('/src/fight/proto_tag.ts')).tagArena(T, friend);
    else { a = (await import('/src/fight/arena.ts')).valleyArena(T); if (mode === 'friend') rec = (await import('/src/fight/proto_friend.ts')).recordFriend(a); }
    const f = await FightChapter.load(a, () => 0);
    const pos = new three.Vector3(), ctl = { yaw: 0, pitch: 0 }; f.bind(pos, ctl, new three.PerspectiveCamera(), new three.Scene()); Math.random = rnd;
    const d = (o) => Math.hypot(o.x - pos.x, o.z - pos.z), seen = new Map(); let wait = 0, n = 0, hits = 0, hp = 100, tagSeen = new Set();
    for (; n < 60 * 600 && !f.done; n++) {
      const hunt = new Set(a.hunters ?? []);
      let live = f.units.filter((u) => !['dead', 'dying', 'spawn'].includes(u.state)).sort((x, y) => d(x.root.position) - d(y.root.position));
      if (mode === 'lifeline' && !mash) { const h = live.filter((u) => hunt.has(u)), o = live.filter((u) => !hunt.has(u)); live = ig ? o : [...h, ...o]; }
      const u = f.emberBy ?? live[0], to = u?.root.position; wait -= dt;
      if (to) { const want = Math.atan2(-(to.x - pos.x), -(to.z - pos.z)); ctl.yaw += Math.atan2(Math.sin(want - ctl.yaw), Math.cos(want - ctl.yaw)) * (mash ? 0.15 : 0.04 + 0.16 * skill);
        if (d(to) > 1.8) { pos.x -= Math.sin(ctl.yaw) * 3.6 * dt; pos.z -= Math.cos(ctl.yaw) * 3.6 * dt; }
        if (d(to) < 2.4 && wait <= 0) { f.strike(); wait = mash ? 0.4 : 0.42 + (1 - skill) * 1.1; } }
      const threats = live.filter((w) => w.state === 'windup' && w.aimP !== false && w.frozen <= 0 && d(w.root.position) < 2.6);
      // tag: out of a blow it sees coming (instead of a dodge), or when low and crowded
      if (mode === 'tag' && !mash && !ig && a.ready(f)) { const fresh = threats.filter((w) => !tagSeen.has(w)); for (const w of fresh) tagSeen.add(w);
        const crowd = live.filter((w) => d(w.root.position) < 3).length;
        if ((fresh.length && br() < skill * 0.85 && (fresh.length > 1 || f.hp < 50 || br() < 0.5)) || (f.hp < 45 && crowd >= 2 && br() < skill * 0.05)) { a.tag(f); for (const w of threats) seen.set(w, false); } }
      for (const w of live) { if (w.state !== 'windup') { seen.delete(w); tagSeen.delete(w); continue; } if (!seen.has(w)) seen.set(w, br() < skill * 0.85); if (seen.get(w) && w.frozen <= 0 && w.st > 0.25 && d(w.root.position) < 2.6) { f.dodge(); seen.set(w, false); } }
      if (f.freezeCd <= 0 && br() < skill * 0.04 && live.length && d(live[0].root.position) < 6) f.freeze();
      if (f.hp <= 0 && f.rewindCharge && br() < 0.02 + skill * 0.1) f.rewind();
      f.update(dt); if (f.hp < hp) hits++; hp = f.hp;
      if (n % 1200 === 0) await new Promise((r) => setTimeout(r));
    }
    const o = { outcome: f.outcome || 'timeout', t: +(n / 60).toFixed(1), hits, loops: f.loops, kills: f.kills, ...(a.stats ?? {}) };
    if (rec) { const run = rec.run(); o.fell = run.fell && { wave: run.fell.wave, n: run.fell.poses.length, end: run.fell.poses.at(-1).t }; o.waves = Object.fromEntries(Object.entries(run.waves).map(([k, v]) => [k, v.length])); o.run = run; }
    return o;
  }, { seed: +seed, sk: +sk, ig: x === 'ig', mode, friend });
  if (out.run) { writeFileSync(file, JSON.stringify(out.run)); delete out.run; }
  console.log(r, JSON.stringify(out)); await p.close();
};
const jobs = runs.split(' '); await Promise.all([0, 1].map(async () => { while (jobs.length) await one(jobs.shift()); }));
await b.close(); process.exit(bad ? 1 : 0);
