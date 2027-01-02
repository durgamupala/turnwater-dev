import { orders } from '../orders';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OUTDOORS } from '../../inch/places/light';
import { lean } from '../few';
import { LateLook } from '../late/look_late';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { plain } from '../plain';
import { lines } from '../signs';
import { LiveLook } from './look_live';
import { PlaceLook, SKY } from './look_place';
import { inBarn } from './plan';
import { rules, under } from './rules';
/* Mission 46, "Both sides of the ring". plan.ts is the farm as numbers, state.ts the ring and what all parts share, battle/hush/quiet/last.ts the twelve parts, look_place.ts the farm and the storm, look_live.ts what moves. */
export const mission: Mission = { n: 46, name: 'Both sides of the ring', first: 'p_46_run', sky: SKY.day,
  async make(k: Kit) { orders(k.S, 46); const { S, view, world, film } = k, { M, nav, late } = rules(S, k), l = new GLTFLoader(), L = new PlaceLook(M, world.stuff), live = new LiveLook(M, k), dead = new LateLook(view, late); await L.load(l); live.make(); view.looks.push(dead); const group = new THREE.Group(); group.add(L.group, live.group, dead.group);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; Object.assign(window, { m46: { M, nav, late, L, live, k } }); let sky = '', dark = 0, fires: unknown[] | null = null; const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_46_')) first()?.set(S.you.yaw, S.you.pitch); };
    const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; view.air = 0.9; fires = world.fires.splice(0); world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 } as never); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } if (!M.on) return; const c = f.cam.position, inn = inBarn(c.x, c.z) && c.y < 7 ? 1 : 0; dark += (inn - dark) * Math.min(1, dt * 3); if (M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; } k.scene.environmentIntensity = SKY[M.sky].env * (1 + 1.9 * dark); film.cine.grade.exposure = SKY[M.sky].eye * (1 + 0.55 * dark); const w = dt * (S.dead ? 0.25 : S.slow); L.update(w, f.cam); live.update(w, f.cam); }, leave() { live.clear(); view.air = 1; if (fires) { world.fires.splice(0); world.fires.push(...(fires as never[])); fires = null; } } };
    lines(S, 'p_46_', 76); plain(S, 46); return lean(group, stage, () => first()?.cam, { skip: /live46|haze46|storm46|rain46|veil46/, film: { scene: k.scene, sun: film.sun }, many: { bags46: { far: 24 }, pear46: { far: 30 }, cart46: { far: 24 }, rick46: { far: 40 } } }); } };
