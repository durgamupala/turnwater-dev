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
const HEART = 7, TIE = 1.3;
const FXK = new URLSearchParams(location.search).has('e2fxslow') ? 0.06 : 1;   // shots: hold the tie/restore glow at its peak while swiftshader renders
const HITCH = 0.62, POLE_L = 1.35, YOKE_HALF = 0.7, YOKE_UP = 0.42;   // pole foot height (m); stand to the necks; neck from the pole; yoke above the neck bone
interface Ox { top?: number; m: Model; side: number; neck: THREE.Object3D; wither: THREE.Object3D; off: THREE.Vector3; mix: THREE.AnimationMixer | null; walk: THREE.AnimationAction | null; idle: THREE.AnimationAction | null }   // metres from a root to start re-tying it; seconds of Hold to re-tie it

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
          float erEdge = (1.0 - smoothstep(0.0, 0.014, erF)) * step(0.001, uCut);`)
          .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          diffuseColor.rgb *= mix(1.0, 0.18, (1.0 - smoothstep(0.0, 0.09, erF)) * step(0.001, uCut));
          float erFr = pow(1.0 - abs(dot(normalize(normal), normalize(vViewPosition))), 3.0);
          totalEmissiveRadiance += mix(vec3(1.5, 0.5, 0.08), vec3(1.2, 0.55, 0.12), uFrz) * uGlow * erEdge * erEdge * 0.5
            + diffuseColor.rgb * vec3(1.7, 1.15, 0.6) * uGlow * uPulse * (erFr * 2.2 + 0.28);   // the re-tie glow lights the item's own grain`);
      };
      c.customProgramCacheKey = () => 'erode2'; return c;
    });
    m.material = Array.isArray(m.material) ? mats : mats[0];
  });
  return u;
}

export interface RoadPlan { look: THREE.Vector3; ford: THREE.Vector3; across: THREE.Vector2; water: THREE.Vector2; road: THREE.Vector3[]; start: THREE.Vector3; roots: { kind: Kind; pos: THREE.Vector3; yaw: number }[]; hill: THREE.Vector3; paths: { hill: THREE.Vector3[]; river: THREE.Vector3[] }; boat: THREE.Vector3; boatYaw: number }

