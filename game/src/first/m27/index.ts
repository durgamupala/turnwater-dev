import { voices } from '../voices';
import { how } from '../how';
import { plain, round } from '../plain';
import { told } from '../told';
import * as PL from './plan';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { OUTDOORS } from '../../inch/places/light';
import { lean } from '../few';
import { HorseLook } from '../m2/look_horses';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { stalls } from '../stall';
import { LiveLook } from './look_live';
import { RockLook, SKY } from './look_place';
import { ground } from './plan';
import { rules } from './rules';
/* Mission 27, "The robber queen". plan.ts is the rock and the castle as numbers, state.ts what all parts share, in/raid/storm.ts the nine parts, look_place.ts the place, look_live.ts what moves. */
export const mission: Mission = { n: 27, name: 'The robber queen', first: 'p_27_foot', sky: SKY.evening,
  async make(k: Kit) { voices(k.view.snd); const { S, view, world, film } = k, { M, nav } = rules(S, k), l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), L = new RockLook(world.stuff), none = { g: new THREE.BoxGeometry(0.1, 0.1, 0.1), m: world.stuff.stone }, horses = new HorseLook(M.H, S, world.stuff, view.snd as never); await Promise.all([L.load(l), horses.load(l, { rock_b: none, rock_c: none })]); const live = new LiveLook(M, k, L); await live.load(l); const group = new THREE.Group(); group.add(L.group, horses.group, live.group); stalls(group, world.stuff, S.solids, M.shops.list, 0.84, 1.0, -0.34, 2.25);
    world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 }); const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; Object.assign(window, { m27: { M, nav, L, live, k } }); const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_27_')) first()?.set(S.you.yaw, S.you.pitch); }; let sky = '', wind = 0; /* a horse behind your back needn't be drawn */ const at = new THREE.Vector3(), way = new THREE.Vector3(), herd = (horses as unknown as { herd: { o: THREE.Object3D; id: number }[] }).herd, behind = (c: THREE.Camera) => { c.getWorldDirection(way); for (const q of herd) if (q.o.visible && M.H.mine?.id !== q.id && at.copy(q.o.position).sub(c.position).dot(way) < -2.5) q.o.visible = false; };
    const stage: Stage = { group, ground, light: () => { sky = ''; live.enter(); film.sun.castShadow = true; view.air = 0.9; }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } if (M.H.turn) { f.set(f.yaw + M.H.turn, f.pitch); M.H.turn = 0; } if (M.on && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; } const w = dt * (S.dead ? 0.25 : S.slow); L.update(w, f.cam.position); horses.update(w, f.cam); behind(f.cam); live.update(w, f.cam); wind -= dt; if (wind < 0) { wind = 8; view.snd.play('whoosh', 1, M.wind.st === 'blows' ? 0.4 : 0.14, { rate: 0.4 + Math.random() * 0.15, gap: 0 }); } }, leave() { live.leave(); view.air = 1; } };
    plain(S, 27); how(S, 27); told(S, 27, PL.THINGS, PL.X, PL.ground); round(S, () => M.H.mine); return lean(stage.group, stage, () => first()?.cam, { skip: /rope/, film: { scene: k.scene, sun: k.film.sun }, many: { rocks: { far: 24 }, firs: {}, 'firs far': {}, tent: { far: 12, cells: 18 }, 'grey coats': {} } }); } };
