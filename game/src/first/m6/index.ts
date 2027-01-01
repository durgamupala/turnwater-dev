import { fewer } from '../fewer';
import { plain } from '../plain';
import { near } from '../near';
import { lite, even } from '../lite';
import { signs, tidy } from '../around';
import { CHAT } from './chat';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OUTDOORS } from '../../inch/places/light';
import { HorseLook } from '../m2/look_horses';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { Field, height } from './field';
import { EMBER, FieldLook, GOLD } from './look_field';
import { ThingsLook } from './look_things';
import { rules } from './rules';
export const mission: Mission = { n: 6, name: 'Harvest', thanks: 'With thanks to venik42 (tent), longtail (old cart) and thedrone (sacks), Sketchfab, CC BY 4.0, changed for this game.', first: 'p_6_torch', sky: GOLD,
  async make(k: Kit) { const { S, view, world, film } = k, { F, M } = rules(S, k), look = new FieldLook(F, world.stuff), first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first, l = new GLTFLoader();
    const horses = new HorseLook(M.H, S, world.stuff, view.snd as never), none = { g: new THREE.BoxGeometry(0.1, 0.1, 0.1), m: world.stuff.stone }; const things = new ThingsLook(M, S, view, look, world.stuff); await Promise.all([look.load(), horses.load(l, { rock_b: none, rock_c: none }), things.load(l)]); look.group.add(horses.group, things.group);
    world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(2169, height(2169, -5), -5), s: 0.25 }); (window as never as { m6: unknown }).m6 = { F, M };
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_6_')) first()?.set(S.you.yaw, S.you.pitch); };
    let ember = 0, crack = 0, smoke = 0; const stage: Stage = { group: look.group, ground: height, update(dt) { const f = first(); if (!f) return; const c = f.cam; if (M.turnTo !== null) { f.set(M.turnTo, 0); M.turnTo = null; } if (M.H.turn) { f.set(f.yaw + M.H.turn, f.pitch); M.H.turn = 0; } const e = M.ember > 0.7 ? 1 : 0; if (e !== ember) { ember = e; OUTDOORS.S6 = e ? EMBER : GOLD; film.set('S6'); setMood(film); } look.update(dt * S.slow, c, M.gust); horses.update(dt * S.slow, c); things.update(dt * S.slow, c);
      /* smoke over the flames, the nearest crackles */ smoke -= dt; if (smoke < 0 && F.burning.length) { smoke = 0.09; for (let i = 0; i < 2; i++) { const [x, z] = Field.mid(F.burning[Math.floor(Math.random() * F.burning.length)]), g = 0.10 + Math.random() * 0.16, w = F.wind; view.puffs.add({ p: new THREE.Vector3(x, height(x, z) + 1.6, z), v: new THREE.Vector3(w.x * w.v * 3, 2.4 + Math.random(), w.z * w.v * 3), life: 5 + Math.random() * 3, size: 1.5, grow: 2.6, drag: 0.15, col: new THREE.Color(g * 1.15, g, g * 0.9), a: 0.30 }); } } crack -= dt; if (crack < 0) { crack = 1; const n = F.near(c.position.x, c.position.z, 40); if (n) { crack = 9; view.snd.play('campfire', 1, 0.9, { d: n.d * 0.5 }); } } } }; return stage; } };
/* people by the way, names over the signs, doors that answer */ { const make = mission.make.bind(mission); mission.make = async (k: Kit) => { const o = await make(k), S = k.S; { const l: never[] = []; o.group.traverse((q) => { if (q.name === 'land') l.push(q as never); }); for (const q of l) await even(q); } const light = await lite(o.group, { split: /stook/, shade: true }), up = o.update; o.update = (dt: number) => { up?.call(o, dt); const c = (window as never as { first?: { cam: { position: never } } }).first?.cam; if (c) light.update(c.position); }; near(S, 'p_6_', CHAT, ['p_6_plan']); tidy(S, 'p_6_', (f) => f.own === 'mass'); /* fewer shells and attackers, houses safe */ fewer(S, 'p_6_', { own: ['', 'theirs', 'climbs', 'behind'] }); plain(S, 6); signs(S, 'p_6_', [[/Steam|engine/, 'Engine'], [/Fetch/, 'Fetch them'], [/Horses/, 'Horse'], [/Ricks/, 'The rick'], [/fire|Beat/, 'Fire!'], [/grain/, 'The grain'], [/./, 'Here']]); return o; }; }