/** where everything goes, found on the real landform around the old camp (pure terrain maths: views call it early to clear scatter) */
export function planRoad(t: Terrain, sun?: THREE.Vector3): RoadPlan {
  // the camera looks along the bank past the cart: keep the sun at its back or side (backlit oxen read as black cut-outs)
  const sl2 = sun ? Math.hypot(sun.x, sun.z) || 1 : 1, sx = sun ? sun.x / sl2 : 0, sz = sun ? sun.z / sl2 : 0;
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
      const vx = wx * 4.3 + tx * 5.6, vz = wz * 4.3 + tz * 5.6, vl = Math.hypot(vx, vz), into = (vx * sx + vz * sz) / vl;
      const sc = slope * 20 + Math.abs(w.r - 12) * 0.2 + Math.abs(d - 70) * 0.01 + Math.max(0, into + 0.25) * 4; if (sc < bs) { bs = sc; best = { x, z, wx, wz, tx, tz }; } }
  }
  const f = best ?? { x: CAMP.x + 30, z: CAMP.z, wx: 1, wz: 0, tx: 0, tz: 1 };
  const ax = f.tx, az = f.tz;   // "across" = the cart's heading (along the bank)
  const ford = new THREE.Vector3(f.x, t.heightAt(f.x, f.z), f.z);
  // the camera: on the land side, three-quarter on to the cart (wheels read), looking past it toward the far water
  // framing cart AND ox: aim at a point 2.8 m ahead of the axle; stand 7 m off on the land side, a little behind
  const look = new THREE.Vector3(f.x + ax * 1.9, 0, f.z + az * 1.9); look.y = t.heightAt(look.x, look.z) + 0.8;
  const start = new THREE.Vector3(look.x - f.wx * 4.3 - ax * 5.6, 0, look.z - f.wz * 4.3 - az * 5.6); start.y = t.heightAt(start.x, start.z);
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
      const lit = (px: number, pz: number) => { const C = t.coverAt(px, pz); return C.woods * 1.3 + C.scrub * 0.5; };   // where the valley lays leaf litter
      if (wetk || hmax - hmin > 0.7 || lit(x, z) > 0.04) continue;
      { let wd = 0; for (const rr of [4, 9]) for (let k = 0; k < 10; k++) { const an = k / 10 * 6.2832; wd = Math.max(wd, lit(x + Math.cos(an) * rr, z + Math.sin(an) * rr)); } if (wd > 0.06) continue; }   // open bank: woodland litter read as a carpet of stickers
      const sc = (hmax - hmin) * 3 + Math.abs(d - (dmin + dmax) / 2) * 0.01; if (sc < s0) { s0 = sc; bb = { x, z, yaw: Math.atan2(tx, tz) }; }
    }
    return bb ?? { x: f.x + f.tx * side * (dmin + dmax) / 2 + f.wx * 8, z: f.z + f.tz * side * (dmin + dmax) / 2 + f.wz * 8, yaw: 0 };
  };
  // the hollowed log lies on DRY open ground well back from the river (its waterline was the frame's weakest part)
  const dryRoot = () => { let bb: { x: number; z: number; yaw: number } | null = null, s0 = 1e9;
    for (let a = 0; a < 96; a++) for (let d = 55; d <= 150; d += 5) { const x = f.x + Math.cos(a / 96 * 6.2832) * d, z = f.z + Math.sin(a / 96 * 6.2832) * d;
      if (Math.abs(x) > t.half - 90 || Math.abs(z) > t.half - 90 || D(x, z) > -1.0) continue;
      let bad = false; for (const r of [6, 12, 18, 26]) for (let k = 0; k < 12 && !bad; k++) { const an = k / 12 * 6.2832, px = x + Math.cos(an) * r, pz = z + Math.sin(an) * r; if (wet(px, pz) || (r <= 12 && t.coverAt(px, pz).woods > 0.05)) bad = true; }
      if (bad || t.coverAt(x, z).woods > 0.02) continue;
      const yaw = a / 96 * 6.2832; let hmin = 1e9, hmax = -1e9; for (const [u, w] of [[-3.5, -1], [3.5, -1], [-3.5, 1], [3.5, 1], [0, 0]]) { const px = x + Math.cos(yaw) * u - Math.sin(yaw) * w, pz = z - Math.sin(yaw) * u - Math.cos(yaw) * w; const h = t.heightAt(px, pz); hmin = Math.min(hmin, h); hmax = Math.max(hmax, h); }
      const sc = (hmax - hmin) * 4 + Math.abs(d - 90) * 0.01 + Math.hypot(x - CAMP.x, z - CAMP.z) * 0.002; if (hmax - hmin < 0.5 && sc < s0) { s0 = sc; bb = { x, z, yaw: yaw + 0.6 }; } }
    return bb; };
  const up = dryRoot() ?? bank(95, 150, 1), down = bank(120, 190, -1);
  const v = (p: { x: number; z: number }) => new THREE.Vector3(p.x, t.heightAt(p.x, p.z), p.z);
  const qx = CAMP.x + 1.6, qz = CAMP.z + 2.2;
  // the hill road: the highest open ground 150-400 m out on the far side
  let hb = { h: -1e9, x: f.x + ax * 200, z: f.z + az * 200 };
  // over the land side (away from the water), rising ground the road can reach dry: the steepest open climb 40-160 m out
  { const a0 = Math.atan2(az, ax), lw = Math.atan2(-f.wz, -f.wx); let bs2 = -1e9; const h0 = t.heightAt(f.x, f.z);
    for (let a = -8; a <= 8; a++) { const an = lw + a * 0.2; let dd = Math.atan2(Math.sin(an - a0), Math.cos(an - a0)); if (Math.abs(dd) > 2.0) continue;
      for (let d = 40; d <= 160; d += 10) { const x = f.x + Math.cos(an) * d, z = f.z + Math.sin(an) * d; if (Math.abs(x) > t.half - 80 || Math.abs(z) > t.half - 80) break;
        let ok = true; for (let s3 = 4; s3 < d && ok; s3 += 4) { const px = f.x + Math.cos(an) * s3, pz = f.z + Math.sin(an) * s3; if (D(px, pz) > -0.4 || t.coverAt(px, pz).woods > 0.15) ok = false; }
        if (!ok) break; const sc = (t.heightAt(x, z) - h0) / Math.sqrt(d) - Math.abs(dd) * 0.05; if (sc > bs2) { bs2 = sc; hb = { h: t.heightAt(x, z), x, z }; } } } }
  // the two roads as 1 m polylines from the ford: over the hill = turns toward the highest open ground and climbs;
  // to the river = bends down to the water's edge, where a boat waits (the cart's stand runs along them)
  const across = new THREE.Vector2(ax, az), hillB = new THREE.Vector2(hb.x - f.x, hb.z - f.z).normalize();
  const trace = (river: boolean) => { const pts = [new THREE.Vector3(f.x, t.heightAt(f.x, f.z), f.z)]; const p = new THREE.Vector2(f.x, f.z), h = across.clone();
    for (let s2 = 1; s2 <= (river ? 34 : 46); s2++) {
      const want = river ? new THREE.Vector2(f.wx, f.wz).multiplyScalar(s2 > 3 ? 0.55 : 0).add(across).normalize() : (s2 > 2 ? hillB : across);
      const da = Math.atan2(h.x * want.y - h.y * want.x, h.dot(want)), turn = THREE.MathUtils.clamp(da, -(river ? 0.07 : 0.11), river ? 0.07 : 0.11); h.rotateAround(new THREE.Vector2(), turn);
      const nx = p.x + h.x, nz = p.y + h.y; if (!river && (wet(nx, nz) || D(nx, nz) > -0.4)) break;
      if (river) { let nearWet = false; for (let k = 0; k < 12 && !nearWet; k++) { const an = k / 12 * 6.2832; if (wet(nx + Math.cos(an) * 3.2, nz + Math.sin(an) * 3.2)) nearWet = true; } if (nearWet || wet(nx, nz)) break; }
      if (Math.abs(nx) > t.half - 60 || Math.abs(nz) > t.half - 60) break;
      p.set(nx, nz); pts.push(new THREE.Vector3(nx, t.heightAt(nx, nz), nz)); }
    return pts; };
  const paths = { hill: trace(false), river: trace(true) };
  const road: THREE.Vector3[] = [...paths.hill, ...paths.river].filter((_, i) => i % 2 === 0);
  // the boat waiting at the end of the river road: on the waterline, parallel to the bank
  const re = paths.river[paths.river.length - 1]; let boat = { x: re.x + f.wx * 4, z: re.z + f.wz * 4, yaw: 0 };
  { let bw: number | null = null; for (let k = 0; k < 48; k++) { const an = k / 48 * 6.2832; for (let r = 1; r <= 9; r += 0.5) if (wet(re.x + Math.cos(an) * r, re.z + Math.sin(an) * r)) { if (bw === null || r < bw) { bw = r; boat = { x: re.x + Math.cos(an) * (r + 0.2), z: re.z + Math.sin(an) * (r + 0.2), yaw: Math.atan2(-Math.sin(an), Math.cos(an)) }; } break; } } }
  return { look, ford, across, water, road, start, hill: v(hb), paths, boat: new THREE.Vector3(boat.x, t.heightAt(boat.x, boat.z), boat.z), boatYaw: boat.yaw,
    roots: [{ kind: 'quern', pos: v({ x: qx, z: qz }), yaw: 0.4 }, { kind: 'dugout', pos: v(up), yaw: up.yaw }, { kind: 'hull', pos: v(down), yaw: down.yaw }] };
}

