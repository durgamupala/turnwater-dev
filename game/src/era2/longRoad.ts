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
const NAMES: Record<Kind, string> = { quern: 'THE TURNING STONE', dugout: 'THE ROLLED LOG', hull: 'THE PLANKED HULL' };
const LINES: Record<Kind, string> = { quern: 'A stone that turns on a peg', dugout: 'A log that rolls under a load', hull: 'Planks that carry a weight' };
const HEART = 7, TIE = 1.3;   // metres from a root to start re-tying it; seconds of Hold to re-tie it

// unmaking as a clean front: the form burns away from its outer edge toward its centre (a wheel from the rim to the hub),
// a soft low-frequency wobble on the front and a wide hot gold edge; the whole part glows faintly while it is cut and
// flares (uPulse) when it is re-tied. No high-frequency noise: the old speckled erosion read as a texture glitch.
export const e2Glow = { value: 1 };
export type ErodeU = { uCut: { value: number }; uPulse: { value: number }; uC: { value: THREE.Vector3 }; uR: { value: number } };
function erodable(root: THREE.Object3D, radius: number): ErodeU {
  const u: ErodeU & { uGlow: { value: number } } = { uCut: { value: 0 }, uPulse: { value: 0 }, uC: { value: new THREE.Vector3() }, uR: { value: radius }, uGlow: e2Glow };
  root.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return;
    const mats = (Array.isArray(m.material) ? m.material : [m.material]).map((mt) => {
      const c = (mt as THREE.MeshStandardMaterial).clone(); const prev = c.onBeforeCompile;
      c.onBeforeCompile = (sh, r) => {
        prev?.call(c, sh, r); Object.assign(sh.uniforms, u);
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vErW;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvErW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
          varying vec3 vErW; uniform float uCut, uGlow, uPulse, uR; uniform vec3 uC;
          float erN(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); float n = dot(i, vec3(1.0, 57.0, 113.0));
            vec4 a = fract(sin(vec4(n, n+1.0, n+57.0, n+58.0)) * 43758.5453), b = fract(sin(vec4(n+113.0, n+114.0, n+170.0, n+171.0)) * 43758.5453);
            vec4 m = mix(a, b, f.z); vec2 k = mix(m.xy, m.zw, f.y); return mix(k.x, k.y, f.x); }`)
          .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
          float erR = length(vErW - uC) / uR;
          float erF = 1.08 - erR + (erN(vErW * 2.2 / uR) - 0.5) * 0.14 - uCut * 1.12;
          if (uCut > 0.001 && erF < 0.0) discard;
          float erEdge = (1.0 - smoothstep(0.0, 0.07, erF)) * step(0.001, uCut);`)
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vec3(1.6, 0.72, 0.22) * uGlow * (erEdge * 0.5 + uPulse * 0.2 + step(0.001, uCut) * 0.03);');
      };
      c.customProgramCacheKey = () => 'erode2'; return c;
    });
    m.material = Array.isArray(m.material) ? mats : mats[0];
  });
  return u;
}

export interface RoadPlan { ford: THREE.Vector3; across: THREE.Vector2; start: THREE.Vector3; roots: { kind: Kind; pos: THREE.Vector3; yaw: number }[]; hill: THREE.Vector3 }

