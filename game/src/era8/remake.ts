import * as THREE from 'three';
import { loadModel, type Model } from '../assets';

// THE REMAKING (era VIII's verb). The prologue's Unmaking runs one way: the Unturner cuts a thread and a thing dissolves
// into what came before it. Here the same dissolve runs both ways on one shared front: the newer form always stands
// above the front and the older form below it, so the front rising = unmaking (the old form is eaten from its base, the
// ancestor grows up under it) and the front falling = remaking (the newer form grows back down out of the air over the
// older one). The Unturner's front burns orange; the player's remaking front is cold blue-white (the colour of Hold).
// The shader is installed once, when a form loads, and switched by uniforms, so a cut never compiles a program mid-play.
// Fronts are measured in the city's frame (uCity = city world inverse), so they stay put while the city falls.

export const cityInv = { value: new THREE.Matrix4() };
export const glow = { value: 1 };   // views set 2^-exposureEv each frame (display-relative glow, like every glow in the game)
export const CUT = new THREE.Color(2.2, 1.05, 0.38), MEND = new THREE.Color(0.55, 1.25, 2.6);

export interface Front { uOn: { value: number }; uSide: { value: number }; uFront: { value: number }; uA: { value: number }; uB: { value: number }; uMid: { value: number }; uNs: { value: number }; uAx: { value: THREE.Vector3 }; uCol: { value: THREE.Color }; uEw?: { value: number }; uTop?: { value: number } }
const front = (): Front => ({ uOn: { value: 0 }, uSide: { value: 1 }, uFront: { value: 0 }, uA: { value: 0 }, uB: { value: 1 }, uMid: { value: 0 }, uNs: { value: 4 }, uAx: { value: new THREE.Vector3(0, 1, 0) }, uCol: { value: CUT.clone() }, uEw: { value: 0.03 }, uTop: { value: 9 } });

/** give every mesh under root its own material copy carrying the two-way dissolve, driven by u */
export function dissolvable(root: THREE.Object3D, u: Front) {
  root.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return;
    const mats = (Array.isArray(m.material) ? m.material : [m.material]).map((mt) => {
      const c = (mt as THREE.MeshStandardMaterial).clone();
      c.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, { uEw: { value: 0.03 }, uTop: { value: 9 } }, u, { uCity: cityInv, uGlowE8: glow });
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vE8; uniform mat4 uCity;')
          .replace('#include <begin_vertex>', '#include <begin_vertex>\nvE8 = (uCity * modelMatrix * vec4(transformed, 1.0)).xyz;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
          varying vec3 vE8; uniform float uOn, uSide, uFront, uA, uB, uMid, uNs, uGlowE8, uEw, uTop; uniform vec3 uAx, uCol; float e8Edge = 0.0;
          float e8N(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); float n = dot(i, vec3(1.0, 57.0, 113.0));
            vec4 a = fract(sin(vec4(n, n+1.0, n+57.0, n+58.0)) * 43758.5453), b = fract(sin(vec4(n+113.0, n+114.0, n+170.0, n+171.0)) * 43758.5453);
            vec4 m = mix(a, b, f.z); vec2 k = mix(m.xy, m.zw, f.y); return mix(k.x, k.y, f.x); }`)
          .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
          if (uOn > 0.5) {
            float d = dot(vE8, uAx);
            float h = uMid > 0.5 ? abs(d - uA) / max(uB, 1e-3) : (d - uA) / max(uB - uA, 1e-3);
            float hn = h + (e8N(vE8 * uNs) - 0.5) * 0.12; float f = hn - uFront;
            if (f * uSide < 0.0) discard;
            // a cut form also burns down from its top (uTop), so no slab of it is left hanging over the ancestor
            if (uSide > 0.0 && hn > uTop) discard;
            e8Edge = max(1.0 - smoothstep(0.0, uEw, abs(f)), uSide > 0.0 ? 1.0 - smoothstep(0.0, uEw, abs(hn - uTop)) : 0.0);
          }`)
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += uCol * uGlowE8 * e8Edge;');
      };
      c.customProgramCacheKey = () => 'e8dis'; return c;
    });
    m.material = Array.isArray(m.material) ? mats : mats[0];
  });
}

