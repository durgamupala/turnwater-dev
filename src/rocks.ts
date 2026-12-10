import * as THREE from 'three';
import { groundHeight, mulberry } from './terrain';
import { asset } from './loader';
import type { Rewindable } from './powers';
import { scan, place, instanced } from './scans';

// Boulders that break from the ridge and roll down on the camp. Real rolling physics on the valley's height field:
// gravity along the slope, bounces, rolling resistance, rock-on-rock hits. Deterministic, so Echo can run the same
// physics ahead and show where each boulder will go. The Walker can turn a frozen boulder: a new heading, same speed.
export type Boulder = { p: THREE.Vector3; v: THREE.Vector3; r: number; q: THREE.Quaternion; live: boolean; mesh: THREE.Object3D; hit: boolean; rest: number; turned: number };
type State = [number, number, number, number, number, number, number, number, number, number, number, number][];

const texLoader = new THREE.TextureLoader();
function tex(name: string, srgb: boolean) { const t = texLoader.load(asset(`tex/${name}.webp`)); t.wrapS = t.wrapT = THREE.RepeatWrapping; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; }

function rockGeo(seed: number) {
  const g = new THREE.IcosahedronGeometry(1, 4);
  const p = g.attributes.position as THREE.BufferAttribute; const r = mulberry(seed);
  const o = [r() * 10, r() * 10, r() * 10];
  const n3 = (x: number, y: number, z: number) => Math.sin(x * 1.7 + o[0]) * Math.sin(y * 1.9 + o[1]) * Math.sin(z * 1.5 + o[2]);
  // flattened faces like a fractured stone: a few cutting planes plus lumpy noise
  const planes = Array.from({ length: 6 }, () => { const n = new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).normalize(); return { n, d: 0.72 + r() * 0.2 }; });
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    let k = 1 + 0.12 * n3(v.x * 2, v.y * 2, v.z * 2) + 0.05 * n3(v.x * 5, v.y * 5, v.z * 5);
    v.multiplyScalar(k);
    for (const pl of planes) { const d = v.dot(pl.n); if (d > pl.d) v.addScaledVector(pl.n, pl.d - d); }
    v.y *= 0.82;
    p.setXYZ(i, v.x, v.y, v.z);
  }
  g.computeVertexNormals();
  return g;
}

