import { voices } from '../voices';
import { how } from '../how';
import { plain } from '../plain';
import { told } from '../told';
import * as PL from './plan';
import { lighten, shade } from '../light_shape';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { OUTDOORS, type Outdoors } from '../../inch/places/light';
import { DAWN as DAWN18, DUSK as DUSK18, NIGHT as NIGHT18 } from '../m18/look_village';
import { Thin } from '../m19/thin';
import { Fewer } from '../few';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { PassLive } from './look_live';
import { PassLook } from './look_pass';
import { ground, X } from './plan';
import { rules } from './rules';
import type { Sky } from './state';
/* Mission 25, "The pass". plan.ts is the mountain as numbers and how deep the snow lies, state.ts what all parts share, up/mid/last.ts the nine parts, look_pass.ts the place, look_live.ts what moves. */
const K = (r: number, g: number, b: number) => new THREE.Color(r, g, b), D = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).normalize();
const day: Outdoors = { dir: D(-0.55, 0.52, 0.5), sun: { color: K(1, 0.92, 0.80), power: 4.6 }, env: 1.0, eye: 0.86, sky: { zenith: K(0.12, 0.26, 0.54), mid: K(0.34, 0.51, 0.75), low: K(0.72, 0.79, 0.85), glow: K(1.0, 0.92, 0.80), disc: K(70, 60, 45), cloudLit: K(1.4, 1.36, 1.32), cloudDark: K(0.52, 0.58, 0.68), ground: K(0.42, 0.45, 0.50), cover: 0.42, seed: 3.3, scale: 1.1 }, air: { cool: K(0.46, 0.57, 0.70), warm: K(0.55, 0.50, 0.42), haze: 0.0022, from: 0 }, walls: { sky: K(0.80, 0.83, 0.88), noon: 1, lamps: 0.1 }, hills: null };
const SKY: Record<Sky, Outdoors> = { day, clear: { ...day, dir: D(0.62, 0.36, 0.45), sun: { color: K(1, 0.88, 0.70), power: 5.0 }, sky: { ...day.sky, cover: 0.12 } }, dawn: { ...DAWN18, dir: D(0.75, 0.22, 0.45), eye: 1.0, hills: null, air: { ...day.air, haze: 0.004 } }, dusk: { ...DUSK18, dir: D(-0.80, 0.24, 0.42), eye: 1.0, hills: null, air: { ...day.air, cool: K(0.26, 0.31, 0.44), haze: 0.003 } }, night: { ...NIGHT18, dir: D(-0.35, 0.62, 0.55), eye: 1.7, hills: null }, storm: { ...NIGHT18, dir: D(-0.45, 0.6, 0.5), sun: { color: K(0.62, 0.76, 1), power: 1.6 }, env: 0.62, eye: 1.25, hills: null, air: { cool: K(0.085, 0.11, 0.155), warm: K(0.09, 0.11, 0.15), haze: 0.011, from: 2 } } };
export const mission: Mission = { n: 25, name: 'The pass', first: 'p_25_snow', sky: SKY.storm,
  async make(k: Kit) { voices(k.view.snd); const { S, view, world, film } = k, { M, nav } = rules(S, k), l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), L = new PassLook(world.stuff); await L.load(l); const live = new PassLive(M, k, L); await live.load(); const group = new THREE.Group(); group.add(L.group, live.group); world.fires.length = 0; world.fires.push({ p: new THREE.Vector3(X + 700, -60, 0), s: 0.01 });
    const fewer = new Fewer(); { const l: THREE.InstancedMesh[] = []; group.traverse((o) => { if ((o as THREE.InstancedMesh).isInstancedMesh && ['rocks', 'firs', 'firs far'].includes(o.name)) l.push(o as THREE.InstancedMesh); }); for (const o of l) fewer.few(o, o.name === 'rocks' ? { far: 38, cells: 9 } : {}); }
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first; Object.assign(window, { m25: { M, nav, L, live, k } }); const start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_25_')) first()?.set(S.you.yaw, S.you.pitch); }; let sky = ''; const thin = new Thin(L.things as unknown as THREE.Scene);
    const light = () => { film.sun.castShadow = true; view.air = M.sky === 'storm' ? 0.5 : 0.9; };
    const stage: Stage = { group, ground, light: () => { sky = ''; live.enter(); }, update(dt) { const f = first(); if (!f) return; if (M.turnTo) { f.set(...M.turnTo); M.turnTo = null; } fewer.look(f.cam); if (M.on && M.sky !== sky) { sky = M.sky; OUTDOORS.S6 = SKY[M.sky]; film.set('S6'); setMood(film); light(); } const w = dt * (S.dead ? 0.25 : S.slow); L.update(dt, f.cam.position, M.works); live.update(w, f.cam); thin.update(dt, f.cam.position); }, leave() { live.leave(); thin.off(); view.air = 1; } }; shade(group, k.scene, k.film.sun); await lighten(group); plain(S, 25); how(S, 25); told(S, 25, PL.THINGS, PL.X, PL.ground); return stage; } };
