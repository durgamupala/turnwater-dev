/* The rough first area, in plain boxes: the street of the first fight, two side lanes that meet behind the houses, a yard, the church front.
   The real one comes from "Explore the world freely on foot"; only the lists below change then. */
import type { P, Solid } from './ground';
export interface Post extends P { kind: 'rifle' | 'rush' | 'bomb'; /** looks that way until he hears you */ a: number }
export interface Party { name: string; /** wakes when you are this near, or at a shot */ near: number; men: Post[]; /** men who come later, when half are down, from here */ more?: { from: P; men: Post['kind'][] }; at: P }
const low = (x: number, z: number, hx: number, hz: number, h = 1.05, a = 0, kind = 'bags'): Solid => ({ x, z, hx, hz, y1: h, turn: a, kind });
const house = (x0: number, x1: number, z0: number, z1: number, h = 7): Solid => ({ x: (x0 + x1) / 2, z: (z0 + z1) / 2, hx: (x1 - x0) / 2, hz: (z1 - z0) / 2, y1: h, kind: 'house' });
/* walking up the street (+z) the lanes are on your left hand (+x) */
export const SOLIDS: Solid[] = [
  house(-16, -5, -8, 78), house(5, 14, -8, 17), house(5, 14, 21, 47), house(5, 14, 51, 78), house(-6, 6, 74, 86, 16), house(-6, 6, -12, -8, 5),
  house(18, 30, -8, 24), house(30, 32, 24, 44, 3), house(18, 30, 44, 78), house(14, 18, 12, 15, 3), house(14, 18, 55, 58, 3), house(18, 18.4, 24, 29, 2.6), house(18, 18.4, 33, 44, 2.6),
  // the street: something to hide behind every six metres or so
  low(-2.6, 4, 1.4, 0.35), low(2.4, 9, 1.2, 0.35), low(-3.2, 13, 0.5, 0.5, 1.05, 0, 'barrel'), low(0, 16.5, 1.5, 0.4), low(3.4, 19, 0.35, 1.2), low(-2.8, 23, 1.3, 0.35), low(1.8, 26.5, 0.9, 0.6, 1.15, 0.2, 'crate'), low(-1, 31, 1.6, 0.35), low(3.4, 34, 0.9, 0.35),
  { x: -2.4, z: 38, hx: 1, hz: 1.7, y1: 1.9, turn: 0.35, kind: 'cart' }, low(1.6, 41, 1.4, 0.35), low(-3.2, 45, 0.9, 0.5, 1.15, 0, 'crate'), low(0.4, 49, 1.5, 0.4), low(3.9, 53, 0.6, 0.35), low(-2.6, 55, 1.3, 0.35), low(1.6, 59, 1.4, 0.4), low(-3.4, 62, 0.5, 0.5, 1.05, 0, 'barrel'),
  // the back lane and the yard
  low(16, 26, 0.7, 0.35), low(15, 36, 0.5, 0.5, 1.05, 0, 'barrel'), low(16.8, 47, 0.8, 0.35), low(21, 31, 0.35, 1.2), low(24.5, 27.5, 1.2, 0.4, 1.15, 0, 'crate'), low(25, 34, 1.4, 0.4), low(22, 38.5, 1.1, 0.5, 1.15, 0.3, 'crate'), low(27.5, 40, 0.5, 0.5, 1.05, 0, 'barrel'), low(11, 49.6, 0.35, 0.8),
  // the church steps with the iron gun behind bags
  low(0, 66.6, 1.9, 0.4, 1.1),
];
export const BOX: [number, number, number, number] = [-6, -8, 31, 74];
export const START = { x: 0, z: -4.5, a: 0 };
export const GOALS = [{ at: { x: 27, z: 31 }, say: 'The bell maker is held in the yard. Get him out' }, { at: { x: 0, z: 69 }, say: 'Silence the iron gun at the church' }];
export const NEST: P = { x: 0, z: 67.6 };
export const PARTIES: Party[] = [
  { name: 'street', near: 19, at: { x: 0, z: 22 }, men: [{ x: -2.8, z: 23.9, kind: 'rifle', a: 3.14 }, { x: 1.8, z: 27.7, kind: 'rifle', a: 3.4 }, { x: 0.5, z: 21, kind: 'rush', a: 3.0 }], more: { from: { x: 9, z: 49 }, men: ['rush', 'rifle', 'rush'] } },
  { name: 'yard', near: 11, at: { x: 25, z: 33 }, men: [{ x: 21.8, z: 31, kind: 'rifle', a: -1.57 }, { x: 25, z: 35.2, kind: 'rifle', a: -1.8 }, { x: 24, z: 38, kind: 'bomb', a: -2.2 }, { x: 16, z: 30.5, kind: 'rush', a: 3.14 }], more: { from: { x: 16, z: 53 }, men: ['rush', 'rush'] } },
  { name: 'church', near: 20, at: { x: 0, z: 58 }, men: [{ x: -2.6, z: 56, kind: 'rifle', a: 3.14 }, { x: 1.6, z: 60.2, kind: 'bomb', a: 3.14 }, { x: 3.9, z: 54, kind: 'rifle', a: 3.0 }, { x: -3.4, z: 63.2, kind: 'rifle', a: 3.14 }], more: { from: { x: 4, z: 72 }, men: ['rush', 'rifle', 'rush'] } },
];
