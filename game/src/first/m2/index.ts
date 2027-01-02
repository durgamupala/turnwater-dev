import { fewer } from '../fewer';
import { plain } from '../plain';
import { near } from '../near';
import { lite, even } from '../lite';
import { latch, signs } from '../around';
import { DOOR, HUT, PEN } from './places';
import { CHAT } from './chat';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OUTDOORS } from '../../inch/places/light';
import { setMood } from '../mood';
import type { Kit, Mission, Stage } from '../missions';
import { BridgeLook } from './look_bridge';
import { CampLook } from './look_camp';
import { rules } from './rules';
import { View } from '../view';
import { NEST } from './places';
import { DAWN, GorgeLook, NIGHT } from './look_gorge';
import { TentLook } from './look_tents';
import { HorseLook } from './look_horses';
const MOON = new THREE.Color(0.8, 0.96, 1.25);
export const mission: Mission = { n: 2, name: 'The canyon road', thanks: 'With thanks to longtail (old cart), Yevhenii_D (howitzer) and thedrone (sacks), Sketchfab, CC BY 4.0, changed for this game.', first: 'p_2_ride', sky: NIGHT,
  async make(k: Kit) {
    const { S, film, view, world } = k, { g, M } = rules(S, k), first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first;
    (window as never as { m2: unknown }).m2 = { M }; /* for the checks */ const look = new GorgeLook(g, S.solids), horses = new HorseLook(M, S, world.stuff, view.snd as never), l = new GLTFLoader(); await look.load(film.gl); await horses.load(l, look.stuff); const camp = new CampLook(M, g, S, world.stuff); await camp.load(l, look.stuff, world.maxim); const tents = new TentLook(M, g, world.stuff); await tents.load(); look.group.add(tents.group); const over = new BridgeLook(M, g, S, world.stuff); look.group.add(horses.group, camp.group, over.group); /* the machine gun stands in the town's group, which is put away here */ k.scene.attach(world.maxim);
    world.fires.length = 0; look.fires.push(...camp.fires, ...tents.flames); for (const f of camp.fires.slice(0, -1)) world.fires.push({ p: f.p.clone(), s: 0.25 * f.k });
    /* a new part begins: you look where it wants you to */ const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_2_')) first()?.set(S.you.yaw, S.you.pitch); };
    /* smoke and dust are drawn as if it were day: by night they get what the moon gives, only fire keeps its own light */ const puff = view.puffs.add.bind(view.puffs); view.puffs.add = (q) => { if (look.group.visible && !q.kind) { const c = q.col!.clone(); q = { ...q, col: c.multiplyScalar(0.17).multiply(MOON), a: (q.a ?? 1) * 0.8 }; } puff(q); };
    let dawn = 0, hum = 0, creak = 0, crack = 0; const stage: Stage = { group: look.group, ground: g.y, light: (f) => { look.light(f, M.dawn > 0);  for (const p of (view.puffs as unknown as { pools: { m: THREE.ShaderMaterial }[] }).pools) (p.m.uniforms.uSunC.value as THREE.Color).setRGB(...(M.dawn ? [0.7, 0.55, 0.4] : [0.10, 0.13, 0.19]) as [number, number, number]); }, update(dt) { const f = first(), c = f?.cam; if (!f || !c) return; if (M.face) { f.set(...M.face); M.face = null; } if (M.turn) { if (/ride|road|home|bridge/.test(S.phase)) f.set(f.yaw + M.turn, f.pitch); M.turn = 0; } if (dawn !== M.dawn) { dawn = M.dawn; OUTDOORS.S6 = dawn ? DAWN : NIGHT; film.set('S6'); setMood(film); stage.light!(film); } look.update(dt, c, film.gl.domElement.height); horses.update(dt * S.slow, c); camp.update(dt * S.slow, c); tents.eye = S.you; tents.update(dt * S.slow); tents.group.visible = c.position.x < 2230 && c.position.x > 1800; over.update(c); /* the wagon's creak, the nearest fire */ hum -= dt; if (hum < 0) { hum = 0.5; const w = M.wagons.find((q) => q.v > 2); if (w && creak < 0) { creak = 11.4; view.snd.play('cart', 1, 0.5, { d: Math.hypot(w.x - c.position.x, w.z - c.position.z) }); } const d = Math.min(...camp.fires.map((q) => q.p.distanceTo(c.position))); if (d < 16 && crack < 0) { crack = 13.3; view.snd.play('campfire', 1, 0.7, { d }); } } creak -= dt; crack -= dt; View.NEST2.x = M.nest.x; View.NEST2.z = M.nest.z; View.NEST2.y = S.phase === 'p_2_home' ? M.nest.y : g.y(M.nest.x, M.nest.z); if (S.phase !== 'p_2_home') { M.nest.x = NEST.x; M.nest.z = NEST.z; } } }; return stage;
  } };
/* people by the way, names over the signs, doors that answer */ { const make = mission.make.bind(mission); mission.make = async (k: Kit) => { const o = await make(k), S = k.S; { const l: never[] = []; o.group.traverse((q) => { if (q.name === 'gorge') l.push(q as never); }); for (const q of l) await even(q); } const light = await lite(o.group, { split: /rock_|isle|sacks|mesh|peb/, shade: true, not: /^camp(cloth|bed|blanket|lamp|tent)/ }), up = o.update; o.update = (dt: number) => { up?.call(o, dt); const c = (window as never as { first?: { cam: { position: never } } }).first?.cam; if (c) light.update(c.position); }; near(S, 'p_2_', CHAT, ['p_2_count', 'p_2_folk']); /* fewer shells and attackers, houses safe */ fewer(S, 'p_2_', { own: ['', 'rush', 'more'] }); plain(S, 2); signs(S, 'p_2_', [[/wagons|Back to the others/, 'Wagons'], [/ledge/, 'The ledge'], [/steep path/, 'Up'], [/stream|horses/, 'Their horses'], [/camp|front tents/, 'The camp'], [/field gun/, 'Field gun'], [/bridge/, 'The bridge'], [/last one/, 'The last one'], [/word|running/, 'Him'], [/wagon|driver/, 'Their wagon'], [/home/, 'Home']]); const sol = (id: string) => S.solids.list.find((q) => q.id === id)!; latch(S, 'p_2_', () => { const a = sol('hut_door'), b = sol('hut_leaf'), g = sol('pen_gate'); return [{ x: HUT.x + DOOR.x, y: S.solids.ground(HUT.x, HUT.z), z: HUT.z - HUT.hz, s: a.off ? 'SHUT DOOR' : 'OPEN DOOR', go: () => { a.off = !a.off; b.off = !a.off; S.ev.push({ k: 'sound', s: 'door', n: 0.7 }); } }, { x: PEN.gate, y: S.solids.ground(PEN.gate, PEN.z1), z: PEN.z1, s: g.off ? 'SHUT GATE' : 'OPEN GATE', go: () => { g.off = !g.off; S.ev.push({ k: 'sound', s: 'wood', n: 0.6 }); } }]; }); return o; }; }
