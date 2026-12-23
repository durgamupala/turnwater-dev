import * as THREE from 'three';
import { ss, V } from '../proof/common';
import type { Card } from '../proof/fx';

/** what you can throw the wreck at, and how it can end */
export type Pick = 'gate' | 'ship' | 'line';
export type End = Pick | 'miss';
export const PICKS: readonly Pick[] = ['ship', 'gate', 'line'];
/** seconds of story in the air, by where it goes */
export const AIR: Record<End, number> = { gate: .8, ship: .85, line: .7, miss: 1.15 };
/** after the airship is hit: how long until its halves come down on the towers */
export const DROP = 1.7, /** where its right half comes to earth, among their men before the gate */ LANDS = V(-3, 0, -146);

const M4 = () => new THREE.Matrix4(), R0 = (i: number) => { const x = Math.sin(i * 53.9 + 17.1) * 43758.5453; return x - Math.floor(x); };

// ---------- the eye. From the stop on it is two still pictures and one move: the choice, then a long lens over your shoulder at what you picked
type Eye = readonly [x: number, y: number, z: number, yaw: number, pitch: number, roll: number, fov: number];
export const CHOOSE: Eye = [2.35, 2.6, 4.6, 0, 14.5, -.6, 64];
const LENS: Record<End, Eye> = { gate: [1.75, 2.5, 5.3, .6, 7.6, 0, 35], ship: [1.75, 2.4, 5.3, 1.5, 17.0, 0, 48], line: [1.35, 3.3, 5.3, -4, 2.8, 0, 40], miss: [1.7, 2.6, 5.3, 6, 8.6, 0, 42] };
/** the lens while the end plays: it leans in slowly, and follows what falls */
export const lens = (e: End, g: number, to: THREE.Vector3): number[] => { const o = [...LENS[e]], late = Math.max(0, g); if (e === 'ship') { const d = ss(.35, DROP, g); o[3] = Math.atan2(o[0] - to.x, o[2] - to.z) * 57.3 * .62; o[4] -= 8.5 * d; o[6] -= 10 * d; o[3] += (1.2 - o[3]) * d; } if (e === 'line') { const d = 1 - Math.exp(-late * 1.1); o[3] += 8.2 * d; o[6] -= 4 * d; } o[6] -= 2.2 * (1 - Math.exp(-late * .35)); return o; };

// ---------- the second airship: it drifts over their gate while you choose
const S2 = .62, HOME = V(-34, 101, -205), Q2 = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 2.72, .04));
export class Second {
  /** 0 while it is still the far speck, 1 when it has come in */ near = 0; /** seconds it has been drifting */ clock = 0;
  constructor(private speck: THREE.Vector3) {}
  at() { const c = this.clock, k = this.near; return this.speck.clone().lerp(V(HOME.x + 15 * Math.sin(c * 1.15), HOME.y + 5 * Math.sin(c * 1.9 + 1), HOME.z), k); }
  whole() { return M4().compose(this.at(), Q2, V(S2, S2, S2).multiplyScalar(.5 + .5 * this.near)); }
  /** half a (0 tail, 1 nose) g seconds after the blow: both hang a moment, then come down on a tower each */
  half(i: number, g: number) {
    const m = this.whole(); if (g <= 0) return m; const c = V(i ? 36 : -14, 0, 0).applyMatrix4(m), out = V(i ? 1 : -1, 0, 0).transformDirection(m), side = out.x > 0 ? 1 : -1, land = side > 0 ? LANDS.clone().setY(6) : V(-27, 48, -210), u = Math.min(1, g / DROP), sink = side > 0 ? 0 : Math.max(0, g - DROP);
    const p = c.clone().lerp(land, u); p.y = c.y + 9 * u - (c.y + 9 - land.y) * u * u - Math.min(60, 9 * sink * sink + 6 * sink); const q = new THREE.Quaternion().setFromAxisAngle(V(.25, .2 * side, 1).normalize(), -side * (.95 * u * u + .22 * Math.min(1, sink)));
    return m.premultiply(M4().makeTranslation(-c.x, -c.y, -c.z)).premultiply(M4().makeRotationFromQuaternion(q)).premultiply(M4().makeTranslation(p.x, p.y, p.z));
  }
}

