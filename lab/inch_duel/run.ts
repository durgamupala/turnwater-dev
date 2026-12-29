import { Duel, rngOf, TUNE, type Level } from '../../game/src/inch/duel/rules.ts';
import { LEVELS, SKILLS } from '../../game/src/inch/duel/levels.ts';
import { Match, easier } from '../../game/src/inch/duel/match.ts';
import { Bot, type Style } from '../../game/src/inch/duel/bots.ts';
type P = [string, Style];
export function play(level: Level, a: P, b: P | null, seed: number) {
  const m = new Match(level, seed), r = rngOf(seed * 7 + 1); let changes = 0, catches = 0, sends = 0, rally = 0, full = 0, secs = 0; const kinds: Record<string, number> = {}, why: Record<string, number> = {};
  for (;;) { const d = m.duel, bots: Bot[] = [];
    d.sides.forEach((s, si) => s.bodies.forEach((q, bi) => { const p = si === 0 ? (q.spec.ai ? null : a) : b; bots.push(new Bot(d, si as 0 | 1, bi, p ? SKILLS[p[0]] : q.spec.ai!, p ? p[1] : 'thinker', r)); }));
    let lead = 0; while (!d.over) { d.ev.length = 0; for (const x of (Math.round(d.t * 30) % 2 ? bots : [...bots].reverse())) x.step(); d.step();
      for (const e of d.ev) { if (e.e === 'catch') { catches++; rally = Math.max(rally, e.n!); } if (e.e === 'send') sends++; if (e.e === 'land') { kinds[e.kind!] = (kinds[e.kind!] ?? 0) + 1; why[e.side + e.why!] = (why[e.side + e.why!] ?? 0) + 1; } }
      const l = Math.sign(d.free(0) - d.free(1)); if (l && l !== lead) { if (lead) changes++; lead = l; } }
    secs += d.t; if (d.how === 'full') full++; if (m.close()) break; m.next(); }
  return { w: m.winner, how: full, t: secs, rounds: m.round, changes, catches, sends, rally, kinds, why };
}
export function many(name: string, level: Level, a: P, b: P | null, n = 140) {
  let w = 0, l = 0, t = 0, ch = 0, ca = 0, se = 0, full = 0, ra = 0, third = 0; const ts: number[] = [];
  for (let i = 1; i <= n; i++) { const r = play(level, a, b, i * 13); if (r.w === 0) w++; if (r.w === 1) l++; t += r.t; ts.push(r.t); ch += r.changes; ca += r.catches; se += r.sends; ra += r.rally; full += r.how / r.rounds; third += r.rounds === 3 ? 1 : 0; }
  ts.sort((x, y) => x - y); const f = (x: number) => (x / n).toFixed(1);
  console.log(name.padEnd(34), 'win', String(Math.round(w / n * 100)).padStart(3), 'lose', String(Math.round(l / n * 100)).padStart(3), 'secs', ts[n >> 1].toFixed(0).padStart(4), 'full', Math.round(full / n * 100) + '%', 'third round', Math.round(third / n * 100) + '%', 'lead changes', f(ch), 'sends', f(se), 'catches', f(ca), 'longest rally', f(ra));
  return w / n;
}
for (const l of Object.values(LEVELS)) l.sides[1].bodies.forEach((b) => { if (!b.ai) console.log('NO AI', l.id, b); });
if (process.argv[1]?.endsWith('run.ts')) {
  const E = LEVELS.B3, plain: Level = { ...LEVELS.B1, sides: [LEVELS.B1.sides[0], { bodies: [{ name: 'x' }], deck: LEVELS.B1.sides[0].deck }] };
  const part = process.argv[2] ?? 'all'; if (part === 'plain' || part === 'all') {
  console.log('MIRROR, plain ground'); for (const k of Object.keys(SKILLS)) many(k + ' v ' + k, plain, [k, 'thinker'], [k, 'thinker']);
  many('strong v fair', plain, ['strong', 'thinker'], ['fair', 'thinker']); many('fair v gentle', plain, ['fair', 'thinker'], ['gentle', 'thinker']); many('best v gentle', plain, ['best', 'thinker'], ['gentle', 'thinker']);
  console.log('ONE-TRICK players (strong hands) v strong thinker'); for (const s of ['spam', 'turtle', 'edge', 'lefty', 'heavy', 'random', 'idle'] as Style[]) many(s, plain, ['strong', s], ['strong', 'thinker']);
  }
  if (part !== 'plain') { console.log('STORY BATTLES'); for (const id of Object.keys(LEVELS).filter((x) => part === 'all' || part.split(',').includes(x))) for (const k of ['gentle', 'fair', 'strong']) many(id + ' ' + k, LEVELS[id], [k, 'thinker'], null, 120); if (part !== 'plain') for (const id of Object.keys(LEVELS).filter((x) => part === 'all' || part.split(',').includes(x))) many(id + ' gentle, lost twice before', easier(LEVELS[id], 2), ['gentle', 'thinker'], null, 100);
  for (const id of Object.keys(LEVELS).filter((x) => part === 'all' || part.split(',').includes(x))) { many(id + ' idle', LEVELS[id], ['fair', 'idle'], null, 30); many(id + ' random', LEVELS[id], ['fair', 'random'], null, 40); }
  }
}
