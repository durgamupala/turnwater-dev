import * as THREE from 'three';
import { groundHeight } from './terrain';

// Chapter 2, Avalanche Run. The mountain behind the ridge lets go. The Walker has Ama's son on her back and has to
// outrun it: boulders overtake from behind (dodge them, or Freeze and slip between), the ground splits open ahead
// (Freeze a bouncing boulder over the crack and run across it), and a wall of dust and stone follows (never stop).
// Everything here moves on world time, so Freeze stops it all while the Walker keeps running.

const PTS = [[124, -66], [113, -52], [101, -41], [90, -27], [80, -16], [70, -6], [61, 1], [52, 0], [44, -4], [38, -7]];
export const RUN_PATH = new THREE.CatmullRomCurve3(PTS.map(([x, z]) => new THREE.Vector3(x, 0, z)), false, 'centripetal');
const N = 600; const SAMPLES = RUN_PATH.getSpacedPoints(N); export const RUN_LEN = RUN_PATH.getLength();
export const HALF = 5.2;   // the run's half-width: the mountain beyond is too steep and broken to cross
/** Path parameter (0..1) and signed lateral offset of a point; tangent at that point. */
export function onPath(x: number, z: number) {
  let bi = 0, bd = 1e9;
  for (let i = 0; i <= N; i += 1) { const p = SAMPLES[i]; const d = (p.x - x) ** 2 + (p.z - z) ** 2; if (d < bd) { bd = d; bi = i; } }
  const u = bi / N; const t = RUN_PATH.getTangentAt(Math.min(0.999, u)); const p = SAMPLES[bi];
  const lat = (x - p.x) * -t.z + (z - p.z) * t.x;   // + is to the right of travel... sign only matters for clamping
  return { u, lat, t, p };
}
export function pathAt(u: number) { const p = RUN_PATH.getPointAt(THREE.MathUtils.clamp(u, 0, 1)); p.y = groundHeight(p.x, p.z); return p; }
export function nearPath(x: number, z: number, w: number) { return Math.abs(onPath(x, z).lat) < w && x > 36; }

type Crack = { u: number; mesh: THREE.Mesh; open: number; bridge: THREE.Object3D; bp: THREE.Vector3; bv: THREE.Vector3; bLive: boolean; launched: boolean; crossed: boolean; side: number };

export function makeAvalanche(scene: THREE.Scene, stoneMat: THREE.Material) {
  const g = new THREE.Group(); scene.add(g); g.visible = false;
  // cracks: a dark split across the whole run, with a lip of torn turf
  const cracks: Crack[] = [];
  const crackGeo = (() => {
    const w = HALF * 2 + 4, gx = 40, gz = 6; const geo = new THREE.PlaneGeometry(w, 2.4, gx, gz).rotateX(-Math.PI / 2);
    const p = geo.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); const jag = Math.sin(x * 2.3) * 0.25 + Math.sin(x * 5.1 + 1) * 0.12; p.setZ(i, z * (1 + 0.25 * Math.sin(x * 1.3)) + jag); p.setY(i, -Math.max(0, 1 - Math.abs(z) / 1.3) * 2.5); }
    geo.computeVertexNormals(); return geo;
  })();
  const crackMat = new THREE.MeshStandardMaterial({ color: 0x0d0a08, roughness: 1, side: THREE.DoubleSide });
  const glowMat = new THREE.MeshBasicMaterial({ color: 0xffa24a, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
  const ring = new THREE.Mesh(new THREE.RingGeometry(1.2, 1.5, 40).rotateX(-Math.PI / 2), glowMat); g.add(ring);
  for (const [u, side] of [[0.27, 1], [0.5, -1], [0.73, 1]] as const) {
    const p = pathAt(u), t = RUN_PATH.getTangentAt(u);
    const mesh = new THREE.Mesh(crackGeo, crackMat); mesh.position.copy(p).setY(p.y + 0.06); mesh.rotation.y = Math.atan2(t.x, t.z) + Math.PI / 2; mesh.scale.set(1, 1, 0.01); g.add(mesh);
    const bridge = new THREE.Mesh(new THREE.IcosahedronGeometry(1.25, 2), stoneMat); bridge.castShadow = true;
    const bp0 = (bridge.geometry as THREE.BufferGeometry).attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < bp0.count; i++) { const v = new THREE.Vector3().fromBufferAttribute(bp0, i); v.multiplyScalar(1 + 0.18 * Math.sin(v.x * 3.1 + v.y * 2.3) * Math.cos(v.z * 2.7)); v.y *= 0.8; bp0.setXYZ(i, v.x, v.y, v.z); }
    (bridge.geometry as THREE.BufferGeometry).computeVertexNormals();
    bridge.visible = false; g.add(bridge);
    cracks.push({ u, mesh, open: 0, bridge, bp: new THREE.Vector3(), bv: new THREE.Vector3(), bLive: false, launched: false, crossed: false, side });
  }
  // the wall: a rolling cloud of dust and stone right behind, as wide as the run
  const wallMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uT: { value: 0 }, uA: { value: 0 } },
    vertexShader: 'varying vec2 vUv; varying vec3 vP; void main(){ vUv = uv; vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec2 vUv; varying vec3 vP; uniform float uT, uA;
