import * as THREE from 'three';
/* A skirt is a solid thing, and so are the legs under it and the arms beside it. The cloth hangs from the waist; where a leg stands further out than the
   cloth would hang, the cloth lies on the leg, straight from the waistband to where it touches. Nothing of a leg can come through it, at no moment of a step.
   The cloth is laid in the vertex shader (GLSL below); `far()` is the same sum for the arms, which stop at the cloth, and for the tests: keep both alike.
   Points of the skirt carry `_skirt` = 1 (tools/game/pia/head.py). */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), N = 34;
/** shares of the way hip to knee, and knee to ankle, where a leg is felt */ const THIGH = [0.18, 0.35, 0.55, 0.75, 0.92], CALF = [0.04, 0.18, 0.32, 0.46, 0.6, 0.74, 0.88, 1];
/** how much further the cloth is laid, m: its own thickness and the skin of the wool */ const CLEAR = 0.012;
const GLSL = `
attribute float _skirt; varying float vFold; uniform vec4 uLeg[${N}]; uniform vec3 uHip; uniform vec2 uCloth; uniform vec4 uRest; uniform vec4 uTurn; uniform float uMost;
/* the cloth hangs straight down from the band, however the hips are tilted: only the band goes with them */
vec3 hang(vec3 rest, vec3 worn, out float k) { vec3 d = (rest - uRest.xyz) * uRest.w; k = 1. - smoothstep(-.07, -.01, d.y); return mix(worn, uHip + vec3(uTurn.x * d.x + uTurn.y * d.z - uTurn.z * d.y, d.y, uTurn.x * d.z - uTurn.y * d.x - uTurn.w * d.y), k); }
/* the root of a number a hair below 0 is no number, and on an iPhone min() then gives 1: every skirt stood out flat like a plate (Raju's recording, 27 Dec). Nothing under a root, an asin or a pow without its max */
/* where the cloth lies: angle from straight down, seen from the waistband, in the direction h */
float lies(vec2 h) { float m = -1.;
  for (int i = 0; i < ${N}; i++) { vec3 s = uLeg[i].xyz - uHip; float R = uLeg[i].w, a = dot(s.xz, h) - uCloth.x, b = abs(s.x * h.y - s.z * h.x), d = max(length(vec2(a, s.y)), .02), q = min(b, R); 
    float t = atan(a, -s.y) + asin(clamp(sqrt(max(R * R - q * q, 0.)) / d, 0., 1.)) - max(b - R, 0.) * 3.2; t = mix(t, -1., smoothstep(uCloth.y + .03, uCloth.y + .15, d - R)); m = max(m, t); }
  return min(m, uMost); }
float turnOut(vec3 p, out vec2 h, out float l, out float t) { vec2 c = p.xz - uHip.xz; float r = length(c); h = c / max(r, 1e-4); vec2 v = vec2(r - uCloth.x, uHip.y - p.y); l = length(v); t = atan(v.x, max(v.y, 1e-4)); float n = lies(h), k = .05, e = max(k - abs(n - t), 0.) / k; return (max(n, t) + e * e * k * .25 - t) * smoothstep(0., .05, v.y); }
`;
export class Hem {
  private legs = Array.from({ length: N }, () => new THREE.Vector4(0, 9, 0, 0)); private hip = V(); private cloth = new THREE.Vector2(0.1, 0.55); private uniforms = { uLeg: { value: this.legs }, uHip: { value: this.hip }, uCloth: { value: this.cloth }, uTurn: { value: new THREE.Vector4(1, 0, 0, 0) }, /** as far out as it lies anywhere by the sum done here: whatever a graphics chip makes of its own sum, the cloth never goes further */ uMost: { value: 0.2 } };
  /** the band at rest, in the space the mesh was made in, and from there to metres; the same for the near figure */ rest0 = V(); private size = 1; /** the hanging cloth as a thing of its own: middle of the band, turned as the hips are */ readonly frame = new THREE.Object3D(); /** it stays behind a little when she goes: share of the height */ sway = V();
  /** the same in the world, for the arms */ private world = Array.from({ length: N }, () => new THREE.Vector4()); private waist = V();
  /** `out`: how far it is from the middle; `long`: from there to the hem */
  constructor(private bone: (n: string) => THREE.Object3D, private o: { out: number; long: number; thigh: number; knee: number; calf: number; ankle: number; /** how much of the thigh is felt right under the waist, where the cloth has room of its own */ hip: number; /** the wool's colour, and how dark a valley and how light a fold's back is */ tone: number[] } = { out: 0.1, long: 0.58, thigh: 0.084, knee: 0.062, calf: 0.062, ankle: 0.056, hip: 1, tone: [0.84, 0.86, 0.94, 0.52, 1.04] }) { this.cloth.set(o.out, o.long); }
  private restOf(mesh: THREE.SkinnedMesh) { const a = mesh.geometry.getAttribute('position'), k = mesh.geometry.getAttribute('_skirt'), v = V(), c = V(), S = mesh.skeleton; let top = -9, n = 0; for (const go of [0, 1]) for (let i = 0; i < a.count; i++) if (k.getX(i) > 0.5) { v.fromBufferAttribute(a, i).applyMatrix4(mesh.bindMatrix); if (!go) top = Math.max(top, v.y); else if (v.y > top - 0.004) { c.add(v); n++; } } c.divideScalar(n);
    const i = S.bones.indexOf(this.bone('pelvis') as THREE.Bone), M = this.bone('pelvis').matrixWorld.clone().multiply(S.boneInverses[i]); return { c, w: M.getMaxScaleOnAxis(), M: S.boneInverses[i] }; }
  private born = new THREE.Matrix4();
  dress(mesh: THREE.SkinnedMesh, m = mesh.material as THREE.Material, near = false) {
    if (m.userData.hem) return; m.userData.hem = true; const r0 = this.restOf(mesh), uRest = { value: new THREE.Vector4(r0.c.x, r0.c.y, r0.c.z, r0.w) }; if (near) { this.rest0.copy(r0.c); this.size = r0.w; this.born.copy(r0.M); } const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey();
    m.onBeforeCompile = (s, r) => { was(s, r); Object.assign(s.uniforms, this.uniforms, { uRest }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + GLSL)
      .replace('#include <skinbase_vertex>', `#include <skinbase_vertex>
vec2 hemH = vec2(0., 1.); float hemL = 0., hemT = 0., hemA = 0., hemK = 0.; vec3 hemP = vec3(0.);
if (_skirt > .5) { vec4 q0 = bindMatrix * vec4(position, 1.); vec3 q = (bindMatrixInverse * (boneMatX * q0 * skinWeight.x + boneMatY * q0 * skinWeight.y + boneMatZ * q0 * skinWeight.z + boneMatW * q0 * skinWeight.w)).xyz; hemP = hang((bindMatrix * vec4(position, 1.)).xyz, q, hemK); hemA = turnOut(hemP, hemH, hemL, hemT); }`)
      .replace('#include <skinnormal_vertex>', `#include <skinnormal_vertex>
if (_skirt > .5) { vec3 n0 = normalize(normal); objectNormal = normalize(mix(objectNormal, vec3(uTurn.x * n0.x + uTurn.y * n0.z, n0.y, uTurn.x * n0.z - uTurn.y * n0.x), hemK)); float ca = cos(hemA), sa = sin(hemA), no = dot(objectNormal.xz, hemH), nu = objectNormal.y; objectNormal += vec3(hemH.x, 0., hemH.y) * (no * ca - nu * sa - no) + vec3(0., 1., 0.) * (nu * ca + no * sa - nu); }`)
      .replace('#include <skinning_vertex>', `#include <skinning_vertex>
if (_skirt > .5) transformed = hemP; vFold = _skirt > .5 ? (_skirt - .56) / .44 : -1.;
if (hemA > 0.) { float t = hemT + hemA, r = uCloth.x + hemL * sin(t); transformed = vec3(uHip.x + hemH.x * r, uHip.y - hemL * cos(t), uHip.z + hemH.y * r); }`);
      /* folds shade each other, more than so few corners can show; the inside is dark; heavy wool, not paint */ s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vFold;').replace('#include <map_fragment>', `#include <map_fragment>\nif (vFold > -.5) diffuseColor.rgb *= vec3(${this.o.tone.slice(0, 3).join(', ')}) * mix(${this.o.tone[3]}, ${this.o.tone[4]}, smoothstep(.0, .85, vFold)) * (gl_FrontFacing ? 1. : .45);`); };
    m.customProgramCacheKey = () => key + 'hem' + this.o.tone.join(); m.needsUpdate = true;
  }
  /** and her shadow is the shadow of the cloth where it lies */ shade(m: THREE.SkinnedMesh) { const d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); this.dress(m, d); m.customDepthMaterial = d; }
  /** after her bones are where they shall be; `mesh` is one of those that wear it */
  set(mesh: THREE.Object3D) {
    const at = (n: string) => V().setFromMatrixPosition(this.bone(n).matrixWorld), o = this.o, inv = mesh.matrixWorld.clone().invert(), s = mesh.matrixWorld.getMaxScaleOnAxis(); let i = 0; 
    { const M = this.bone('pelvis').matrixWorld.clone().multiply(this.born), c = this.rest0; this.waist.copy(c).applyMatrix4(M); const x = V(1, 0, 0).transformDirection(M), yaw = Math.atan2(-x.z, x.x); this.frame.matrixWorld.compose(this.waist, new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), yaw), V(this.size, this.size, this.size)); const y2 = x.transformDirection(inv), yl = Math.atan2(-y2.z, y2.x), w = this.sway.clone().transformDirection(inv).multiplyScalar(this.sway.length()); this.uniforms.uTurn.value.set(Math.cos(yl), Math.sin(yl), w.x, w.z); }
    const put = (p: THREE.Vector3, R: number) => { this.world[i].set(p.x, p.y, p.z, R); p.applyMatrix4(inv); this.legs[i++].set(p.x, p.y, p.z, R / s); };
    for (const e of ['l', 'r']) { const a = at('thigh_' + e), b = at('calf_' + e), c = at('foot_' + e), t = at('ball_' + e); for (const k of THIGH) put(a.clone().lerp(b, k), CLEAR + (o.thigh + (o.knee - o.thigh) * Math.max(0, k - 0.4) / 0.6) * (o.hip + (1 - o.hip) * THREE.MathUtils.smoothstep(k, 0.1, 0.75))); for (const k of CALF) put(b.clone().lerp(c, k), CLEAR + o.calf + (o.ankle - o.calf) * k + (k < 0.1 ? 0.004 : 0)); /* the shoe: heel, instep, ball, toes */ { const f = t.clone().sub(c), n = f.clone().normalize(), sole = c.clone().sub(b).normalize(); sole.addScaledVector(n, -sole.dot(n)).normalize(); put(c.clone().addScaledVector(n, -0.022).addScaledVector(sole, 0.03), CLEAR + 0.044); put(c.clone().lerp(t, 0.5), CLEAR + 0.044); put(t.clone(), CLEAR + 0.044); put(t.clone().addScaledVector(n, 0.045), CLEAR + 0.04); } }
    this.hip.copy(this.waist).applyMatrix4(inv); this.cloth.set(o.out / s, o.long / s);
    { let m = -1; for (let k = 0; k < 40; k++) m = Math.max(m, this.lies(Math.sin(k * Math.PI / 20), Math.cos(k * Math.PI / 20))); this.uniforms.uMost.value = Math.min(1.35, m + 0.04); }
  }
  /** the cloth's angle in a direction (world), as in the shader */
  private lies(hx: number, hz: number) { const { out, long } = this.o; let m = -1; for (const l of this.world) { const x = l.x - this.waist.x, y = l.y - this.waist.y, z = l.z - this.waist.z, R = l.w, a = x * hx + z * hz - out, b = Math.abs(x * hz - z * hx), d = Math.max(Math.hypot(a, y), 0.02), q = Math.min(b, R); let t = Math.atan2(a, -y) + Math.asin(Math.min(Math.sqrt(R * R - q * q) / d, 1)) - Math.max(b - R, 0) * 3.2; t += (-1 - t) * THREE.MathUtils.smoothstep(d - R, long + 0.03, long + 0.15); m = Math.max(m, t); } return Math.min(m, 1.35); }
  /** where a point of the hanging cloth (world) really lies */
  lay(/** as it goes with the bones, world */ p: THREE.Vector3, /** at rest, near figure */ rest: THREE.Vector3) { const { out } = this.o, D = rest.clone().sub(this.rest0), dy = D.y * this.size; p.lerp(D.applyMatrix4(this.frame.matrixWorld).addScaledVector(this.sway, -dy), 1 - THREE.MathUtils.smoothstep(dy, -0.07, -0.01)); const x = p.x - this.waist.x, z = p.z - this.waist.z, r = Math.hypot(x, z), hx = x / Math.max(r, 1e-4), hz = z / Math.max(r, 1e-4), vx = r - out, vy = this.waist.y - p.y, l = Math.hypot(vx, vy), t = Math.atan2(vx, Math.max(vy, 1e-4)), n = this.lies(hx, hz), e = Math.max(0.05 - Math.abs(n - t), 0) / 0.05, a = (Math.max(n, t) + e * e * 0.0125 - t) * THREE.MathUtils.smoothstep(vy, 0, 0.05); if (a <= 0) return p; const T = t + a, R = out + l * Math.sin(T); return p.set(this.waist.x + hx * R, this.waist.y - l * Math.cos(T), this.waist.z + hz * R); }
  /** how deep a point is under the cloth that lies on a leg, m, and the way out */
  deep(p: THREE.Vector3, dir: THREE.Vector3) { const x = p.x - this.waist.x, z = p.z - this.waist.z, y = this.waist.y - p.y, r = Math.hypot(x, z); if (y < 0.03 || r < 1e-3) return -9; const hx = x / r, hz = z / r, t = Math.min(this.lies(hx, hz), 1.2), R = this.o.out + y * Math.tan(t); if (t <= 0 || y > this.o.long * Math.cos(t)) return -9; const c = Math.cos(t); dir.set(hx * c, Math.sin(t), hz * c); return (R - r) * c; }
}
