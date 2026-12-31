import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Kit, Mission, Stage } from '../missions';
import { Gorge, hook } from './gorge';
import { GorgeLook, NIGHT } from './look_gorge';
import { HorseLook } from './look_horses';
import { ride } from './ride';
import { Road } from './state';
const MOON = new THREE.Color(0.8, 0.96, 1.25);
export const mission: Mission = { n: 2, name: 'The canyon road', first: 'p_2_ride', sky: NIGHT,
  async make(k: Kit) {
    const { S, film, view, world } = k, g = new Gorge(), M = new Road(g), first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; yaw: number; pitch: number; set(y: number, p: number): void } }).first;
    const look = new GorgeLook(g, S.solids), horses = new HorseLook(M, S, world.stuff, view.snd as never), l = new GLTFLoader(); await look.load(film.gl); await horses.load(l, look.stuff); hook(S.solids, g); look.group.add(horses.group);
    Object.assign(S.parts, ride(M)); S.parts.p_2_posts = { start() {}, step() {} };
    world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(2000, 0.3, 0), s: 0.6 }); look.fires.push({ p: new THREE.Vector3(2000, 0.1, 0), k: 1, on: true });
    /* smoke and dust are drawn as if it were day: by night they get what the moon gives, only fire keeps its own light */ const puff = view.puffs.add.bind(view.puffs); view.puffs.add = (q) => { if (look.group.visible && !q.kind) { const c = q.col!.clone(); q = { ...q, col: c.multiplyScalar(0.17).multiply(MOON), a: (q.a ?? 1) * 0.8 }; } puff(q); };
    const stage: Stage = { group: look.group, ground: g.y, light: (f) => { look.light(f); for (const p of (view.puffs as unknown as { pools: { m: THREE.ShaderMaterial }[] }).pools) (p.m.uniforms.uSunC.value as THREE.Color).setRGB(0.10, 0.13, 0.19); }, update(dt) { const f = first(), c = f?.cam; if (!f || !c) return; if (M.turn) { if (S.phase === 'p_2_ride') f.set(f.yaw + M.turn, f.pitch); M.turn = 0; } look.update(dt, c, film.gl.domElement.height); horses.update(dt * S.slow, c); } }; return stage;
  } };