// ---------- the line: where the wreck lands, which way it rolls, and how it slows
export const ROLL = { a: V(17, 0, -66), b: V(-15, 0, -98), k: 1.0, wide: 9.5 };
const along = ROLL.b.clone().sub(ROLL.a), LONG = along.length(); along.normalize();
export const rollU = () => ({ a: new THREE.Vector4(ROLL.a.x, ROLL.a.z, along.x, along.z), t: new THREE.Vector4(1e9, LONG, ROLL.k, ROLL.wide) });
/** how far along it is, 0 to 1, g seconds after it lands */
const rolled = (g: number) => 1 - Math.exp(-Math.max(0, g) * ROLL.k);
export const rollAt = (g: number, ground: (x: number, z: number) => number) => { const p = ROLL.a.clone().addScaledVector(along, LONG * rolled(g)); p.y = ground(p.x, p.z); return p; };
/** the nose lying on its side, open end to you, turning as it goes. mid = the point of the hull it turns about */
export function rolling(g: number, mid: THREE.Vector3, ground: (x: number, z: number) => number) {
  const p = rollAt(g, ground), bounce = g < 0 ? 0 : 3.2 * Math.abs(Math.sin(g * 4.2)) * Math.exp(-g * 2.4), axis = along.clone().cross(V(0, 1, 0)).normalize(); if (axis.z > 0) axis.negate(); const d = axis.setY(-.13).normalize(), z = d.clone().cross(V(0, 1, 0)).normalize(), R = M4().makeBasis(d, z.clone().cross(d), z);
  return R.multiply(M4().makeRotationX(-LONG * rolled(g) / 8.6)).multiply(M4().makeTranslation(-mid.x, 0, 0)).premultiply(M4().makeTranslation(p.x, p.y + 7.4 + bounce, p.z));
}

// ---------- fire and earth for the ends that are not the gate
const SOOT = [.085, .08, .08] as const, EARTH = [.36, .29, .22] as const;
/** one hard burst: a short white heart, fire that turns to soot, r metres across */
export function burst(L: Card[], p: THREE.Vector3, g: number, r: number, rn: (i: number) => number, seed: number, n = 14) {
  if (g <= 0 || g > 2.6) return; const e = 1 - Math.exp(-g * 7);
  if (g < 1) for (let i = 0; i < n; i++) { const b = g - (i % 4) * .025, an = i * 2.4 + seed, q = Math.sqrt((i + .5) / n); if (b > 0) L.push({ fire: true, p: p.clone().add(V(Math.cos(an) * q * r * e, Math.sin(an) * q * r * .8 * e + b * r * .3, rn(i + seed) * r * .3)), s: r * (.18 + .30 * e) * (1 + .5 * rn(i * 3 + seed)), f: 9 + b * 44, glow: 1.5 + 6 * Math.exp(-b * 9), a: ss(0, .02, b) * ss(.55, .15, b), tint: SOOT, flip: i % 2 ? 1 : -1, rot: rn(i * 5 + seed) * 1.5, under: 2 }); }
  for (let i = 0; i < 9; i++) { const b = g - .1 - (i % 4) * .05; if (b > 0) L.push({ p: p.clone().add(V(rn(i * 7 + seed) * r * .8 * e, rn(i * 7 + seed + 1) * r * .5 * e + b * r * .35, -2)), s: r * (.25 + .4 * e) * (1 + .3 * rn(i + seed)), f: 7 + b * 9, a: .6 * ss(0, .12, b) * ss(1.7, .6, b), tint: SOOT, flip: i % 2 ? 1 : -1, rot: rn(i + seed + 9), under: 5 * Math.exp(-b * 3) }); }
}
/** earth thrown up where something heavy strikes the ground */
export function earth(L: Card[], p: THREE.Vector3, g: number, r: number, rn: (i: number) => number, seed: number, n = 8) { if (g <= 0 || g > 2.8) return; const e = 1 - Math.exp(-g * 4); for (let i = 0; i < n; i++) { const an = i / n * 6.28 + seed; L.push({ p: p.clone().add(V(Math.cos(an) * r * e, 1.5 + r * .45 * e * Math.abs(rn(i + seed)), Math.sin(an) * r * .5 * e)), s: r * (.22 + .5 * e), f: 7 + g * 7, a: .72 * ss(2.8, 1, g) * ss(0, .05, g), tint: EARTH, flip: i % 2 ? 1 : -1, rot: rn(i * 5 + seed), under: 3 * Math.exp(-g * 2) }); } }

