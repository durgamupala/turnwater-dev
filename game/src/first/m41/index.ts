import { harder } from '../harder';
import { how } from '../how';
import { voices } from '../voices';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OUTDOORS } from '../../inch/places/light';
import { lean } from '../few';
import { LateLook } from '../late/look_late';
import { HorseLook, parts } from '../m2/look_horses';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { plain, round } from '../plain';
import { told } from '../told';
import * as PL from './plan';
import { stalls } from '../stall';
import { GiantLook } from './look_giant';
import { LiveLook } from './look_live';
import { PlaceLook, SKY } from './look_place';
import { G0, X } from './plan';
import { rules, under } from './rules';
/* Mission 41, "The giant". plan.ts is the field and the giant as numbers, state.ts what all parts share, field/up/last.ts the twelve parts, look_giant.ts the giant out of four hundred and sixty men, look_place.ts field, towns, storm, its back and its chest, look_live.ts ropes, crowds, guns and sounds. */
export const mission: Mission = { n: 41, name: 'The giant', first: 'p_41_steps', sky: SKY.dawn,
  async make(k: Kit) { voices(k.view.snd); const { S, view, world, film, scene } = k, { M, nav, late } = rules(S, k), l = new GLTFLoader(), L = new PlaceLook(M, world.stuff), A = new GiantLook(M, view), live = new LiveLook(M, k, A), horses = new HorseLook(M.H, S, world.stuff, view.snd as never), dead = new LateLook(view, late); const [b, c] = await Promise.all([parts(l, 'rock_b'), parts(l, 'rock_c')]); await Promise.all([L.load(l), A.load(), horses.load(l, { rock_b: b[0], rock_c: c[0] })]); live.make(); view.looks.push(dead);
    const group = new THREE.Group(); group.add(L.field, L.kneel, L.stand, L.room, L.lamp, A.group, live.group, horses.group, dead.group); stalls(L.field, world.stuff, S.solids, M.shops.list, 0.84, 1.0, -0.34, 2.25);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; Object.assign(window, { m41: { M, nav, late, L, A, live, k } }); let sky = '', fires: unknown[] | null = null;
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_41_')) first()?.set(S.you.yaw, S.you.pitch); };
    const stage: Stage = { group, ground: under, light: () => { sky = ''; film.sun.castShadow = true; view.air = 0.9; fires = world.fires.splice(0); world.fires.push({ p: new THREE.Vector3(2700, -60, 0), s: 0.01 } as never); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } if (M.H.turn) { f.set(f.yaw + M.H.turn, f.pitch); M.H.turn = 0; } if (!M.on) return; if (M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); film.sun.castShadow = true; } const w = dt * (S.dead ? 0.25 : S.slow), c = f.cam, moves = M.mode === 'stand' || M.mode === 'chest', dx = moves ? -M.fu : 0, dz = moves ? G0.z - M.fz : 0, inside = M.mode === 'chest'; horses.update(w, c); A.update(w, c, inside); L.update(w, c, A.trunk, dx, dz, inside); live.update(w, c, dx, dz, { dawn: 0.7, storm: 0.55, high: 1, gold: 0.85, after: 0.9 }[M.sky]); A.draw(c, w); },
      leave() { A.clear(); view.air = 1; if (fires) { world.fires.splice(0); world.fires.push(...(fires as never[])); fires = null; } } };
    void scene; void X; harder(S, 'p_41_', 1.4); plain(S, 41); how(S, 41); told(S, 41, PL.THINGS, PL.X, PL.height); round(S, () => M.H.mine); return lean(group, stage, () => first()?.cam, { skip: /live41|giant41|room41|stubble41|storm41|weak41/, film: { scene: k.scene, sun: film.sun }, many: { stook41: { far: 26 }, cart41: { far: 24 }, rick41: { far: 40 }, bags41: { far: 24 }, held41: { far: 24 } } }); } };
