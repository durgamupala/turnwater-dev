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
import type { Clip, Dress } from '../../next/crowd';
import { LateLook } from '../late/look_late';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { V } from '../things';
import { WAY } from './dam';
import { EVENING, LakeLook, MORNING } from './look_lake';
import { VillageLook } from './look_village';
import { BELL, DAM, height, HOUSES, NAVE, RAFT, ROW, RUNGS, seat, TOWER, WHEELS, X } from './plan';
import { rules } from './rules';
import type { Sitter, Village } from './village';
/* Mission 24, The drowned village. plan.ts the village as numbers, village.ts the lake, the bell, boats and raft, dam/mud/church.ts the seven parts, look_lake.ts and look_village.ts the pictures. */
export const mission: Mission = { n: 24, name: 'The drowned village', thanks: 'Movements of the Late: 100STYLE by Ian Mason, Sebastian Starke and Taku Komura, CC BY 4.0', first: 'p_24_dam', sky: MORNING,
  async make(k: Kit) { const { S, view, world, film } = k, { Q, nav } = rules(S, k), l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first;
    const lake = new LakeLook(Q), vill = new VillageLook(Q, world.stuff), late = new LateLook(view, Q.late), group = new THREE.Group(); await Promise.all([lake.load(l), vill.load(l)]); group.add(lake.group, vill.group, late.group); view.looks.push(late); (window as never as { m24: unknown }).m24 = { Q, nav, k, WAY, HOUSES, BELL, TOWER, NAVE, RUNGS, seat, X, height, lake, vill };
    const C = view.crowd, ids = new Map<Sitter, { id: number; ice: number }>(); let t = 0, evening = false, mist = 0, budget = C.budget; const free = () => { for (const q of ids.values()) C.remove(q.id); ids.clear(); };
    /** everybody in the church: grey as the lake until his own says his name */ const sit = (dt: number) => { const now = new Set(Q.sitters); for (const [s, q] of ids) if (!now.has(s)) { C.remove(q.id); ids.delete(s); } for (const s of Q.sitters) { let q = ids.get(s); if (!q) { if (C.stats.alive > 440) continue; const id = C.add(s.folk ? 'civilian' : 'soldier', s.dress as Dress); C.unarm(id); q = { id, ice: 0.36 }; ids.set(s, q); } const p = seat(s.k, s.q), up = s.gone > 0 || s.up > 0, a = Math.min(1, s.t / 0.7), in_ = ROW * (up ? Math.min(1, Math.max(s.gone, s.up) / 0.7) : 1 - a * a * (3 - 2 * a)); q.ice += ((s.gone ? 0 : 0.36) - q.ice) * Math.min(1, dt * 2.2); C.set(q.id, p.x + in_, 0, p.z, Math.PI / 2, (s.gone ? 'IdleA' : up || s.t < 0.35 ? 'LateStandA' : s.mother && Q.names > 5 ? 'SitUp' : 'Sit') as Clip, t + s.seed * 4); C.fx(q.id, { ice: q.ice, cut: s.gone > 1.9 ? Math.min(0.97, (s.gone - 1.9) / 1.4) : 0, flash: s.gone ? 0.08 * Math.min(1, s.gone) : 0 }); } };
    /** breath of the lake, and spray where the gates are open */ const air = (dt: number, c: THREE.Vector3) => { const R = Math.random; if ((mist -= dt) < 0) { mist = 0.35; if (Q.W > 0.8) { const a = R() * 6.28, r = 9 + R() * 30, x = c.x + Math.cos(a) * r, z = c.z + Math.sin(a) * r; if (x > X + DAM.x + 4 && height(x, z) < Q.W - 0.2) view.puffs.add({ p: V(x, Q.W + 0.5, z), v: V(0.25, 0.05, 0.1), life: 7, size: 2.6, grow: 1.7, drag: 0.1, col: new THREE.Color(0.36, 0.77, 0.78), a: 0.10 }); } } if (Q.jet > 0.1 && c.x < X - 40) for (const [i, w] of WHEELS.entries()) if (Q.gates[i] >= 1 && R() < dt * 11) view.puffs.add({ p: V(X + DAM.x - 18 - R() * 6, -13 + R() * 4, w.z + (R() - 0.5) * 6), v: V(-3, 4 + R() * 3, (R() - 0.5) * 3), life: 2.6, size: 2.4, grow: 2.2, drag: 0.7, col: new THREE.Color(0.82, 0.86, 0.87), a: 0.30 }); };
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_24_')) { free(); first()?.set(S.you.yaw, S.you.pitch); } };
    const light = (f: Film) => { f.sun.castShadow = true; f.cine.grade.shafts *= 0.7; }; const stage: Stage = { group, ground: (x, z) => Q.ground(x, z), light: (f) => { evening = false; lake.sun(false); budget = C.budget; C.budget = 210000; light(f); }, leave() { free(); C.budget = budget; },
      update(dt) { const f = first(); if (!f) return; if (Q.turnTo !== null) { f.set(Q.turnTo, Q.pitchTo); Q.turnTo = null; Q.pitchTo = 0; } if (!S.phase.startsWith('p_24_')) return; const e = S.phase === 'p_24_end' || S.phase === 'p_24_rise'; if (e !== evening) { evening = e; OUTDOORS.S6 = e ? EVENING : MORNING; film.set('S6'); setMood(film); light(film); lake.sun(e); } const d = dt * S.slow; t += d; lake.update(d); vill.update(d); sit(d); air(d, f.cam.position); } }; return stage; } };
void RAFT;
/* people by the way, names over the signs, doors that answer */ { const make = mission.make.bind(mission); mission.make = async (k: Kit) => { const o = await make(k), S = k.S; { const l: never[] = []; o.group.traverse((q) => { if (q.name === 'land') l.push(q as never); }); for (const q of l) await even(q); } const light = await lite(o.group, { split: /rock_|cart|sacks|crate/, shade: true }), up = o.update; o.update = (dt: number) => { up?.call(o, dt); const c = (window as never as { first?: { cam: { position: never } } }).first?.cam; if (c) light.update(c.position); }; near(S, 'p_24_', CHAT, ['p_24_names']); /* fewer shells and attackers, houses safe */ fewer(S, 'p_24_', { own: ['', 'rush', 'bags', 'slope'] }); plain(S, 24); signs(S, 'p_24_', [[/raft/, 'The raft'], [/bell/, 'The bell'], [/gates|wheel/, 'A wheel'], [/stairs/, 'The stairs'], [/rungs/, 'The rungs'], [/roof/, 'The church'], [/tower/, 'The tower'], [/the key|the grease|the book/, 'Look here'], [/church/, 'The church']]); const Q = (window as unknown as { m24: { Q: Village } }).m24.Q, sami = knock(S, ['“Not yet!” Sami calls down. “She’s still deciding which way to fall.”', '“It’s barred from up here,” calls Sami. “Take the long way, I’m told it’s lovely.”', '“Who is it?” asks Sami. “If you’re wet, it’s the wrong door.”']); latch(S, 'p_24_', () => [{ x: TOWER.x - TOWER.h, y: height(TOWER.x - TOWER.h - 0.5, 0), z: 0, s: Q.open || Q.W > 0.5 ? '' : 'KNOCK', go: sami }]); return o; }; }