// ---------- white flags
export class Surrender {
  mesh: THREE.InstancedMesh; private P: THREE.Vector3[]; u = { uUp: { value: 0 }, uT: { value: 0 } };
  constructor(men: THREE.Vector3[]) {
    const ok = men.filter((m) => m.z < -32 && m.z > -100 && Math.abs(m.x) < 5 - m.z * .16).sort((a, b) => R0(a.x + a.z) - R0(b.x + b.z)); this.P = []; for (const m of ok) if (this.P.length < 26 && this.P.every((q) => q.distanceTo(m) > 4.5)) this.P.push(m);
    const pole = new THREE.BoxGeometry(.09, 3.6, .09).translate(0, 1.8, 0).toNonIndexed(), cloth = new THREE.PlaneGeometry(1.9, 1.25, 8, 2).translate(.95, 2.95, 0).toNonIndexed(), g = new THREE.BufferGeometry(), join = (k: string, n: number) => g.setAttribute(k, new THREE.Float32BufferAttribute([...(pole.getAttribute(k).array as Float32Array), ...(cloth.getAttribute(k).array as Float32Array)], n)); join('position', 3); join('normal', 3); g.setAttribute('aK', new THREE.Float32BufferAttribute([...new Array(pole.getAttribute('position').count).fill(0), ...new Array(cloth.getAttribute('position').count).fill(1)], 1));
    this.mesh = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: this.u, vertexShader: 'attribute float aK; uniform float uUp, uT; varying float vK, vL; void main(){ vec3 c = instanceMatrix[3].xyz, p = position; float ph = c.x * 1.7 + c.z, up = smoothstep(0.0, .35, uUp - fract(ph * .37) * .7), w = p.x * aK; p *= 1.35; p.z += sin(p.x * 3.2 - uT * 8.0 + ph) * .22 * w; p.y += sin(p.x * 2.3 - uT * 6.0 + ph) * .08 * w; float a = sin(uT * 3.4 + ph) * .30; p.xy = mat2(cos(a), sin(a), -sin(a), cos(a)) * p.xy; vK = aK; vL = .72 + .28 * cos(position.x * 3.2 - uT * 8.0 + ph); gl_Position = projectionMatrix * viewMatrix * vec4(c + vec3(p.x, p.y * up + .9 * up, p.z), 1.0); if (up <= 0.0) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }', fragmentShader: 'varying float vK, vL; void main(){ gl_FragColor = vec4(mix(vec3(.05, .035, .02), vec3(1.05, .98, .88) * vL, vK), 1.0); }' }), Math.max(1, this.P.length));
    this.P.forEach((p, i) => this.mesh.setMatrixAt(i, M4().makeTranslation(p.x, p.y, p.z))); this.mesh.frustumCulled = false; this.mesh.visible = false;
  }
  pose(g: number, t: number) { this.mesh.visible = g > 0; this.u.uUp.value = g; this.u.uT.value = t; }
}