function rockMat() {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9 });
  const d = tex('rock_face_d', true), n = tex('rock_face_n', false);
  m.onBeforeCompile = (sh) => {
    sh.uniforms.tRock = { value: d }; sh.uniforms.tRockN = { value: n };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOp; varying vec3 vOn;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvOp = position; vOn = normal;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vOp; varying vec3 vOn; uniform sampler2D tRock, tRockN;')
      .replace('#include <map_fragment>', `#include <map_fragment>
vec3 bw = pow(abs(normalize(vOn)), vec3(4.0)); bw /= (bw.x + bw.y + bw.z);
vec3 rc = texture2D(tRock, vOp.zy * 0.6).rgb * bw.x + texture2D(tRock, vOp.xz * 0.6).rgb * bw.y + texture2D(tRock, vOp.xy * 0.6).rgb * bw.z;
diffuseColor.rgb = rc * 0.95;`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ vec3 tn = (texture2D(tRockN, vOp.zy * 0.6).xyz * bw.x + texture2D(tRockN, vOp.xz * 0.6).xyz * bw.y + texture2D(tRockN, vOp.xy * 0.6).xyz * bw.z) * 2.0 - 1.0;
  normal = normalize(normal + (viewMatrix * vec4(tn.x, tn.y, tn.x * 0.5, 0.0)).xyz * 0.5); }`);
  };
  return m;
}

const G = 9.81;
let onImpact: ((k: number, b: Boulder) => void) | undefined;
function stepOne(b: { p: THREE.Vector3; v: THREE.Vector3; r: number; live: boolean; rest: number }, dt: number) {
  if (!b.live) return;
  b.v.y -= G * dt;
  b.p.addScaledVector(b.v, dt);
  const h = groundHeight(b.p.x, b.p.z);
  if (b.p.y - b.r < h) {
    const e = 0.3;
    const hx = groundHeight(b.p.x + e, b.p.z) - groundHeight(b.p.x - e, b.p.z), hz = groundHeight(b.p.x, b.p.z + e) - groundHeight(b.p.x, b.p.z - e);
    const n = new THREE.Vector3(-hx, 2 * e, -hz).normalize();
    b.p.y = h + b.r;
    const vn = b.v.dot(n);
    if (vn < 0) b.v.addScaledVector(n, -vn * (vn < -3 ? 1.35 : 1.0)); // bounce a little when it lands hard
    // rolling resistance and grass drag
    const sp = b.v.length(); const flat = THREE.MathUtils.smoothstep(n.y, 0.9, 0.99); if (sp > 0) b.v.multiplyScalar(Math.max(0, sp - (0.9 + flat * 11 + (h < 0.3 ? 3 : 0)) * dt) / sp);
    if (h < -0.2) b.v.multiplyScalar(1 - Math.min(1, dt * 2.5)); // in the river: water stops it
  }
  if (b.v.lengthSq() < 0.04) { b.rest += dt; if (b.rest > 1.2) b.live = false; } else b.rest = 0;
}
function collide(all: { p: THREE.Vector3; v: THREE.Vector3; r: number; live: boolean }[]) {
  for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) {
    const a = all[i], b = all[j]; if (!a.live && !b.live) continue;
    const d = new THREE.Vector3().subVectors(b.p, a.p); const L = d.length(), R = a.r + b.r;
    if (L < R && L > 1e-4) {
      d.divideScalar(L); const ma = a.r ** 3, mb = b.r ** 3;
      const pen = R - L; a.p.addScaledVector(d, -pen * mb / (ma + mb)); b.p.addScaledVector(d, pen * ma / (ma + mb));
      const rv = new THREE.Vector3().subVectors(b.v, a.v).dot(d);
      if (rv < 0) { const j2 = -(1.5) * rv / (1 / ma + 1 / mb); a.v.addScaledVector(d, -j2 / ma); b.v.addScaledVector(d, j2 / mb); a.live = b.live = true; }
    }
  }
}

export function makeRocks(scene: THREE.Scene) {
  const mat = rockMat();
  const geos = [1, 2, 3, 4, 5].map(rockGeo);
  const list: Boulder[] = [];
  const group = new THREE.Group(); scene.add(group);
  // dust: soft particles kicked up where boulders hit the ground
  const DUST = 260; const dp = new Float32Array(DUST * 3), dl = new Float32Array(DUST), ds = new Float32Array(DUST);
  const dv = new Float32Array(DUST * 3); let di = 0;
  const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(dp, 3)); dg.setAttribute('aLife', new THREE.BufferAttribute(dl, 1)); dg.setAttribute('aSize', new THREE.BufferAttribute(ds, 1));
  const dm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uScale: { value: 400 } },
    vertexShader: 'attribute float aLife; attribute float aSize; varying float vL; uniform float uScale; void main(){ vL = aLife; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_PointSize = aSize * (1.6 - aLife * 0.6) * uScale / -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'varying float vL; void main(){ float d = length(gl_PointCoord - 0.5); if (vL <= 0.0) discard; float a = smoothstep(0.5, 0.0, d) * vL * 0.16; gl_FragColor = vec4(vec3(0.5, 0.45, 0.38), a); }' });
  const dust = new THREE.Points(dg, dm); dust.frustumCulled = false; dust.renderOrder = 3; scene.add(dust);
  function puff(at: THREE.Vector3, n: number, k: number) {
    for (let i = 0; i < n; i++) {
      const j = di++ % DUST; dp.set([at.x + (Math.random() - 0.5) * k, at.y + Math.random() * 0.4, at.z + (Math.random() - 0.5) * k], j * 3);
      dv.set([(Math.random() - 0.5) * 2.4, 0.6 + Math.random() * 1.6, (Math.random() - 0.5) * 2.4], j * 3); dl[j] = 1; ds[j] = 0.7 + Math.random() * 1.0 * k;
    }
  }

  function add(x: number, z: number, r: number, vx: number, vz: number, delay = 0) {
    // a real scanned boulder (Poly Haven), sized to the stone's radius; a carved stand-in until it has loaded
    const mesh = new THREE.Group(); group.add(mesh);
    const stand = new THREE.Mesh(geos[list.length % geos.length], mat); stand.scale.setScalar(r); stand.castShadow = true; mesh.add(stand);
    scan('boulder_b').then((sc) => { const o = place(sc, true); const k = (2 * r) / Math.max(sc.size.x, sc.size.y, sc.size.z) * 1.15; o.scale.set(k, k * 1.25, k); mesh.remove(stand); mesh.add(o); });
    const b: Boulder = { p: new THREE.Vector3(x, groundHeight(x, z) + r + Math.min(delay, 1.2) * 0.5, z), v: new THREE.Vector3(vx, 0, vz), r, q: new THREE.Quaternion().random(), live: true, mesh, hit: false, rest: 0, turned: 0 };
    mesh.userData.boulder = b; list.push(b); mesh.position.copy(b.p); mesh.quaternion.copy(b.q); return b;
  }
  function clear() { for (const b of list) group.remove(b.mesh); list.length = 0; }

  const axis = new THREE.Vector3(), dq = new THREE.Quaternion();
  const H = 1 / 60; let acc = 0;   // fixed physics step: the same result at any frame rate, and Echo sees exactly what will happen
  function update(dt: number) {
    acc += dt;
    while (acc >= H) {
      acc -= H; const h = H;
      for (const b of list) {
        const vy0 = b.v.y; const wasAir = b.p.y - b.r > groundHeight(b.p.x, b.p.z) + 0.05;
        stepOne(b, h);
        if (wasAir && vy0 < -4 && b.live) { puff(b.p.clone().setY(b.p.y - b.r), 6, b.r); onImpact?.(Math.min(1, -vy0 / 12), b); }
        const sp = Math.hypot(b.v.x, b.v.z);
        if (sp > 0.05) { axis.set(b.v.z, 0, -b.v.x).normalize(); dq.setFromAxisAngle(axis, sp * h / b.r); b.q.premultiply(dq); }
        if (b.live && sp > 3 && Math.random() < h * 8) puff(b.p.clone().setY(b.p.y - b.r * 0.8), 1, b.r * 0.6);
      }
      collide(list);
    }
    for (const b of list) { b.mesh.position.copy(b.p); b.mesh.quaternion.copy(b.q); }
    for (let i = 0; i < DUST; i++) if (dl[i] > 0) {
      dl[i] -= dt * 0.45; dp[i * 3] += dv[i * 3] * dt; dp[i * 3 + 1] += dv[i * 3 + 1] * dt; dp[i * 3 + 2] += dv[i * 3 + 2] * dt;
      dv[i * 3] *= 1 - dt * 0.8; dv[i * 3 + 1] *= 1 - dt * 1.2; dv[i * 3 + 2] *= 1 - dt * 0.8;
    }
    dg.attributes.position.needsUpdate = true; dg.attributes.aLife.needsUpdate = true; dg.attributes.aSize.needsUpdate = true;
  }

  /** Run the same physics ahead (seconds) and return each live boulder's path. */
  function predict(seconds: number, step = H) {
    const ghost = list.map((b) => ({ p: b.p.clone(), v: b.v.clone(), r: b.r, live: b.live, rest: b.rest }));
    const paths: THREE.Vector3[][] = ghost.map((g) => [g.p.clone()]);
    for (let t = 0; t < seconds; t += step) {
      for (const g of ghost) stepOne(g, step); collide(ghost);
      ghost.forEach((g, i) => { if (g.live) paths[i].push(g.p.clone()); });
    }
    return paths;
  }

  /** Turn a boulder to a new heading on the ground (keeps its speed, at least walking pace of a falling stone). */
  function turn(b: Boulder, dir: THREE.Vector3) {
    const sp = Math.max(5, Math.hypot(b.v.x, b.v.z));
    const d = dir.clone().setY(0).normalize();
    b.v.x = d.x * sp; b.v.z = d.z * sp; b.live = true; b.rest = 0; b.turned++;
  }

  const rew: Rewindable = {
    save: () => list.map((b) => [b.p.x, b.p.y, b.p.z, b.v.x, b.v.y, b.v.z, b.q.x, b.q.y, b.q.z, b.q.w, b.live ? 1 : 0, b.rest]) as State,
    load: (s) => { (s as State).forEach((a, i) => { const b = list[i]; if (!b) return; b.p.set(a[0], a[1], a[2]); b.v.set(a[3], a[4], a[5]); b.q.set(a[6], a[7], a[8], a[9]); b.live = a[10] > 0; b.rest = a[11]; }); },
  };
  /** Rock outcrops on the ridge face and scattered boulders on the scree below: real scans, instanced. */
  function scatter(cliffTest: (x: number, z: number) => number, screeTest: (x: number, z: number) => number) {
    const r = mulberry(21);
    // foot: half the scan's footprint; each piece is seated on the lowest ground under it so no edge hangs in the air,
    // and long pieces turn their face down the slope like real outcrops
    const pick = (test: (x: number, z: number) => number, n: number, big: [number, number], tilt: number, foot: number, face: boolean) => {
      const out: THREE.Matrix4[] = [];
      for (let tries = 0; tries < 8000 && out.length < n; tries++) {
        const x = 36 + r() * 40, z = -60 + r() * 104; if (r() > test(x, z)) continue;
        const k = big[0] + r() * (big[1] - big[0]);
        let lo = groundHeight(x, z);
        for (let a = 0; a < 8; a++) lo = Math.min(lo, groundHeight(x + Math.cos(a * 0.785) * foot * k, z + Math.sin(a * 0.785) * foot * k));
        const e = 0.8, gx = groundHeight(x + e, z) - groundHeight(x - e, z), gz = groundHeight(x, z + e) - groundHeight(x, z - e);
        const yaw = face && Math.hypot(gx, gz) > 0.3 ? Math.atan2(-gx, -gz) + (r() - 0.5) * 0.6 : r() * 6.28;
        const q = new THREE.Quaternion().setFromEuler(new THREE.Euler((r() - 0.5) * tilt, yaw, (r() - 0.5) * tilt));
        out.push(new THREE.Matrix4().compose(new THREE.Vector3(x, lo - k * 0.35, z), q, new THREE.Vector3(k, k, k)));
      }
      return out;
    };
    scan('cliff').then((sc) => scene.add(instanced(sc, pick(cliffTest, 90, [0.7, 1.6], 0.25, 3.2, true))));
    scan('boulder_b').then((sc) => scene.add(instanced(sc, pick(screeTest, 60, [0.25, 0.8], 1.2, 1.0, false))));
  }
  return { list, add, clear, update, predict, turn, rew, puff, group, scatter, set onImpact(f: (k: number, b: Boulder) => void) { onImpact = f; } };
}
export type Rocks = ReturnType<typeof makeRocks>;
