import * as THREE from 'three';
import type { Solids } from '../../foot/solids';
import { WAYS, type P2 } from '../map';
import type { SceneId } from '../scenes';
import { Route, long } from './route';
import { wayShows } from './save';
/* The way: one thin line on the ground. Raju, 29 Dec: "way too big, it should be little and after one play it should go."
   It comes only when he has stood about for eight seconds, goes when he is on his way, and a part that has been played to its end never shows it by itself again.
   Then the small WHISTLE brings it back for a moment, or the settings turn it on. */
const N = 56, FROM = 0.95, LONG = 9; /** half the line, as a part of its distance from the eye: about 5 pixels on an iPhone with its soft edge */ const THIN = 0.0034;
export const WAIT = 8, CALL = 7;
const VERT = 'attribute vec2 s;varying vec2 v;void main(){v=s;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}';
const FRAG = `precision highp float;uniform float t,k,all,call,light;varying vec2 v;void main(){float a=abs(v.y),core=1.-smoothstep(.3,.62,a),ends=smoothstep(${FROM.toFixed(2)},${(FROM + 0.8).toFixed(2)},v.x)*(1.-smoothstep(${(LONG - 3.5).toFixed(1)},${LONG.toFixed(1)},v.x))*(1.-smoothstep(all-.7,all-.2,v.x));
  float run=exp(-pow((fract(v.x/3.2-t*.32)-.5)*5.,2.)),wave=call<0.?0.:exp(-pow((v.x-call*5.)/.9,2.));float o=k*ends*mix((1.-a)*.4,.5+.3*run+.2*wave,core);
  gl_FragColor=vec4(mix(vec3(.02,.03,.04),vec3(.9,.95,1.)*light,core),o);
  #include <colorspace_fragment>
  }`;