/** a point and heading s metres along a polyline (1 m steps) */
export function along(pts: THREE.Vector3[], s: number) { const i = THREE.MathUtils.clamp(Math.floor(s), 0, pts.length - 2), u = THREE.MathUtils.clamp(s - i, 0, 1);
  const a = pts[i], b = pts[i + 1]; const h = new THREE.Vector2(b.x - a.x, b.z - a.z); const l = h.length() || 1; h.multiplyScalar(1 / l);
  return { p: new THREE.Vector2(a.x + (b.x - a.x) * u, a.z + (b.z - a.z) * u), h, len: pts.length - 1 }; }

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
        const m = await loadModel(id); const sc = id === 'reed_basket' ? 0.72 : 1; m.root.scale.setScalar(sc); m.root.rotation.y = ry; const p = mid.clone().addScaledVector(front, u).addScaledVector(side, v); m.root.position.set(p.x, top - m.box.min.y * sc, p.z); cart.root.add(m.root); } } catch { /* an empty cart still reads */ }
    // the wheel nodes' origins are the cart's origin, not their hubs: turn them about the hub (parent space)
    for (const [k, o] of wheelObjs.entries()) { const pw = new THREE.Matrix4().copy(o.parent!.matrixWorld).invert(); const ax = axle.clone().transformDirection(pw);
      const wb0 = new THREE.Box3().setFromObject(o), hub = (hubs[k] ?? wb0.getCenter(new THREE.Vector3())).clone().applyMatrix4(pw);
      c.wheels.push({ o, u: erodable(o, Math.max(0.3, (wb0.max.y - wb0.min.y) / 2) * 1.02), q0: o.quaternion.clone(), p0: o.position.clone(), hub, ax }); }
    { c.pivot.updateMatrixWorld(true); const wb = new THREE.Box3(); for (const w of c.wheels) wb.expandByObject(w.o); if (wb.isEmpty()) wb.setFromObject(cart.root);
      c.wheelR = Math.max(0.3, (wb.max.y - wb.min.y) / 2);
      // rest the wheels on the stream bed: tilt the whole cart about the stand until the rims touch the ground under them
      const wc = wb.getCenter(new THREE.Vector3());
      const dh = wb.min.y - (terrain.heightAt(wc.x, wc.z) - 0.02); c.tilt0 = Math.asin(THREE.MathUtils.clamp(dh / c.armL, -0.35, 0.35)); c.tiltG.rotation.z = c.tilt0; }
    // the pair of oxen that pull it, yoked either side of the cart's pole (a pair yoke: beam over both necks, a bow
    // round each throat, the pole run up from the cart's front to the beam's middle). Walk clip when it rolls.
    try { for (const side of [-1, 1]) { const ox = await loadModel('aurochs_ox'); ox.root.updateMatrixWorld(true);
        // working oxen: a lighter dun-brown hide than the wild aurochs (near-black at 0.04 albedo read as a silhouette)
        ox.root.traverse((o) => { const k = o as THREE.Mesh; if (!k.isMesh) return; k.material = (Array.isArray(k.material) ? k.material : [k.material]).map((mt) => { const c = (mt as THREE.MeshStandardMaterial).clone(); if (!/eye|lid/i.test(c.name) && c.color) { c.color.setRGB(2.2, 1.75, 1.35); } return c; }) as any; if ((k.material as any).length === 1) k.material = (k.material as any)[0]; });
        const bone = (n: string) => { let b: THREE.Object3D | undefined; ox.root.traverse((o) => { if (o.name === n) b = o; }); return b; };
        const nk = bone('neck') ?? bone('head'), pv = bone('pelvis'); if (!nk || !pv) throw new Error('ox bones');
        const a = nk.getWorldPosition(new THREE.Vector3()), b2 = pv.getWorldPosition(new THREE.Vector3()); c.oxFwd.set(a.x - b2.x, 0, a.z - b2.z).normalize();
        const o: Ox = { m: ox, side, neck: nk, wither: bone('spine_2') ?? nk, off: a.clone().sub(ox.root.position), mix: null, walk: null, idle: null };
        if (ox.gltf.animations.length) { o.mix = new THREE.AnimationMixer(ox.root); const A = (re: RegExp) => ox.gltf.animations.find((x) => re.test(x.name));
          const idle = A(/^idle/) ?? A(/ruminate/); o.walk = A(/^walk/) ? o.mix.clipAction(A(/^walk/)!) : null; if (idle) { o.idle = o.mix.clipAction(idle); o.idle.time = side > 0 ? 0 : idle.duration * 0.43; o.idle.play(); } }
        c.oxBox = ox.box.clone(); c.oxen.push(o); c.group.add(ox.root);
        c.blobs.push({ m: c.flatBlob(0.3), get: () => { const bx = new THREE.Box3().setFromObject(ox.root); return [(bx.min.x + bx.max.x) / 2, (bx.min.z + bx.max.z) / 2, (bx.max.x - bx.min.x) / 2 * 0.8, (bx.max.z - bx.min.z) / 2 * 0.8, 0]; } }); }
      c.ox = c.oxen[0].m; c.buildYoke(cart);
    } catch (e) { console.warn('e2: no oxen', e); }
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
    c.motes = new Motes(blobTex!); c.group.add(c.motes.pts); c.road = new RoadRibbon(terrain, plan, c.group, far);
    // the day's load waiting beside the cart (camera side): a plank chest, a basket, a fired bowl
    for (const [id, u, w, ry] of [['plank_chest', -3.3, 1.2, 0.5], ['reed_basket', -1.4, 1.3, 1.2], ['clay_bowl_fired', -3.0, 2.2, 0]] as [string, number, number, number][]) {
      const x = plan.ford.x + plan.across.x * u - plan.water.x * w, z = plan.ford.z + plan.across.y * u - plan.water.y * w;
      try { const m = await loadModel(id); settle(terrain, m, x, z, ry, 0.02); c.group.add(m.root); c.group.add(blobUnder(terrain, m.root, 0.4, 1.1)); } catch { /* */ } }
    // the boat waiting at the end of the river road
    c.far.push(async () => { try { const m = await loadModel('era2_plankboat'); settle(terrain, m, plan.boat.x, plan.boat.z, plan.boatYaw, 0.1); m.root.updateMatrixWorld(true);
      const cb = new THREE.Box3().setFromObject(m.root).getCenter(new THREE.Vector3()); settle(terrain, m, plan.boat.x * 2 - cb.x, plan.boat.z * 2 - cb.z, plan.boatYaw, 0.1); c.group.add(m.root); c.group.add(blobUnder(terrain, m.root, 0.35, 1.02)); } catch { /* */ } });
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
  ox: Model | null = null; oxen: Ox[] = []; private oxFwd = new THREE.Vector3(1, 0, 0); private oxBox = new THREE.Box3();
  private yoke = new THREE.Group(); private pole: THREE.Mesh | null = null; private bows: THREE.Mesh[] = []; private beam: THREE.Mesh | null = null;
  /** the pair yoke and the pole, in the cart's own weathered wood */
  private buildYoke(cart: Model) {
    let wood: THREE.Material | null = null; cart.root.traverse((o) => { const m = o as THREE.Mesh; if (!wood && m.isMesh && !/wheel/.test(m.name)) wood = (Array.isArray(m.material) ? m.material[0] : m.material); });
    const mat = (wood as THREE.MeshStandardMaterial | null)?.clone() ?? new THREE.MeshStandardMaterial({ color: 0x5a4632, roughness: 0.85 });
    // beam: a squared timber bowed up a little at its ends, 2 m long, ~12 cm thick
    const crv = new THREE.CatmullRomCurve3([-1, -0.5, 0, 0.5, 1].map((u) => new THREE.Vector3(u * YOKE_HALF * 1.12, 0.05 * u * u, 0)));
    this.beam = new THREE.Mesh(new THREE.TubeGeometry(crv, 24, 0.065, 8, false), mat); this.yoke.add(this.beam);
    for (const sd of [-1, 1]) { const b = new THREE.Mesh(new THREE.TorusGeometry(0.27, 0.026, 6, 20, Math.PI), mat); b.rotation.z = Math.PI; b.scale.y = 1.7; b.position.x = sd * YOKE_HALF; this.yoke.add(b); this.bows.push(b); }
    for (const k of [this.beam, ...this.bows]) { k.castShadow = true; k.receiveShadow = true; }
    this.pole = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.065, 1, 8), mat); this.pole.castShadow = true; this.group.add(this.yoke, this.pole);
  }
  /** the oxen stand with their necks under the yoke, 1.7 m ahead of the pole's foot; yoke and pole follow their necks */
  private placeOx() { if (!this.oxen.length) return; const h = this.heading.lengthSq() ? this.heading : this.plan.across; const sp = this.pivot.position;
    const yaw = Math.atan2(h.x, h.y) - Math.atan2(this.oxFwd.x, this.oxFwd.z); const UP = new THREE.Vector3(0, 1, 0);
    for (const o of this.oxen) { o.m.root.rotation.set(0, yaw, 0); const off = o.off.clone().applyAxisAngle(UP, yaw);
      const tx = sp.x + h.x * POLE_L - h.y * o.side * YOKE_HALF, tz = sp.z + h.y * POLE_L + h.x * o.side * YOKE_HALF;
      const bx = tx - h.x * 1.1, bz = tz - h.y * 1.1;   // ground under the body's middle
      o.m.root.position.set(tx - off.x, this.terrain.heightAt(bx, bz) - this.oxBox.min.y - 0.03, tz - off.z); o.m.root.updateMatrixWorld(true); }
    // the yoke: across both necks, sitting on top of them
    // on the top of the neck just ahead of the withers: between the front spine bone and the neck bone, above the spine
    const at = (o: Ox) => { const w = o.wither.getWorldPosition(new THREE.Vector3()), n = o.neck.getWorldPosition(new THREE.Vector3()); const q = n.clone().lerp(w, 0.2);
      if (o.top === undefined) { // the neck's crest under the yoke, measured once at rest by a ray down onto the ox's own skin
        const rc = new THREE.Raycaster(new THREE.Vector3(q.x, q.y + 3, q.z), new THREE.Vector3(0, -1, 0)); const hits = rc.intersectObject(o.m.root, true);
        o.top = hits.length ? hits[0].point.y - n.y : YOKE_UP; }
      q.y = n.y + o.top + 0.05; return q; };
    const a = at(this.oxen[0]), b = at(this.oxen[this.oxen.length - 1]);
    const c = a.clone().lerp(b, 0.5); this.yoke.position.copy(c); this.yoke.rotation.set(0, Math.atan2(h.x, h.y), 0);
    // the pole: from the cart's front (the stand, at hitch height) up to the yoke's middle
    if (this.pole) { const f = sp.clone(); f.y += 0.05; const d = c.clone().add(new THREE.Vector3(0, -0.02, 0)).sub(f); const L = d.length();
      this.pole.position.copy(f).addScaledVector(d, 0.5); this.pole.scale.set(1, L + 0.15, 1); this.pole.quaternion.setFromUnitVectors(UP, d.normalize()); } }
  private heading = new THREE.Vector2(); private road: RoadRibbon | null = null; private motes: Motes | null = null; private beams: Beam[] = [];
  /** what the camera should keep in frame while the cart rolls (world.ts turns the view to it) */
  get focus() { if (this.endT < 0 && !this.chosen) return null; const p = this.pivot.position; return new THREE.Vector3(p.x, this.terrain.heightAt(p.x, p.z) + 0.9, p.z); }
  /** where the camera stands for the ending: the hill road from low behind the cart (the road climbing ahead of it);
   *  the river road from the land side, cart, oxen, boat and water in one frame */
  get endView(): { pos: THREE.Vector3; look: THREE.Vector3 } | null { if (!this.chosen) return null; const p = this.pivot.position, h = this.heading, T = this.terrain;
    let nx = -h.y, nz = h.x; if (nx * this.plan.water.x + nz * this.plan.water.y > 0) { nx = -nx; nz = -nz; }   // n: the land side
    if (this.chosen === 'hill') {   // low, close behind and to the land side: oxen and cart big in frame, the road climbing ahead of them
      const x = p.x - h.x * 9.5 + nx * 4.5, z = p.z - h.y * 9.5 + nz * 4.5; const lx = p.x + h.x * 9, lz = p.z + h.y * 9;
      return { pos: new THREE.Vector3(x, T.heightAt(x, z), z), look: new THREE.Vector3(lx, T.heightAt(lx, lz) + 1.6, lz) }; }
    // the river road: three-quarter from behind on the land side, looking down the road over the cart and the oxen to
    // the boat and the water (the cart in front, never hidden behind oxen walking at the camera)
    const b = this.plan.boat; let x = p.x - h.x * 7 + nx * 8, z = p.z - h.y * 7 + nz * 8;
    for (let k = 0; k < 12 && T.waterAt(x, z) > T.heightAt(x, z) - 0.3; k++) { x += nx; z += nz; }
    const lx = p.x + (b.x - p.x) * 0.55, lz = p.z + (b.z - p.z) * 0.55;
    return { pos: new THREE.Vector3(x, T.heightAt(x, z), z), look: new THREE.Vector3(lx, T.heightAt(lx, lz) + 0.6, lz) }; }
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

  /** a story or end card is up: the chapter's own HUD steps out of its way */
  set cardUp(v: boolean) { const d = v ? 'none' : ''; this.hud.style.display = d; this.msg.style.display = d; for (const p of this.pins) if (v) p.style.display = 'none'; }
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
    if (!quiet || new URLSearchParams(location.search).has('e2beams')) { const bm = new Beam(r.pos, this.camera); this.beams.push(bm); this.group.add(bm.mesh); if (quiet) bm.t = 9; }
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
    for (const w of this.wheels) this.blobs.push({ m: this.flatBlob(0.42), get: () => { const b = bb(w.o); return [(b.min.x + b.max.x) / 2, (b.min.z + b.max.z) / 2, 0.3, 0.3, 0]; } });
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
    this.wheelPulse = 0; for (const bm of this.beams) bm.mesh.visible = false;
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
      if (was < 0 && this.cutT >= 0) { kick(0.7, '#ffd9a0'); this.say('THE UNTURNER IS UNMAKING IT \u2014 HOLD', 4); const p = this.plan.ford; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: p.x, y: p.y + 0.6, z: p.z } })); }
      if (this.cutT > 0) { this.cut = Math.min(0.5, this.cut + dt * 0.2); if (this.cut >= 0.5 && this.msgT < 0) this.say('HOLD TIME', 2); }
      if (this.cutT > 0 && held) { this.heldFor += dtReal; if (this.heldFor > 0.9) { this.locked = true; this.lockCut = this.target = Math.max(0.3, this.cut); kick(0.5); this.say('THE CUT IS HELD. FIND THE WHEEL\u2019S ROOTS', 4); } }
    } else if (!this.restored) { const tgt = this.done && !this.atHome ? Math.max(this.target, 0.55) : this.target; this.cut += (tgt - this.cut) * Math.min(1, dtReal * (this.done ? (this.atHome ? 0.55 : 3) : 1.6)); }
    // re-tying: stand by a root and Hold; it unmakes while you are near and not holding
    for (const r of this.roots) {
      if (r.u) { r.pulse = Math.max(0, (r.pulse ?? 0) - dtReal * 0.35 * FXK); r.u.uPulse.value = (r.pulse ?? 0) * (r.pulse ?? 0); }
      if (r.tied) { if (r.u) r.u.uCut.value = Math.max(0, r.u.uCut.value - dtReal * 0.8); continue; }
      const d = Math.hypot(pos.x - r.pos.x, pos.z - r.pos.z); if (!this.locked || d > HEART + 6) { if (r.u) r.u.uCut.value = Math.max(0, r.u.uCut.value - dtReal * 0.5); r.tie = Math.max(0, r.tie - dtReal); continue; }
      if (!r.seen) { r.seen = true; this.say(`${NAMES[r.kind]} \u2014 HOLD TO RE-TIE IT`, 3.6); }
      if (held) { r.tie += dtReal; if (r.u) r.u.uCut.value = Math.max(0.08, 0.4 * (1 - r.tie / TIE)); if (r.tie >= TIE) this.tieNow(r); }
      else if (r.u) r.u.uCut.value = Math.min(0.4, r.u.uCut.value + dt * 0.12);
    }
    // last root re-tied: a white cut back to the ford (the walker is far away), the wheel grows whole in front of them
    if (this.locked && this.done && !this.homing && !this.restored) { this.homing = true;
      setTimeout(() => { dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: ['Back at the ford.'], ms: 300 } })); setTimeout(() => this.home?.(), 1400); }, Number(new URLSearchParams(location.search).get('e2home') ?? 4000)); }
    if (this.locked && this.done && !this.restored && this.cut < 0.02) { this.restored = true; this.cut = 0; this.pushT = 0; this.wheelPulse = 0.45;   /* no beam at the cart: it stood over the hitch (reviewer) */ kick(0.8, '#fff0c8'); this.say('THE WHEEL HOLDS', 3.5); setTimeout(() => this.ask(), 2600 / Math.max(FXK, 0.1)); }
    if (this.atHome && !this.saidHome) { this.saidHome = true; this.say('THREE ROOTS HELD \u2014 THE WHEEL GROWS BACK', 3.4); }
    // the cart: wheels erode with the cut; with the wheels going the bed slumps about the shafts' stand into the ford
    this.wheelPulse = Math.max(0, this.wheelPulse - dtReal * 0.4 * FXK);
    for (const bm of this.beams) { bm.update(dtReal * FXK, this.camera); if (this.chosen) bm.mesh.visible = false; }   // the beams have done their work once the road is chosen this.motes?.update(dtReal, this.wheels.map((w) => ({ c: w.u.uC.value, ax: w.u.uAx.value })), this.restored ? 0 : this.cut, this.wheelR);
    const frz = (held && !this.restored) || (this.locked && !this.done) ? 1 : 0;
    for (const w of this.wheels) { w.u.uCut.value = this.cut; w.u.uFrz.value = frz; w.u.uPulse.value = this.wheelPulse; w.u.uC.value.copy(w.hub).applyMatrix4(w.o.parent!.matrixWorld); w.u.uAx.value.copy(w.ax).transformDirection(w.o.parent!.matrixWorld); }
    const sl = THREE.MathUtils.smoothstep(this.cut, 0.1, 0.5);
    this.slump = Math.asin(Math.min(0.5, this.wheelR * 0.28 * sl / this.armL)); this.tiltG.rotation.z = this.tilt0 + this.slump;
    // the choice made: the ox walks and the cart rolls 20 m down its road (the hill road curves away from the water,
    // the river road toward it), the shafts lifted to the ox's yoke, wheels turning about their hubs
    // the cart is hitched from the start: its pole's foot held up at the yoke's hitch height, the stand riding along
    // the chosen road (the hill road at rest: both roads leave the ford the same way). On the choice the oxen walk and
    // the cart rolls to the road's end, wheels turning about their hubs.
    for (const o of this.oxen) o.mix?.update(dt);
    const spd = Number(new URLSearchParams(location.search).get('e2speed') ?? 1); let v = 0;
    const path = this.plan.paths[this.chosen ?? 'hill'], endS = path.length - 1 - this.stand - (this.chosen === 'river' ? 2.6 : 1.5);
    if (this.endT >= 0) { this.endT += dtReal * spd;
      for (const o of this.oxen) if (o.walk && !o.walk.isRunning()) { o.walk.reset().play(); o.walk.time = o.side > 0 ? 0 : 0.37; if (o.idle) o.walk.crossFadeFrom(o.idle, 0.6, false); }
      v = THREE.MathUtils.smoothstep(this.endT, 0.6, 2.2) * 1.25 * (this.rollT < endS ? 1 : 0); this.rollT += v * dtReal * spd;
      for (const o of this.oxen) if (o.walk) o.walk.timeScale = 0.2 + v / 1.25 * spd;
      if (this.rollT >= endS || this.endT > 40) { this.endT = -1; this.rollT = Math.max(this.rollT, endS); const o = this.chosen;   // the arrival holds on screen a moment before the card
        setTimeout(() => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e2c1', outcome: o } })), 2600); } }
    { const a = along(path, Math.min(this.stand + this.rollT, path.length - 1.001)); this.heading.copy(a.h); this.pivot.rotation.y = Math.atan2(-a.h.y, a.h.x);
      const p = this.pivot.position; p.x = a.p.x; p.z = a.p.y; p.y = this.terrain.heightAt(p.x, p.z) - 0.03 + HITCH;
      const wx = p.x - a.h.x * this.armL, wz = p.z - a.h.y * this.armL; this.tilt0 = Math.asin(THREE.MathUtils.clamp((p.y - this.terrain.heightAt(wx, wz)) / this.armL, -0.5, 0.5));
      this.tiltG.rotation.z = this.tilt0 + this.slump;
      if (this.rollT > 0) for (const w of this.wheels) { const R = new THREE.Quaternion().setFromAxisAngle(w.ax, -this.rollT / this.wheelR); w.o.quaternion.copy(R).multiply(w.q0); w.o.position.copy(w.p0).sub(w.hub).applyQuaternion(R).add(w.hub); }
      this.pivot.updateMatrixWorld(true); this.placeOx(); }
    this.road?.update(this.chosen, dtReal, this.rollT);
    this.layBlobs();
    for (const a of this.arcs) { a.t += dtReal; const u = Math.max(0, a.t) / 1.8, mt = a.line.material as THREE.MeshBasicMaterial;
      a.line.visible = a.t > 0; a.line.scale.setScalar(0.6 + a.size * (1 - Math.pow(1 - Math.min(1, u), 2.2)));
      mt.color.setRGB(1.3, 0.75, 0.3).multiplyScalar(e2Glow.value * 0.28 * Math.max(0, 1 - u)); mt.opacity = 1;
      if (a.t > 1.8) { this.group.remove(a.line); a.line.geometry.dispose(); } }
    this.arcs = this.arcs.filter((a) => a.t <= 1.8);
    this.drawHud();
  }
}

/** a re-tied root's thread of light: a soft, tapered gold column standing up into the sky (an axis-locked billboard,
 *  gaussian across, fading with height). Flares on the tie, then stays faint so tied roots show from far off. */
class Beam {
  mesh: THREE.Mesh; t = 0; private u = { uK: { value: 0 } };
  constructor(at: THREE.Vector3, cam: THREE.Camera | null) {
    const H = 46, geo = new THREE.PlaneGeometry(3.2, H); geo.translate(0, H / 2, 0);
    const mat = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `varying vec2 vUv; uniform float uK;
        void main(){ float u = abs(vUv.x - 0.5) * 2.0; float w = mix(0.12, 0.04, vUv.y); float core = exp(-(u / w) * (u / w) * 0.5), halo = pow(max(0.0, 1.0 - u), 3.0) * 0.18;
          float a = (core + halo) * pow(1.0 - vUv.y, 1.6) * smoothstep(0.0, 0.02, vUv.y);
          gl_FragColor = vec4(vec3(1.6, 0.95, 0.42) * uK * a, 1.0); }` });
    this.mesh = new THREE.Mesh(geo, mat); this.mesh.position.copy(at); this.mesh.renderOrder = 4; this.mesh.frustumCulled = false; this.update(0, cam);
  }
  update(dt: number, cam: THREE.Camera | null) { this.t += dt; const fl = Math.exp(-this.t * 0.9); this.u.uK.value = e2Glow.value * (0.12 + 0.55 * fl * Math.min(1, this.t * 6 + 0.2));
    if (cam) this.mesh.rotation.set(0, Math.atan2(cam.position.x - this.mesh.position.x, cam.position.z - this.mesh.position.z), 0); }
}

