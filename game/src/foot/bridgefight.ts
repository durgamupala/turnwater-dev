/* Day 2, the fight along the train: who guards it, and what lies on the walkway to hide behind. The bridge itself is bridge.ts.
   Bridge metres, as there: a along it from your side to theirs, b across (you walk at b = -3.4 to -0.35, the train stands at b > -0.1).
   Three groups: beside the first wagon, beside the great gun, and before the wagon of shells; more climb out of the gaps between the wagons. No drawing in here. */
import type { Area, Frame, Kind, Post } from './battlefield';
import type { P, Solid } from './ground';

const OUT = Math.PI / 2, BACK = -Math.PI / 2; // away from your side is +x
/** a, b, half its length along the bridge, half its width across, height, what it is. On the walkway each leaves 1.2 m to one side */
const PILES: [number, number, number, number, number, string][] = [
  [11.5, -2.75, 0.45, 0.65, 1.1, 'crates'], [17, -1.05, 0.4, 0.7, 1.05, 'bags'], [22.8, -2.8, 0.45, 0.6, 1.1, 'crates'], [28.4, -1.0, 0.4, 0.65, 1.05, 'bags'], [34.4, -2.75, 0.4, 0.65, 1.05, 'bags'],
  [40, -1.05, 0.45, 0.7, 1.1, 'crates'], [45.6, -2.8, 0.4, 0.6, 1.0, 'barrels'], [51.4, -1.0, 0.4, 0.65, 1.05, 'bags'], [56.4, -2.75, 0.4, 0.65, 1.05, 'bags'],
];
/** `there` = the wagons and walls, tops measured from the deck */
export function trainfight(f: Frame, there: Solid[]): Area {
  const p = (a: number, b: number): P => ({ x: f.x(a), z: f.z(b) }), m = (a: number, b: number, kind: Kind, turn = BACK): Post => ({ ...p(a, b), kind, a: turn }), q0 = p(-4, -3.7), q1 = p(59.6, 3.7);
  const piles = PILES.map(([a, b, ha, hb, h, kind]): Solid => ({ ...p(a, b), hx: ha, hz: hb, y1: h, kind, turn: 0 }));
  return {
    piles, solids: [...there, ...piles], box: [Math.min(q0.x, q1.x), Math.min(q0.z, q1.z), Math.max(q0.x, q1.x), Math.max(q0.z, q1.z)], start: { ...p(4, -1.9), a: OUT }, nest: null, won: 'THE TRAIN IS YOURS', atOnce: 3,
    goal: { at: p(58.6, -1.9), say: 'Guards! Go forward from wagon to wagon' },
    parties: [
      { name: 'first wagon', near: 26, at: p(24, -1.9), men: [m(23.9, -2.8, 'rifle'), m(29.4, -0.9, 'rifle'), m(30.6, 1.2, 'rush')], more: { from: p(30.6, 1.3), men: ['rifle', 'rush'] } },
      { name: 'great gun', near: 22, at: p(41, -1.9), men: [m(41.1, -0.9, 'rifle'), m(35.5, -2.8, 'bomb'), m(44.4, 1.2, 'rifle')], more: { from: p(44.6, 1.3), men: ['rush', 'rifle'] } },
      { name: 'shells', near: 18, at: p(54, -1.9), men: [m(52.4, -0.9, 'rifle'), m(57.4, -2.7, 'bomb'), m(58.6, 1.1, 'rifle')], more: { from: p(58.6, 1.3), men: ['rush', 'rifle', 'rush'] } },
    ],
  };
}
