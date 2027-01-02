import { harder } from '../harder';
import { voices } from '../voices';
import { plain } from '../plain';
import { lean } from '../few';
import { through } from '../through';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { OUTDOORS, type Outdoors } from '../../inch/places/light';
import { DAWN as DAWN2 } from '../m2/look_gorge';
import { STORM } from '../m12/look_plain';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { Lit } from './lit';
import { Live15 } from './look_live';
import { Mats, Still15 } from './look_mine';
import { rockStuff, skin } from './look_rock';
import { ground } from './plan';
import { stalls } from '../stall';
import { rules } from './rules';
/* Mission 15, "Iron under the hill". plan.ts is the mine as numbers, state.ts what all parts share, first/haul/ore/props/dark/deep.ts the eight parts, lit.ts the lamplight, look_*.ts the picture. */
const K = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** a grey afternoon, and the morning after */ const EVENING: Outdoors = { ...STORM, dir: new THREE.Vector3(-0.70, 0.55, 0.30).normalize(), sun: { color: K(1, 0.86, 0.70), power: 2.6 }, env: 0.8, eye: 1.05, air: { cool: K(0.17, 0.19, 0.21), warm: K(0.34, 0.32, 0.28), haze: 0.0050, from: 10 } }, MORNING: Outdoors = { ...DAWN2, dir: new THREE.Vector3(-0.35, 0.50, -0.55).normalize() };
export const mission: Mission = { n: 15, name: 'Iron under the hill', first: 'p_15_mouth', sky: EVENING,
  async make(k: Kit) { voices(k.view.snd); const { S, world, film } = k, M = rules(S, k), lit = new Lit(M), group = new THREE.Group(), l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), K15 = new Mats(), rock = await rockStuff(world.stuff); await K15.load(world.stuff, rock); const R = skin(lit, rock), still = new Still15(M, lit, K15, world.stuff); await still.load(l); lit.forget(); const live = new Live15(M, K15, k, still, lit); await live.load(); group.add(R.group, still.group, live.group); for (const q of M.shops.list) stalls(group, world.stuff, S.solids, [q], 0.8, 0.9, -0.42, 2.1);
    through(S, 'p_15_', () => !!M.ride || S.you.full); const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(2330, 6, 46), s: 0.2 }); Object.assign(window, { m15: { M, look: { R, still, live }, k } });
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_15_')) first()?.set(S.you.yaw, S.you.pitch); }; let was = 0;
    const stage: Stage = { group, ground, light: (f) => { was = 0; live.airNew(); live.light(f, false); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo !== null) { f.set(M.turnTo, 0); M.turnTo = null; } if (M.on && M.day !== was) { was = M.day; OUTDOORS.S6 = was ? MORNING : EVENING; film.set('S6'); setMood(film); live.airNew(); live.light(film, was > 0); } live.update(dt * S.slow, f.cam); }, leave() { live.leave(); } }; harder(S, 'p_15_', 1.5); plain(S, 15); return lean(stage.group, stage, () => first()?.cam, { film: { scene: k.scene, sun: k.film.sun }, many: { rocks: {} } }); } };