/** one invention chain on the deck: forms[0] is the newest. step = which form stands now. */
export class Station {
  group = new THREE.Group(); models: Model[] = []; fronts: Front[] = []; step = 0; chain: string[] = [];
  /** running transition: from step a to step b (b = a + 1 unmaking, b = a - 1 remaking); k 0..1 */
  anim: { a: number; b: number; k: number; dur: number } | null = null;
  /** remaking runs on through several steps back to the newest form */
  private remakeTo = -1; gone = false; private goneK = -1;
  shadow: THREE.Mesh | null = null;
  constructor(public name: string, public label: string[]) {}
  static async load(name: string, chain: string[], label: string[]) {
    const s = new Station(name, label); s.chain = chain; s.models = await Promise.all(chain.map((id) => loadModel(id)));
    for (const m of s.models) { m.root.position.y -= m.box.min.y; m.root.updateMatrixWorld(true); m.root.visible = false; const f = front(); s.fronts.push(f); dissolvable(m.root, f); s.group.add(m.root); }
    s.models[0].root.visible = true; s.fitShadow(); return s;
  }
  get done() { return this.step >= this.models.length - 1; }
  get busy() { return !!this.anim; }
  get remaking() { return !!this.anim && this.anim.b < this.anim.a; }
  get cut() { return this.step > 0 || (!!this.anim && this.anim.b > this.anim.a); }
  /** the Unturner: current form -> the one before it */
  unmake(dur = 2) { if (this.gone || this.done || this.anim) return false; this.begin(this.step, this.step + 1, dur); return true; }
  /** the player: run back to the newest form. Mid-cut, the cut reverses from where it stands. */
  remake() {
    if (this.gone || (this.step === 0 && !this.anim)) return false;
    this.remakeTo = 0;
    if (this.anim && this.anim.b > this.anim.a) { const A = this.anim; this.anim = { a: A.b, b: A.a, k: 1 - A.k, dur: 0.9 }; this.style(); return true; }
    if (!this.anim) this.begin(this.step, this.step - 1, 0.9);
    return true;
  }
  /** the cost: the form standing now unmakes into nothing (its root is cut out of history) */
  vanish() { if (this.gone) return; this.anim = null; this.remakeTo = -1; this.gone = true; this.goneK = 0; for (let i = 0; i < this.models.length; i++) this.models[i].root.visible = i === this.step;
    const m = this.models[this.step], f = this.fronts[this.step]; const b = this.boxOf([this.step]); f.uOn.value = 1; f.uSide.value = 1; f.uA.value = b.min.y; f.uB.value = b.max.y; f.uNs.value = 6 / Math.max(b.max.y - b.min.y, 0.05); f.uCol.value.copy(CUT); f.uFront.value = -0.1; f.uTop!.value = 9; m.root.traverse((o) => { o.castShadow = false; }); }
  private boxOf(ix: number[]) { const b = new THREE.Box3(); const inv = cityInv.value; for (const i of ix) { const r = this.models[i].root; const was = r.visible; r.visible = true; r.updateMatrixWorld(true); const bb = new THREE.Box3().setFromObject(r).applyMatrix4(inv); b.union(bb); r.visible = was; } return b; }
  private begin(a: number, b: number, dur: number) { this.anim = { a, b, k: 0, dur }; this.models[a].root.visible = this.models[b].root.visible = true; this.style();
    if (b > a) { const p = new THREE.Box3().setFromObject(this.models[a].root).getCenter(new THREE.Vector3()); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: p.x, y: p.y, z: p.z } })); } }
  private style() { const A = this.anim!; const nw = Math.min(A.a, A.b), od = Math.max(A.a, A.b); const b = this.boxOf([nw, od]); const col = A.b < A.a ? MEND : CUT;
    for (const [i, side] of [[nw, 1], [od, -1]] as const) { const f = this.fronts[i]; f.uOn.value = 1; f.uSide.value = side; f.uA.value = b.min.y; f.uB.value = b.max.y; f.uNs.value = 6 / Math.max(b.max.y - b.min.y, 0.05); f.uCol.value.copy(col); f.uMid.value = 0; f.uAx.value.set(0, 1, 0); } }
  /** front height for progress k: rising when unmaking, falling when remaking (ends pushed past the noise) */
  private fh(k: number, up: boolean) { const e = k * k * (3 - 2 * k); return up ? -0.12 + e * 1.24 : 1.12 - e * 1.24; }
  update(dt: number) {
    if (this.gone && this.goneK >= 0) { this.goneK = Math.min(1, this.goneK + dt / 1.6); { const e = this.goneK * this.goneK * (3 - 2 * this.goneK); this.fronts[this.step].uFront.value = -0.12 + e * 1.24; this.fronts[this.step].uTop!.value = 1.12 - e * 0.62; } if (this.goneK >= 1) { this.models[this.step].root.visible = false; if (this.shadow) this.shadow.visible = false; this.goneK = -1; } else if (this.shadow) (this.shadow.material as THREE.MeshBasicMaterial).opacity = 1 - this.goneK; return; }
    const A = this.anim; if (!A) return;
    A.k = Math.min(1, A.k + dt / A.dur); const up = A.b > A.a; const fv = this.fh(A.k, up);
    this.fronts[A.a].uFront.value = this.fronts[A.b].uFront.value = fv;
    { const e = A.k * A.k * (3 - 2 * A.k); this.fronts[Math.min(A.a, A.b)].uTop!.value = up ? 1.12 - e * 0.62 : 0.5 + e * 0.62; }   // remaking: the top comes back with the front (continuous when a cut is reversed mid-way)
    // sun shadow maps don't see the dissolve: hand the shadow from one form to the other half way
    const half = A.k > 0.5; this.models[A.a].root.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.castShadow = !half; }); this.models[A.b].root.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.castShadow = half; });
    if (A.k >= 1) {
      this.models[A.a].root.visible = false; this.fronts[A.a].uOn.value = 0; this.fronts[A.b].uOn.value = 0; this.fronts[A.a].uTop!.value = this.fronts[A.b].uTop!.value = 9; this.step = A.b; this.anim = null; this.fitShadow();
      if (this.remakeTo >= 0 && this.step > this.remakeTo) this.begin(this.step, this.step - 1, 0.7); else this.remakeTo = -1;
    }
  }
  /** contact shadow under whichever form stands (as the prologue's Unmaking) */
  private fitShadow() {
    const m = this.models[this.step]; if (!m) return;
    if (!this.shadow) {
      const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d')!; const gr = g.createRadialGradient(32, 32, 4, 32, 32, 32);
      gr.addColorStop(0, 'rgba(0,0,0,0.62)'); gr.addColorStop(0.6, 'rgba(0,0,0,0.38)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
      this.shadow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
      this.shadow.renderOrder = 1; this.group.add(this.shadow);
    }
    const ctr = m.box.getCenter(new THREE.Vector3()); this.shadow.position.set(ctr.x, 0.015, ctr.z); this.shadow.scale.set(m.size.x * 1.15, 1, m.size.z * 1.25);
  }
  /** world-space point a little above the standing form (pins, roots) */
  top(out = new THREE.Vector3()) { const h = Math.max(this.models[this.step].size.y, this.anim ? this.models[this.anim.b].size.y : 0); return out.set(0, h + 0.35, 0).applyMatrix4(this.group.matrixWorld); }
}

