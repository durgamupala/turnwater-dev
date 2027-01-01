import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { Outdoors } from '../../inch/places/light';
import { OUTDOORS } from '../../inch/places/light';
import { fewAll, ready, seen } from '../cull';
import { LateLook } from '../late/look_late';
import { DAWN as DAWN18, DUSK as DUSK18, NIGHT as NIGHT18 } from '../m18/look_village';
import type { Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { HillLook } from './look_hill';
import { HouseLook } from './look_house';
import { ThingLook } from './look_things';
import { ground, roomOf, X } from './plan';
import { rules } from './rules';
/* Mission 45, The well of names. plan.ts is convent and mountain as numbers, state.ts what the scenes share, start/siege/morning.ts the ten scenes, light.ts and look_*.ts the picture. */
const K = (r: number, g: number, b: number) => new THREE.Color(r, g, b), D = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).normalize();
type Hour = 'dusk' | 'night' | 'storm' | 'dawn'; const SKY: Record<Hour, Outdoors> = { dusk: { ...DUSK18, dir: D(-0.8, 0.26, 0.42), eye: 0.82, hills: null, air: { ...DUSK18.air, haze: 0.0035 } }, night: { ...NIGHT18, dir: D(-0.42, 0.60, 0.58), sun: { color: K(0.56, 0.72, 1), power: 1.25 }, env: 0.36, eye: 1.5, hills: null }, storm: { ...NIGHT18, dir: D(-0.45, 0.6, 0.5), sun: { color: K(0.62, 0.76, 1), power: 1.5 }, env: 0.58, eye: 1.35, hills: null, air: { cool: K(0.075, 0.095, 0.135), warm: K(0.09, 0.10, 0.13), haze: 0.014, from: 3 } }, dawn: { ...DAWN18, dir: D(0.62, 0.34, 0.50), eye: 0.95, hills: null, air: { ...DAWN18.air, haze: 0.003 } } };
const HOUR: Record<string, Hour> = { path: 'dusk', supper: 'dusk', names: 'storm', page: 'dawn' };
export const mission: Mission = { n: 45, name: 'The well of names', thanks: 'Movements of the Late: 100STYLE by Ian Mason, Sebastian Starke and Taku Komura, CC BY 4.0', first: 'p_45_path', sky: SKY.dusk,
  async make(k) { const { S, view, film } = k, M = rules(S, k.done), l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), H = new HouseLook(), hill = new HillLook(); await Promise.all([H.load(), hill.load(l)]); const Th = new ThingLook(M, H, hill, view, S); await Th.load(l); const late = new LateLook(view, M.late), group = new THREE.Group(); group.name = 'm45'; group.add(hill.group, H.group, Th.group, late.group); view.looks.push(late); await ready(); fewAll(group, { not: /stones45|heaps45/ });
    const start = S.start.bind(S), eye = (a: number, b: number) => (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(a, b); M.eye = eye; S.start = (p) => { const flow = M.flow; start(p); if (String(p).startsWith('p_45_') && !flow) eye(S.you.yaw, S.you.pitch); };
    const cam = view['cam'] as THREE.PerspectiveCamera, at = new THREE.Vector3(); let inn = 0, hour = '' as Hour | ''; const stage: Stage = { group, ground: (x, z) => ground(x, z), light: () => { hour = ''; film.sun.castShadow = true; }, leave: () => { view.air = 1; view.lit(null); Th.leave(); }, update(dt) { seen(group); const h = HOUR[String(S.phase).slice(5)] ?? 'night'; if (h !== hour) { hour = h; OUTDOORS.S6 = SKY[h]; film.set('S6'); setMood(film); film.sun.castShadow = true; view.air = h === 'dawn' ? 0.9 : h === 'dusk' ? 0.6 : 0.3; } const w = dt * (S.dead ? 0.25 : S.slow); cam.getWorldPosition(at); let s: THREE.Object3D | null = group; while (s && !(s as THREE.Scene).isScene) s = s.parent; const r = roomOf(at.x - X, at.y, at.z) ? 1 : 0; inn += (r - inn) * Math.min(1, dt * 4); if (s) (s as THREE.Scene).environmentIntensity = SKY[h].env * (1 - 0.3 * inn); view.lit(inn > 0.5 ? [0.40, 0.27, 0.16] : h === 'dawn' ? [0.9, 0.75, 0.6] : h === 'dusk' ? [0.42, 0.34, 0.34] : [0.17, 0.19, 0.25]); Th.update(w, cam); } };
    Object.assign(window, { m45: { M, H, hill, Th, X } }); return stage; } };
