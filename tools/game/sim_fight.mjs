// Play a fight without drawing it: a seeded bot of a given skill at 60 steps a second, as fast as the CPU goes.
//   node tools/game/sim_fight.mjs BASE_URL arena(f1|highward|daily[:day]|b1[:echoes]) "seed:skill seed:skill ..."
// skill -1 = only ever walks at the nearest and mashes STRIKE. skill 0..1 = how often the bot reacts to a wind-up, how quickly it strikes, whether it uses its powers.
// Prints one line per run: outcome, loops, seconds, plus a hash of the whole run (same code + same seed = same hash).
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [base, arena, runs] = process.argv.slice(2);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
let bad = 0;
await Promise.all(runs.split(' ').map(async (r) => {
  const [seed, sk] = r.split(':').map(Number), mash = sk < 0, skill = mash ? 0 : sk; const p = await b.newPage({ viewport: { width: 390, height: 844 } });
  p.on('pageerror', (e) => { bad++; console.log('PAGE ERROR', e.message); });
  await p.goto(base + '/?blank'); 
  const out = await p.evaluate(async ({ seed, skill, arena, mash }) => {
    let s = seed * 7919 + 1; const rnd = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const { FightChapter } = await import('/src/fight/fight.ts'); const { Terrain } = await import('/src/world/terrain.ts');
    const three = await import('/node_modules/.vite/deps/three.js').catch(() => null); if (!three) return { err: 'three' };
    let a, t; const ar = await import('/src/fight/arena.ts').catch(() => null);
    if (arena === 'f1') { t = await Terrain.load('valley'); a = ar ? ar.valleyArena(t) : t; }
    else if (arena.startsWith('daily')) { t = await Terrain.load('valley'); const D = await import('/src/fight/daily.ts'); a = (await import('/src/fight/dailyArena.ts')).dailyArena(t, Number(arena.split(':')[1] ?? D.runDay)); }
    else if (arena.startsWith('b1')) { t = await Terrain.load('valley'); const B = await import('/src/fight/battleArena.ts'), R = await import('/src/fight/raids.ts'); a = new B.BattleArena(t, (await import('/src/fight/crowdStandin.ts')).noCrowd(), R.PRACTICE.flatMap((c) => c.guards.map((g) => g.life)).slice(0, Number(arena.split(':')[1] ?? 3)), { cap: 60 }); }
    else a = (await import('/src/fight/highwardArena.ts')).testArena();
    const f = await FightChapter.load(a, () => 0); 
    // the crowd and the boss stream in while the fight runs; this clock runs far faster than the network, so wait for them or a wave stands still for minutes that no player would see
    for (let k = 0; k < 600 && !(a.files ?? []).every((x) => f.has(x)); k++) await new Promise((r) => setTimeout(r, 100));
    let done = null; addEventListener('tw:complete', (e) => { done = e.detail; });
    const pos = new three.Vector3(), ctl = { yaw: 0, pitch: 0 }, cam = new three.PerspectiveCamera(); let bot = seed; const br = () => { bot = (bot * 16807 + 11) % 2147483647; return bot / 2147483647; };
    f.bind(pos, ctl, cam, new three.Scene()); Math.random = rnd;
    let h = 0, wait = 0, n = 0; const log = []; const seen = new Map(); let lw = 0, ll = 0; const dt = 1 / 60;
    for (; n < 60 * 600 && !f.done; n++) {
      // the bot
      const live = f.units.filter((u) => !['dead', 'dying', 'spawn'].includes(u.state)); const d = (o) => Math.hypot(o.x - pos.x, o.z - pos.z);
      live.sort((x, y) => d(x.root.position) - d(y.root.position)); const goal = f.A?.botGoal?.(f);
      const u = f.emberBy ?? live[0]; const tgt = goal?.at ?? u?.root.position; wait -= dt;
      if (tgt) { const want = Math.atan2(-(tgt.x - pos.x), -(tgt.z - pos.z)); ctl.yaw += Math.atan2(Math.sin(want - ctl.yaw), Math.cos(want - ctl.yaw)) * (mash ? 0.15 : 0.04 + 0.16 * skill);
        const L = d(tgt); if (L > 1.8) { pos.x -= Math.sin(ctl.yaw) * 3.6 * dt; pos.z -= Math.cos(ctl.yaw) * 3.6 * dt; }
        if (L < 2.4 && wait <= 0 && (mash || !goal?.noStrike)) { f.strike(); wait = mash ? 0.4 : 0.42 + (1 - skill) * 1.1; } }
      for (const w of live) { if (w.state !== 'windup') { seen.delete(w); continue; } if (!seen.has(w)) seen.set(w, br() < skill * 0.85); if (seen.get(w) && w.frozen <= 0 && w.st > 0.25 && d(w.root.position) < 2.6) { f.dodge(); seen.set(w, false); } }
      if (goal?.dodge && !goal.key.rolled) { goal.key.rolled = true; if (!mash && br() < 0.25 + skill * 0.7) f.dodge(); }
      if (f.freezeCd <= 0 && br() < (goal?.now ? 0.004 : 0) + skill * 0.04 && (goal?.freeze ?? (live.length > 1 || live.some((u) => u.kind === 'brute' || u.kind === 'alpha')))) f.freeze();
      if (f.hp <= 0 && f.rewindCharge && br() < 0.02 + skill * 0.1) f.rewind();
      if (!mash) a.bot?.(f, skill, br);
      f.update(dt); h = (Math.imul(h, 31) + Math.round(pos.x * 1000) + Math.round(pos.z * 1000) * 7 + Math.round(f.hp * 10) + f.units.length) | 0;
      if (f.wave !== lw || f.loops !== ll) { log.push(`${(n / 60).toFixed(0)}s w${f.wave} loops${f.loops}${f.A?.foeHp !== undefined && f.wave === 4 ? ' foe' + f.A.foeHp : ''}`); lw = f.wave; ll = f.loops; }
      if (n % 1200 === 0) await new Promise((r) => setTimeout(r));
    }
    return { outcome: f.outcome || 'timeout', t: (n / 60).toFixed(1), kills: f.kills, freezes: f.freezes, rewinds: f.rewinds, hash: h, log: log.join(', ') };
  }, { seed, skill, arena, mash });
  console.log(`seed ${seed} skill ${sk}`, JSON.stringify(out)); await p.close();
}));
await b.close(); process.exit(bad ? 1 : 0);
