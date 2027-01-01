import * as THREE from 'three';
import type { Outdoors } from '../../inch/places/light';
import { toSun } from '../../inch/places/light';
import { ready, fewAll } from '../cull';
import type { Mission, Stage } from '../missions';
import { EYE, BURN, HouseLook } from './look_house';
import { LandLook } from './look_land';
import { ThingsLook } from './look_things';
import { ground, indoors, room, up, X } from './plan';
import { rules } from './rules';
/* Mission 34, Two letters: plan.ts is the town hall as numbers, state.ts what the scenes share, the scenes stand in order in talk, fight and after.ts, look_*.ts the pictures. */
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** ten o'clock in summer, hay weather */
const SUMMER: Outdoors = { dir: toSun(126, 41), sun: { color: C(1, 0.92, 0.79), power: 4.7 }, env: 0.86, eye: 1.0, sky: { zenith: C(0.17, 0.27, 0.45), mid: C(0.36, 0.46, 0.60), low: C(0.66, 0.70, 0.73), glow: C(1.05, 0.95, 0.78), disc: C(70, 60, 42), cloudLit: C(1.35, 1.3, 1.22), cloudDark: C(0.42, 0.46, 0.52), ground: C(0.13, 0.135, 0.10), cover: 0.58, seed: 3.4, scale: 0.95 }, air: { cool: C(0.42, 0.48, 0.55), warm: C(0.52, 0.48, 0.39), haze: 0.0034, from: 8 }, walls: { sky: C(0.8, 0.8, 0.8), noon: 1, lamps: 0 }, hills: null };
export const mission: Mission = { n: 34, name: 'Two letters', thanks: 'With thanks to Josué Boisvert (cow in the paintings), Sketchfab, CC BY 4.0, changed for this game.', first: 'p_34_line', sky: SUMMER,
  async make(k) { const { S, view, world } = k, M = rules(S, k.done), H = new HouseLook(world.stuff), L = new LandLook(world), group = new THREE.Group(); group.name = 'm34'; await Promise.all([H.load(), L.load()]); group.add(H.group, L.group); await ready(); fewAll(group, { not: /woods|turf/ }); const T = new ThingsLook(H, M, view.crowd, view as never); T.make(); group.add(T.group);
    const start = S.start.bind(S), eye = (a: number, b: number) => (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(a, b); M.eye = eye; S.start = (p) => { start(p); if (String(p).startsWith('p_34_')) eye(S.you.yaw, S.you.pitch); };
    const cam = view['cam'] as THREE.PerspectiveCamera, at = new THREE.Vector3(); let scene: THREE.Scene | null = null, inn = 0; const stage: Stage = { group, ground: (x, z) => ground(x, z), light: (f) => { scene = (f as unknown as { scene?: THREE.Scene }).scene ?? null; f.sun.castShadow = true; }, leave: () => { view.air = 1; up.on = false; }, update(dt) { const w = dt * (S.dead ? 0.25 : S.slow); cam.getWorldPosition(at); let s: THREE.Object3D | null = group; while (s && !(s as THREE.Scene).isScene) s = s.parent; scene = s as THREE.Scene | null; const r = indoors(at.x - X, at.z) && at.y < 5 ? (room(at.x - X, at.z) === 'hohl' ? 0.7 : 1) : 0; inn += (r - inn) * Math.min(1, dt * 3); EYE.value = 1 + 1.5 * inn; if (scene) scene.environmentIntensity = SUMMER.env * EYE.value; view.air = 1 - 0.45 * inn; BURN.value = M.burn; L.update(w, at); T.update(w, String(S.phase).startsWith('p_34_') ? String(S.phase) : 'p_34_line'); L.gapWall.visible = !M.broken; L.rubble.visible = M.broken; } };
    Object.assign(window, { m34: { M, H, L, T, X } }); return stage; } };
