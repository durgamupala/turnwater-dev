import { orders } from '../orders';
import { jobs } from './jobs';
import { fewAll, ready, seen } from '../cull';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { OUTDOORS } from '../../inch/places/light';
import { NIGHT } from '../m2/look_gorge';
import { stuffs } from '../m3/look_valley';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { ShopLook } from '../shop_look';
import { View } from '../view';
import type { World } from '../world';
import { RoadLook } from './look_road';
import { GOLD, TownLook } from './look_town';
import { rules } from './rules';
import { AT } from './town';
export const mission: Mission = { n: 11, name: 'Bread for the pass', thanks: 'With thanks to longtail (old cart), Sketchfab, CC BY 4.0, changed for this game.', first: 'p_11_market', sky: GOLD,
  async make(k: Kit) { orders(k.S, 11); const { S, view, world, film, scene } = k, { D, M, shops } = rules(S, k), mats = await stuffs(world.stuff), L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), town = new TownLook(M, D, S, world.stuff, mats), road = new RoadLook(M, S, view, world.stuff, mats), group = new THREE.Group(), first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first; jobs(S, M); await Promise.all([town.load(L), road.load(L)]); group.name = 'mission11'; group.add(town.group, road.group); road.put(group);
    const goods = new THREE.Group(); town.group.add(goods); const wares = new ShopLook(S, shops, { stuff: world.stuff, solids: { add: () => ({}) } } as unknown as World, goods as unknown as THREE.Scene, (id) => (id === 'pies' ? { x: AT + 25.5 - 1.02, z: -4.7, side: 1 } : { x: AT + 14.4 - 1.02, z: 10.6, side: 1 }));
    scene.attach(world.maxim); world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(AT + 29, 17.6, 90.5), s: 0.35 }); (window as never as { m11: unknown }).m11 = { D, M, town, road };
    const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_11_')) first()?.set(S.you.yaw, S.you.pitch); };
    /** day in the town, night in the cellar */ let night = 0; const hour = (n: number) => { if (n === night) return; night = n; OUTDOORS.S6 = n ? NIGHT : GOLD; film.set('S6'); setMood(film); town.light(film, n); view.air = n ? 0.09 : 1; view.lit(n ? [0.12, 0.14, 0.18] : null); };
    const dust = () => { for (const q of M.struck.splice(0)) for (let i = 0; i < q.n * 5; i++) { const c = q.c === 'syrup' ? new THREE.Color(0.35, 0.17, 0.04) : q.c === 'crumbs' ? new THREE.Color(0.75, 0.52, 0.26) : new THREE.Color(0.66, 0.55, 0.40); view.puffs.add({ p: new THREE.Vector3(q.p.x + (Math.random() - 0.5) * 0.8, q.p.y + Math.random() * 0.3, q.p.z + (Math.random() - 0.5) * 0.8), v: new THREE.Vector3((Math.random() - 0.5) * 2.4, 0.6 + Math.random() * 1.4, (Math.random() - 0.5) * 2.4), life: q.c === 'crumbs' ? 0.7 : 1.4 + Math.random(), size: q.c === 'crumbs' ? 0.09 : 0.5, grow: q.c === 'crumbs' ? 0 : 1.6, drag: 1.4, up: q.c === 'crumbs' ? -4 : 0.1, col: c, a: q.c === 'crumbs' ? 0.9 : 0.4 }); } };
    let held = false, wheelT = 0, steamT = 0; const grab = () => { const f = first(); if (f && !held) { held = true; town.hold(f.cam, view.own.root); road.inn.hold(f.cam); } };
    await ready(); fewAll(group, { not: /^$/ }); const budget = view.crowd.budget; const stage: Stage = { group, ground: () => 0, light: (f) => (M.part === 'truck' || M.part === 'plain' ? road.light(f) : town.light(f, night)), leave: () => { view.crowd.budget = budget; view.crowd.close = 16; view.crowd.heroes = 14; hour(0); town.leave(); road.inn.leave(); view.poles = null; view.me.also = null; view.air = 1; view.lit(null); },
      update(dt) { const f = first(); if (!f) return; seen(group); /* a market full of people: the far ones in their plain shape */ view.crowd.budget = M.part === 'market' ? 70000 : 160000; view.crowd.close = M.part === 'market' ? 5 : 16; view.crowd.heroes = M.part === 'market' ? 7 : 14; grab(); if (M.nest) Object.assign(View.NEST2, M.nest); if (M.turnTo !== null) { f.set(M.turnTo, M.pitchTo ?? 0); M.turnTo = M.pitchTo = null; } hour(M.part === 'cellar' ? 1 : 0); const w = dt * S.slow; town.update(w, f.cam); road.update(w); wares.update(); dust(); view.poles = town.poles ?? road.poles; view.me.also = M.hands === 'sack' ? town.hug : null;
        /* the wheels throw up dust */ const R = M.road; if (road.group.visible && M.part === 'plain' && M.inn.steam > 0.02 && (steamT -= w) < 0) { steamT = 0.07; if (Math.random() < M.inn.steam) view.puffs.add({ p: new THREE.Vector3(AT + (Math.random() - 0.5) * 0.3, 1.42, 404.92), v: new THREE.Vector3((Math.random() - 0.5) * 0.5, 1.6 + Math.random(), -R.v * 0.6 + (Math.random() - 0.5) * 0.4), life: 1.5, size: 0.14, grow: 0.8, drag: 0.6, up: 0.7, col: new THREE.Color(0.92, 0.92, 0.92), a: 0.34 }); } if (road.group.visible && R.v > 3 && (wheelT -= w) < 0) { wheelT = 0.09; for (const e of [-0.9, 0.9]) view.puffs.add({ p: new THREE.Vector3(AT + e, 0.15, 399 - Math.random()), v: new THREE.Vector3((Math.random() - 0.5) * 1.5, 0.7, -R.v * 0.75), life: 1.3, size: 0.4, grow: 1.7, drag: 0.4, up: 0.1, col: new THREE.Color(0.68, 0.56, 0.40), a: R.plain ? 0.28 : 0.16 }); } } }; return stage; } };