/** gold motes lifting off the wheel's cut edge while it is being unmade */
class Motes {
  pts: THREE.Points; private n = 72; private life: Float32Array; private vel: Float32Array; private k = 0;
  constructor(tex: THREE.Texture) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.n * 3), 3)); this.life = new Float32Array(this.n); this.vel = new Float32Array(this.n * 3);
    this.pts = new THREE.Points(g, new THREE.PointsMaterial({ size: 0.045, map: tex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, color: new THREE.Color(1.6, 0.9, 0.35) }));
    this.pts.frustumCulled = false; this.pts.renderOrder = 4;
  }
  update(dt: number, wheels: { c: THREE.Vector3; ax: THREE.Vector3 }[], cut: number, R: number) {
    const P = this.pts.geometry.getAttribute('position') as THREE.BufferAttribute; const live = cut > 0.03 && wheels.length && dt > 0;
    (this.pts.material as THREE.PointsMaterial).color.setRGB(1.5, 0.62, 0.16).multiplyScalar(e2Glow.value * 0.9);
    for (let i = 0; i < this.n; i++) { if (this.life[i] > 0) { this.life[i] -= dt; P.setXYZ(i, P.getX(i) + this.vel[i * 3] * dt, P.getY(i) + this.vel[i * 3 + 1] * dt, P.getZ(i) + this.vel[i * 3 + 2] * dt); }
      else P.setXYZ(i, 0, -1e4, 0); }
    if (live) { this.k += dt * 26; while (this.k > 1) { this.k -= 1; const i = this.life.findIndex((l) => l <= 0); if (i < 0) break; const w = wheels[Math.floor(Math.random() * wheels.length)];
      const up2 = new THREE.Vector3(0, 1, 0).addScaledVector(w.ax, -w.ax.y).normalize(), sd = new THREE.Vector3().crossVectors(w.ax, up2); const an = Math.min(1, cut) * Math.PI * (Math.random() < 0.5 ? 1 : -1), r = R * (0.25 + 0.75 * Math.random());
      const p = w.c.clone().addScaledVector(up2, Math.cos(an) * r).addScaledVector(sd, Math.sin(an) * r); P.setXYZ(i, p.x, p.y, p.z);
      this.vel[i * 3] = (Math.random() - 0.5) * 0.25; this.vel[i * 3 + 1] = 0.25 + Math.random() * 0.35; this.vel[i * 3 + 2] = (Math.random() - 0.5) * 0.25; this.life[i] = 1.2 + Math.random() * 0.8; } }
    P.needsUpdate = true; this.pts.visible = true;
  }
}

