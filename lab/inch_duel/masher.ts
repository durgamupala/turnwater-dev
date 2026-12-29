// One trick only: both thumbs down, hold, flick, repeat. Never walks, never looks. node --no-warnings masher.ts [n]
import { rngOf } from '../../game/src/inch/duel/rules.ts';
import { LEVELS, SKILLS } from '../../game/src/inch/duel/levels.ts';
import { Match } from '../../game/src/inch/duel/match.ts';
import { Bot } from '../../game/src/inch/duel/bots.ts';
const n = +(process.argv[2] ?? 100), only = process.argv[3];
export function masher(id: string, hold: number, how: string, seed: number) {
  const L = LEVELS[id], m = new Match(L, seed), r = rngOf(seed * 7 + 1);
  for (;;) { const d = m.duel, bots: Bot[] = [];
    d.sides.forEach((s, si) => s.bodies.forEach((q, bi) => { if (si || bi) bots.push(new Bot(d, si as 0 | 1, bi, q.spec.ai!, 'thinker', r)); }));
    let k = 0; const cyc = Math.round((hold + 0.3) * 30), up = Math.round(hold * 30);
    while (!d.over) { d.ev.length = 0; const hs = d.sides[0].bodies[0].hands.length, c = k % cyc;
      if (c === 0) for (let h = 0; h < hs; h++) d.cmd(0, 0, { c: 'shut', h });
      if (c === up) for (let h = 0; h < hs; h++) d.cmd(0, 0, d.sides[0].bodies[0].hands[h].thing ? { c: 'send', h, dir: how === 'out' ? (h ? 1 : -1) : how === 'rand' ? Math.floor(r() * 3) - 1 : 0 } : { c: 'open', h });
      k++; for (const x of bots) x.step(); d.step(); }
    if (m.close()) break; m.next(); }
  return m.winner === 0;
}
for (const id of Object.keys(LEVELS)) { if (only && !only.split(',').includes(id)) continue; const out: string[] = []; for (const how of ['out', 'up', 'rand']) for (const h of [0.5, 1, 1.6, 2.3]) { let w = 0; for (let i = 1; i <= n; i++) if (masher(id, h, how, i * 13)) w++; out.push(`${how}${h}:${String(Math.round(w / n * 100)).padStart(3)}`); } console.log(id.padEnd(7), out.join(' ')); }