/** where everything goes, found on the real landform around the old camp (pure terrain maths: views call it early to clear scatter) */
export function planRoad(t: Terrain): RoadPlan {
  const D = (x: number, z: number) => t.waterAt(x, z) - t.heightAt(x, z);
  const wet = (x: number, z: number) => D(x, z) > 0.02;
  // the ford: the deepest line of a shallow (0.25-0.5 m), 4.5-9 m wide stretch 25-90 m from the village; the cart's
  // wheels stand on that line, the shafts' stand on the far bank
  let best: { x: number; z: number; bx: number; bz: number } | null = null, bs = 1e9;
  for (let a = 0; a < 128; a++) for (let d = 25; d <= 90; d += 1.5) {
    const x = CAMP.x + Math.cos(a / 128 * 6.2832) * d, z = CAMP.z + Math.sin(a / 128 * 6.2832) * d, dep = D(x, z);
    if (!(dep > 0.12 && dep < 0.7)) continue;
    const gx = D(x + 1, z) - D(x - 1, z), gz = D(x, z + 1) - D(x, z - 1), gl = Math.hypot(gx, gz); if (gl < 1e-3) continue;
    let bx = gx / gl, bz = gz / gl; if ((CAMP.x - x) * bx + (CAMP.z - z) * bz > 0) { bx = -bx; bz = -bz; }   // b: across, away from the village
    const tx = -bz, tz = bx;   // t: along the stream
    let lo = 0, hi = 0; while (lo > -12 && wet(x + bx * (lo - 0.5), z + bz * (lo - 0.5))) lo -= 0.5; while (hi < 12 && wet(x + bx * (hi + 0.5), z + bz * (hi + 0.5))) hi += 0.5;
    const w = hi - lo; if (w < 3.5 || w > 10) continue;
    let cd = -1; for (let s = lo; s <= hi; s += 0.25) cd = Math.max(cd, D(x + bx * s, z + bz * s)); if (cd > 0.75) continue;
    // the wheels stand where the far half is ~0.28 m deep (rims show above the water); the shafts' stand 3.5 m on, near the far bank
    let ws = 1e9, wd = 1e9; for (let s = lo; s <= hi; s += 0.25) { const dd = D(x + bx * s, z + bz * s); if (s > (lo + hi) / 2 - 0.5 && Math.abs(dd - 0.28) < wd) { wd = Math.abs(dd - 0.28); ws = s; } }
    if (wd > 0.08 || ws + 3.5 > hi + 2.5) continue;
    const cx = x + bx * ws, cz = z + bz * ws;
    if ([-3, -1.5, 1.5, 3].some((u) => D(cx + tx * u, cz + tz * u) < 0.08)) continue;   // the stream runs on past the cart
    if (t.coverAt(cx, cz).woods > 0.1) continue;
    const sc = wd * 4 + Math.abs(w - 6) * 0.2 + Math.abs(d - 50) * 0.01; if (sc < bs) { bs = sc; best = { x: cx, z: cz, bx, bz }; }
  }
  const f = best ?? { x: CAMP.river.x, z: CAMP.river.z, bx: 1, bz: 0 };
  // point "across" away from the village, so the cart heads out of it
  let ax = f.bx, az = f.bz; if ((CAMP.x - f.x) * ax + (CAMP.z - f.z) * az > 0) { ax = -ax; az = -az; }
  const ford = new THREE.Vector3(f.x, t.waterAt(f.x, f.z), f.z);
  // the player opens on the village bank 7-10 m from the cart, three-quarter on (the wheels read), with as little open
  // water as possible between (the near water's edge is the weakest thing in the frame) and on dry, open ground
  // the player opens on either bank 6-12 m from the cart, three-quarter on (the wheels read). The river sheet is the
  // weakest thing in a frame (a flat grey plane with a straight cell-edge shoreline), so the sight line should cross as
  // little water as possible: the cart stands by the far bank, so look from there, on dry open ground
  let start = new THREE.Vector3(f.x - ax * 7, 0, f.z - az * 7), ss = 1e9;
  for (let k = 0; k < 72; k++) for (const dd of [4.5, 5, 5.5, 6, 7]) {
    const an = k / 72 * 6.2832, x = f.x + Math.cos(an) * dd, z = f.z + Math.sin(an) * dd;
    if (D(x, z) > -0.3 || t.coverAt(x, z).woods > 0.1) continue;
    let wetn = 0; for (let u = 0.0; u < 0.92; u += 0.04) { const sx = x + (f.x - x) * u, sz = z + (f.z - z) * u; if (wet(sx, sz)) wetn++; }
    // and the wider foreground (a 50 deg cone out to the cart's distance)
    let cone = 0; for (const v of [-0.4, -0.2, 0.2, 0.4]) for (const u of [0.3, 0.6, 0.9]) { const a2 = Math.atan2(f.z - z, f.x - x) + v; if (wet(x + Math.cos(a2) * dd * u, z + Math.sin(a2) * dd * u)) cone++; }
    const side = Math.abs(((x - f.x) * ax + (z - f.z) * az) / dd); const off = Math.abs(side - Math.cos(0.7));   // ~45 deg off the cart's axis
    const sc = wetn * 0.5 + cone * 0.6 + off * 9 + Math.abs(dd - 5) * 0.15; if (sc < ss) { ss = sc; start = new THREE.Vector3(x, 0, z); } }
  start.y = t.heightAt(start.x, start.z);
  // the roots: the quern in the village; the old dugout and the new hull drawn up on dry banks up and down the stream
  const bank = (dmin: number, dmax: number, side: number) => {
    let bb: { x: number; z: number; yaw: number } | null = null, s0 = 1e9;
    for (let a = 0; a < 128; a++) for (let d = dmin; d <= dmax; d += 3) {
      const x = f.x + Math.cos(a / 128 * 6.2832) * d, z = f.z + Math.sin(a / 128 * 6.2832) * d;
      if (((x - f.x) * -az + (z - f.z) * ax) * side < d * 0.5) continue;   // up or down the stream from the ford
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
    return bb ?? { x: f.x - az * side * (dmin + dmax) / 2 - ax * 8, z: f.z + ax * side * (dmin + dmax) / 2 - az * 8, yaw: 0 };
  };
  const up = bank(95, 150, 1), down = bank(120, 190, -1);
  const v = (p: { x: number; z: number }) => new THREE.Vector3(p.x, t.heightAt(p.x, p.z), p.z);
  const qx = CAMP.x + 1.6, qz = CAMP.z + 2.2;
  // the hill road: the highest open ground 150-400 m out on the far side
  let hb = { h: -1e9, x: f.x + ax * 200, z: f.z + az * 200 };
  for (let a = -6; a <= 6; a++) for (let d = 150; d <= 400; d += 25) { const an = Math.atan2(az, ax) + a * 0.1, x = f.x + Math.cos(an) * d, z = f.z + Math.sin(an) * d;
    if (Math.abs(x) > t.half - 80 || Math.abs(z) > t.half - 80) continue; const h = t.heightAt(x, z); if (h > hb.h && D(x, z) < -1) hb = { h, x, z }; }
  return { ford, across: new THREE.Vector2(ax, az), start, hill: v(hb),
    roots: [{ kind: 'quern', pos: v({ x: qx, z: qz }), yaw: 0.4 }, { kind: 'dugout', pos: v(up), yaw: up.yaw }, { kind: 'hull', pos: v(down), yaw: down.yaw }] };
}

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
    // the village (the old camp ground, four centuries on): tents, the cold hearth, the quern, pots, the wood store
    const village: [string, number, number, number][] = [['hide_tent', Math.PI + 0.3 - 0.72, 7.5, 0], ['hide_tent', Math.PI + 0.3, 8.5, 0], ['hide_tent', Math.PI + 0.3 + 0.72, 7.5, 0],
      ['stone_fire_pit', 0, 0, 0.3], ['reed_basket', 1.1, 3.0, 0.8], ['clay_bowl_fired', 1.35, 2.7, 0], ['clay_bowl_fired', 1.5, 3.1, 1], ['plank_chest', -0.6, 3.2, 0], ['water_skin', -1.0, 2.4, 0.4], ['carved_ladle', 0.9, 2.2, 2.0]];
    for (const [id, a, d, ry] of village) { const x = CAMP.x + Math.cos(a) * d, z = CAMP.z + Math.sin(a) * d;
      try { const m = await loadModel(id); settle(terrain, m, x, z, id === 'hide_tent' ? Math.atan2(CAMP.x - x, CAMP.z - z) : ry, id === 'hide_tent' ? 0.05 : 0.02); c.group.add(m.root); } catch (e) { console.warn('e2: skip', id); } }
    // the roots
    for (const r of plan.roots) c.roots.push({ ...r, model: null, u: null, tie: 0, tied: false, seen: false });
    const placeRoot = async (r: Root) => { const id = r.kind === 'quern' ? 'quern' : r.kind === 'dugout' ? 'era1_dugout_oak' : 'era2_plankboat';
      try { const m = await loadModel(id); settle(terrain, m, r.pos.x, r.pos.z, r.yaw, r.kind === 'quern' ? 0.02 : r.kind === 'dugout' ? 0.16 : 0.08);
        // the models' origins are not their centres: put the middle of the footprint on the root's spot, then settle again
        { m.root.updateMatrixWorld(true); const cb = new THREE.Box3().setFromObject(m.root).getCenter(new THREE.Vector3()); const ox = r.pos.x - cb.x, oz = r.pos.z - cb.z;
          if (Math.hypot(ox, oz) > 0.05) settle(terrain, m, r.pos.x + ox, r.pos.z + oz, r.yaw, r.kind === 'quern' ? 0.02 : r.kind === 'dugout' ? 0.16 : 0.08); } if (r.kind === 'quern') m.root.traverse((o) => { const k = o as THREE.Mesh; if (k.isMesh) for (const mt of (Array.isArray(k.material) ? k.material : [k.material]) as THREE.MeshStandardMaterial[]) if (mt.color) mt.color.multiplyScalar(0.7); });
        // the oak dugout came out near-black in the valley's sun (studio-metered bake): lift it to read as dark, oiled oak
        if (r.kind === 'dugout') m.root.traverse((o) => { const k = o as THREE.Mesh; if (k.isMesh) for (const mt of (Array.isArray(k.material) ? k.material : [k.material]) as THREE.MeshStandardMaterial[]) if (mt.color) { mt.color.multiplyScalar(1.25); mt.roughness = Math.max(mt.roughness ?? 0.8, 0.82); } });   // a used stone: the studio-lit pale grit read as plaster in a sunlit meadow
        m.root.updateMatrixWorld(true); { const rb = new THREE.Box3().setFromObject(m.root); r.u = erodable(m.root, Math.max(0.3, rb.getSize(new THREE.Vector3()).length() / 2)); r.u.uC.value.copy(rb.getCenter(new THREE.Vector3())); } r.model = m; c.group.add(m.root); } catch { console.warn('e2: skip root', id); } };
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
  private mixers: THREE.AnimationMixer[] = []; private homing = false;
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
    if (!quiet) { kick(0.55, '#ffd9a0'); this.say(`${NAMES[r.kind]} \u2014 ${LINES[r.kind].toLowerCase()}`, 3.6); this.ring(r.pos, 7); r.pulse = 1; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: r.pos.x, y: r.pos.y + 1, z: r.pos.z } })); }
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
  // ripples where the wheels stand in the water (the cart read as dropped onto a flat sheet)
  private ripples: THREE.Mesh[] = [];
  private contact() {
    for (const w of this.wheels) { const bb = new THREE.Box3().setFromObject(w.o), cx = (bb.min.x + bb.max.x) / 2, cz = (bb.min.z + bb.max.z) / 2, wy = this.terrain.waterAt(cx, cz);
      if (wy < this.terrain.heightAt(cx, cz) + 0.03) continue;
      for (let k = 0; k < 3; k++) { const m = new THREE.Mesh(new THREE.RingGeometry(0.8, 1, 48), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
        m.rotation.x = -Math.PI / 2; m.scale.set(0.5, 0.5, 0.5); m.position.set(cx, wy + 0.015, cz); m.userData.ph = k / 3; m.userData.sx = Math.max(0.15, bb.max.x - bb.min.x) / 2; m.userData.sz = Math.max(0.15, bb.max.z - bb.min.z) / 2; this.group.add(m); this.ripples.push(m); }
      // a dark wet band on the water around the rim (the wheel parts the surface)
      const band = new THREE.Mesh(new THREE.CircleGeometry(1, 32), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.28, depthWrite: false, fog: false }));
      band.rotation.x = -Math.PI / 2; band.position.set(cx, wy + 0.01, cz); band.scale.set(Math.max(0.12, (bb.max.x - bb.min.x) / 2 + 0.06), Math.max(0.12, (bb.max.z - bb.min.z) / 2 + 0.06), 1); band.renderOrder = 2; this.group.add(band); this.ripples.push(band); band.userData.band = true; }
  }
  private drawPins(pos: THREE.Vector3) {
    if (!this.camera) return; const show = this.locked && !this.restored;
    if (!this.pins.length) for (const r of this.roots) { const d = document.createElement('div');
      Object.assign(d.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#ffe9c0', font: '600 12px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000, 0 0 12px #a60', pointerEvents: 'none', zIndex: '5', whiteSpace: 'nowrap', textAlign: 'center', display: 'none' });
      if (!new URLSearchParams(location.search).has('shot') || new URLSearchParams(location.search).has('hud')) document.body.appendChild(d); this.pins.push(d); void r; }
    for (let i = 0; i < this.roots.length; i++) { const r = this.roots[i], pin = this.pins[i], dist = Math.hypot(pos.x - r.pos.x, pos.z - r.pos.z);
      if (!show || r.tied || dist < HEART + 2) { pin.style.display = 'none'; continue; }
      const p = r.pos.clone().add(new THREE.Vector3(0, 3, 0)).project(this.camera);
      const behind = p.z > 1, sx = behind ? -Math.sign(p.x || 1) : p.x, edge = behind || Math.abs(sx) > 0.6, cx = THREE.MathUtils.clamp(sx, -0.6, 0.6);
      pin.style.display = 'block'; pin.style.left = `${(cx * 0.5 + 0.5) * innerWidth}px`; pin.style.top = `${(-THREE.MathUtils.clamp(behind ? 0.2 : p.y, -0.5, 0.55) * 0.5 + 0.5) * innerHeight}px`;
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
    if (this.locked && this.done && !this.restored && this.cut < 0.02) { this.restored = true; this.cut = 0; this.pushT = 0; this.wheelPulse = 1; this.ring(this.plan.ford, 9); kick(0.8, '#fff0c8'); this.say('THE WHEEL HOLDS', 3.5); setTimeout(() => this.ask(), 2600); }
    // the cart: wheels erode with the cut; with the wheels going the bed slumps about the shafts' stand into the ford
    this.wheelPulse = Math.max(0, this.wheelPulse - dtReal * 0.45);
    for (const w of this.wheels) { w.u.uCut.value = this.cut; w.u.uPulse.value = this.wheelPulse * this.wheelPulse + (this.cut > 0.001 ? 0.12 : 0); w.u.uC.value.copy(w.hub).applyMatrix4(w.o.parent!.matrixWorld); }
    for (const m of this.ripples) { if (m.userData.band) { m.visible = this.endT < 0; continue; } const u = ((performance.now() / 1000) * 0.45 + m.userData.ph) % 1; const s = 1 + u * 1.6;
      m.scale.set(m.userData.sx * s, m.userData.sz * s, 1); (m.material as THREE.MeshBasicMaterial).color.setScalar(e2Glow.value * 0.16 * (1 - u) * Math.min(1, u * 6)); (m.material as THREE.MeshBasicMaterial).opacity = 1; m.visible = this.endT < 0; }
    const sl = THREE.MathUtils.smoothstep(this.cut, 0.25, 0.75);
    this.slump = Math.asin(Math.min(0.5, this.wheelR * 0.6 * sl / this.armL)); this.tiltG.rotation.z = this.tilt0 + this.slump;
    // the choice made: the cart rolls up out of the ford (wheels turning), then the chapter ends
    if (this.endT >= 0) { this.endT += dtReal; const v = Math.min(1, this.endT * 0.8) * 1.1 * (this.endT < 5 ? 1 : 0); this.rollT += v * dtReal;
      const p = this.pivot.position; p.x += this.plan.across.x * v * dtReal; p.z += this.plan.across.y * v * dtReal; p.y = this.terrain.heightAt(p.x, p.z) - 0.03;
      const wx = p.x - this.plan.across.x * this.armL, wz = p.z - this.plan.across.y * this.armL; this.tilt0 = Math.asin(THREE.MathUtils.clamp((p.y - this.terrain.heightAt(wx, wz) - this.wheelR * 0) / this.armL, -0.35, 0.35));
      for (const w of this.wheels) { const R = new THREE.Quaternion().setFromAxisAngle(w.ax, -this.rollT / this.wheelR); w.o.quaternion.copy(R).multiply(w.q0); w.o.position.copy(w.p0).sub(w.hub).applyQuaternion(R).add(w.hub); }
      if (this.endT > 5.2) { this.endT = -1; dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e2c1', outcome: this.chosen } })); } }
    for (const a of this.arcs) { a.t += dtReal; const u = Math.max(0, a.t) / 1.8, mt = a.line.material as THREE.MeshBasicMaterial;
      a.line.visible = a.t > 0; a.line.scale.setScalar(0.6 + a.size * (1 - Math.pow(1 - Math.min(1, u), 2.2)));
      mt.color.setRGB(1.3, 0.75, 0.3).multiplyScalar(e2Glow.value * 0.28 * Math.max(0, 1 - u)); mt.opacity = 1;
      if (a.t > 1.8) { this.group.remove(a.line); a.line.geometry.dispose(); } }
    this.arcs = this.arcs.filter((a) => a.t <= 1.8);
    this.drawHud();
  }
}
