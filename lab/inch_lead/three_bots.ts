/* Robots play three-ball by the hundred: node /tmp/inch/three_bots.mjs 60 */
import { Solids } from '../../game/src/foot/solids'; import { Hands } from '../../game/src/inch/hands'; import { SPOTS } from '../../game/src/inch/map'; import { Thumbs } from '../../game/src/inch/thumbs'; import { ThreeBall } from '../../game/src/inch/three'; import { lasts } from '../../game/src/inch/lines_grey'; import { edges } from '../../game/src/inch/edges'; import { Robot, type Skill } from './robot';
declare const process: { argv: string[] };
const seeded = (a: number) => () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
export function play(skill: Skill, seed: number, rounds = 4, log = false) {
  const rnd = seeded(seed), solids = new Solids(); edges(solids, 'yard', 'S3'); const h = new Hands(solids), th = new Thumbs(), S = SPOTS.S3.you!; h.you = { x: S.x, y: 0, z: S.z }; h.yaw = Math.PI;
  const said: string[] = [], g = new ThreeBall(h, (l) => { said.push(l); if (log) console.log(g?.t?.toFixed(1), l); return lasts(l); }, rnd), bot = new Robot(skill, h, th, g, rnd), DT = 1 / 60, phases: Record<string, number> = {}, rs: { you: number; them: number; t: number }[] = []; let was = g.phase as string, t0 = 0, tried = 0;
  for (let i = 0; i < 60 * 420 && g.phase !== 'end'; i++) {
    bot.step(DT); const q = th.read(DT); h.yaw -= q.lx * bot.perPixel; for (const a of q.taps) h.tap(a); h.step(DT); g.step(DT); for (const e of h.ev) if (e.k === 'hit') tried++; h.ev = [];
    h.targets = g.bros.map((b) => ({ id: b.id, p: g.chest(b), r: 0.6 })); phases[g.phase] = (phases[g.phase] ?? 0) + DT; if (g.phase !== was) { if (log) console.log(g.t.toFixed(1), was, '->', g.phase); if (was === 'game') { rs.push({ you: g.you, them: g.them, t: g.t - t0 }); if (rs.length < rounds) g.ask(); else g.enough(); } if (g.phase === 'game') t0 = g.t; was = g.phase; }
  }
  return { g, rs, phases, said, hits: tried, stuck: g.phase !== 'end' };
}
const n = +(process.argv[2] ?? 60); if (process.argv[3] === 'log') play((process.argv[4] ?? 'usual') as Skill, +(process.argv[5] ?? 7), 3, true); else for (const s of ['new', 'usual', 'good'] as Skill[]) {
  const R = Array.from({ length: n }, (_, i) => play(s, i * 77 + 3)), av = (f: (r: (typeof R)[0]) => number) => (R.reduce((a, r) => a + f(r), 0) / n).toFixed(1), rounds = [0, 1, 2, 3].map((k) => { const L = R.map((r) => r.rs[k]).filter(Boolean); return `${Math.round(L.filter((q) => q.you > q.them).length / (L.length || 1) * 100)}% ${(L.reduce((a, q) => a + q.t, 0) / (L.length || 1)).toFixed(0)}s`; });
  console.log(s.padEnd(6), `stuck ${R.filter((r) => r.stuck).length}/${n}${[...new Set(R.filter((r) => r.stuck).map((r) => ' in ' + r.g.phase))]}`, `lesson ${av((r) => ['one', 'send', 'two', 'third', 'blind', 'glass', 'let'].reduce((a, p) => a + (r.phases[p] ?? 0), 0))}s`, `caught ${av((r) => r.g.caught)}`, `best row ${av((r) => r.g.best)}`, `rounds won, length: ${rounds.join(' | ')}`);
}
