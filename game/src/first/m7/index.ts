import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Kit, Mission, Stage } from '../missions';
import { MORNING, PitLook } from './look_pit';
import { WorksLook } from './look_works';
import { AT, height } from './pit';
import { rules } from './rules';
export const mission: Mission = { n: 7, name: 'The quarry', first: 'p_7_rim', sky: MORNING,
  async make(k: Kit) { const { S, view, world, film } = k, { P, M, shops } = rules(S, k), look = new PitLook(P, world.stuff), first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; await look.load(new GLTFLoader()); const works = new WorksLook(M, S, view, world); works.shopFront(shops); look.group.add(works.group); world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(AT - 118, 46, -96), s: 0.8 }); (window as never as { m7: unknown }).m7 = { P, M };
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_7_')) first()?.set(S.you.yaw, S.you.pitch); };
    const stage: Stage = { group: look.group, ground: height, light: (f) => look.light(f), leave: () => look.leave(), update(dt) { const f = first(); if (!f) return; if (M.turnTo !== null) { f.set(M.turnTo, S.phase === 'p_7_crane' ? -0.32 : S.phase === 'p_7_slope' ? 0.16 : 0); M.turnTo = null; } look.dust = M.dust; look.update(dt, f.cam, film.gl.domElement.height, M.gate); works.update(dt * S.slow, f.cam); } }; return stage; } };
