import type { SceneId, SceneInfo } from '../scenes';
import type { Spot } from '../map';
import * as THREE from 'three';
import type { Outdoors } from '../places/light';
import type { More } from './index';
import { lines } from './last_lines';
import { words } from './last_words';
/* Scenes S29 to the end. This file belongs to the thread that builds them. A number after a point is a part of a scene with a place of its own: the save stands at its beginning */
const N = 0, S = Math.PI, W = -Math.PI / 2, E = Math.PI / 2, at = (x: number, z: number, yaw = N): Spot => ({ x, z, yaw });
type Row = [id: SceneId, name: string, day: number, hour: string, minutes: number, next: SceneId | null, how: Partial<SceneInfo>, spots: Record<string, Spot>, make: NonNullable<More['make'][SceneId]>];
const lone = { load: [] as never[] }, up = { load: ['kitchen', 'air'] as SceneInfo['load'], like: 'S4' as SceneId }, home = { load: ['kitchen'] as SceneInfo['load'], like: 'S1' as SceneId }, table = { you: at(12.4, 11.85, S), maia: at(13.32, 10.6, W), adam: at(11.48, 10.6, E) };
const id = (s: string) => s as SceneId;
const ROWS: Row[] = [
  ['S29', 'Nine hours of air', 35, 'night', 4, id('S29.1'), up, table, () => import('./s29')],
  [id('S29.1'), 'The small moon', 35, 'blue light', 3, id('S29.2'), lone, { you: at(0, 0.4) }, () => import('./s29b')],
  [id('S29.2'), 'The way down', 35, 'night', 2, id('S29.3'), up, table, () => import('./s29c')],
  [id('S29.3'), 'She examines Nora', 36, 'morning', 1, 'S30', lone, { you: at(0, 0) }, () => import('./s29d')],
  ['S30', 'Whoever is on the hill', 37, 'morning', 4, 'S30b', { ...lone, like: 'S5' }, { you: at(0, 2) }, () => import('./s30')],
  ['S30b', 'Twenty-six letters', 38, 'noon', 3, 'S31', lone, { you: at(0, 0) }, () => import('./s30b')],
  ['S31', 'The long table', 38, 'evening', 6, 'S32', { ...lone, like: 'S5' }, { you: at(0, 60), maia: at(1, 64), adam: at(-1, 64), jonas: at(1, 66) }, () => import('./s31')],
  ['S32', 'Her morning', 0, 'early', 6, 'S33', { ...lone, like: 'S3' }, { you: at(199, -1.2) }, () => import('./s32')],
  ['S33', 'The gate', 38, 'night', 2, id('S33.1'), { ...lone, like: 'S5' }, { you: at(0.3, 3.4, S), adam: at(3.4, 9.5, S) }, () => import('./s33')],
  [id('S33.1'), 'The second street', 38, 'night', 2, id('S33.2'), { ...lone, like: 'S5' }, { you: at(0, 39, S), adam: at(-1.2, 40.7, S) }, () => import('./s33b')],
  [id('S33.2'), 'The bed', 38, 'night', 1, id('S33.3'), { ...lone, like: 'S5' }, { you: at(0, 47) }, () => import('./s33c')],
  [id('S33.3'), 'Two hands', 38, 'night', 4, id('S33.4'), { ...lone, like: 'S5' }, { you: at(0, 27, S), adam: at(-1.9, 27.2, S) }, () => import('./s33d')],
  [id('S33.4'), 'Eleven guns', 38, 'before morning', 1, 'S34', { ...lone, like: 'S5' }, { you: at(0.9, 105.05, S), adam: at(3.3, 102.4, W), jonas: at(-3.6, 102, E), maia: at(3.5, 102, W) }, () => import('./s33e')],
  ['S34', 'Four hands', 39, 'sunrise', 3, 'E1', { ...lone, like: 'S3' }, { you: at(0.9, 105.05, S), adam: at(2.2, 105.75, S), jonas: at(3.4, 98.2, S), maia: at(-5, 94.6, E) }, () => import('./s34')],
  ['E1', 'Your sister', 39, 'morning', 3, id('S35.1'), { ...lone, like: 'S3' }, { you: at(0.9, 105.05, S), adam: at(2.2, 105.75, S), jonas: at(3.4, 98.2, S), maia: at(-5, 94.6, E) }, () => import('./e1')],
  [id('S35.1'), 'Winter', 80, 'snow', 1, id('S35.2'), { ...lone, like: 'S5' }, { you: at(0, 60), adam: at(1, 62), jonas: at(-1, 62), maia: at(1, 64) }, () => import('./winter')],
  [id('S35.2'), 'The kitchen', 140, 'morning', 2, id('S35.3'), home, { you: at(12.345, 9.425), maia: at(13.32, 10.6, W) }, () => import('./e1_home')],
  [id('S35.3'), 'The sea', 200, 'morning', 2, null, { ...lone, like: 'S3' }, { you: at(0, 0), maia: at(1, 0) }, () => import('./sea')],
  ['E2', 'Your hands stayed', 39, 'morning', 2, id('S35.4'), { ...lone, like: 'S3' }, { you: at(0.9, 105.05, S), adam: at(2.2, 105.75, S), jonas: at(3.4, 98.2, S) }, () => import('./e2')],
  [id('S35.4'), 'The kitchen', 140, 'evening', 2, null, home, { you: at(12.345, 9.425) }, () => import('./e2_home')],
];
/** the scene's people have their bodies before it begins */ const worn = (load: Row[8]): Row[8] => (async () => { const [m, f] = await Promise.all([load(), import('./folk29')]); return { make: async (g: Parameters<typeof m.make>[0]) => { await f.load29(g); return m.make(g); } }; }) as Row[8];
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b), dir = new THREE.Vector3(-0.5, 0.62, -0.6).normalize();
/** the last night: a moon behind thin cloud, so that lamps and lit windows are what you see by */
const night: Outdoors = { dir, sun: { color: C(0.55, 0.68, 1), power: 0.5 }, env: 0.2, eye: 1.25, sky: { zenith: C(0.012, 0.018, 0.034), mid: C(0.026, 0.036, 0.058), low: C(0.055, 0.066, 0.09), glow: C(0.07, 0.08, 0.1), disc: C(0, 0, 0), cloudLit: C(0.09, 0.105, 0.14), cloudDark: C(0.02, 0.025, 0.037), ground: C(0.02, 0.02, 0.022), cover: 0.7, seed: 3.1, scale: 1 }, air: { cool: C(0.03, 0.038, 0.055), warm: C(0.05, 0.05, 0.055), haze: 0.005, from: 6 }, walls: { sky: C(0.1, 0.12, 0.17), noon: 0, lamps: 1 }, hills: [C(0.02, 0.025, 0.035), C(0.04, 0.048, 0.065)] };
/** the evening of the long table: the last light low behind the hill */
const dusk: Outdoors = { dir: new THREE.Vector3(-0.8, 0.2, 0.55).normalize(), sun: { color: C(1, 0.62, 0.36), power: 1.5 }, env: 0.42, eye: 1.15, sky: { zenith: C(0.06, 0.1, 0.21), mid: C(0.16, 0.19, 0.29), low: C(0.52, 0.36, 0.28), glow: C(0.95, 0.52, 0.27), disc: C(0, 0, 0), cloudLit: C(0.62, 0.38, 0.3), cloudDark: C(0.13, 0.14, 0.2), ground: C(0.06, 0.055, 0.05), cover: 0.5, seed: 4.2, scale: 1 }, air: { cool: C(0.13, 0.15, 0.21), warm: C(0.32, 0.22, 0.17), haze: 0.004, from: 6 }, walls: { sky: C(0.4, 0.4, 0.48), noon: 0.2, lamps: 0.8 }, hills: [C(0.06, 0.07, 0.085), C(0.18, 0.17, 0.2)] };
/** by the sea there are no hills */
const shore: Outdoors = { dir: new THREE.Vector3(-0.55, 0.5, 0.65).normalize(), sun: { color: C(1, 0.91, 0.76), power: 4.6 }, env: 0.95, eye: 1.02, sky: { zenith: C(0.13, 0.27, 0.56), mid: C(0.34, 0.50, 0.74), low: C(0.72, 0.79, 0.86), glow: C(1.05, 0.95, 0.80), disc: C(70, 60, 44), cloudLit: C(1.45, 1.38, 1.30), cloudDark: C(0.52, 0.55, 0.60), ground: C(0.15, 0.145, 0.135), cover: 0.35, seed: 5.4, scale: 0.9 }, air: { cool: C(0.42, 0.48, 0.56), warm: C(0.46, 0.42, 0.36), haze: 0.0016, from: 0 }, walls: { sky: C(0.79, 0.79, 0.815), noon: 1, lamps: 0 }, hills: null };
const of = <T>(f: (r: Row) => T) => Object.fromEntries(ROWS.map((r) => [r[0], f(r)])) as Record<SceneId, T>;
export const more: More = {
  scenes: of((r) => ({ name: r[1], day: r[2], hour: r[3], goal: null, begins: '', ends: '', next: r[5], minutes: r[4], load: [], ...r[6] })), spots: of((r) => r[7]) as More['spots'], make: of((r) => worn(r[8])),
  outdoors: { S31: dusk, 'S35.3': shore, ...Object.fromEntries(['S33', 'S33.1', 'S33.2', 'S33.3', 'S33.4'].map((s) => [s, night])) }, lines, words, names: { x_general: 'The General', x_nora: 'Nora', x_doctor: 'The doctor', x_victor: 'Victor', x_rosa: 'Rosa', x_cook: 'The cook', x_nurse: 'The nurse', x_mother: 'A mother', x_cards1: 'A patient', x_cards2: 'A patient', x_leg: 'A patient', x_boots1: 'A soldier', x_boots2: 'A soldier', x_gunboy: 'A soldier', x_crowd1: 'A woman', x_crowd2: 'A man', x_crowd3: 'An old man', x_crowd4: 'A soldier' },
};
