// node --experimental-strip-types lab/noonfall/bots.ts [seeds]
import { Sim, GW, GH, X0, Y0, ARMY, elMaxAt, elMinAt, rng } from './sim.ts';
const D = Math.PI / 180, cotd = (e: number) => 1 / Math.tan(e * D);
export type Bot = (s: Sim) => void;
export function idle(): Bot { return () => {}; }
/** Drags about without looking. */
export function random(seed: number): Bot { const r = rng(seed + 9), P = () => { const q = r(); return q; }; let next = .8; return s => { if (s.t > next) { next = s.t + .6 + P() * 2.5; s.release(); s.grab(); s.drag((P() * 2 - 1) * 60, (P() * 2 - 1) * 60); } }; }
/** Which sun carries the men who are safe now furthest, without burning them on the way? */
export function plan(s: Sim, mask: Float32Array<ArrayBuffer>): { a: number; cot: number; v: number } {
  let best = { a: s.a, cot: s.cot, v: -1e9 }; const pts: number[] = []; for (let i = 0; i < ARMY; i += 24) if (!s.state[i]) pts.push(s.px[i], s.py[i]);
  const tmp = s;
  const lo = elMinAt(s.t + 2), hi = elMaxAt(s.t + 2);
  for (let ai = -6; ai <= 6; ai++) for (let ei = 0; ei < 4; ei++) {
    const a = ai * 9 * D, cot = cotd(lo + .5 + (hi - lo - 1) * ei / 3.4), keep = tmp.mask; s.shade(a, cot, mask, null); tmp.mask = mask; s.flow(mask);
    let v = 0; for (let i = 0; i < pts.length; i += 2) { const sh = s.shaded(pts[i], pts[i + 1]) > .5; v -= Math.min(2600, s.value(pts[i], pts[i + 1])) + (sh ? 0 : 160); }
    v = v / pts.length * 2 - Math.abs(a - s.a) * 40; tmp.mask = keep; if (v > best.v) best = { a, cot, v };
  }
  s.flow(); return best;
}
/** Skilled: finds the next link, waits until the men have gathered where the swing will not burn them, then goes. */
export function skilled(): Bot {
  const mask = new Float32Array(GW * GH); let g = { a: 0, cot: 1, v: 0 }, next = .4, go = false, since = 0;
  return s => {
    if (s.t < .4 || s.over) return;
    if (s.t > next) { next = s.t + (s.t < 3 ? 3 : 1); const p = plan(s, mask); if (Math.abs(p.a - s.a) > .05 || Math.abs(p.cot - s.cot) > .2) { if (Math.abs(p.a - g.a) > .1) since = s.t; g = p; }
      const keep = s.mask; let worst = 0, n = 0; s.mask = mask;
      for (const u of [.2, .4, .6, .8, 1]) { s.shade(s.a + (g.a - s.a) * u, s.cot + (g.cot - s.cot) * u, mask, null); let l = 0; n = 0; for (let i = 0; i < ARMY; i += 12) if (!s.state[i]) { n++; if (s.shaded(s.px[i], s.py[i]) < .5) l++; } worst = Math.max(worst, l / n); }
      s.mask = keep; go = worst < .07 || s.t - since > 7; }
    if (s.tick % 6) return; s.grab(); if (go) { const f = s.litNow / Math.max(1, s.alive - s.inside) > .12 ? .3 : 1; s.aim(s.a + (g.a - s.a) * f, s.cot + (g.cot - s.cot) * f); } else s.aim(s.a, s.cot);
  };
}
/** Careless: sees the same links but whips straight to them, and reads the field late. */
export function careless(seed = 1): Bot {
  const mask = new Float32Array(GW * GH), r = rng(seed + 31); let next = 1;
  return s => { if (s.t < next || s.over) return; next = s.t + 3 + r() * 3; const p = plan(s, mask); s.grab(); s.aim(p.a + (r() - .5) * 26 * D, p.cot * (.8 + r() * .5)); };
}
export const BOTS: Record<string, (seed: number) => Bot> = { idle, random, careless, skilled };
const argv = (globalThis as unknown as { process?: { argv: string[] } }).process?.argv ?? [];
if (argv[1]?.endsWith('bots.ts')) {
  const N = +(argv[2] || 60), only = argv[3];
  for (const k of Object.keys(BOTS)) { if (only && k !== only) continue; let w = 0, sc = 0, al = 0, ins = 0, T = 0, ms = 0; const sco: number[] = [];
    for (let i = 0; i < N; i++) { const s = new Sim(i + 1), b = BOTS[k](i + 1), t0 = performance.now(); while (!s.over) { b(s); s.step(); s.events.length = 0; } ms += (performance.now() - t0) / s.tick; if (s.over === 'win') { w++; T += s.t; sco.push(s.alive); } al += s.alive; ins += s.inside; sc += s.score; }
    sco.sort((a, b) => a - b); console.log(k.padEnd(9), 'win', (100 * w / N).toFixed(0) + '%', 'alive', (al / N) | 0, 'inside', (ins / N) | 0, 'winT', (T / Math.max(1, w)).toFixed(0), 'survivors when won p10/50/90', sco[(sco.length * .1) | 0], sco[(sco.length * .5) | 0], sco[(sco.length * .9) | 0], 'ms/step', (ms / N).toFixed(2)); }
}