/** the first road: a worn earth track with two wheel ruts, laid on the ground and drawn out ahead of the cart once the
 *  road is chosen (the hill road climbs away from the river, the river road runs down to the boat) */
class RoadRibbon {
  private meshes: Partial<Record<'hill' | 'river', THREE.Mesh>> = {}; private grow = 0;
  constructor(private t: Terrain, plan: RoadPlan, group: THREE.Group, startS: number) {
    const cv = document.createElement('canvas'); cv.width = 64; cv.height = 256; const g = cv.getContext('2d')!;
    const img = g.createImageData(64, 256);
    for (let y = 0; y < 256; y++) for (let x = 0; x < 64; x++) { const u = x / 63, e = Math.min(1, Math.min(u, 1 - u) / 0.28), rut = Math.exp(-(((u - 0.3) / 0.045) ** 2)) + Math.exp(-(((u - 0.7) / 0.045) ** 2));
      const n = (Math.sin(x * 1.7 + y * 0.9) + Math.sin(x * 0.37 - y * 2.3) + Math.sin(y * 0.21)) / 3; const k = 4 * (y * 64 + x);
      const v = 0.92 + 0.1 * n - 0.18 * rut; img.data[k] = 78 * v; img.data[k + 1] = 62 * v; img.data[k + 2] = 45 * v; img.data[k + 3] = 255 * Math.pow(e, 1.6) * (0.78 + 0.22 * rut) * (0.85 + 0.15 * n); }
    g.putImageData(img, 0, 0); const tex = new THREE.CanvasTexture(cv); tex.wrapT = THREE.RepeatWrapping; tex.colorSpace = THREE.SRGBColorSpace;
    for (const key of ['hill', 'river'] as const) { const pts = plan.paths[key]; const n = pts.length; if (n < 3) continue; const W = 2.3;
      const pos: number[] = [], uv: number[] = [], idx: number[] = [];
      for (let i = 0; i < n; i++) { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)]; const hx = b.x - a.x, hz = b.z - a.z, hl = Math.hypot(hx, hz) || 1; const nx = -hz / hl, nz = hx / hl;
        for (const sd of [-1, 1]) { const x = pts[i].x + nx * sd * W / 2, z = pts[i].z + nz * sd * W / 2; pos.push(x, t.heightAt(x, z) + 0.1, z); uv.push(sd < 0 ? 0 : 1, i / 4); }
        if (i < n - 1) { const k = i * 2; idx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); } }
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals();
      const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: tex, transparent: true, depthWrite: false, roughness: 0.95, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }));
      m.receiveShadow = true; m.renderOrder = 1; m.visible = false; m.userData.n = n; m.userData.s0 = Math.max(0, Math.floor(startS) - 3); group.add(m); this.meshes[key] = m; }
  }
  update(chosen: 'hill' | 'river' | null, dt: number, rollT: number) { if (!chosen) return; const m = this.meshes[chosen]; if (!m) return; m.visible = true; this.grow += dt;
    const n = m.userData.n as number, s0 = m.userData.s0 as number; const reach = Math.min(n - 1, s0 + 6 + rollT + this.grow * 14);   // the road draws itself out ahead of the cart
    (m.geometry as THREE.BufferGeometry).setDrawRange(s0 * 6, Math.max(0, Math.floor(reach) - s0) * 6); void this.t; }
}
