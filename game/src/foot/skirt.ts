import * as THREE from 'three';
/* A skirt as real cloth. A coarse net of points (COLS round, ROWS down) hangs from the waistband, falls, swings and lies on thighs, knees, calves, arms and the ground;
   the fine mesh with its gathers and pockets is laid on that net in the vertex shader. Lengthwise the cloth does not stretch; round about the gathers open as far as they have cloth.
   Unlike hem.ts (a cone laid outside the legs) it also holds when she crouches, sits, crawls or lies. Points of the mesh carry
   `_skirt` = place round, place down, how far the fold stands off, shade (+2: sewn on top) and `_skirtn` = their normal seen from the net. (tools/people/maia/build_maia.py) */
export const COLS = 32, ROWS = 11; /** points sewn to the waistband */ const PIN = COLS, STEP = 1 / 120, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
/** gathers: how far the cloth opens round about */ const OPEN = 1.45, /** from the limb to the middle of the cloth, room for the valley of a fold, m */ ROOM = 0.011;
const GLSL = `
attribute vec4 _skirt; attribute vec3 _skirtn; varying float vFold; uniform sampler2D uNet; uniform float uUnit;
vec3 net(int c, int r) { return texelFetch(uNet, ivec2((c + ${COLS}) % ${COLS}, clamp(r, 0, ${ROWS - 1})), 0).xyz; }
vec4 cr(float t) { return .5 * vec4(-t + 2. * t * t - t * t * t, 2. - 5. * t * t + 3. * t * t * t, t + 4. * t * t - 3. * t * t * t, -t * t + t * t * t); }
vec4 crd(float t) { return .5 * vec4(-1. + 4. * t - 3. * t * t, -10. * t + 9. * t * t, 1. + 8. * t - 9. * t * t, -2. * t + 3. * t * t); }
void lay(vec2 at, out vec3 p, out vec3 du, out vec3 dv) { ivec2 i = ivec2(floor(at)); vec2 f = at - vec2(i); if (i.y >= ${ROWS - 1}) { i.y = ${ROWS - 2}; f.y = 1.; } vec4 a = cr(f.x), ad = crd(f.x), b = cr(f.y), bd = crd(f.y); p = du = dv = vec3(0.);
  for (int y = 0; y < 4; y++) { vec3 q = vec3(0.), qd = vec3(0.); for (int x = 0; x < 4; x++) { int r = i.y + y - 1; vec3 n = r < 0 ? 2. * net(i.x + x - 1, 0) - net(i.x + x - 1, 1) : r > ${ROWS - 1} ? 2. * net(i.x + x - 1, ${ROWS - 1}) - net(i.x + x - 1, ${ROWS - 2}) : net(i.x + x - 1, r); q += a[x] * n; qd += ad[x] * n; } p += b[y] * q; du += b[y] * qd; dv += bd[y] * q; } }
`;
/** a rounded limb: from a to b, thickness at both ends; where it was a moment ago */ interface Limb { a: THREE.Vector3; b: THREE.Vector3; ra: number; rb: number; a0: THREE.Vector3; b0: THREE.Vector3; arm: boolean; web: boolean }
export interface Legs { hip: number; thigh: number; knee: number; calf: number; ankle: number; foot: number; arm: number; hand: number; /** middle of thigh, knee, calf, ankle: outward and forward from the bone */ middle: [number, number][] }
export class Skirt {
  /** the net now, before, and as sewn (in the space of the pelvis bone) */ readonly p: THREE.Vector3[] = []; private old: THREE.Vector3[] = []; private born: THREE.Vector3[] = []; private down: number[] = []; private round: number[] = []; private limbs: Limb[] = []; private part = 0; private last = V(); private fresh = true;
  private tex: THREE.DataTexture; private data = new Float32Array(COLS * ROWS * 4); private pelvis: THREE.Object3D; private uniforms;
  /** the ground, and things she sits on: tops as boxes (world) */ floor = -1e9; readonly boxes: { box: THREE.Box3; at: THREE.Matrix4; back: THREE.Matrix4 }[] = []; /** a box in its own space, and where that stands */ thing(box: THREE.Box3, at: THREE.Matrix4) { this.boxes.push({ box, at: at.clone(), back: at.clone().invert() }); }
  /** `net`: the net as sewn, in the space she was made in (metres) */
  constructor(private bones: Record<string, THREE.Object3D>, private mesh: THREE.SkinnedMesh, net: number[][], private legs: Legs) {
    this.pelvis = bones.pelvis; /* asked for while she still stands as she was made: there the net is where it was sewn. (The mesh's own matrices hold packed numbers) */ const I = this.pelvis.matrixWorld.clone().invert(); this.unit = V().setFromMatrixScale(mesh.matrixWorld).x; const rest = net.map((q) => V(...(q as [number, number, number])).applyMatrix4(I));
    for (const b of ['thigh_l', 'thigh_r', 'calf_l', 'calf_r']) this.rest[b] = bones[b].getWorldQuaternion(new THREE.Quaternion());
    this.born = rest; const w = net.map((q) => V(...(q as [number, number, number]))); for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) { const k = r * COLS + c; this.down.push(r ? w[k].distanceTo(w[k - COLS]) : 0); this.round.push(w[k].distanceTo(w[r * COLS + ((c + 1) % COLS)])); this.p.push(V()); this.old.push(V()); }
    this.tex = new THREE.DataTexture(this.data, COLS, ROWS, THREE.RGBAFormat, THREE.FloatType); this.uniforms = { uNet: { value: this.tex }, uUnit: { value: 1 / this.unit } }; this.dress(mesh.material as THREE.Material); const d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); this.dress(d); mesh.customDepthMaterial = d; mesh.frustumCulled = false;
  }
  private unit: number;
  private dress(m: THREE.Material) {
    const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey(); m.side = THREE.DoubleSide;
    m.onBeforeCompile = (s, r) => { was(s, r); Object.assign(s.uniforms, this.uniforms); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + GLSL)
      .replace('#include <skinnormal_vertex>', `#include <skinnormal_vertex>
vec3 skP, skU, skV; lay(_skirt.xy, skP, skU, skV); vec3 skN = normalize(cross(skV, skU)), skT = normalize(skU), skB = cross(skN, skT); float skK = smoothstep(.0, .9, _skirt.y);
objectNormal = normalize(mix(objectNormal, skT * _skirtn.x + skN * _skirtn.y + skB * _skirtn.z, skK));`)
      .replace('#include <skinning_vertex>', `#include <skinning_vertex>
#ifndef USE_SKNORMAL
vec3 skP2, skU2, skV2; lay(_skirt.xy, skP2, skU2, skV2); vec3 skN2 = normalize(cross(skV2, skU2)); float skK2 = smoothstep(.0, .9, _skirt.y);
transformed = mix(transformed, skP2 + skN2 * _skirt.z * uUnit, skK2);
#endif
vFold = mod(_skirt.w, 2.);`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vFold;').replace('#include <map_fragment>', `#include <map_fragment>\ndiffuseColor.rgb *= mix(.62, 1.05, smoothstep(.0, .85, vFold)) * (gl_FrontFacing ? 1. : .5);`); };
    m.customProgramCacheKey = () => key + 'skirt'; m.needsUpdate = true;
  }
  /** flesh does not lie evenly about the bone: the thigh is full in front, the calf behind. Where its middle lies, from the bone, as she was made (m, for the left; +x outward) */ private at0 = new Map<string, THREE.Vector3>();
  private off(s: string, bone: string, p: THREE.Vector3, i: number) { const k = bone + s + i, B = this.bones[bone + s]; let d = this.at0.get(k); if (!d) { const m = this.legs.middle[i]; this.at0.set(k, (d = V(s === 'l' ? m[0] : -m[0], 0, m[1]).applyQuaternion(this.rest[bone + s].clone().invert()))); } return p.clone().add(this.mv.copy(d).applyQuaternion(B.getWorldQuaternion(new THREE.Quaternion()))); }
  private rest: Record<string, THREE.Quaternion> = {};
  reset() { this.fresh = true; }
  private feel(first: boolean) {
    const at = (n: string) => V().setFromMatrixPosition(this.bones[n].matrixWorld), L = this.legs, l: [THREE.Vector3, THREE.Vector3, number, number, boolean, boolean?][] = [];
    for (const s of ['l', 'r']) { const h = at('thigh_' + s), k = at('calf_' + s), f = at('foot_' + s), t = at('ball_' + s), mid = this.off(s, 'thigh_', h.clone().lerp(k, 0.5), 0), kn = this.off(s, 'thigh_', k, 1), ca = this.off(s, 'calf_', k.clone().lerp(f, 0.35), 2), an = this.off(s, 'calf_', f, 3), e = at('lowerarm_' + s), w = at('hand_' + s), m = at('middle_02_' + s); const o = at('thigh_' + (s === 'l' ? 'r' : 'l')); /* the seat is no wider than the hips: its middle lies further in than the joint */ l.push([h.clone().lerp(o, 0.17), mid, L.hip, L.thigh, false], [mid, kn, L.thigh, L.knee, false], [kn, ca, L.knee, L.calf, false], [ca, an, L.calf, L.ankle, false], [f, t.clone().add(t.clone().sub(f).multiplyScalar(0.35)), L.foot, L.foot * 0.85, false], [e, w, L.arm, L.hand, true], [w, m, L.hand, L.hand * 0.7, true]); }
/* a skirt goes round both legs and does not creep in between them: a web from leg to leg, which it lies on as on a lap when she sits */
    { const T = (s: string, k: number) => (k <= 1 ? at('thigh_' + s).lerp(at('calf_' + s), k) : at('calf_' + s).lerp(at('foot_' + s), k - 1)); for (const [k, r] of [[0, L.hip * 0.98], [0.25, L.thigh], [0.5, L.thigh * 0.95], [0.75, L.knee], [1, L.knee * 0.85], [1.3, L.calf * 0.8]]) l.push([T('l', k), T('r', k), r, r, false, true]); }
    /* the last word is the strongest: an arm presses the lap down between the knees, but no cloth into a thigh */ const w = (x: (typeof l)[0]) => (x[5] ? 0 : x[4] ? 1 : 2); l.sort((x, y) => w(x) - w(y)); l.forEach(([a, b, ra, rb, arm, web], i) => { const q = this.limbs[i]; if (!q) this.limbs[i] = { a, b, ra, rb, arm, web: !!web, a0: a.clone(), b0: b.clone() }; else { q.a0.copy(first ? a : q.a); q.b0.copy(first ? b : q.b); q.a.copy(a); q.b.copy(b); } });
  }
  /** after her bones are where they shall be */
  step(dt: number) {
    const M = this.pelvis.matrixWorld, root = V().setFromMatrixPosition(M), first = this.fresh || dt > 0.25 || root.distanceTo(this.last) > 0.6; if (dt <= 0 && !first) return this.show(); this.feel(first);
    if (first) { this.fresh = false; this.born.forEach((b, i) => { this.p[i].copy(b).applyMatrix4(M); this.old[i].copy(this.p[i]); }); this.top0 = this.p.slice(0, PIN).map((x) => x.clone()); this.last.copy(root); for (let n = 0; n < 240; n++) this.tick(1, 1); return this.show(); }
    this.part += dt; const n = Math.floor(this.part / STEP); this.part -= n * STEP; if (n) { for (let i = 1; i <= n; i++) this.tick(i / n, 1 / n); this.top0 = this.pinned(1); this.last.copy(root); } else this.limbs.forEach((l) => { l.a.copy(l.a0); l.b.copy(l.b0); }); this.show();
  }
  private top0: THREE.Vector3[] = []; private pinned(u: number) { const M = this.pelvis.matrixWorld; return this.top0.map((q, i) => V().copy(this.born[i]).applyMatrix4(M).lerp(q, 1 - u)); }
  private a = V(); private b = V(); private d = V(); private c = V(); private mv = V(); private o = V();
  private hit(q: THREE.Vector3, o: THREE.Vector3 | null, u: number, share: number) {
    let on = false; for (const l of this.limbs) { const a = this.a.copy(l.a0).lerp(l.a, u), d = this.b.copy(l.b0).lerp(l.b, u).sub(a), L2 = Math.max(1e-8, d.lengthSq()), t = Math.min(1, Math.max(0, this.d.copy(q).sub(a).dot(d) / L2)), all = l.ra + (l.rb - l.ra) * t + (l.arm ? 0.003 : ROOM); let r = all; const c = this.c.copy(a).addScaledVector(d, t), e = this.d.copy(q).sub(c); let h = e.length(); if (l.arm && h < r) { /* the cloth is between her arm and her leg, never on the far side of the arm */ const o = this.o, n = V(); let best = 1e9; for (const g of this.limbs) if (!g.arm) { const x = V().copy(g.a0).lerp(g.a, u), y = V().copy(g.b0).lerp(g.b, u).sub(x), k = Math.min(1, Math.max(0, n.copy(c).sub(x).dot(y) / Math.max(1e-8, y.lengthSq()))); x.addScaledVector(y, k); const f = x.distanceTo(c) - g.ra; if (f < best) { best = f; o.copy(c).sub(x); } } const L = Math.max(1e-6, o.length()), k = e.dot(o) / L; if (k > 0) { e.addScaledVector(o, (-2 * k) / L); q.copy(c).add(e); } /* a hand that lies on her lap holds the cloth, it does not shovel it away */ r = Math.min(r, Math.max(0, best - ROOM)); h = e.length(); }
      if (h < r && h > 1e-7) { q.addScaledVector(e, l.arm ? Math.min(r - h, 0.004) / h : (r - h) / h); on = true; if (o) { /* wool on wool: it goes with the limb */ const m = this.mv.copy(l.a).lerp(l.b, t).sub(this.c.copy(l.a0).lerp(l.b0, t)).multiplyScalar(share); const v = this.c.copy(q).sub(o).sub(m), out = v.dot(e) / Math.max(1e-9, h * h); /* the push itself is no throw */ if (out > 0) { o.addScaledVector(e, out); v.addScaledVector(e, -out); } o.addScaledVector(v, l.arm ? 0.03 : 0.12); } } }
    if (q.y < this.floor + ROOM * 0.7) { q.y = this.floor + ROOM * 0.7; on = true; if (o) { o.x += (q.x - o.x) * 0.5; o.z += (q.z - o.z) * 0.5; } }
    for (const { box: B, at, back } of this.boxes) { const w0 = this.c.copy(q); q.applyMatrix4(back); const g = ROOM * 0.7; if (q.x > B.min.x - g && q.x < B.max.x + g && q.z > B.min.z - g && q.z < B.max.z + g && q.y > B.min.y - g && q.y < B.max.y + g) { const w = [B.max.y + g - q.y, q.x - B.min.x + g, B.max.x + g - q.x, q.z - B.min.z + g, B.max.z + g - q.z], k = w.indexOf(Math.min(...w)); if (k === 0) q.y += w[0]; else if (k === 1) q.x -= w[1]; else if (k === 2) q.x += w[2]; else if (k === 3) q.z -= w[3]; else q.z += w[4]; q.applyMatrix4(at); on = true; if (o) o.lerp(q, 0.4); } else q.copy(w0); }
    return on;
  }
  private tick(u: number, share: number) {
    const go = V().setFromMatrixPosition(this.pelvis.matrixWorld).sub(this.last).multiplyScalar(share < 1 || this.fresh ? share : 0), P = this.p, O = this.old, t = V(), m = V(), N = COLS * ROWS, top = this.pinned(u); for (let i = 0; i < PIN; i++) { O[i].copy(P[i]); P[i].copy(top[i]); }
    for (let i = PIN; i < N; i++) { t.copy(P[i]).sub(O[i]).sub(go).multiplyScalar(0.975).clampLength(0, 0.022).add(go); /* the air a wide skirt has to push aside */ O[i].copy(P[i]); P[i].add(t); P[i].y -= 9.81 * STEP * STEP; }
    for (let k = 0; k < 5; k++) {
      for (let r = 1; r < ROWS; r++) for (let c = 0; c < COLS; c++) { const i = r * COLS + c, a = P[i - COLS], q = P[i]; t.copy(q).sub(a); const l = t.length() || 1e-6, e = (l - this.down[i]) / l; if (r === 1) q.addScaledVector(t, -e); else { q.addScaledVector(t, -e * 0.62); a.addScaledVector(t, e * 0.38); }
        /* heavy linen falls in a round line, not in a corner */ if (r > 1) { m.copy(a).multiplyScalar(2).sub(P[i - 2 * COLS]).sub(q); /* what lifts one point presses its neighbours down, or the cloth would fly */ q.addScaledVector(m, 0.012); a.addScaledVector(m, -0.024); if (r > 2) P[i - 2 * COLS].addScaledVector(m, 0.012); } }
      for (let r = 1; r < ROWS; r++) for (let c = 0; c < COLS; c++) { const i = r * COLS + c, j = r * COLS + ((c + 1) % COLS), L = this.round[i]; t.copy(P[j]).sub(P[i]); const l = t.length() || 1e-6; let e = 0; if (l > L * OPEN) e = (l - L * OPEN) / l; else if (l < L * 0.92) e = ((l - L * 0.92) / l) * 0.35; else e = ((l - L) / l) * 0.02; if (e) { P[i].addScaledVector(t, e * 0.5); P[j].addScaledVector(t, -e * 0.5); }
        /* and round about it stands in one line */ const h = r * COLS + ((c + 2) % COLS); m.copy(P[i]).add(P[h]).multiplyScalar(0.5).sub(P[j]); P[j].addScaledVector(m, 0.04); }
      for (let i = PIN; i < N; i++) this.hit(P[i], k === 4 ? O[i] : null, u, share);
      if (k > 2) for (let r = 1; r < ROWS; r++) for (let c = 0; c < COLS; c++) { /* a knee must not come through between two points either */ const i = r * COLS + c, j = r * COLS + ((c + 1) % COLS), g = i - COLS; for (const o of [j, g]) { m.copy(P[i]).add(P[o]).multiplyScalar(0.5); t.copy(m); if (this.hit(m, null, u, share)) { m.sub(t); P[i].add(m); if (o >= PIN) P[o].add(m); } } }
    }
  }
  private show() { const I = this.mesh.matrixWorld.clone().invert(), q = V(); for (let i = 0; i < this.p.length; i++) { q.copy(i < PIN ? this.c.copy(this.born[i]).applyMatrix4(this.pelvis.matrixWorld) : this.p[i]).applyMatrix4(I); this.data[i * 4] = q.x; this.data[i * 4 + 1] = q.y; this.data[i * 4 + 2] = q.z; } this.tex.needsUpdate = true; }
  /** deepest point of the net inside a limb without its room, m, for tests */ inside() { let m = 0; for (const q of this.p.slice(PIN)) for (const l of this.limbs) { if (l.arm) continue; const d = l.b.clone().sub(l.a), t = Math.min(1, Math.max(0, q.clone().sub(l.a).dot(d) / Math.max(1e-8, d.lengthSq()))); m = Math.max(m, l.ra + (l.rb - l.ra) * t - q.distanceTo(l.a.clone().addScaledVector(d, t))); } return m; }
  /** longest thread against its sewn length, for tests */ stretch() { let m = 0; for (let i = PIN; i < this.p.length; i++) m = Math.max(m, this.p[i].distanceTo(this.p[i - COLS]) / this.down[i]); return m; }
}
