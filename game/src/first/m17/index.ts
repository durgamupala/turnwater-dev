import { fewer } from '../fewer';
import { plain } from '../plain';
import { near } from '../near';
import { lite, even } from '../lite';
import { signs, tidy } from '../around';
import { CHAT } from './chat';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Film } from '../../inch/film';
import { OUTDOORS } from '../../inch/places/light';
import { HorseLook } from '../m2/look_horses';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { END, FieldLook, FROST, LOW, NOON } from './look_field';
import { HostLook, nearHorses } from './look_host';
import { height } from './plan';
import { rules } from './rules';
/* Mission 17, The field of stoves. plan.ts the plain as numbers, host.ts the two armies, battle.ts the fight in three lanes, one/two/three/four.ts the parts in order, look_*.ts the pictures. */
const SKY = { frost: FROST, noon: NOON, low: LOW, end: END };
export const mission: Mission = { n: 17, name: 'The field of stoves', thanks: 'With thanks to longtail (old cart) and Yevhenii_D (howitzer), Sketchfab, CC BY 4.0, changed for this game.', first: 'p_17_first', sky: FROST,
  async make(k: Kit) { const { S, view, world, film } = k, { M, B, nav } = rules(S, k), first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first, l = new GLTFLoader(), look = new FieldLook(M, world.stuff), near = nearHorses(M), horses = new HorseLook(near, S, world.stuff, view.snd as never), host = new HostLook(M, view, world.stuff, near), none = { g: new THREE.BoxGeometry(0.1, 0.1, 0.1), m: world.stuff.stone };
    await Promise.all([look.load(l), horses.load(l, { rock_b: none, rock_c: none }), host.load()]); look.group.add(horses.group, host.group); (window as never as { m17: unknown }).m17 = { M, B, nav, look, host, k }; const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_17_')) first()?.set(S.you.yaw, S.you.pitch); };
    let sky = 'frost', budget = view.crowd.budget; const light = (f: Film) => { const g = f.cine.grade; f.sun.castShadow = true; g.shafts *= 0.6; }; const stage: Stage = { group: look.group, ground: height, light: (f) => { sky = 'frost'; budget = view.crowd.budget; view.crowd.budget = 180000; light(f); }, leave() { view.crowd.budget = budget; },
      update(dt) { const f = first(); if (!f) return; const c = f.cam; if (M.turnTo !== null) { f.set(M.turnTo, 0); M.turnTo = null; } if (M.H.turn) { f.set(f.yaw + M.H.turn, f.pitch); M.H.turn = 0; } if (S.phase.startsWith('p_17_') && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); light(film); } look.update(dt * S.slow, c); horses.update(dt * S.slow, c); host.update(dt * S.slow, c, 0); } }; return stage; } };
/* people by the way, names over the signs, doors that answer */ { const make = mission.make.bind(mission); mission.make = async (k: Kit) => { const o = await make(k), S = k.S; { const l: never[] = []; o.group.traverse((q) => { if (q.name === 'land') l.push(q as never); }); for (const q of l) await even(q); } const light = await lite(o.group, { split: /apples|stoves|piles|gun|wagon/, shade: true }), up = o.update; o.update = (dt: number) => { up?.call(o, dt); const c = (window as never as { first?: { cam: { position: never } } }).first?.cam; if (c) light.update(c.position); }; near(S, 'p_17_', CHAT, ['p_17_mirror', 'p_17_same']); tidy(S, 'p_17_', (f) => f.own === 'mass'); /* fewer shells and attackers, houses safe */ fewer(S, 'p_17_', { own: ['', 'row', 'rush'] }); plain(S, 17); signs(S, 'p_17_', [[/brickworks/, 'Brickworks'], [/waiting/, 'Rustem'], [/wagons/, 'Iron'], [/Home/, 'Home'], [/guns/, 'Their gun'], [/flag/, 'The hill'], [/wounded/, 'Wounded'], [/row/, 'Next row']]); return o; }; }
