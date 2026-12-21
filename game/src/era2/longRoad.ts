import * as THREE from 'three';
import { kick } from '../juice';
import { loadModel, type Model } from '../assets';
import type { Terrain } from '../world/terrain';
import type { TimePowers } from '../opening/uninvent';
import { CAMP } from '../world/camp';

// Era II, chapter 1 "The Long Road" (?view=world&e2). Four hundred years after the first fire the band has stopped
// moving, and the valley's first cart stands in the ford. The Unturner cuts the wheel: the cart's wheels unmake and it
// slumps into the water. HOLD stops the cut; then the wheel's three roots in the valley (the turning stone, the rolled
// log, the planked hull) are each re-tied by holding time beside them while they unmake too. With the wheel whole, the
// player chooses where the first road goes: over the hill or down to the river (tw.choices.e2c1).
// Only frozen pipeline models. Nobody stands in this scene (the band waits for its phone check).

type Kind = 'quern' | 'dugout' | 'hull';
const NAMES: Record<Kind, string> = { quern: 'THE TURNING STONE', dugout: 'THE HOLLOWED LOG', hull: 'THE PLANKED HULL' };
const LINES: Record<Kind, string> = { quern: 'A stone that turns on a peg', dugout: 'A log that carries a load', hull: 'Planks that carry a weight' };
const HEART = 7, TIE = 1.3;   // metres from a root to start re-tying it; seconds of Hold to re-tie it

