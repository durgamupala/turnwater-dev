import { fewer } from '../fewer';
import { plain } from '../plain';
import { near } from '../near';
import { lite, even } from '../lite';
import { knock, latch, signs } from '../around';
import { CHAT } from './chat';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { Film } from '../../inch/film';
import { OUTDOORS } from '../../inch/places/light';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { ARMS } from './all';
import { BELTS } from './high';
import { DUSK, MORNING, ValleyLook } from './look';
import { MillsLook } from './look_mills';
import { at, GALLERY, height, MILLS, river, rail, railZ } from './plan';
import { rules } from './rules';
/* Mission 21, The seven mills. plan.ts the valley as numbers, valley.ts seven fights at once and the way between them, low.ts mills 1 to 4, high.ts mills 5 to 7 and the way home, look*.ts the pictures. */
export const mission: Mission = { n: 21, name: 'The seven mills', first: 'p_21_valley', sky: MORNING,
  async make(k: Kit) { const { S, view, world, film } = k, { Q, nav } = rules(S, k), first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first, l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), look = new ValleyLook(Q, world.stuff), mills = new MillsLook(Q, view, world.stuff);
    await Promise.all([look.load(l), mills.load(l)]); look.group.add(mills.group); (window as never as { m21: unknown }).m21 = { Q, nav, look, mills, k, at, rail, railZ, ARMS, BELTS, riv: river, my: (i: number) => MILLS[i].y, mz: (i: number) => MILLS[i].z }; const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_21_')) first()?.set(S.you.yaw, S.you.pitch); };
    let dusk = false, budget = view.crowd.budget; const light = (f: Film) => { const g = f.cine.grade; f.sun.castShadow = true; g.shafts *= 0.6; }; const stage: Stage = { group: look.group, ground: height, light: (f) => { dusk = false; look.sky(false); budget = view.crowd.budget; view.crowd.budget = 190000; light(f); }, leave() { view.crowd.budget = budget; mills.leave(); },
      update(dt) { const f = first(); if (!f) return; const c = f.cam; if (Q.turnTo !== null) { f.set(Q.turnTo, Q.pitchTo); Q.turnTo = null; Q.pitchTo = 0; } if (S.phase.startsWith('p_21_')) { const d = S.phase === 'p_21_end'; if (d !== dusk) { dusk = d; OUTDOORS.S6 = d ? DUSK : MORNING; film.set('S6'); setMood(film); light(film); look.sky(d); } } look.update(dt * S.slow, c); mills.update(dt * S.slow, c); } }; return stage; } };
/* people by the way, names over the signs, doors that answer */ { const make = mission.make.bind(mission); mission.make = async (k: Kit) => { const o = await make(k), S = k.S; { const l: never[] = []; o.group.traverse((q) => { if (q.name === 'land') l.push(q as never); }); for (const q of l) await even(q); } const light = await lite(o.group, { split: /rock_|peb|cart|sack|crate|barrel/, shade: true }), up = o.update; o.update = (dt: number) => { up?.call(o, dt); const c = (window as never as { first?: { cam: { position: never } } }).first?.cam; if (c) light.update(c.position); }; near(S, 'p_21_', CHAT, ['p_21_f']); /* fewer shells and attackers, houses safe */ fewer(S, 'p_21_', { own: ['', 'rush', 'run', 'wade', 'over', 'push', 'bank', 'slope', 'near', 'fresh'], all: /valley/ }); plain(S, 21); signs(S, 'p_21_', [[/Help|needs you|mill/, 'The mill'], [/column|cart/, 'The cart'], [/rafts/, 'The raft'], [/scales/, 'The scales'], [/inside|Go in/, 'The mill'], [/belts/, 'A belt'], [/pipe|machine/, 'The pipe'], [/ford/, 'The sluice'], [/gallery/, 'Gallery'], [/log/, 'The logs']]); const m = MILLS[1], no = knock(S, ['“Not until it’s quiet out there!” somebody calls.', '“The key’s in the flour,” somebody says. “Somewhere in the flour.”', '“We’re counting sacks!” somebody calls. “Loudly!”']); latch(S, 'p_21_', () => [[Math.PI, 0], [m.side * Math.PI / 2, GALLERY.y]].map(([a, y]) => ({ x: m.x + Math.cos(a) * 3.3, y: m.y + y, z: m.z + Math.sin(a) * 3.3, s: 'KNOCK', go: no }))); return o; }; }
