import * as THREE from 'three';
/* It is darker on the ground close to a body: the sky does not reach there. Worked out for every bit of ground from the body itself (some thirty balls along her bones) and from the things beside her (boxes), so a heel that lifts takes its shade with it and a hand that comes down meets its own. Without it a person in the shade of a house hangs above the stones. */
const V = () => new THREE.Vector3(), BALLS = 32, BOXES = 12;
/** from which bone to which, how far along, how thick (m) */
const ALONG: [string, string, number, number][] = [...(['l', 'r'] as const).flatMap((s): [string, string, number, number][] => [['calf_' + s, 'foot_' + s, 0.02, 0.058], ['calf_' + s, 'foot_' + s, 0.4, 0.052], ['calf_' + s, 'foot_' + s, 0.78, 0.045], ['thigh_' + s, 'calf_' + s, 0.35, 0.08], ['thigh_' + s, 'calf_' + s, 0.72, 0.068], ['lowerarm_' + s, 'hand_' + s, 0, 0.042], ['lowerarm_' + s, 'hand_' + s, 0.5, 0.038], ['hand_' + s, 'middle_01_' + s, 0.6, 0.036], ['hand_' + s, 'middle_01_' + s, 1.6, 0.024]]), ['pelvis', 'spine_02', 0, 0.13], ['spine_02', 'spine_03', 0, 0.125], ['spine_03', 'neck_01', 0.4, 0.135], ['neck_01', 'Head', 1.6, 0.095]];
export interface Thing { /** middle of its underside, its half width and half depth, height, the way it is turned */ x: number; y: number; z: number; w: number; d: number; h: number; yaw: number }
export class Under {
  readonly o = new THREE.Group(); private balls = Array.from({ length: BALLS }, () => new THREE.Vector4(0, 9, 0, 0)); private boxes = Array.from({ length: BOXES }, () => new THREE.Vector4()); private sizes = Array.from({ length: BOXES }, () => new THREE.Vector4()); private count = { value: 0 }; private n = { value: 0 }; private floor: THREE.Mesh; private flat = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
  private mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -12, uniforms: { balls: { value: this.balls }, n: this.n, boxes: { value: this.boxes }, sizes: { value: this.sizes }, count: this.count },
    vertexShader: 'varying vec3 vW; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `varying vec3 vW; uniform vec4 balls[${BALLS}]; uniform int n; uniform vec4 boxes[${BOXES}]; uniform vec4 sizes[${BOXES}]; uniform int count;
void main() { float open = 1.0;
  for (int i = 0; i < ${BALLS}; i++) { if (i >= n) break; vec3 d = balls[i].xyz - vW; float r = balls[i].w, y = max(d.y, 0.0), l = max(dot(d, d), r * r); open *= 1.0 - min(0.9, y / sqrt(l) * r * r / l); }
  for (int i = 0; i < ${BOXES}; i++) { if (i >= count) break; vec4 b = boxes[i], s = sizes[i]; float y = b.y - vW.y; if (y + s.z < 0.02) continue; y = max(y, 0.0); vec2 q = vW.xz - b.xz, a = vec2(cos(b.w), sin(b.w)); q = abs(vec2(q.x * a.x - q.y * a.y, q.x * a.y + q.y * a.x)) - s.xy; float e = length(max(q, 0.0)), m = min(s.x, s.y), t = y + s.z, w = max(s.x, s.y);
    float side = 0.5 * (e / sqrt(e * e + y * y + 1e-6) - e / sqrt(e * e + t * t + 1e-6)) * w / (w + e), below = m * m / (m * m + y * y + e * e) * y / sqrt(y * y + e * e + 1e-4); open *= 1.0 - min(0.9, max(side, 0.0) + below); }
  gl_FragColor = vec4(0.02, 0.016, 0.014, clamp((1.0 - open) * 1.06 - 0.045, 0.0, 0.88)); }` });
  /** `wide`: how far round the shade is worked out, m */ constructor(wide = 4) { this.floor = new THREE.Mesh(this.flat, this.mat); this.floor.scale.set(wide, 1, wide); this.floor.frustumCulled = false; this.floor.renderOrder = 1; this.o.add(this.floor); }
  /** the tops of steps get their shade as well: middle, size, height, beside the figure's start */
  tops(l: { x: number; y: number; z: number; w: number; d: number }[]) { this.o.clear(); this.o.add(this.floor); for (const b of l) { const m = new THREE.Mesh(this.flat, this.mat); m.position.set(b.x, b.y + 0.004, b.z); m.scale.set(b.w, 1, b.d); m.renderOrder = 1; this.o.add(m); } }
  /** where she and her things are now; `o` stands in a group that is already in its place */
  step(bones: Record<string, THREE.Object3D>, soles: THREE.Vector3[], y: number, things: Thing[]) {
    let k = 0; const a = V(), b = V(); for (const [f, t, u, r] of ALONG) { if (!bones[f] || !bones[t]) continue; a.setFromMatrixPosition(bones[f].matrixWorld); b.setFromMatrixPosition(bones[t].matrixWorld); a.lerp(b, u); this.balls[k++].set(a.x, a.y, a.z, r); }
    for (const p of soles) if (k < BALLS) this.balls[k++].set(p.x, p.y + 0.036, p.z, 0.042); this.n.value = k;
    this.count.value = Math.min(BOXES, things.length); for (let i = 0; i < this.count.value; i++) { const t = things[i]; this.boxes[i].set(t.x, t.y, t.z, t.yaw); this.sizes[i].set(t.w, t.d, t.h, 0); }
    a.setFromMatrixPosition(bones.pelvis.matrixWorld); a.y = y + 0.006; this.floor.position.copy(this.o.worldToLocal(a));
  }
}