// ROOTS. "This time every root of Highward is one your people planted, and you can see them all": from each station a
// thread of light runs down through the deck, out under the island and 2 km down to the valley floor where era I was
// played. Thin at the city, thickening with depth so it still reads from far off. A pulse climbs it when it is remade;
// when a root is cut (the cost) it goes dark from the valley up.
export const holdU = { value: 0 };   // Look's Hold wash (0..1): roots pre-compensate it, so held time makes them glow, not grey
const rootVS = `varying float vT; varying float vR; attribute float aT; void main(){ vT = aT; vec4 mv = modelViewMatrix * vec4(position, 1.0);
  vR = abs(dot(normalize(normalMatrix * normal), normalize(-mv.xyz))); gl_Position = projectionMatrix * mv; }`;
const rootHead = `uniform float uK, uP, uCut, uG, uTime, uHold; uniform vec3 uCol;
  vec3 e8Hold(vec3 c){ float s = 0.55 * uHold / (1.0 - 0.55 * uHold); float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); return max(c * (1.0 + s) - s * l * vec3(0.86, 0.97, 1.18), 0.0); }`;
const rootFS = `${rootHead} varying float vT; varying float vR;
  void main(){ if (vT < uCut) discard;
    float core = vR * vR;
    float shimmer = 0.75 + 0.25 * sin(vT * 90.0 - uTime * 3.0);
    float pulse = exp(-pow((vT - uP) * 14.0, 2.0)) * step(0.0, uP) * 2.0;
    float k = uK * (shimmer + pulse) * core * (0.6 + 0.4 * vT);
    gl_FragColor = vec4(e8Hold(uCol * (1.0 + pulse * 0.6)) * uG * k, 1.0); }`;
// the deck seam: a flat ribbon (aS = -1..1 across), bright core, soft falloff, a slow light running out toward the rim
// drawn as a line facing the camera (side = tangent x view), never thinner than ~2 px: a flat strip vanished edge-on
const ribVS = `attribute float aT; attribute float aS; attribute float aD; attribute vec3 aTan; varying float vT; varying float vS; varying float vD;
  void main(){ vT = aT; vS = aS; vD = aD; vec4 wc = modelMatrix * vec4(position, 1.0); vec3 v = wc.xyz - cameraPosition; float dist = length(v); float w = max(0.075, dist * 0.004);
    vec3 tg = normalize(mat3(modelMatrix) * aTan); vec3 sd = cross(tg, v / dist); sd = length(sd) > 1e-3 ? normalize(sd) : vec3(0.0, 1.0, 0.0);
    wc.xyz += sd * aS * w; wc.y += w * 0.7; gl_Position = projectionMatrix * viewMatrix * wc; }`;
