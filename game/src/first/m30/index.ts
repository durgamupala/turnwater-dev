import { voices } from '../voices';
import { how } from '../how';
import { told } from '../told';
import * as PL from './plan';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { OUTDOORS } from '../../inch/places/light';
import { lean } from '../few';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { stalls } from '../stall';
import { LiveLook } from './look_live';
import { PlaceLook, SKY } from './look_place';
import { ground } from './plan';
import { rules } from './rules';
/* Mission 30, "Our own wagon". plan.ts is the place as numbers, car.ts the wagon that drives, state.ts what all parts share, yard/ring.ts the eleven parts, look_make.ts the wagon's pieces, look_place.ts the place, look_live.ts what moves. */
export const mission: Mission = { n: 30, name: 'Our own wagon', first: 'p_30_yard', sky: SKY.morning,
  async make(k: Kit) { voices(k.view.snd); const { S, view, world, film } = k, { M, nav } = rules(S, k), l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), L = new PlaceLook(world.stuff); await L.load(l); const live = new LiveLook(M, k, L); await live.load(l); const group = new THREE.Group(); group.add(L.group, live.group); stalls(group, world.stuff, S.solids, M.shops.list, 0.84, 1.15, -0.34, 2.25);
    world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 }); const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; Object.assign(window, { m30: { M, nav, L, live, k } }); const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_30_')) first()?.set(S.you.yaw, S.you.pitch); }; let sky = '', wind = 0;
    const stage: Stage = { group, ground, light: () => { sky = ''; live.enter(); film.sun.castShadow = true; view.air = 0.9; }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } if (M.on && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; } const w = dt * (S.dead ? 0.25 : S.slow); L.update(w, f.cam.position, M.mill, M.mill > 0 ? M.car : null); live.update(w, f.cam); wind -= dt; if (wind < 0) { wind = 9; view.snd.play('whoosh', 1, 0.12, { rate: 0.4 + Math.random() * 0.15, gap: 0 }); } }, leave() { live.leave(); view.air = 1; } };
    how(S, 30); told(S, 30, PL.THINGS, PL.X, PL.ground); return lean(stage.group, stage, () => first()?.cam, { skip: /wagon|bull|nose|gun|flag|name|engine|feet|lies|cart|load|fell|ramp|rivet|bolt|torch|stove|block|trolley|belt|town gate|sails|mill wheel|breaks|sacks/, film: { scene: k.scene, sun: k.film.sun }, many: { rocks: { far: 24 }, firs: {}, 'firs far': {}, tent: { far: 12, cells: 18 } } }); } };
