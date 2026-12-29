import { WORDS21 } from './words21';
import * as THREE from 'three';
import { OUTDOORS, toSun, type Outdoors } from '../places/light';
import { YAW } from '../map';
import type { More } from './index';
import type { Game, MakeScene, MakeSceneSlow } from '../game';
import { CHAIR, HIS } from './hut21';
import { LINES21 } from './text21';
/* Scenes S21 to S28. This file belongs to the thread that builds them. S24 is two parts: the kitchen (S24) and the street (S24.5) */
/** the scene's people get their bodies before it begins */ const worn = (load: () => Promise<{ make: MakeScene | MakeSceneSlow }>) => async () => { const [m, f] = await Promise.all([load(), import('./folk21')]); return { make: async (g: Game) => { await f.dress21(g); return m.make(g); } }; };
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b), base = OUTDOORS.S2!;
/** high up at noon */ const high: Outdoors = { ...base, dir: toSun(200, 48), hills: null, air: { ...base.air, haze: 0.0022 }, sky: { ...base.sky, cover: 0.5, seed: 8.2 } };
/** nine airships before the sun */ const shade: Outdoors = { ...high, sun: { color: C(1, 0.93, 0.82), power: 2.2 }, env: 0.72, sky: { ...high.sky, cover: 0.8, seed: 3.3 } };
/** over the clouds, late */ const gold: Outdoors = { ...base, eye: 0.8, dir: toSun(262, 14), sun: { color: C(1, 0.82, 0.6), power: 4.6 }, hills: null, air: { cool: C(0.5, 0.55, 0.62), warm: C(0.75, 0.62, 0.5), haze: 0.00012, from: 60 }, sky: { ...base.sky, cover: 0.12, seed: 1.2, glow: C(1.3, 1.0, 0.72) } };
/** the light is going */ const evening: Outdoors = { ...base, dir: toSun(250, 12), sun: { color: C(0.7, 0.75, 1), power: 0.35 }, env: 0.5, eye: 1.08, sky: { zenith: C(0.05, 0.07, 0.13), mid: C(0.11, 0.13, 0.2), low: C(0.27, 0.23, 0.24), glow: C(0.42, 0.29, 0.22), disc: C(0, 0, 0), cloudLit: C(0.2, 0.18, 0.2), cloudDark: C(0.06, 0.07, 0.1), ground: C(0.03, 0.03, 0.035), cover: 0.6, seed: 4.1, scale: 1 }, air: { cool: C(0.12, 0.13, 0.17), warm: C(0.2, 0.16, 0.14), haze: 0.004, from: 6 }, walls: { sky: C(0.3, 0.32, 0.4), noon: 0, lamps: 1.6 }, hills: null };
/** the morning after: no sun */ const grey: Outdoors = { ...base, dir: toSun(140, 30), sun: { color: C(0.92, 0.95, 1), power: 1.4 }, env: 0.8, hills: null, sky: { ...base.sky, cover: 1, seed: 6.4 }, air: { ...base.air, haze: 0.006 } };
const night: Outdoors = { ...evening, dir: toSun(150, 40), sun: { color: C(0.6, 0.7, 1), power: 0.5 }, env: 0.34, eye: 1.12, sky: { ...evening.sky, zenith: C(0.016, 0.025, 0.055), mid: C(0.03, 0.045, 0.085), low: C(0.07, 0.08, 0.12), glow: C(0.1, 0.1, 0.12) }, air: { cool: C(0.04, 0.05, 0.075), warm: C(0.05, 0.05, 0.07), haze: 0.006, from: 5 } };
const { north, south, east, west } = YAW, hers = { x: 0, z: 0.98, yaw: south }, his = { x: HIS.x, z: HIS.z, yaw: HIS.yaw };
export const more: More = {
  scenes: {
    S21: { name: 'The market in the air', day: 28, hour: 'noon', load: [], goal: null, begins: 'both hands on the kitchen, Maia in the window', ends: 'Those are ours', next: 'S22', minutes: 4 },
    S22: { name: 'Nine airships', day: 28, hour: 'noon, and it gets dark', load: [], goal: null, begins: 'the bells, nine ships before the sun', ends: 'half a bun', next: 'S23', minutes: 4 },
    S23: { name: 'That\u2019s number one', day: 28, hour: 'late', load: [], goal: 'Fly higher', begins: 'in the clouds', ends: 'black, still quiet', next: 'S24', minutes: 1.5 },
    S24: { name: 'Forty', day: 29, hour: 'evening, one lamp', load: ['kitchen', 'air'], like: 'S4', goal: null, begins: 'she packs for the sea', ends: 'you go out into the street', next: 'S24.5', minutes: 1.5 },
    'S24.5': { name: 'Forty', day: 29, hour: 'night', load: ['street'], like: 'S2', goal: 'Catch them', begins: 'the first shell over the roofs', ends: 'Jonas with the cap', next: 'S24.6', minutes: 1.4 },
    'S24.6': { name: 'Forty', day: 30, hour: 'seven in the morning', load: ['yard'], like: 'S3', goal: null, begins: 'two cups, a broom, nobody', ends: 'one light by the river', next: 'S25', minutes: 0.5 },
    S25: { name: 'This one I\u2019ll do', day: 30, hour: 'grey morning, then evening', load: [], goal: 'Help', begins: 'the camp by the river', ends: 'Jonas digs', next: 'S25.5', minutes: 3 },
    'S25.5': { name: 'This one I\u2019ll do', day: 30, hour: 'evening', load: [], goal: null, begins: 'one hut with a light', ends: 'you take the knife', next: 'S26', minutes: 0.4 },
    S26: { name: 'The hut', day: 30, hour: 'night', load: [], goal: "Go to the General's hut", begins: 'the edge of the camp, the knife in your hand', ends: 'Oh! It\u2019s you!', next: 'S27', minutes: 4 },
    S27: { name: 'An inch', day: 31, hour: 'night', load: [], goal: null, begins: 'the same place, the same eyes', ends: 'he sleeps, your thumb stays where it is', next: 'S28', minutes: 5 },
    S28: { name: 'Let go', day: 31, hour: 'three nights', load: [], goal: 'Hold it', begins: 'on the free chair', ends: 'she points up', next: null, minutes: 7 },
  },
  spots: {
    S21: { you: { x: 0, z: -12, yaw: north }, maia: { x: -0.8, z: -12.4, yaw: north }, x_gate: { x: 1.5, z: -6.1, yaw: south }, x_halden: { x: -7.2, z: -2.3, yaw: west }, x_belmar: { x: -2.6, z: -0.6, yaw: west }, x_flour: { x: -9, z: -4.55, yaw: north } },
    S23: { you: { x: 0.2, z: -0.3, yaw: north }, maia: { x: -0.36, z: 0.62, yaw: north } },
    S25: { you: { x: -10.5, z: -1.5, yaw: 0.5 }, x_bearer: { x: -5.45, z: 2, yaw: west }, x_woman: { x: 9.5, z: 5.4, yaw: west }, jonas: { x: 1.6, z: 5, yaw: north } },
    'S25.5': { you: { x: -10.5, z: -1.5, yaw: 0.5 }, x_bearer: { x: -5.45, z: 2, yaw: west }, x_woman: { x: 9.5, z: 5.4, yaw: west }, jonas: { x: 1.6, z: 5, yaw: north } },
    S22: { you: { x: 0, z: 0.4, yaw: north }, maia: { x: -1.5, z: -0.9, yaw: north }, x_halden: { x: 4.6, z: 0.6, yaw: north }, x_belmar: { x: 5.4, z: -0.4, yaw: north }, x_gate: { x: 2.6, z: -5.2, yaw: north }, x_washer: { x: 6.4, z: 0.6, yaw: north }, x_flour: { x: -9.2, z: -4.8, yaw: north }, x_captain: { x: 0.5, z: 3.0, yaw: south } },
    S24: { you: { x: 12.4, z: 11.85, yaw: south }, maia: { x: 11.9, z: 9.3, yaw: north }, adam: { x: 11.4, z: 5.6, yaw: north } },
    'S24.5': { you: { x: 17, z: 0, yaw: east }, adam: { x: 6, z: 4.5, yaw: east }, jonas: { x: 5, z: 4.5, yaw: east }, x_woman: { x: 29, z: 2.5, yaw: west }, x_man: { x: 36, z: -2.5, yaw: west }, x_lina: { x: 33.5, z: 4.6, yaw: 3.6 } },
    'S24.6': { you: { x: 53.45, z: -22.35, yaw: east } },
    S26: { you: { x: 0, z: -21, yaw: north }, x_general: his, x_nora: hers, x_guard1: { x: 1.75, z: -16.4, yaw: 3.6 }, x_guard2: { x: -1.8, z: -12.6, yaw: 1.9 }, x_guard3: { x: 1.7, z: -9.1, yaw: south } },
    S27: { you: { x: 0, z: 0.2, yaw: north }, x_general: his, x_nora: hers }, S28: { you: { x: CHAIR.x, z: CHAIR.z, yaw: CHAIR.yaw }, x_general: his, x_nora: hers, adam: { x: 0, z: -7, yaw: north } },
  },
  make: { S21: worn(() => import('./s21')), S23: worn(() => import('./s23')), S25: worn(() => import('./s25')), 'S25.5': worn(() => import('./s25')), S22: worn(() => import('./s22')), S24: worn(() => import('./s24')), 'S24.5': worn(() => import('./s24b')), 'S24.6': worn(() => import('./s24c')), S26: worn(() => import('./s26')), S27: worn(() => import('./s27')), S28: worn(() => import('./s28')) },
  walked: { S21: [-13, 29, -23, 6.4], S25: [-16, 14, -12, 23], S22: [-13, 29, -23, 6.4], 'S24.5': [-9, 73, -21, 7.4], S26: [-6, 6, -24, 3], S27: [-3, 3, -3, 3], S28: [-3, 3, -3, 3] }, ground: { S21: 'boards', S23: 'boards', S22: 'boards', S24: 'boards', 'S24.5': 'cobble', 'S24.6': 'boards', S26: 'boards', S27: 'boards', S28: 'boards' }, outdoors: { S21: high, S23: gold, S25: grey, 'S25.5': evening, S22: shade, 'S24.5': evening, 'S24.6': evening, S26: night, S27: night, S28: night },
  lines: LINES21, words: WORDS21, names: { x_general: 'The General', x_nora: 'Nora', x_bearer: 'A bearer', x_halden: 'The man from Halden', x_belmar: 'The man from Belmar', x_gate: 'The woman at the entrance', x_washer: 'A man with washing', x_flour: 'The flour woman', x_captain: 'The captain', x_woman: 'A woman', x_man: 'A man', x_child: 'A child' },
};

