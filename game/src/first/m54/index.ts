import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { Outdoors } from '../../inch/places/light';
import { OUTDOORS } from '../../inch/places/light';
import { AIR } from '../../next/cine';
import { fewAll, ready, seen } from '../cull';
import { SKY as SKY50 } from '../m50';
import { Kit } from '../m50/look_kit';
import type { Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { Ears } from './ears';
import { dark, lit, room, shine, U } from './light';
import { LandLook } from './look_land';
import { LiveLook } from './look_live';
import { TrainLook } from './look_train';
import { ground, X } from './plan';
import { rules } from './rules';
/* Mission 54, Nine tunnels. plan.ts is both trains as numbers, state.ts what the scenes share, one..four.ts the fifteen scenes, light.ts and look_*.ts the picture. */
const K = (r: number, g: number, b: number) => new THREE.Color(r, g, b), D = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).normalize(), day: Outdoors = { ...SKY50.day, dir: D(0.55, 0.40, 0.48), sky: { ...SKY50.day.sky, cover: 0.42, seed: 5.1 }, air: { ...SKY50.day.air, haze: 0.0030 } };
type Hour = 'day' | 'late' | 'gold'; const SKY: Record<Hour, Outdoors> = { day, late: { ...day, dir: D(0.72, 0.30, 0.30), sun: { color: K(1, 0.87, 0.70), power: 4.6 }, sky: { ...day.sky, mid: K(0.44, 0.52, 0.66), low: K(0.80, 0.78, 0.76), cover: 0.5 } }, gold: { ...SKY50.gold, dir: D(0.80, 0.24, 0.20), hills: null } };
const HOUR = (p: string): Hour => (/gun|third|roll|storm|brakes/.test(p) ? 'late' : /nine/.test(p) ? 'gold' : 'day');
export const mission: Mission = { n: 54, name: 'Nine tunnels', first: 'p_54_first', sky: SKY.day,
  async make(k) { const { S, view, film } = k, M = rules(S, k.done), l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), group = new THREE.Group(), kit = new Kit(lit as never); group.name = 'm54'; await kit.load(); const land = new LandLook(M, kit); await land.load(l); const train = new TrainLook(M, kit); train.load(); const live = new LiveLook(M, kit, view, S), ears = new Ears(); group.add(land.group, train.group, live.group); await ready(); fewAll(group, { not: /54$/ });
    const start = S.start.bind(S), eye = (a: number, b: number) => (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(a, b); M.eye = eye; S.start = (p) => { const flow = M.flow; start(p); if (String(p).startsWith('p_54_') && !flow) eye(S.you.yaw, S.you.pitch); };
    const cam = view['cam'] as THREE.PerspectiveCamera, at = new THREE.Vector3(), cool = new THREE.Color(), warm = new THREE.Color(); let hour = '' as Hour | '', inn = 0, car = 0, sun = 1; const add = (x: number, y: number, z: number, vx: number, vy: number, vz: number, life: number, size: number, c: number, a: number) => view.puffs.add({ p: new THREE.Vector3(x, y, z), v: new THREE.Vector3(vx, vy, vz), life, size, grow: 1.8, col: new THREE.Color(c, c * 1.02, c * 1.05), a } as never);
    const stage: Stage = { group, ground: () => ground(), light: () => { hour = ''; film.sun.castShadow = true; }, leave: () => { view.air = 1; view.lit(null); live.leave(); ears.quiet(); }, update(dt) { seen(group); const h = HOUR(String(S.phase).slice(5)); if (h !== hour) { hour = h; OUTDOORS.S6 = SKY[h]; film.set('S6'); setMood(film); film.sun.castShadow = true; cool.copy(AIR.uAirCool.value); warm.copy(AIR.uAirWarm.value); sun = film.sun.intensity; }
      const w = dt * (S.dead ? 0.25 : S.slow); cam.getWorldPosition(at); U.day.value = h === 'gold' ? 0.8 : 0.9; land.update(w, at, 0.9); const t = dark(at.z) ? 1 : 0, c = room(at.x - X, at.y, at.z) ? 1 : 0; if (Math.abs(t - inn) > 0.9 && S.t < 0.3) inn = t; inn += (t - inn) * Math.min(1, dt * 5); car += (c - car) * Math.min(1, dt * 5); let s: THREE.Object3D | null = group; while (s && !(s as THREE.Scene).isScene) s = s.parent; if (s) (s as THREE.Scene).environmentIntensity = SKY[h].env * (1 - 0.72 * inn) * (1 - 0.35 * car * (1 - inn)); film.sun.intensity = sun * (1 - inn) * (1 - 0.75 * car); AIR.uAirCool.value.copy(cool).multiplyScalar(1 - 0.88 * inn); AIR.uAirWarm.value.copy(warm).multiplyScalar(1 - 0.9 * inn); const smoky = M.smoke * (String(S.phase) === 'p_54_smoke' ? 1 : 0); AIR.uAirD.value.x = SKY[h].air.haze * 1.2 + 0.006 * inn + 0.10 * smoky; view.air = 0.8 - 0.5 * inn;
      view.lit(inn > 0.5 ? [0.34, 0.27, 0.20] : [0.9 - 0.3 * car, 0.84 - 0.3 * car, 0.76 - 0.3 * car]); train.update(w, add, 0.85, at, !M.E.on); live.update(w, at, 0.85, inn); ears.update(w, M, S, cam, view.snd as never, inn, car); shine([...train.lamps, ...live.lamps, ...land.lamps], at.x - X, at.y, at.z); } };
    Object.assign(window, { m54: { M, X, land, train, S } }); return stage; } };