export interface Here { you: { x: number; y: number; z: number }; eye: { x: number; y: number; z: number }; /** he is talking, holding something, or a film-like moment runs: time does not count */ busy?: boolean; floor: (x: number, z: number) => number; /** where the camera looks, rotation as in map.ts: for the small arrow when the way lies outside the picture */ yaw?: number; /** half of what the camera sees from side to side, rad */ half?: number; /** how light it is where he is, 1 = day */ light?: number }
export class Way {
  root: THREE.Mesh; private g = new THREE.BufferGeometry(); private p = new Float32Array((N + 1) * 6); private s = new Float32Array((N + 1) * 4); private u = { t: { value: 0 }, k: { value: 0 }, all: { value: 0 }, call: { value: -1 }, light: { value: 1 } };
  private route: Route | null = null; private scene: SceneId = 'S1'; private still = 0; private at = { x: 1e9, z: 0 }; private k = 0; private on = false; private from = { x: 0, z: 0, left: 0 }; private called = 99; private line: P2[] | null = null; private look = 0;
  /** metres still to walk; 0 when not known */ left = 0;
  /** the small whistle is offered now */ get offer() { return !!this.route?.ready && !this.on && this.still > WAIT && !wayShows(this.scene); } get shown() { return this.on; } /** how much of it is there, 0..1 */ get seen() { return this.k; }
  /** the way starts outside the picture: -1 left, 1 right */ turn: -1 | 0 | 1 = 0;
  constructor() {
    const ix: number[] = []; for (let i = 0; i <= N; i++) { this.s[i * 4 + 1] = -1; this.s[i * 4 + 3] = 1; if (i < N) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); }
    this.g.setAttribute('position', new THREE.BufferAttribute(this.p, 3)); this.g.setAttribute('s', new THREE.BufferAttribute(this.s, 2)); this.g.setIndex(ix);
    /* it lies on the ground: whatever stands in front of it hides it */ this.root = new THREE.Mesh(this.g, new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 })); this.root.name = 'way_line'; this.root.frustumCulled = false; this.root.renderOrder = 3; this.root.visible = false;
  }
  /** a part begins. Parts without a way (the kitchen, the yard, the letter) have no line */
  begin(scene: SceneId, solids: Solids) { this.scene = scene; const w = WAYS[scene]; this.route = w ? new Route(solids, w) : null; /* at the beginning it does not wait so long */ this.still = Math.max(0, WAIT - 1.5); this.on = false; this.k = 0; this.line = null; this.called = 99; this.left = 0; this.at.x = 1e9; this.root.visible = false; }
  /** he whistled */ whistle() { if (!this.route) return; this.called = 0; this.look = 0; this.still = 0; }
  /** a door opened, a cart went away: look at the ground again */ again(solids: Solids) { const w = WAYS[this.scene]; if (w) this.route = new Route(solids, w); }
  step(dt: number, h: Here) {
    const r = this.route; if (!r) return; this.u.t.value += dt; this.called += dt; const known = r.work();
    if (Math.hypot(h.you.x - this.at.x, h.you.z - this.at.z) > 1.1) { this.at = { x: h.you.x, z: h.you.z }; this.still = 0; } else if (!h.busy) this.still += dt;
    if (!known) return; const call = this.called < CALL; if (!this.on && (call || this.still > WAIT && wayShows(this.scene) && !h.busy)) { this.find(h); if (this.line && this.left > 2.2) { this.on = true; this.from = { x: h.you.x, z: h.you.z, left: this.left }; } }
    if (this.on) { if ((this.look -= dt) <= 0) this.find(h); const on = Math.hypot(h.you.x - this.from.x, h.you.z - this.from.z); /* he is on his way, or he wants to go elsewhere */ if (!this.line || this.left < 2 || !call && (this.from.left - this.left > 3.5 || on > 7)) { this.on = false; this.still = 0; } }
    this.k += ((this.on ? 1 : 0) - this.k) * Math.min(1, dt * (this.on ? 2.2 : 3)); this.root.visible = this.k > 0.02 && !!this.line; this.turn = 0; if (!this.root.visible) return;
    this.u.k.value = this.k; this.u.call.value = this.called < 3 ? this.called : -1; this.u.light.value = h.light ?? 1; this.draw(h);
  }
  private find(h: Here) { this.look = 0.4; const p = this.route!.path(h.you.x, h.you.z); if (p) { this.line = p; this.left = long(p); } }
  private draw(h: Here) {
    let w = [[h.you.x, h.you.z] as P2, ...this.line!.slice(1)]; if (w.length < 2) return;
    /* corners cut round, by less than the room there is beside them */ for (let n = 0; n < 3; n++) { const o = [w[0]]; for (let i = 1; i < w.length; i++) { const a = w[i - 1], b = w[i], q = Math.min(0.25, 0.32 / Math.max(Math.hypot(b[0] - a[0], b[1] - a[1]), 0.01)); if (i > 1) o.push([a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q]); if (i < w.length - 1) o.push([b[0] + (a[0] - b[0]) * q, b[1] + (a[1] - b[1]) * q]); } o.push(w[w.length - 1]); w = o; }
    const len = [0]; for (let i = 1; i < w.length; i++) len.push(len[i - 1] + Math.hypot(w[i][0] - w[i - 1][0], w[i][1] - w[i - 1][1])); const all = len[len.length - 1], end = Math.max(FROM + 0.1, Math.min(LONG, all)); this.u.all.value = all; let j = 1; const side = this.side(h);
    const at = (s: number): P2 => { while (j > 1 && len[j - 1] > s) j--; while (j < w.length - 1 && len[j] < s) j++; const q = Math.min(1, Math.max(0, (s - len[j - 1]) / Math.max(len[j] - len[j - 1], 1e-3))); return [w[j - 1][0] + (w[j][0] - w[j - 1][0]) * q, w[j - 1][1] + (w[j][1] - w[j - 1][1]) * q]; };
    for (let i = 0; i <= N; i++) { const s = FROM + (end - FROM) * i / N, c = at(s), a = at(Math.max(0, s - 0.12)), b = at(Math.min(end, s + 0.12)), dx = b[0] - a[0], dz = b[1] - a[1], L = Math.hypot(dx, dz) || 1, r = THIN * Math.hypot(c[0] - h.eye.x, c[1] - h.eye.z, h.eye.y - h.you.y), y = h.floor(c[0], c[1]) + 0.012; for (const e of [0, 1]) { const q = i * 6 + e * 3, d = e ? r : -r, by = Math.exp(-s / 2.4); this.p[q] = c[0] + dz / L * d + side[0] * by; this.p[q + 1] = y; this.p[q + 2] = c[1] - dx / L * d + side[1] * by; this.s[i * 4 + e * 2] = s; } }
    if (h.yaw !== undefined) { const c = at(Math.min(end, 3.2)), a = Math.atan2(c[0] - h.eye.x, c[1] - h.eye.z) - h.yaw, d = Math.atan2(Math.sin(a), Math.cos(a)); /* it can also run towards the camera and out below: he has to turn round */ const f = at(Math.min(end, 6)), b = Math.atan2(f[0] - h.you.x, f[1] - h.you.z) - h.yaw, back = Math.atan2(Math.sin(b), Math.cos(b)), v = Math.abs(back) > 1.4 ? back : Math.abs(d) < (h.half ?? 0.3) * 0.8 ? 0 : d; this.turn = !v ? 0 : v > 0 ? -1 : 1; }
    this.g.getAttribute('position').needsUpdate = true; this.g.getAttribute('s').needsUpdate = true;
  }
  /** it begins a hand's breadth beside his feet, on the side where the camera is, or he would stand in front of it */
  private side(h: Here): P2 { const dx = h.eye.x - h.you.x, dz = h.eye.z - h.you.z; if (h.yaw === undefined || Math.hypot(dx, dz) < 0.8) return [0, 0]; const rx = -Math.cos(h.yaw), rz = Math.sin(h.yaw), q = Math.sign(dx * rx + dz * rz) * 0.55; return [rx * q, rz * q]; }
  free() { this.g.dispose(); (this.root.material as THREE.Material).dispose(); this.root.removeFromParent(); }
}
