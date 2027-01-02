import type { Sim } from './sim';
/* EATING AND DRINKING, for every mission (Raju, 2 Jan: "when I drink coffee it's not realistic"). One call: sip(S, { what: 'coffee', done: () => {} }).
   The rifle goes down, his own hand brings the thing up to his mouth, he drinks or bites twice, swallows, and puts it away; what it does for him (`done`) comes with the first swallow, not with the tap.
   He can walk while he does it. Who shoots at once or is hit puts it away: nothing is lost, `done` has happened or happens then. The picture is made in meal_look.ts. */
export type Food = 'coffee' | 'tea' | 'milk' | 'water' | 'lemon' | 'soup' | 'bread' | 'pie' | 'apple' | 'plum';
export interface Meal { what: Food; t: number; /** how long it all takes, s */ T: number; /** when the two sips or bites come */ at: [number, number]; done?: () => void; fed: boolean; /** put away early: seconds since */ off: number }
export const LIQUID = (w: Food) => w !== 'bread' && w !== 'pie' && w !== 'apple' && w !== 'plum';
/** start it. false = he's busy with something else, and nothing happens (the button may stay) */
export function sip(S: Sim, o: { what: Food; done?: () => void }): boolean {
  if (S.meal || S.dead) return false; const wet = LIQUID(o.what);
  S.meal = { what: o.what, t: 0, T: wet ? 4.7 : 4.3, at: wet ? [1.25, 2.75] : [1.1, 2.6], done: o.done, fed: false, off: -1 }; S.ev.push({ k: 'sound', s: wet ? 'cloth' : 'paper', n: 0.25 }); return true; }
const feed = (S: Sim, m: Meal) => { if (m.fed) return; m.fed = true; m.done?.(); };
/** once a step, from sim.ts */
export function meals(S: Sim, dt: number, fire: boolean) { const m = S.meal; if (!m) return; const was = m.t; m.t += dt; if (m.off >= 0) { m.off += dt; if (m.off > 0.25) S.meal = null; return; }
  if (S.dead || S.phase !== (m as Meal & { in?: string }).in && (m as Meal & { in?: string }).in) { feed(S, m); S.meal = null; return; } (m as Meal & { in?: string }).in = S.phase;
  if (m.t > 0.3 && (fire || S.you.holding || S.you.hurtT < 0.1 || S.you.climb || S.you.swing < 0.3)) { feed(S, m); m.off = 0; return; }
  const wet = LIQUID(m.what); m.at.forEach((a, i) => { if (was < a && m.t >= a) S.ev.push({ k: 'sound', s: wet ? 'sip' : m.what === 'apple' ? 'crunch' : 'bite', n: 0.5 }); const g = a + (wet ? 0.85 : 1.0); if (was < g && m.t >= g) { S.ev.push({ k: 'sound', s: 'gulp', n: 0.4 }); if (i === 0) feed(S, m); } });
  if (m.t >= m.T) { feed(S, m); S.meal = null; } }
