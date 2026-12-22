import { Sim, HALF } from './sim.ts';
import { rng } from './sim.ts';
// Bots use only what a player can see: rocks, army, snow already spent.
export const P = { d: 1.5, nw: 0.4, r: 0.9, doom: 0, w: 2, lead: 1.8, fort: 260, dodge: 1 };
export type Bot = (s: Sim) => void;
export function makeBot(name: string, seed = 1): Bot {
  const r = rng(seed * 77 + 13); let st = 0, pr = true, until = 0, tgt = -1, mode = 0;
  const go = (s: Sim, i: number, press: boolean, noise = 0) => { const q = s.rocks[i], a = Math.atan2(q.x - s.px, Math.max(1, q.s - s.ps)); s.input(Math.max(-1, Math.min(1, a / 1.08 + noise)), press); };
  if (name === 'idle') return s => s.input(0, false, false);
  if (name === 'random') return s => { if (s.t > until) { until = s.t + 0.4 + r() * 1.4; st = r() * 2 - 1; pr = r() < 0.6; } s.input(st, pr); };
  const reach = (s: Sim, x: number, y: number, skip: number) => { const o: number[] = []; s.rocks.forEach((q, i) => { const ds = q.s - y, dx = Math.abs(q.x - x); if (i !== skip && ds > 8 && ds < 110 && dx < ds * 1.75 && Math.abs(q.x) < HALF) o.push(i); }); return o; };
  if (name === 'careless') return s => { // blades always down, next rock whatever it is
    if (tgt < 0 || s.rocks[tgt].s < s.ps + 2 || s.lastRock === tgt || s.from === tgt && s.cutting) { const c = reach(s, s.px, s.ps, s.from); tgt = c.length ? c[r() * Math.min(3, c.length) | 0] : -1; until = (r() - .5) * 0.16; }
    if (tgt < 0) s.input(0, true); else go(s, tgt, true, until);
  };
  // skilled: values every cut by who will be under it when it lands
  const value = (s: Sim, a: number, b: number, t0: number) => {
    const A = s.rocks[a], B = s.rocks[b], span = Math.hypot(A.x - B.x, A.s - B.s), tc = t0 + span / 15, hang = Math.min(46, Math.max(17, span * .62)), lo = Math.min(A.x, B.x) - 4, hi = Math.max(A.x, B.x) + 4;
    let snow = 0; for (let u = .15; u < 1; u += .17) for (let v = 4; v < hang; v += 9) snow += s.bil(s.D, A.x + (B.x - A.x) * u, A.s + (B.s - A.s) * u + v) > 0.6 ? 1 : 0; snow /= 5 * Math.ceil((hang - 4) / 9);
    const R = (48 + span * 1.1) * P.r, mid = (A.s + B.s) / 2; let n = 0;
    const live = !P.doom ? [] : s.slides.filter(q => q.live > 12 && s.t - q.t < 5); const doomed = (m: { x: number; s: number }) => live.some(q => m.s > q.front - 6 && m.s < q.s + q.reach * 0.9 && Math.abs(m.x - q.cx) < q.span * 0.4);
    for (const m of s.men) if (m.st < 2 && !doomed(m) && m.s - s.ps < 330) { const y = m.s - m.sp * (tc + P.lead); const g = s.gx(m.co, mid); if (g > lo - P.w && g < hi + P.w && y > mid - 4 && y < mid + R) n++; }
    for (const m of s.machines) if (m.st === 0) { const w = m.kind === 2 ? P.fort : 16, y = m.s - 2 * (tc + P.lead), e = m.kind === 2 ? 14 : 2; const g = m.kind === 2 ? m.x : s.gx(m.x > 2 ? 1 : 0, mid); if (g > lo - 8 - e && g < hi + 8 + e && y > mid && y < mid + R) n += w * Math.min(1, span / 50) * (m.kind === 2 ? Math.min(1.5, 34 / Math.max(12, B.s - s.ps)) : 1); }
    return n * snow / (P.d + span / 15) + snow * 0.4;
  };
  const next = (s: Sim, b: number, t: number) => { let m = 0; const B = s.rocks[b]; for (const c of reach(s, B.x, B.s, b)) m = Math.max(m, value(s, b, c, t)); return m * P.nw; };
  let plan: [number, number] = [-1, -1];
  return s => {
    if (plan[1] < 0 || s.rocks[plan[1]].s < s.ps - 2 || (!s.cutting && s.rocks[plan[0]].s < s.ps - 4) || s.releases !== mode || (s.cutting && s.from !== plan[0])) {
      mode = s.releases;
      let bv = -1;
      if (s.cutting) { for (const b of reach(s, s.px, s.ps, s.from)) { const v = value(s, s.from, b, 0) + next(s, b, 3); if (v > bv) { bv = v; plan = [s.from, b]; } } }
      else for (const a of reach(s, s.px, s.ps, -1)) { const q = s.rocks[a], t0 = Math.hypot(q.x - s.px, q.s - s.ps) / 19; if (q.s - s.ps > 75) continue; for (const b of reach(s, q.x, q.s, a)) { const v = (value(s, a, b, t0) + next(s, b, t0 + 3)) / (1 + t0 * 0.3); if (v > bv) { bv = v; plan = [a, b]; } } }
      if (bv < 0) plan = [-1, -1];
    }
    const i = s.cutting ? plan[1] : plan[0]; if (i < 0) { s.input(0, true); return; }
    const q = s.rocks[i], d = Math.hypot(q.x - s.px, q.s - s.ps); let nudge = 0;
    if (P.dodge) for (const h of s.shells) { const w = h.T - h.t, x = s.px + Math.sin(s.dir) * s.v * w, y = s.ps + Math.cos(s.dir) * s.v * w, e = x - h.x; if (Math.hypot(e, y - h.s) < 7 && d > 16) nudge = e >= 0 ? 0.45 : -0.45; }
    go(s, i, s.cutting || d < 12, nudge);
  };
}
