/* The first fight in your own street: what they pile up to hide behind, who stands where, and what you came for.
   Street metres: s up the street toward the church, w across it (your side is w < 0), as in town.ts. No drawing in here. */
import type { P, Solid } from './ground';
export type Kind = 'rifle' | 'rush' | 'bomb';
export interface Post extends P { kind: Kind; /** looks that way until he hears you */ a: number }
export interface Party { name: string; /** wakes when you are this near, or at a shot */ near: number; at: P; men: Post[]; /** men who come later, when half are down, from here */ more?: { from: P; men: Kind[] } }
export interface Area { solids: Solid[]; /** what was piled up for the fight; the rest was there before */ piles: Solid[]; box: [number, number, number, number]; start: P & { a: number }; goals: { at: P; say: string }[]; nest: P & { a: number }; parties: Party[] }
export interface Frame { x: (s: number) => number; z: (w: number) => number }

const UP = Math.PI / 2, DOWN = -Math.PI / 2; // up the street is +x
/** s, w, half its length along the street, half its width across, height, what it is, turned by */
const PILES: [number, number, number, number, number, string, number?][] = [
  [21.5, -2.4, 0.4, 1.4, 1.05, 'bags'], [25.4, 2.8, 0.45, 1.2, 1.1, 'crates'], [29, -4.6, 0.4, 0.9, 1.0, 'barrels'], [33, -1.2, 0.4, 1.5, 1.05, 'bags'], [33.6, 4.4, 0.45, 0.9, 1.1, 'crates'], [38.2, 2.2, 0.4, 1.4, 1.05, 'bags'], [39.2, -3.7, 0.45, 1.2, 1.1, 'crates'],
  [44, 0.2, 1.75, 0.85, 1.9, 'cart', 0.5], [47.4, -4.2, 0.4, 1.2, 1.05, 'bags'], [47.8, 3.7, 0.4, 0.9, 1.0, 'barrels'], [52.2, 0.8, 0.4, 1.5, 1.05, 'bags'], [55.6, -3.6, 0.45, 1.2, 1.1, 'crates'], [57.2, 4.1, 0.4, 1.1, 1.05, 'bags'], [60.8, -1.3, 0.4, 1.4, 1.05, 'bags'], [65, 3, 0.45, 1.2, 1.1, 'crates'], [66.2, -3.7, 0.4, 1.1, 1.05, 'bags'],
  // the lane behind the houses and the empty plot
  [28.1, 11.8, 0.9, 0.4, 1.0, 'barrels'], [38.4, 19.5, 0.45, 0.8, 1.1, 'crates'], [45.4, 21.3, 0.4, 0.9, 1.05, 'bags'], [54.4, 19.6, 0.4, 0.9, 1.0, 'barrels'], [59, 21.2, 0.4, 0.9, 1.05, 'bags'], [27, 26.4, 1.2, 0.4, 1.05, 'bags'], [31.4, 25.8, 0.4, 1.2, 1.05, 'bags'], [28.6, 30.4, 1.3, 0.45, 1.1, 'crates'], [33.2, 30.2, 0.4, 0.9, 1.0, 'barrels'],
  // the church steps with the iron gun behind bags
  [70.4, 0, 0.45, 1.9, 1.1, 'bags'], [71.75, 0, 0.95, 0.85, 1.3, 'stand'],
];
/** nothing is piled up where a car or a cart stands already */
const touch = (a: Solid, b: Solid) => { const r = (s: Solid) => { const c = Math.abs(Math.cos(s.turn ?? 0)), n = Math.abs(Math.sin(s.turn ?? 0)); return [s.hx * c + s.hz * n, s.hx * n + s.hz * c]; }, [ax, az] = r(a), [bx, bz] = r(b); return Math.abs(a.x - b.x) < ax + bx - 0.02 && Math.abs(a.z - b.z) < az + bz - 0.02; };
/** `there` = the walls that were there before, tops measured from the road */
export function battlefield(f: Frame, there: Solid[]): Area {
  const p = (s: number, w: number): P => ({ x: f.x(s), z: f.z(w) }), m = (s: number, w: number, kind: Kind, a = DOWN): Post => ({ ...p(s, w), kind, a });
  const piles = PILES.map(([s, w, hs, hw, h, kind, turn]): Solid => ({ ...p(s, w), hx: hs, hz: hw, y1: h, kind, turn: turn ?? 0, thin: kind === 'stand' })).filter((p) => !there.some((q) => !q.thin && q.y1 > 0.2 && touch(p, q))), a = p(-9, 34.5), b = p(77, -30);
  return { piles, solids: [...there, ...piles], box: [a.x, a.z, b.x, b.z], start: { ...p(16.4, -5.6), a: UP }, nest: { ...p(71.5, 0), a: DOWN },
    goals: [{ at: p(25.4, 32.6), say: 'They hold the bell maker in the yard behind the houses' }, { at: p(73, 0), say: 'Silence the iron gun at the church' }],
    parties: [
      { name: 'street', near: 17, at: p(39, 0), men: [m(39.1, 2.4, 'rifle'), m(40.1, -3.6, 'rifle', DOWN + 0.3), m(36.4, 0.2, 'rush')], more: { from: p(62.4, 12), men: ['rush', 'rifle', 'rush'] } },
      { name: 'yard', near: 12, at: p(29.5, 28), men: [m(32.3, 25.8, 'rifle'), m(28.6, 31.3, 'rifle', Math.PI * 0.05), m(34, 30, 'bomb', DOWN + 0.4), m(29, 20.4, 'rush', DOWN)], more: { from: p(50, 20.4), men: ['rush', 'rush'] } },
      { name: 'church', near: 19, at: p(62, 0), men: [m(61.7, -1.5, 'rifle'), m(58.1, 4, 'bomb'), m(66, 3, 'rifle'), m(67.1, -3.6, 'rifle')], more: { from: p(74, 4.4), men: ['rush', 'rifle', 'rush'] } },
    ] };
}