// unmaking as a clean front: the form burns away from its outer edge toward its centre (a wheel from the rim to the hub),
// a soft low-frequency wobble on the front and a wide hot gold edge; the whole part glows faintly while it is cut and
// flares (uPulse) when it is re-tied. No high-frequency noise: the old speckled erosion read as a texture glitch.
export const e2Glow = { value: 1 };
export type ErodeU = { uCut: { value: number }; uPulse: { value: number }; uC: { value: THREE.Vector3 }; uR: { value: number }; uAx: { value: THREE.Vector3 }; uFrz: { value: number } };
function erodable(root: THREE.Object3D, radius: number): ErodeU {
  const u: ErodeU & { uGlow: { value: number } } = { uCut: { value: 0 }, uPulse: { value: 0 }, uC: { value: new THREE.Vector3() }, uR: { value: radius }, uAx: { value: new THREE.Vector3() }, uFrz: { value: 0 }, uGlow: e2Glow };
  root.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return;
    const mats = (Array.isArray(m.material) ? m.material : [m.material]).map((mt) => {
      const c = (mt as THREE.MeshStandardMaterial).clone(); const prev = c.onBeforeCompile;
      c.onBeforeCompile = (sh, r) => {
        prev?.call(c, sh, r); Object.assign(sh.uniforms, u);
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vErW;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvErW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
          varying vec3 vErW; uniform float uCut, uGlow, uPulse, uR, uFrz; uniform vec3 uC, uAx;
          float erN(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); float n = dot(i, vec3(1.0, 57.0, 113.0));
            vec4 a = fract(sin(vec4(n, n+1.0, n+57.0, n+58.0)) * 43758.5453), b = fract(sin(vec4(n+113.0, n+114.0, n+170.0, n+171.0)) * 43758.5453);
            vec4 m = mix(a, b, f.z); vec2 k = mix(m.xy, m.zw, f.y); return mix(k.x, k.y, f.x); }`)
          .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
          vec3 erV = vErW - uC; float erF;
          if (dot(uAx, uAx) > 0.5) {   // a wheel: a wedge cut away around its axle, like a slice taken out of it
            vec3 up2 = normalize(vec3(0.0, 1.0, 0.0) - uAx * uAx.y + vec3(1e-4)); vec3 sd = cross(uAx, up2); vec3 vp = erV - uAx * dot(erV, uAx);
            float an = abs(atan(dot(vp, sd), dot(vp, up2))) / 3.14159;   // 0 at the top of the wheel, 1 at the ground: eaten from the top down
            erF = an - uCut + (erN(vErW * 9.0) - 0.5) * 0.012;
          } else { float erR = length(erV) / uR; erF = 1.08 - erR + (erN(vErW * 2.2 / uR) - 0.5) * 0.14 - uCut * 1.12; }
          if (uCut > 0.001 && erF < 0.0) discard;
          float erEdge = (1.0 - smoothstep(0.0, 0.018, erF)) * step(0.001, uCut);`)
          .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          float erFr = pow(1.0 - abs(dot(normalize(normal), normalize(vViewPosition))), 3.0);
          totalEmissiveRadiance += mix(vec3(1.6, 0.72, 0.22), vec3(0.95, 0.92, 0.8), uFrz) * uGlow * (erEdge * 0.3 + uPulse * erFr * 0.45);`);
      };
      c.customProgramCacheKey = () => 'erode2'; return c;
    });
    m.material = Array.isArray(m.material) ? mats : mats[0];
  });
  return u;
}

export interface RoadPlan { look: THREE.Vector3; ford: THREE.Vector3; across: THREE.Vector2; water: THREE.Vector2; road: THREE.Vector3[]; start: THREE.Vector3; roots: { kind: Kind; pos: THREE.Vector3; yaw: number }[]; hill: THREE.Vector3 }

/** where everything goes, found on the real landform around the old camp (pure terrain maths: views call it early to clear scatter) */
export function planRoad(t: Terrain): RoadPlan {
  const D = (x: number, z: number) => t.waterAt(x, z) - t.heightAt(x, z);
  const wet = (x: number, z: number) => D(x, z) > 0.02;
  // the cart stands on DRY open ground on the river road, 9-16 m back from the water (a reviewer read the cart in the
  // ford as sunk into a flat decal: the river sheet is the weakest thing in a frame, so it stays a far background strip)
  // and its road runs along the bank: 22 m clear ahead of it (both roads curve off that line).
  const nearW = (x: number, z: number, rmax: number) => { for (let r = 2; r <= rmax; r += 1) for (let k = 0; k < 24; k++) { const an = k / 24 * 6.2832; if (wet(x + Math.cos(an) * r, z + Math.sin(an) * r)) return { r, an }; } return null; };
  const okGround = (x: number, z: number) => !wet(x, z) && D(x, z) < -0.3 && t.coverAt(x, z).woods < 0.08 && Math.abs(x) < t.half - 90 && Math.abs(z) < t.half - 90;
  let best: { x: number; z: number; wx: number; wz: number; tx: number; tz: number } | null = null, bs = 1e9;
  for (let a = 0; a < 96; a++) for (let d = 30; d <= 150; d += 3) {
    const x = CAMP.x + Math.cos(a / 96 * 6.2832) * d, z = CAMP.z + Math.sin(a / 96 * 6.2832) * d;
    if (!okGround(x, z)) continue;
    const w = nearW(x, z, 17); if (!w || w.r < 9) continue;
    const wx = Math.cos(w.an), wz = Math.sin(w.an);
    for (const sgn of [1, -1]) { const tx = -wz * sgn, tz = wx * sgn;
      // the road ahead (both curves) and the camera's ground behind: dry, open, gentle
      let bad = 0, hmin = 1e9, hmax = -1e9;
      for (let s = -4; s <= 24; s += 2) for (const c of [-0.3, 0, 0.3]) { const hh = c * (s / 24) * (s / 24) * 24 * 0.5; const px = x + tx * s - wx * hh, pz = z + tz * s - wz * hh;
        if (!okGround(px, pz)) bad++; const h = t.heightAt(px, pz); hmin = Math.min(hmin, h); hmax = Math.max(hmax, h); }
      for (const [u, v] of [[-7, 0], [-6, 3], [-6, -3], [-9, 0]]) { const px = x + wx * u + tx * v, pz = z + wz * u + tz * v; if (!okGround(px, pz)) bad++; }
      if (bad) continue; const slope = (hmax - hmin) / 28; if (slope > 0.12) continue;
      const sc = slope * 20 + Math.abs(w.r - 12) * 0.2 + Math.abs(d - 70) * 0.01; if (sc < bs) { bs = sc; best = { x, z, wx, wz, tx, tz }; } }
  }
  const f = best ?? { x: CAMP.x + 30, z: CAMP.z, wx: 1, wz: 0, tx: 0, tz: 1 };
  const ax = f.tx, az = f.tz;   // "across" = the cart's heading (along the bank)
  const ford = new THREE.Vector3(f.x, t.heightAt(f.x, f.z), f.z);
  // the camera: on the land side, three-quarter on to the cart (wheels read), looking past it toward the far water
  // framing cart AND ox: aim at a point 2.8 m ahead of the axle; stand 7 m off on the land side, a little behind
  const look = new THREE.Vector3(f.x + ax * 1.6, 0, f.z + az * 1.6); look.y = t.heightAt(look.x, look.z) + 0.8;
  const start = new THREE.Vector3(look.x - f.wx * 6.4 - ax * 5.6, 0, look.z - f.wz * 6.4 - az * 5.6); start.y = t.heightAt(start.x, start.z);
  const water = new THREE.Vector2(f.wx, f.wz);
  // the roots: the quern in the village; the old dugout and the new hull drawn up on dry banks up and down the stream
  const bank = (dmin: number, dmax: number, side: number) => {
    let bb: { x: number; z: number; yaw: number } | null = null, s0 = 1e9;
    for (let a = 0; a < 128; a++) for (let d = dmin; d <= dmax; d += 3) {
      const x = f.x + Math.cos(a / 128 * 6.2832) * d, z = f.z + Math.sin(a / 128 * 6.2832) * d;
      if (((x - f.x) * f.tx + (z - f.z) * f.tz) * side < d * 0.5) continue;   // up or down the stream from the ford
      if (Math.abs(x) > t.half - 80 || Math.abs(z) > t.half - 80) continue;
      if (D(x, z) > -0.25 || D(x, z) < -1.2) continue;                         // dry, but only just above the water
      // the water within 3-5 m (drawn up on the bank)
      let near = -1; for (let k = 0; k < 16 && near < 0; k++) { const an = k / 16 * 6.2832; for (const r of [3, 4, 5]) if (wet(x + Math.cos(an) * r, z + Math.sin(an) * r)) { near = an; break; } }
      if (near < 0) continue;
      // a flat-ish 7 x 3 m footprint along the bank (boats lie parallel to the water)
      const tx = -Math.sin(near), tz = Math.cos(near); let hmin = 1e9, hmax = -1e9, wetk = 0;
      for (const [u, v] of [[-3.2, -1], [3.2, -1], [-3.2, 1], [3.2, 1], [0, 0], [-1.6, 0], [1.6, 0]]) { const px = x + tx * u + Math.cos(near) * v, pz = z + tz * u + Math.sin(near) * v;
        const h = t.heightAt(px, pz); hmin = Math.min(hmin, h); hmax = Math.max(hmax, h); if (wet(px, pz)) wetk++; }
      if (wetk || hmax - hmin > 0.7 || t.coverAt(x, z).woods > 0.15) continue;
      const sc = (hmax - hmin) * 3 + Math.abs(d - (dmin + dmax) / 2) * 0.01; if (sc < s0) { s0 = sc; bb = { x, z, yaw: Math.atan2(tx, tz) }; }
    }
    return bb ?? { x: f.x + f.tx * side * (dmin + dmax) / 2 + f.wx * 8, z: f.z + f.tz * side * (dmin + dmax) / 2 + f.wz * 8, yaw: 0 };
  };
  const up = bank(95, 150, 1), down = bank(120, 190, -1);
  const v = (p: { x: number; z: number }) => new THREE.Vector3(p.x, t.heightAt(p.x, p.z), p.z);
  const qx = CAMP.x + 1.6, qz = CAMP.z + 2.2;
  // the hill road: the highest open ground 150-400 m out on the far side
  let hb = { h: -1e9, x: f.x + ax * 200, z: f.z + az * 200 };
  for (let a = -6; a <= 6; a++) for (let d = 150; d <= 400; d += 25) { const an = Math.atan2(az, ax) + a * 0.1, x = f.x + Math.cos(an) * d, z = f.z + Math.sin(an) * d;
    if (Math.abs(x) > t.half - 80 || Math.abs(z) > t.half - 80) continue; const h = t.heightAt(x, z); if (h > hb.h && D(x, z) < -1) hb = { h, x, z }; }
  const road: THREE.Vector3[] = []; for (const sg of [1, -1]) { const p = new THREE.Vector2(f.x, f.z); for (let s2 = 0; s2 <= 26; s2 += 1) { const d2 = roadDir(new THREE.Vector2(ax, az), water, sg, s2); p.addScaledVector(d2, 1); if (s2 % 3 === 0) road.push(v({ x: p.x, z: p.y })); } }
  return { look, ford, across: new THREE.Vector2(ax, az), water, road, start, hill: v(hb),
    roots: [{ kind: 'quern', pos: v({ x: qx, z: qz }), yaw: 0.4 }, { kind: 'dugout', pos: v(up), yaw: up.yaw }, { kind: 'hull', pos: v(down), yaw: down.yaw }] };
}

/** the road's heading s metres on: along the bank, curving away from the water (hill, sg=1) or toward it (river, sg=-1) */
export function roadDir(T: THREE.Vector2, W: THREE.Vector2, sg: number, s: number) { const ph = 0.55 * Math.min(1, s / 24) * Math.min(1, s / 24) + 0.0; const k = Math.sin(ph) * -sg; return new THREE.Vector2(T.x * Math.cos(ph) + W.x * k, T.y * Math.cos(ph) + W.y * k).normalize(); }

/** a soft dark contact shadow laid on the terrain under a prop (props read pasted on the grass without one) */
let blobTex: THREE.Texture | null = null;
export function contactBlob(t: Terrain, x: number, z: number, rx: number, rz: number, yaw: number, k = 0.55) {
  if (!blobTex) { const cv = document.createElement('canvas'); cv.width = cv.height = 64; const g = cv.getContext('2d')!; const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.55, 'rgba(255,255,255,0.6)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); blobTex = new THREE.CanvasTexture(cv); }
  const geo = new THREE.PlaneGeometry(2, 2, 8, 8); geo.rotateX(-Math.PI / 2); const P = geo.getAttribute('position') as THREE.BufferAttribute; const c = Math.cos(yaw), sn = Math.sin(yaw);
  for (let i = 0; i < P.count; i++) { const u = P.getX(i) * rx, w = P.getZ(i) * rz, wx = x + c * u + sn * w, wz = z - sn * u + c * w; P.setXYZ(i, wx, t.heightAt(wx, wz) + 0.025, wz); }
  geo.computeBoundingSphere();
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0x000000, alphaMap: blobTex, transparent: true, opacity: k, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, fog: false }));
  m.renderOrder = 1; m.receiveShadow = false; m.castShadow = false; return m;
}
function blobUnder(t: Terrain, root: THREE.Object3D, k = 0.55, grow = 1.25) { root.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(root); const cx = (b.min.x + b.max.x) / 2, cz = (b.min.z + b.max.z) / 2;
  return contactBlob(t, cx, cz, Math.max(0.15, (b.max.x - b.min.x) / 2 * grow), Math.max(0.15, (b.max.z - b.min.z) / 2 * grow), 0, k); }

interface Root { pulse?: number; kind: Kind; pos: THREE.Vector3; yaw: number; model: Model | null; u: ErodeU | null; tie: number; tied: boolean; seen: boolean }

/** set a model on the ground: tilted to the ground plane under its footprint, lowest corner a little into the soil */
function settle(t: Terrain, m: Model, x: number, z: number, yaw: number, sink = 0.03) {
  const g = m.root; g.rotation.set(0, yaw, 0); g.updateMatrixWorld(true);
  const hx = m.size.x * 0.42, hz = m.size.z * 0.42, c = Math.cos(yaw), s = Math.sin(yaw);
  const P = (u: number, v: number) => { const px = x + c * u + s * v, pz = z - s * u + c * v; return t.heightAt(px, pz); };
  const fx = (P(hx, 0) - P(-hx, 0)) / (2 * hx), fz = (P(0, hz) - P(0, -hz)) / (2 * hz);
  const h = P(0, 0); g.rotation.set(0, 0, 0);
  const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.atan(fz) * -1, 0, Math.atan(fx), 'XYZ'));
  // local slope -> world: apply yaw after the tilt about the model's own axes
  g.quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw).multiply(q);
  g.position.set(x, h - m.box.min.y - sink, z);
}

export class LongRoad {
  group = new THREE.Group(); plan!: RoadPlan; roots: Root[] = []; camera: THREE.Camera | null = null;
  cart: Model | null = null; private pivot = new THREE.Group(); private wheels: { o: THREE.Object3D; u: ErodeU; q0: THREE.Quaternion; p0: THREE.Vector3; hub: THREE.Vector3; ax: THREE.Vector3 }[] = []; private tiltG = new THREE.Group();
  private cutT = -2.6; cut = 0; locked = false; private heldFor = 0; restored = false; chosen: 'hill' | 'river' | null = null;
  private hud = document.createElement('div'); private msg = document.createElement('div'); private msgT = 0; private pins: HTMLDivElement[] = [];
  private choiceEl = document.createElement('div'); private arcs: { line: THREE.Mesh; t: number; size: number }[] = [];
  private arcMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.3, 0.75, 0.3), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false });
  private far: (() => Promise<void>)[] = []; private started = false; private rollT = 0; private endT = -1; private wheelR = 0.44; private stand = 0; private armL = 2; private tilt0 = 0; private slump = 0;
  constructor(private terrain: Terrain, private powers: TimePowers, private ev: () => number) {}

  static async load(terrain: Terrain, powers: TimePowers, ev: () => number, plan = planRoad(terrain)) {
    const c = new LongRoad(terrain, powers, ev); c.plan = plan; const q = new URLSearchParams(location.search);
    c.group.add(c.pivot);
    // the cart in the ford, across the stream, shafts toward the far bank (model +x = the shafts' end)
    const cart = await loadModel('era2_cart'); c.cart = cart;
    // the cart's own frame from its parts: axle = between the two wheel hubs, "front" = from the axle toward the shafts
    const ang = (x: number, z: number) => Math.atan2(-z, x);   // yaw that turns +x onto (x, z)
    cart.root.updateMatrixWorld(true);
    const wheelObjs = Object.entries(cart.movers).filter(([n]) => /wheel/.test(n)).map(([, o]) => o);
    const hubs = wheelObjs.map((o) => new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3()));
    const mid = hubs.length === 2 ? hubs[0].clone().lerp(hubs[1], 0.5) : cart.box.getCenter(new THREE.Vector3());
    const axle = hubs.length === 2 ? hubs[1].clone().sub(hubs[0]).setY(0).normalize() : new THREE.Vector3(0, 0, 1);
    const front = new THREE.Vector3(-axle.z, 0, axle.x); const toCtr = cart.box.getCenter(new THREE.Vector3()).sub(mid); if (toCtr.dot(front) < 0) front.negate();
    // the stand = the farthest point of the box along "front", on the ground
    let far = -1e9; for (const x of [cart.box.min.x, cart.box.max.x]) for (const z of [cart.box.min.z, cart.box.max.z]) far = Math.max(far, (x - mid.x) * front.x + (z - mid.z) * front.z);
    const standL = mid.clone().addScaledVector(front, far); standL.y = cart.box.min.y; c.stand = far; c.armL = Math.max(0.8, far);
    const align = new THREE.Group(); align.rotation.y = -ang(front.x, front.z); align.add(cart.root); cart.root.position.copy(standL).negate();
    c.tiltG.add(align); c.pivot.add(c.tiltG); c.pivot.rotation.y = ang(plan.across.x, plan.across.y);
    const px = plan.ford.x + plan.across.x * far, pz = plan.ford.z + plan.across.y * far; c.pivot.position.set(px, terrain.heightAt(px, pz) - 0.03, pz);
    // the cart reads pale and new under a high sun: weather the wood toward wet, used oak (albedo x0.72)
    cart.root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; for (const mt of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) if (mt.color && !mt.userData.e2w) { mt.userData.e2w = 1; mt.color.multiplyScalar(0.72); } });
    // load: two baskets and a fired bowl on the boards between the wheels (household/props pipeline)
    try { const top = c.bedTop(cart, mid, front); const side = axle;
      for (const [id, u, v, ry] of [['reed_basket', -0.25, -0.3, 0.3], ['reed_basket', 0.25, 0.25, 1.9], ['clay_bowl_fired', 0.45, -0.25, 0]] as [string, number, number, number][]) {
        const m = await loadModel(id); m.root.rotation.y = ry; const p = mid.clone().addScaledVector(front, u).addScaledVector(side, v); m.root.position.set(p.x, top - m.box.min.y, p.z); cart.root.add(m.root); } } catch { /* an empty cart still reads */ }
    // the wheel nodes' origins are the cart's origin, not their hubs: turn them about the hub (parent space)
    for (const [k, o] of wheelObjs.entries()) { const pw = new THREE.Matrix4().copy(o.parent!.matrixWorld).invert(); const ax = axle.clone().transformDirection(pw);
      const wb0 = new THREE.Box3().setFromObject(o), hub = (hubs[k] ?? wb0.getCenter(new THREE.Vector3())).clone().applyMatrix4(pw);
      c.wheels.push({ o, u: erodable(o, Math.max(0.3, (wb0.max.y - wb0.min.y) / 2) * 1.02), q0: o.quaternion.clone(), p0: o.position.clone(), hub, ax }); }
    { c.pivot.updateMatrixWorld(true); const wb = new THREE.Box3(); for (const w of c.wheels) wb.expandByObject(w.o); if (wb.isEmpty()) wb.setFromObject(cart.root);
      c.wheelR = Math.max(0.3, (wb.max.y - wb.min.y) / 2);
      // rest the wheels on the stream bed: tilt the whole cart about the stand until the rims touch the ground under them
      const wc = wb.getCenter(new THREE.Vector3());
      const dh = wb.min.y - (terrain.heightAt(wc.x, wc.z) - 0.02); c.tilt0 = Math.asin(THREE.MathUtils.clamp(dh / c.armL, -0.35, 0.35)); c.tiltG.rotation.z = c.tilt0; }
    // the ox that will pull it: stands in front of the shafts' end, facing down the road (walk clip when it rolls)
    try { const ox = await loadModel('aurochs_ox'); c.ox = ox; ox.root.updateMatrixWorld(true);
      const bone = (n: string) => { let b: THREE.Object3D | undefined; ox.root.traverse((o) => { if (o.name === n) b = o; }); return b; };
      const hd = bone('neck') ?? bone('head'), pv = bone('pelvis');
      if (hd && pv) { const a = hd.getWorldPosition(new THREE.Vector3()), b2 = pv.getWorldPosition(new THREE.Vector3()); c.oxFwd.set(a.x - b2.x, 0, a.z - b2.z).normalize(); c.oxBack = Math.hypot(b2.x - ox.box.getCenter(new THREE.Vector3()).x, b2.z - ox.box.getCenter(new THREE.Vector3()).z) + Math.max(ox.size.x, ox.size.z) * 0.08; }
      c.oxBox = ox.box.clone();
      if (ox.gltf.animations.length) { c.oxMix = new THREE.AnimationMixer(ox.root); const A = (re: RegExp) => ox.gltf.animations.find((x) => re.test(x.name));
        const idle = A(/ruminate|idle/); c.oxWalk = A(/^walk/) ? c.oxMix.clipAction(A(/^walk/)!) : null; if (idle) { c.oxIdle = c.oxMix.clipAction(idle); c.oxIdle.play(); } }
      c.group.add(ox.root); c.placeOx(); c.blobs.push({ m: c.flatBlob(0.45), get: () => { const b = new THREE.Box3().setFromObject(ox.root); return [(b.min.x + b.max.x) / 2, (b.min.z + b.max.z) / 2, (b.max.x - b.min.x) / 2 * 0.8, (b.max.z - b.min.z) / 2 * 0.8, 0]; } });
    } catch { console.warn('e2: no ox'); }
    // the village (the old camp ground, four centuries on): tents, the cold hearth, the quern, pots, the wood store
    const village: [string, number, number, number][] = [['hide_tent', Math.PI + 0.3 - 0.72, 7.5, 0], ['hide_tent', Math.PI + 0.3, 8.5, 0], ['hide_tent', Math.PI + 0.3 + 0.72, 7.5, 0],
      ['stone_fire_pit', 0, 0, 0.3], ['reed_basket', 1.1, 3.0, 0.8], ['clay_bowl_fired', 1.35, 2.7, 0], ['clay_bowl_fired', 1.5, 3.1, 1], ['plank_chest', -0.6, 3.2, 0], ['water_skin', -1.0, 2.4, 0.4], ['carved_ladle', 0.9, 2.2, 2.0]];
    for (const [id, a, d, ry] of village) { const x = CAMP.x + Math.cos(a) * d, z = CAMP.z + Math.sin(a) * d;
      try { const m = await loadModel(id); settle(terrain, m, x, z, id === 'hide_tent' ? Math.atan2(CAMP.x - x, CAMP.z - z) : ry, id === 'hide_tent' ? 0.05 : 0.02); c.group.add(m.root); c.group.add(blobUnder(terrain, m.root, id === 'hide_tent' ? 0.22 : 0.34, id === 'hide_tent' ? 0.95 : 1.08)); } catch (e) { console.warn('e2: skip', id); } }
    // the roots
    for (const r of plan.roots) c.roots.push({ ...r, model: null, u: null, tie: 0, tied: false, seen: false });
    const placeRoot = async (r: Root) => { const id = r.kind === 'quern' ? 'quern' : r.kind === 'dugout' ? 'era1_dugout_oak' : 'era2_plankboat';
      try { const m = await loadModel(id); settle(terrain, m, r.pos.x, r.pos.z, r.yaw, r.kind === 'quern' ? 0.02 : r.kind === 'dugout' ? 0.16 : 0.08);
        // the models' origins are not their centres: put the middle of the footprint on the root's spot, then settle again
        { m.root.updateMatrixWorld(true); const cb = new THREE.Box3().setFromObject(m.root).getCenter(new THREE.Vector3()); const ox = r.pos.x - cb.x, oz = r.pos.z - cb.z;
          if (Math.hypot(ox, oz) > 0.05) settle(terrain, m, r.pos.x + ox, r.pos.z + oz, r.yaw, r.kind === 'quern' ? 0.02 : r.kind === 'dugout' ? 0.16 : 0.08); } if (r.kind === 'quern') m.root.traverse((o) => { const k = o as THREE.Mesh; if (k.isMesh) for (const mt of (Array.isArray(k.material) ? k.material : [k.material]) as THREE.MeshStandardMaterial[]) if (mt.color) mt.color.multiplyScalar(0.7); });
        // the oak dugout came out near-black in the valley's sun (studio-metered bake): lift it to read as dark, oiled oak
        if (r.kind === 'dugout') m.root.traverse((o) => { const k = o as THREE.Mesh; if (k.isMesh) for (const mt of (Array.isArray(k.material) ? k.material : [k.material]) as THREE.MeshStandardMaterial[]) if (mt.color) { mt.color.multiplyScalar(1.25); mt.roughness = Math.max(mt.roughness ?? 0.8, 0.82); } });   // a used stone: the studio-lit pale grit read as plaster in a sunlit meadow
        m.root.updateMatrixWorld(true); { const rb = new THREE.Box3().setFromObject(m.root); r.u = erodable(m.root, Math.max(0.3, rb.getSize(new THREE.Vector3()).length() / 2)); r.u.uC.value.copy(rb.getCenter(new THREE.Vector3())); } r.model = m; c.group.add(m.root); c.group.add(blobUnder(terrain, m.root, 0.4, r.kind === 'quern' ? 1.12 : 1.05)); } catch { console.warn('e2: skip root', id); } };
    await placeRoot(c.roots[0]);
    // far things stream in once the scene is on screen (first load stays small on phones)
    c.far.push(() => placeRoot(c.roots[1]), () => placeRoot(c.roots[2]));
    c.far.push(async () => { const x = CAMP.x + Math.cos(-0.9) * 11, z = CAMP.z + Math.sin(-0.9) * 11; try { const m = await loadModel('wood_store'); settle(terrain, m, x, z, Math.atan2(CAMP.x - x, CAMP.z - z), 0.03); c.group.add(m.root); } catch { /* */ } });
    // two wild oxen grazing on the far bank (POSTLAUNCH-grade: 30 m+)
    c.far.push(async () => { for (const [s, k] of [[-1, 34], [1, 41]]) { const x = plan.ford.x + plan.across.x * k - plan.across.y * s * 14, z = plan.ford.z + plan.across.y * k + plan.across.x * s * 14;
      if (terrain.waterAt(x, z) > terrain.heightAt(x, z) - 0.1) continue;
      try { const m = await loadModel('aurochs_ox'); m.root.rotation.y = s * 1.7 + 0.4; m.root.position.set(x, terrain.heightAt(x, z) - m.box.min.y - 0.03, z);
        if (m.gltf.animations.length) { const mx = new THREE.AnimationMixer(m.root); const clip = m.gltf.animations.find((a) => /graze/i.test(a.name)) ?? m.gltf.animations[0]; const act = mx.clipAction(clip); act.time = Math.random() * clip.duration; act.play(); c.mixers.push(mx); }
        c.group.add(m.root); } catch { /* */ } } });
    c.pivot.updateMatrixWorld(true); c.contact();
    if (q.has('shot')) await c.startRest();
    // shots / tests: ?e2cut=<0..1> sets the cut and locks it; ?e2tied=n ties the first n roots
    if (q.has('e2cut')) { c.cutT = 99; c.cut = Number(q.get('e2cut')); c.locked = true; }
    if (q.has('e2tied')) { c.locked = true; c.cutT = 99; for (let i = 0; i < Number(q.get('e2tied')); i++) c.tieNow(c.roots[i], true); }
    Object.assign(c.hud.style, { position: 'fixed', left: 'calc(16px + env(safe-area-inset-left))', top: 'calc(14px + env(safe-area-inset-top))', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6', maxWidth: '62vw' });
    Object.assign(c.msg.style, { position: 'fixed', left: '50%', transform: 'translateX(-50%)', top: '70%', width: 'max-content', maxWidth: 'min(74vw, 340px)', padding: '8px 14px', borderRadius: '12px', background: 'rgba(14,10,4,.5)', backdropFilter: 'blur(4px)', textAlign: 'center', color: '#ffe9c0', font: '600 17px system-ui', letterSpacing: '.07em', textShadow: '0 0 14px #c80, 0 1px 4px #000', pointerEvents: 'none', opacity: '0', transition: 'opacity .5s', zIndex: '5' });
    if (!q.has('shot') || q.has('hud')) document.body.append(c.hud, c.msg);
    c.drawHud(); return c;
  }
  private mixers: THREE.AnimationMixer[] = []; private homing = false; private saidHome = false;
  ox: Model | null = null; private oxFwd = new THREE.Vector3(1, 0, 0); private oxBack = 1.2; private oxBox = new THREE.Box3(); private oxMix: THREE.AnimationMixer | null = null; private oxWalk: THREE.AnimationAction | null = null; private oxIdle: THREE.AnimationAction | null = null;
  private heading = new THREE.Vector2(); private lift = 0;
  /** the ox: its hindquarters just ahead of the shafts' end, facing along the cart's heading */
  private placeOx() { if (!this.ox) return; const h = this.heading.lengthSq() ? this.heading : this.plan.across; const sp = this.pivot.position;
    const yaw = Math.atan2(h.x, h.y) - Math.atan2(this.oxFwd.x, this.oxFwd.z); this.ox.root.rotation.set(0, yaw, 0);
    const ctr = this.oxBox.getCenter(new THREE.Vector3()); const half = Math.max(this.oxBox.max.x - this.oxBox.min.x, this.oxBox.max.z - this.oxBox.min.z) / 2;
    const cx = sp.x + h.x * (half + 0.25), cz = sp.z + h.y * (half + 0.25); const off = ctr.clone().setY(0).applyAxisAngle(new THREE.Vector3(0, 1, 0), yaw);
    this.ox.root.position.set(cx - off.x, this.terrain.heightAt(cx, cz) - this.oxBox.min.y - 0.03, cz - off.z); }
  /** what the camera should keep in frame while the cart rolls (world.ts turns the view to it) */
  get focus() { if (this.endT < 0 && !this.chosen) return null; const p = this.pivot.position; return new THREE.Vector3(p.x, this.terrain.heightAt(p.x, p.z) + 0.9, p.z); }
  /** set by the view: put the walker back at the opening spot facing the cart */
  home: (() => void) | null = null; atHome = false;
  /** the boards' top between the wheels: a high percentile of the body's vertices within 0.7 m of the axle line */
  private bedTop(cart: Model, mid: THREE.Vector3, front: THREE.Vector3) {
    const ys: number[] = []; const v = new THREE.Vector3(); const wheels = new Set<THREE.Object3D>(); for (const [n, o] of Object.entries(cart.movers)) if (/wheel/.test(n)) o.traverse((k) => wheels.add(k));
    cart.root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh || wheels.has(m)) return; const lod = m.parent as THREE.LOD; if (lod?.isLOD && lod.levels[0]?.object !== m) return;
      const p = m.geometry.getAttribute('position'); for (let i = 0; i < p.count; i += 2) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); const u = (v.x - mid.x) * front.x + (v.z - mid.z) * front.z; if (Math.abs(u) < 0.7) ys.push(v.y); } });
    if (!ys.length) return cart.box.min.y + 0.8; ys.sort((a, b) => a - b); return ys[Math.floor(ys.length * 0.6)];
  }
  startRest() { if (this.started) return Promise.resolve(); this.started = true; return (async () => { for (const f of this.far) await f(); })(); }

  get done() { return this.roots.every((r) => r.tied); }
  private say(t: string, s = 3.2) { this.msg.textContent = t; this.msg.style.opacity = '1'; this.msgT = s; }
  private hudKey = '';
  private drawHud() {
    const key = `${this.locked}${this.roots.map((r) => +r.tied).join('')}${this.restored}${this.chosen}`; if (key === this.hudKey) return; this.hudKey = key;
    if (!this.locked) { this.hud.innerHTML = 'THE WHEEL IS BEING CUT<br>◇ hold time to stop it'; return; }
    if (this.restored) { this.hud.innerHTML = 'THE WHEEL HOLDS<br>' + (this.chosen ? `◆ the road ${this.chosen === 'hill' ? 'over the hill' : 'to the river'}` : '◇ choose where the first road goes'); return; }
    this.hud.innerHTML = 'RE-TIE THE WHEEL\u2019S ROOTS<br>' + this.roots.map((r) => `${r.tied ? '◆' : '◇'} ${NAMES[r.kind].toLowerCase()}`).join('<br>');
  }
  private tieNow(r: Root, quiet = false) {
    r.tied = true; r.tie = TIE; const k = this.roots.filter((x) => x.tied).length;
    if (!quiet) { kick(0.55, '#ffd9a0'); this.say(`${NAMES[r.kind]} \u2014 ${LINES[r.kind].toLowerCase()}`, 3.6); r.pulse = 1; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: r.pos.x, y: r.pos.y + 1, z: r.pos.z } })); }
    this.target = this.lockCut * (1 - k / this.roots.length);
    if (quiet) this.cut = this.target;
  }
  private wheelPulse = 0; private lockCut = 0.62; private target = 0.62;
  // a gold ripple that runs out over the ground from a re-tied root (or from the cart when the wheel holds): the
  // thread-of-light arcs read as a stray straight line from the ford, so the moment stays where the player stands
  private ring(at: THREE.Vector3, size: number) {
    for (const [k, d] of [[1, 0], [0.7, 0.35]] as [number, number][]) {
      const m = new THREE.Mesh(new THREE.RingGeometry(0.95, 1, 96), this.arcMat.clone()); m.rotation.x = -Math.PI / 2;
      m.position.set(at.x, Math.max(this.terrain.heightAt(at.x, at.z), this.terrain.waterAt(at.x, at.z)) + 0.12, at.z); m.renderOrder = 3;
      this.group.add(m); this.arcs.push({ line: m, t: -d, size: size * k }); }
  }
  /** a short camera push when the wheel holds (degrees taken off the view; world.ts applies it) */
  fovPush(dtReal: number) { if (this.pushT < 0) return 0; this.pushT += dtReal; const u = this.pushT / 1.6; if (u > 1) { this.pushT = -1; return 0; } return 7 * Math.sin(Math.PI * Math.min(1, u * 1.4)) * (u < 0.7 ? 1 : 1 - (u - 0.7) / 0.3); }
  private pushT = -1;
  // contact shadows under the cart (each wheel + the bed) and the ox; flat soft discs re-laid every frame as they move
  private blobs: { m: THREE.Mesh; get: () => [number, number, number, number, number] }[] = [];
  private flatBlob(k: number) { contactBlob(this.terrain, 0, 0, 1, 1, 0, k); const m = new THREE.Mesh(new THREE.CircleGeometry(1, 32).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x000000, alphaMap: blobTex!, transparent: true, opacity: k, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, fog: false })); m.renderOrder = 1; this.group.add(m); return m; }
  private contact() {
    const bb = (o: THREE.Object3D) => new THREE.Box3().setFromObject(o);
    for (const w of this.wheels) this.blobs.push({ m: this.flatBlob(0.6), get: () => { const b = bb(w.o); return [(b.min.x + b.max.x) / 2, (b.min.z + b.max.z) / 2, 0.45, 0.45, 0]; } });
    if (this.cart) { const cr = this.cart.root; this.blobs.push({ m: this.flatBlob(0.38), get: () => { const b = bb(cr); return [(b.min.x + b.max.x) / 2, (b.min.z + b.max.z) / 2, (b.max.x - b.min.x) / 2 * 0.95, (b.max.z - b.min.z) / 2 * 0.95, 0]; } }); }
    this.layBlobs();
  }
  private layBlobs() { for (const b of this.blobs) { const [x, z, rx, rz] = b.get(); b.m.position.set(x, this.terrain.heightAt(x, z) + 0.03, z); b.m.scale.set(rx, 1, rz); } }
  private drawPins(pos: THREE.Vector3) {
    if (!this.camera) return; const show = this.locked && !this.restored;
    if (!this.pins.length) for (const r of this.roots) { const d = document.createElement('div');
      Object.assign(d.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#ffe9c0', font: '600 12px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000, 0 0 12px #a60', pointerEvents: 'none', zIndex: '5', whiteSpace: 'nowrap', textAlign: 'center', display: 'none' });
      if (!new URLSearchParams(location.search).has('shot') || new URLSearchParams(location.search).has('hud')) document.body.appendChild(d); this.pins.push(d); void r; }
    for (let i = 0; i < this.roots.length; i++) { const r = this.roots[i], pin = this.pins[i], dist = Math.hypot(pos.x - r.pos.x, pos.z - r.pos.z);
      if (!show || r.tied || dist < HEART + 2) { pin.style.display = 'none'; continue; }
      const p = r.pos.clone().add(new THREE.Vector3(0, 3, 0)).project(this.camera);
      const behind = p.z > 1, sx = behind ? -Math.sign(p.x || 1) : p.x, edge = behind || Math.abs(sx) > 0.6, cx = THREE.MathUtils.clamp(sx, -0.6, 0.6);
      pin.style.display = 'block'; pin.style.left = `${(cx * 0.5 + 0.5) * innerWidth}px`; pin.style.top = `${Math.min(innerHeight * 0.3, (-THREE.MathUtils.clamp(behind ? 0.2 : p.y, -0.5, 0.55) * 0.5 + 0.5) * innerHeight - 40)}px`;   // above the tree line, in the sky
      const m = dist > 950 ? `${(dist / 1000).toFixed(1)} km` : `${Math.round(dist / 5) * 5} m`;
      pin.innerHTML = `${edge && sx < 0 ? '\u2039 ' : ''}${NAMES[r.kind]}${edge && sx > 0 ? ' \u203a' : ''}<br><span style="font-size:11px;opacity:.8">${m}</span>`; }
    const placed: [number, number][] = []; for (const pin of this.pins) { if (pin.style.display === 'none') continue; const x = parseFloat(pin.style.left); let y = parseFloat(pin.style.top);
      for (let k = 0; k < 4 && placed.some(([px, py]) => Math.abs(px - x) < 150 && Math.abs(py - y) < 34); k++) y -= 36; pin.style.top = `${y}px`; placed.push([x, y]); }
  }
  /** the closing choice: two big buttons over the lower screen */
  private ask() {
    const q = new URLSearchParams(location.search); if (q.has('shot') && !q.has('hud')) return;
    Object.assign(this.choiceEl.style, { position: 'fixed', left: '0', right: '0', bottom: 'calc(124px + env(safe-area-inset-bottom))', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '10px', zIndex: '7', padding: '0 20px' });
    const btn = (label: string, sub: string, o: 'hill' | 'river') => { const b = document.createElement('button'); b.innerHTML = `<b style="letter-spacing:.12em">${label}</b><br><span style="font-size:12px;opacity:.75;font-weight:500">${sub}</span>`;
      Object.assign(b.style, { width: 'min(86vw, 360px)', minHeight: '58px', borderRadius: '16px', border: '1px solid rgba(255,230,180,.55)', background: 'rgba(28,20,8,.62)', color: '#fff3dc', font: '600 15px system-ui', backdropFilter: 'blur(6px)', touchAction: 'manipulation' });
      b.addEventListener('pointerdown', (e) => e.stopPropagation()); b.addEventListener('click', () => this.choose(o)); return b; };
    const head = document.createElement('div'); head.textContent = 'Where does the first road go?'; Object.assign(head.style, { color: '#ffe9c0', font: '600 16px system-ui', textShadow: '0 1px 6px #000', marginBottom: '4px', padding: '6px 14px', borderRadius: '12px', background: 'rgba(14,10,4,.5)' });
    this.choiceEl.replaceChildren(head, btn('OVER THE HILL', 'Find the next valley and its people', 'hill'), btn('DOWN TO THE RIVER', 'Wheel and hull, working together', 'river'));
    this.msg.style.opacity = '0'; this.msgT = 0; document.body.append(this.choiceEl);
  }
  choose(o: 'hill' | 'river') { if (this.chosen) return; this.chosen = o; this.choiceEl.remove(); kick(0.4); this.say(o === 'hill' ? 'THE ROAD OVER THE HILL' : 'THE ROAD TO THE RIVER', 4); this.endT = 0; }

  /** pos: the walker's eye position; dt world time (0 while held); dtReal for UI and re-tying */
  update(pos: THREE.Vector3, dt: number, dtReal: number) {
    if ((window as any).__ready) void this.startRest();
    for (const m of this.mixers) m.update(dt);
    const held = this.powers.scale < 0.3; e2Glow.value = Math.pow(2, -this.ev()); this.drawPins(pos);
    if ((this.msgT -= dtReal) < 0) this.msg.style.opacity = '0';
    // the cut: starts 2.6 s in, eats the wheels in world time (Hold stops it); a second of Hold pins it where it is
    if (!this.locked) {
      const was = this.cutT; this.cutT += dt;
      if (was < 0 && this.cutT >= 0) { kick(0.7, '#ffd9a0'); this.say('THE WHEEL IS BEING CUT \u2014 HOLD', 4); const p = this.plan.ford; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: p.x, y: p.y + 0.6, z: p.z } })); }
      if (this.cutT > 0) { this.cut = Math.min(0.8, this.cut + dt * 0.16); if (this.cut >= 0.8 && this.msgT < 0) this.say('HOLD TIME', 2); }
      if (this.cutT > 0 && held) { this.heldFor += dtReal; if (this.heldFor > 0.9) { this.locked = true; this.lockCut = this.target = Math.max(0.12, this.cut); kick(0.5); this.say('THE CUT IS HELD. FIND THE WHEEL\u2019S ROOTS', 4); } }
    } else if (!this.restored) { const tgt = this.done && !this.atHome ? Math.max(this.target, 0.55) : this.target; this.cut += (tgt - this.cut) * Math.min(1, dtReal * (this.done ? (this.atHome ? 0.55 : 3) : 1.6)); }
    // re-tying: stand by a root and Hold; it unmakes while you are near and not holding
    for (const r of this.roots) {
      if (r.u) { r.pulse = Math.max(0, (r.pulse ?? 0) - dtReal * 0.6); r.u.uPulse.value = (r.pulse ?? 0) * (r.pulse ?? 0); }
      if (r.tied) { if (r.u) r.u.uCut.value = Math.max(0, r.u.uCut.value - dtReal * 0.8); continue; }
      const d = Math.hypot(pos.x - r.pos.x, pos.z - r.pos.z); if (!this.locked || d > HEART + 6) { if (r.u) r.u.uCut.value = Math.max(0, r.u.uCut.value - dtReal * 0.5); r.tie = Math.max(0, r.tie - dtReal); continue; }
      if (!r.seen) { r.seen = true; this.say(`${NAMES[r.kind]} \u2014 HOLD TO RE-TIE IT`, 3.6); }
      if (held) { r.tie += dtReal; if (r.u) r.u.uCut.value = Math.max(0.08, 0.4 * (1 - r.tie / TIE)); if (r.tie >= TIE) this.tieNow(r); }
      else if (r.u) r.u.uCut.value = Math.min(0.4, r.u.uCut.value + dt * 0.12);
    }
    // last root re-tied: a white cut back to the ford (the walker is far away), the wheel grows whole in front of them
    if (this.locked && this.done && !this.homing && !this.restored) { this.homing = true;
      setTimeout(() => { dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: ['Back at the ford.'], ms: 300 } })); setTimeout(() => this.home?.(), 1400); }, Number(new URLSearchParams(location.search).get('e2home') ?? 4000)); }
    if (this.locked && this.done && !this.restored && this.cut < 0.02) { this.restored = true; this.cut = 0; this.pushT = 0; this.wheelPulse = 1; kick(0.8, '#fff0c8'); this.say('THE WHEEL HOLDS', 3.5); setTimeout(() => this.ask(), 2600); }
    if (this.atHome && !this.saidHome) { this.saidHome = true; this.say('THREE ROOTS HELD \u2014 THE WHEEL GROWS BACK', 3.4); }
    // the cart: wheels erode with the cut; with the wheels going the bed slumps about the shafts' stand into the ford
    this.wheelPulse = Math.max(0, this.wheelPulse - dtReal * 0.45);
    const frz = (held && !this.restored) || (this.locked && !this.done) ? 1 : 0;
    for (const w of this.wheels) { w.u.uCut.value = this.cut; w.u.uFrz.value = frz; w.u.uPulse.value = this.wheelPulse * this.wheelPulse; w.u.uC.value.copy(w.hub).applyMatrix4(w.o.parent!.matrixWorld); w.u.uAx.value.copy(w.ax).transformDirection(w.o.parent!.matrixWorld); }
    const sl = THREE.MathUtils.smoothstep(this.cut, 0.25, 0.75);
    this.slump = Math.asin(Math.min(0.5, this.wheelR * 0.25 * sl / this.armL)); this.tiltG.rotation.z = this.tilt0 + this.slump;
    // the choice made: the ox walks and the cart rolls 20 m down its road (the hill road curves away from the water,
    // the river road toward it), the shafts lifted to the ox's yoke, wheels turning about their hubs
    this.oxMix?.update(dt);
    if (this.endT >= 0) { const spd = Number(new URLSearchParams(location.search).get('e2speed') ?? 1); this.endT += dtReal * spd; this.lift = Math.min(1, this.lift + dtReal * spd * 1.2);
      if (this.oxWalk && !this.oxWalk.isRunning()) { this.oxWalk.reset().play(); if (this.oxIdle) this.oxWalk.crossFadeFrom(this.oxIdle, 0.6, false); }
      const v = THREE.MathUtils.smoothstep(this.endT, 0.6, 2.2) * 1.25 * (this.rollT < 20 ? 1 : 0); this.rollT += v * dtReal * spd; if (this.oxWalk) this.oxWalk.timeScale = 0.2 + v / 1.25 * spd;
      const d2 = roadDir(this.plan.across, this.plan.water, this.chosen === 'river' ? -1 : 1, this.rollT); this.heading.copy(d2);
      this.pivot.rotation.y = Math.atan2(-d2.y, d2.x);
      const p = this.pivot.position; p.x += d2.x * v * dtReal * spd; p.z += d2.y * v * dtReal * spd; p.y = this.terrain.heightAt(p.x, p.z) - 0.03 + 0.85 * this.lift;
      const wx = p.x - d2.x * this.armL, wz = p.z - d2.y * this.armL; this.tilt0 = Math.asin(THREE.MathUtils.clamp((p.y - this.terrain.heightAt(wx, wz)) / this.armL, -0.5, 0.5));
      for (const w of this.wheels) { const R = new THREE.Quaternion().setFromAxisAngle(w.ax, -this.rollT / this.wheelR); w.o.quaternion.copy(R).multiply(w.q0); w.o.position.copy(w.p0).sub(w.hub).applyQuaternion(R).add(w.hub); }
      this.placeOx();
      if (this.rollT >= 20 || this.endT > 26) { this.endT = -1; this.rollT = Math.max(this.rollT, 20); dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e2c1', outcome: this.chosen } })); } }
    this.layBlobs();
    for (const a of this.arcs) { a.t += dtReal; const u = Math.max(0, a.t) / 1.8, mt = a.line.material as THREE.MeshBasicMaterial;
      a.line.visible = a.t > 0; a.line.scale.setScalar(0.6 + a.size * (1 - Math.pow(1 - Math.min(1, u), 2.2)));
      mt.color.setRGB(1.3, 0.75, 0.3).multiplyScalar(e2Glow.value * 0.28 * Math.max(0, 1 - u)); mt.opacity = 1;
      if (a.t > 1.8) { this.group.remove(a.line); a.line.geometry.dispose(); } }
    this.arcs = this.arcs.filter((a) => a.t <= 1.8);
    this.drawHud();
  }
}