const ribFS = `${rootHead} varying float vT; varying float vS; varying float vD;
  void main(){ if (vT < uCut) discard;
    float across = exp(-vS * vS * 5.0) * 0.35 + exp(-vS * vS * 40.0) * 0.9;
    float run = 0.75 + 0.25 * sin(vD * 0.9 - uTime * 2.4);
    float pulse = exp(-pow((vT - uP) * 14.0, 2.0)) * step(0.0, uP) * 2.5;
    float k = uK * (run + pulse) * across * smoothstep(0.0, 0.5, vD);
    gl_FragColor = vec4(e8Hold(uCol * (1.0 + pulse * 0.5)) * uG * k * 0.5, 1.0); }`;
export class Root {
  mesh: THREE.Mesh; ribbon: THREE.Mesh; u = { uK: { value: 0 }, uP: { value: -1 }, uCut: { value: 0 }, uG: glow, uHold: holdU, uTime: { value: 0 }, uCol: { value: new THREE.Color(1.0, 0.55, 0.16) } };
  private pulseT = -1; private cutT = -1; k = 0; target = 0.55;
  constructor(pts: THREE.Vector3[], r0: number, r1: number, deck: THREE.Vector3[] = []) {
    const curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.3); const N = 260, R = 6;
    const pos: number[] = [], aT: number[] = [], nrm: number[] = [], idx: number[] = [];
    const fr = curve.computeFrenetFrames(N, false);
    for (let i = 0; i <= N; i++) { const t = i / N; const p = curve.getPointAt(t); const r = r0 + (r1 - r0) * Math.pow(t, 1.6);
      for (let j = 0; j <= R; j++) { const a = (j / R) * Math.PI * 2; const n = fr.normals[i].clone().multiplyScalar(Math.cos(a)).add(fr.binormals[i].clone().multiplyScalar(Math.sin(a)));
        pos.push(p.x + n.x * r, p.y + n.y * r, p.z + n.z * r); nrm.push(n.x, n.y, n.z); aT.push(1 - t); } }
    for (let i = 0; i < N; i++) for (let j = 0; j < R; j++) { const a = i * (R + 1) + j, b = a + R + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('aT', new THREE.Float32BufferAttribute(aT, 1)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3)); g.setIndex(idx);
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: rootVS, fragmentShader: rootFS, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 2;
    // deck ribbon (station -> rim), then a short drop over the rim edge into the tube's first point
    const rp = deck.length ? [...deck, pts[0]] : []; const rpos: number[] = [], rT: number[] = [], rS: number[] = [], rD: number[] = [], rSd: number[] = [], rix: number[] = []; let dist = 0;
    for (let i = 0; i < rp.length; i++) { const a = rp[Math.max(0, i - 1)], b = rp[Math.min(rp.length - 1, i + 1)]; const tg = b.clone().sub(a).setY(0).normalize();
      if (i) dist += rp[i].distanceTo(rp[i - 1]);
      for (const sgn of [-1, 1]) { rpos.push(rp[i].x, rp[i].y, rp[i].z); rSd.push(tg.x, 0, tg.z); rS.push(sgn); rD.push(dist); rT.push(1 - 0.004 * i / Math.max(1, rp.length - 1)); } }
    for (let i = 0; i + 1 < rp.length; i++) { const a = i * 2; rix.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.Float32BufferAttribute(rpos, 3)); rg.setAttribute('aT', new THREE.Float32BufferAttribute(rT, 1)); rg.setAttribute('aS', new THREE.Float32BufferAttribute(rS, 1)); rg.setAttribute('aD', new THREE.Float32BufferAttribute(rD, 1)); rg.setAttribute('aTan', new THREE.Float32BufferAttribute(rSd, 3)); rg.setIndex(rix);
    this.ribbon = new THREE.Mesh(rg, new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: ribVS, fragmentShader: ribFS, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4 }));
    this.ribbon.frustumCulled = false; this.ribbon.renderOrder = 2;
  }
  pulse() { this.pulseT = 0; }
  cutOff() { this.cutT = 0; }
  update(dt: number, time: number) {
    this.k += (this.target - this.k) * Math.min(1, dt * 2); this.u.uK.value = this.k; this.u.uTime.value = time;
    if (this.pulseT >= 0) { this.pulseT += dt; this.u.uP.value = this.pulseT / 2.2 * 1.2 - 0.1; if (this.pulseT > 2.4) { this.pulseT = -1; this.u.uP.value = -1; } }
    if (this.cutT >= 0) { this.cutT += dt; this.u.uCut.value = Math.min(1.01, this.cutT / 2.5); }
    this.mesh.visible = this.ribbon.visible = this.k > 0.003 && this.u.uCut.value < 1;
  }
}