float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { s += a * n(p); p *= 2.1; a *= 0.5; } return s; }
void main(){
  vec2 q = vec2(vUv.x * 6.0, vUv.y * 3.0 - uT * 0.9);
  float c = fbm(q + fbm(q * 1.7 + uT * 0.3));
  float edge = smoothstep(0.0, 0.2, vUv.x) * (1.0 - smoothstep(0.8, 1.0, vUv.x));
  float top = 1.0 - smoothstep(0.35 + 0.3 * c, 1.0, vUv.y);
  float a = clamp((c * 1.6 - 0.2) * top * edge, 0.0, 1.0) * uA;
  vec3 col = mix(vec3(0.33, 0.27, 0.21), vec3(0.72, 0.64, 0.54), c) * (0.55 + 0.6 * vUv.y);
  gl_FragColor = vec4(col, a);
}` });
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(13, 13, 26, 48, 1, true, -Math.PI * 0.6, Math.PI * 1.2), wallMat); wall.renderOrder = 4; g.add(wall);

  const S = { wallU: 0, active: false, t: 0, spawnT: 0, checkpoint: 0 };
  const WALL_SPEED = 5.4 / RUN_LEN; // u per second: a little slower than the Walker at full run
  function reset(fromU = 0) {
    S.wallU = fromU - 16 / RUN_LEN; S.t = 0; S.spawnT = 1.2; S.checkpoint = fromU; S.active = true; g.visible = true;
    for (const c of cracks) { if (c.u > fromU) { c.open = 0; c.launched = false; c.crossed = false; c.bLive = false; c.bridge.visible = false; c.mesh.scale.z = 0.01; } }
  }
  /** World-time update. Returns a fail reason, 'done', or ''. */
  function update(dt: number, wdt: number, hero: THREE.Vector3, heroU: number, frozen: boolean, spawn: (x: number, z: number, r: number, vx: number, vz: number) => void) {
    if (!S.active) return '';
    S.t += wdt; wallMat.uniforms.uT.value += wdt; wallMat.uniforms.uA.value = Math.min(1, wallMat.uniforms.uA.value + dt);
    S.wallU += WALL_SPEED * wdt;
    const wp = pathAt(Math.max(0, S.wallU)), wt = RUN_PATH.getTangentAt(THREE.MathUtils.clamp(S.wallU, 0, 0.999));
    wall.position.copy(wp).addScaledVector(wt.clone().setY(0).normalize(), -13).setY(wp.y + 9); wall.rotation.y = Math.atan2(wt.x, wt.z);
    // overtaking stones, from the wall, every couple of seconds, in lanes
    S.spawnT -= wdt;
    if (S.spawnT <= 0 && heroU < 0.94) {
      S.spawnT = 1.6 + Math.random() * 1.1;
      const u0 = Math.max(0.005, S.wallU + 3 / RUN_LEN); const p = pathAt(u0), t = RUN_PATH.getTangentAt(Math.min(0.999, u0));
      const lat = (Math.random() * 2 - 1) * (HALF - 1.2), r = 0.55 + Math.random() * 0.55, sp = 8.5 + Math.random() * 2;
      spawn(p.x - t.z * lat, p.z + t.x * lat, r, t.x * sp, t.z * sp);
    }
    // cracks open as the Walker comes; their bridge stone is launched across from the uphill side
    ring.visible = false;
    for (const c of cracks) {
      const ahead = (c.u - heroU) * RUN_LEN;
      if (ahead < 26 && ahead > -2) c.open = Math.min(1, c.open + wdt * 1.4);
      c.mesh.scale.z = Math.max(0.01, c.open);
      if (!c.launched && ahead < 17) {
        c.launched = true; c.bLive = true; c.bridge.visible = true; onLaunch?.();
        const p = pathAt(c.u), t = RUN_PATH.getTangentAt(c.u); const nx = -t.z * c.side, nz = t.x * c.side;
        // it will cross the crack about 1.9 s from now at its 5.4 m/s: freeze it over the split
        c.bp.set(p.x + nx * 10.3, p.y + 3, p.z + nz * 10.3); c.bv.set(-nx * 5.4, 4.5, -nz * 5.4);
      }
      if (c.bLive) {
        c.bv.y -= 14 * wdt; c.bp.addScaledVector(c.bv, wdt);
        const gy = groundHeight(c.bp.x, c.bp.z) + 0.95; if (c.bp.y < gy) { c.bp.y = gy; c.bv.y = Math.abs(c.bv.y) * 0.55 + 1.5; }
        c.bridge.position.copy(c.bp); c.bridge.rotation.x += wdt * 4; c.bridge.rotation.z += wdt * 2;
        const pc = pathAt(c.u); const over = Math.hypot(c.bp.x - pc.x, c.bp.z - pc.z);
        if (over > 16) { c.bLive = false; c.bridge.visible = false; }
        if (frozen && over < 2) { ring.visible = true; ring.position.set(c.bp.x, pc.y + 0.12, c.bp.z); glowMat.opacity = 0.8; }
        else if (!frozen && over < 5 && ahead > 0) { ring.visible = true; ring.position.set(c.bp.x, groundHeight(c.bp.x, c.bp.z) + 0.1, c.bp.z); glowMat.opacity = 0.35 + 0.3 * Math.sin(S.t * 18); }
      }
      // crossing: only on top of a stone held over the split
      if (!c.crossed && c.open > 0.5 && Math.abs(ahead) < 0.6) {
        const pc = pathAt(c.u); const on = c.bridge.visible && Math.hypot(c.bp.x - hero.x, c.bp.z - hero.z) < 1.9 && Math.hypot(c.bp.x - pc.x, c.bp.z - pc.z) < 2.2;
        if (!on) return 'fell';
        c.crossed = true; S.checkpoint = c.u + 0.01;
      }
    }
    if (S.wallU * RUN_LEN > heroU * RUN_LEN - 1.5) return 'buried';
    if (heroU > 0.965) { S.active = false; return 'done'; }
    return '';
  }
  /** Height to lift the Walker while she is running over a bridge stone. */
  function lift(hero: THREE.Vector3) { let y = 0; for (const c of cracks) if (c.bridge.visible && Math.hypot(c.bp.x - hero.x, c.bp.z - hero.z) < 1.5) y = Math.max(y, c.bp.y + 0.9 - groundHeight(hero.x, hero.z)); return y; }
  function stop() { S.active = false; g.visible = false; }
  let onLaunch: (() => void) | undefined;
  return { g, update, reset, lift, stop, S, cracks, wall, set onLaunch(f: () => void) { onLaunch = f; } };
}
export type Avalanche = ReturnType<typeof makeAvalanche>;
