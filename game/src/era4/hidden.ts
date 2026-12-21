import { kick } from '../juice';
import * as THREE from 'three';
import { loadModel, type Model } from '../assets';
import { groundMaterial } from '../ground';
import type { Terrain } from '../world/terrain';
import { Unmaking, CHAINS, unmakeGlow, type TimePowers } from '../opening/uninvent';
import { CAMP } from '../world/camp';

// Era IV "Gearwork", opening chapter "The Hidden Idea". The same valley thousands of years after Ama: a new rail line
// runs down the valley floor and the locomotive is on its first run, pulling the old carts it grew from. The Unturner's
// cut races along the line toward it (rails, sleepers and ballast unmake back into the cart road they were laid on) and
// bites the locomotive (Unmaking: era4_locomotive -> era2_cart). HOLD freezes it. While held, find the inventor's idea
// (her reckoning gear, kept in the chest by the line: frozen plank_chest, pocket_watch, spanner, hand_plane, tape_measure)
// and hide it: PAST (its Echo sinks into the valley's roots, toward Ama's camp) or FUTURE (it rises to Highward's ghost).
// Release: PAST saves the line, but the idea is no longer hers; FUTURE loses the line, the idea survives up there.
// The track is ground-level infrastructure built here from Poly Haven scans (river_small_rocks ballast, rough_wood
// sleepers, forest_ground_04 cart road) and steel rails swept on the loco's own wheel gauge.
export type Hide = 'past' | 'future';
const NAMES: Record<Hide, string> = { past: 'PAST', future: 'FUTURE' };
const LABEL: Record<Hide, string> = { past: 'PAST: HIDE IT IN AMA\u2019S TIME. THE LINE MAY CHANGE.', future: 'FUTURE: HIDE IT IN HIGHWARD. IT MAY BE LOST.' };
const GAUGE = 1.49, RAIL_H = 0.14, SLEEPER_TOP = 0.06;   // rail head centres = the loco's wheel tread centres (1.49 m)

// the line: west end at the river ford (cart road only: the cut has already taken that stretch), east along the flat
// meadow, then curving north up the valley floor
const PTS: [number, number][] = [[446, -299], [480, -300.5], [530, -301.5], [600, -301], [680, -300], [760, -298], [830, -294], [880, -284], [920, -264], [952, -232], [972, -190], [987, -130], [998, -60], [1006, 20]];
const RAIL0 = 120;   // arc length (from the ford) where the cut starts when the chapter opens: the rails west of it are already gone
export const E4_VIEW = { at: [575, -306] as [number, number] };   // the scene's ?at= (scenes.ts); the line runs 8 m to the right

type Path = { s: Float32Array; p: THREE.Vector3[]; t: THREE.Vector3[]; step: number; len: number };
function buildPath(terrain: Terrain): Path {
  const curve = new THREE.CatmullRomCurve3(PTS.map(([x, z]) => new THREE.Vector3(x, 0, z)), false, 'centripetal');
  const len = curve.getLength(), step = 0.5, n = Math.ceil(len / step) + 1;
  const raw: THREE.Vector3[] = [], t: THREE.Vector3[] = [], s = new Float32Array(n);
  for (let i = 0; i < n; i++) { const u = Math.min(1, (i * step) / len); const p = curve.getPointAt(u); p.y = terrain.heightAt(p.x, p.z); raw.push(p); t.push(curve.getTangentAt(u).setY(0).normalize()); s[i] = i * step; }
  // formation level: the ground smoothed over +-20 m (a gentle grade, not every hummock), never under the ground by more
  // than the ballast depth (cuttings) nor more than half a metre above it (low banks)
  const W = 40, p = raw.map((q, i) => { let a = 0, c = 0; for (let k = -W; k <= W; k++) { const j = Math.min(n - 1, Math.max(0, i + k)); a += raw[j].y; c++; } return new THREE.Vector3(q.x, THREE.MathUtils.clamp(a / c, q.y + 0.3, q.y + 0.6), q.z); });
  return { s, p, t, step, len };
}
function at(P: Path, s: number, out = new THREE.Vector3()) { const f = THREE.MathUtils.clamp(s / P.step, 0, P.p.length - 1.001), i = Math.floor(f); return out.copy(P.p[i]).lerp(P.p[i + 1], f - i); }
function tanAt(P: Path, s: number, out = new THREE.Vector3()) { const f = THREE.MathUtils.clamp(s / P.step, 0, P.t.length - 1.001), i = Math.floor(f); return out.copy(P.t[i]).lerp(P.t[i + 1], f - i).normalize(); }

// the cut along the line: everything with arc length below uFront is gone; a thin, noise-broken hot edge at the front.
// Same patch for the lit materials and the shadow depth material, so an unmade rail casts no shadow either.
const cutU = { uFront: { value: -1e3 }, uHot: { value: 0 }, uGlow: unmakeGlow };
function cuttable<T extends THREE.Material>(m: T, lit: boolean): T {
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, cutU);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aS; varying float vCutS; varying vec3 vCutW;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vCutS = aS; vec4 cutW = vec4(transformed, 1.0);
        #ifdef USE_INSTANCING
          cutW = instanceMatrix * cutW;
        #endif
        vCutW = (modelMatrix * cutW).xyz;`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
        varying float vCutS; varying vec3 vCutW; uniform float uFront, uHot, uGlow;
        float cutN(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); float n = dot(i, vec3(1.0, 57.0, 113.0));
          vec4 a = fract(sin(vec4(n, n+1.0, n+57.0, n+58.0)) * 43758.5453), b = fract(sin(vec4(n+113.0, n+114.0, n+170.0, n+171.0)) * 43758.5453);
          vec4 m = mix(a, b, f.z); vec2 k = mix(m.xy, m.zw, f.y); return mix(k.x, k.y, f.x); }`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        float cutF = vCutS - uFront + (cutN(vCutW * 2.3) - 0.5) * 1.1;
        if (cutF < 0.0) discard;`);
    if (lit) sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        totalEmissiveRadiance += vec3(2.2, 1.05, 0.38) * 2.5 * uGlow * uHot * (1.0 - smoothstep(0.0, 0.55, cutF));`);
  };
  m.customProgramCacheKey = () => 'e4cut' + (lit ? 1 : 0); return m;
}
const depthCut = () => cuttable(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), false);

async function trackMeshes(P: Path, terrain: Terrain) {
  const g = new THREE.Group(); const n = P.p.length; const up = new THREE.Vector3(0, 1, 0), r = new THREE.Vector3(), q = new THREE.Vector3();
  const right = (i: number) => r.crossVectors(P.t[i], up).normalize();
  // a swept ribbon: profile points (lateral, height) along the path, with arc length per vertex and uv in metres/tile
  const sweep = (prof: [number, number][], i0: number, i1: number, tile: number, closedNormals = false, lat0 = 0) => {
    const pos: number[] = [], uv: number[] = [], aS: number[] = [], col: number[] = [], idx: number[] = []; const segs = closedNormals ? prof.length - 1 : 0;
    if (!closedNormals) {
      for (let i = i0; i <= i1; i++) { right(i); let acc = 0; for (let k = 0; k < prof.length; k++) { const [l, h] = prof[k]; if (k) acc += Math.hypot(l - prof[k - 1][0], h - prof[k - 1][1]);
        q.copy(P.p[i]).addScaledVector(r, l + lat0); q.y += h; pos.push(q.x, q.y, q.z); uv.push(acc / tile, P.s[i] / tile); aS.push(P.s[i]); } }
      const w = prof.length; for (let i = 0; i < i1 - i0; i++) for (let k = 0; k < w - 1; k++) { const a = i * w + k, b = a + w; idx.push(a, a + 1, b, a + 1, b + 1, b); }
    } else {   // hard-edged profile (rails): each face its own vertices; head top lighter (bare steel where wheels run)
      for (let i = i0; i <= i1; i++) { right(i); for (let k = 0; k < segs; k++) for (const kk of [k, k + 1]) { const [l, h] = prof[kk];
        q.copy(P.p[i]).addScaledVector(r, l + lat0); q.y += h; pos.push(q.x, q.y, q.z); uv.push(0, 0); aS.push(P.s[i]);
        const top = k === Math.floor(segs / 2); col.push(...(top ? [0.24, 0.24, 0.25] : [0.06, 0.045, 0.036])); } }
      const w = segs * 2; for (let i = 0; i < i1 - i0; i++) for (let k = 0; k < segs; k++) { const a = i * w + k * 2, b = a + w; idx.push(a, a + 1, b, a + 1, b + 1, b); }
    }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    geo.setAttribute('aS', new THREE.Float32BufferAttribute(aS, 1)); if (col.length) geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    geo.setIndex(idx); geo.computeVertexNormals(); return geo;
  };
  const i0 = 0;
  // the cart road the line was laid on (always there; what the cut leaves behind). Laid on the ground itself.
  const road = await groundMaterial('forest_ground_04', 3); const roadM = road.clone(); roadM.polygonOffset = true; roadM.polygonOffsetFactor = -2; roadM.color.setRGB(0.62, 0.56, 0.5);
  { const pos: number[] = [], uv: number[] = [], idx: number[] = []; const L = [-2.3, -1.2, 0, 1.2, 2.3];
    for (let i = 0; i < n; i++) { right(i); for (const l of L) { q.copy(P.p[i]).addScaledVector(r, l); pos.push(q.x, terrain.heightAt(q.x, q.z) + 0.03, q.z); uv.push(l / 3, P.s[i] / 3); } }
    for (let i = 0; i < n - 1; i++) for (let k = 0; k < L.length - 1; k++) { const a = i * L.length + k, b = a + L.length; idx.push(a, a + 1, b, a + 1, b + 1, b); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals();
    const m = new THREE.Mesh(geo, roadM); m.receiveShadow = true; m.name = 'e4_road'; (m.userData as any).drape = true; g.add(m); }
  // ballast: crushed stone, flat top 3 m wide, shoulders down into the ground
  const bal = (await groundMaterial('river_small_rocks', 1.6)).clone(); bal.color.setRGB(0.4, 0.4, 0.42);
  const ballast = new THREE.Mesh(sweep([[-2.9, -0.55], [-2.2, -0.12], [-1.55, 0], [0, 0.015], [1.55, 0], [2.2, -0.12], [2.9, -0.55]], i0, n - 1, 1.6), cuttable(bal, true));
  ballast.receiveShadow = true; ballast.customDepthMaterial = depthCut(); g.add(ballast);
  // rails: flat-bottom section (foot 0.13, web 0.017, head 0.065 wide), on the loco's gauge
  const hw = 0.0325, fw = 0.065, ww = 0.0085, y0 = SLEEPER_TOP + 0.012;
  const prof: [number, number][] = [[-fw, y0], [-fw, y0 + 0.012], [-ww, y0 + 0.03], [-ww, y0 + RAIL_H - 0.045], [-hw, y0 + RAIL_H - 0.04], [-hw, y0 + RAIL_H - 0.006], [-hw + 0.006, y0 + RAIL_H], [hw - 0.006, y0 + RAIL_H], [hw, y0 + RAIL_H - 0.006], [hw, y0 + RAIL_H - 0.04], [ww, y0 + RAIL_H - 0.045], [ww, y0 + 0.03], [fw, y0 + 0.012], [fw, y0]];
  const railM = cuttable(new THREE.MeshStandardMaterial({ vertexColors: true, metalness: 0.35, roughness: 0.6 }), true);
  for (const side of [-1, 1]) { const m = new THREE.Mesh(sweep(prof, i0, n - 1, 1, true, side * GAUGE / 2), railM); m.castShadow = m.receiveShadow = true; m.customDepthMaterial = depthCut(); g.add(m); }
  // sleepers: creosoted timber 2.6 x 0.24 x 0.14 every 0.65 m, bedded in the ballast
  const wood = (await groundMaterial('rough_wood', 1)).clone(); wood.color.setRGB(0.17, 0.13, 0.1);
  const box = new THREE.BoxGeometry(0.24, 0.14, 2.6); { const p = box.attributes.position as THREE.BufferAttribute, uv = box.attributes.uv as THREE.BufferAttribute; const nr = box.attributes.normal as THREE.BufferAttribute;
    for (let k = 0; k < p.count; k++) { const ax = Math.abs(nr.getX(k)) > 0.5 ? p.getY(k) : p.getX(k); uv.setXY(k, ax * 1.2 + 0.31, p.getZ(k) * 0.42); } }
  const count = Math.floor((P.len - 1) / 0.65); const sl = new THREE.InstancedMesh(box, cuttable(wood, true), count); const sA = new Float32Array(count);
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3(1, 1, 1), c = new THREE.Vector3(), tg = new THREE.Vector3();
  for (let k = 0; k < count; k++) { const s = 0.5 + k * 0.65; at(P, s, c); tanAt(P, s, tg); c.y += SLEEPER_TOP - 0.07;
    Q.setFromAxisAngle(up, Math.atan2(-tg.z, tg.x) + (Math.sin(k * 12.9898) * 0.012)); M.compose(c, Q, S); sl.setMatrixAt(k, M); sA[k] = s; }
  box.setAttribute('aS', new THREE.InstancedBufferAttribute(sA, 1)); sl.castShadow = sl.receiveShadow = true; sl.customDepthMaterial = depthCut(); sl.frustumCulled = false; g.add(sl);
  return g;
}

/** an Echo-style glowing thread (additive, display-relative colour set per frame) */
function thread(pts: THREE.Vector3[], r: number, mat: THREE.Material) { return new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 96, r, 8), mat); }
const glowMat = (c: THREE.Color) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false });

export class HiddenIdea {
  group = new THREE.Group(); camera: THREE.Camera | null = null; P!: Path;
  // state
  front = RAIL0; trainS = 0; sCam = 0; trainV = 8; contact = false; found = false; aim: Hide | null = null; hidden: Hide | null = null; t = 0; endT = 0; doneSent = false;
  private un!: Unmaking; private loco!: Model; private holder = new THREE.Group(); private wagons: { g: THREE.Group; m: Model }[] = []; private dist = 0;
  private wheels: { o: THREE.Object3D; r: number; c: THREE.Vector3; p0: THREE.Vector3; q0: THREE.Quaternion }[] = []; private chest = new THREE.Vector3(); private idea: THREE.Group | null = null; private ideaMat = glowMat(new THREE.Color());
  private hull: THREE.Object3D | null = null; private hullMat = glowMat(new THREE.Color()); private sky = new THREE.Vector3(); private pastAt = new THREE.Vector3();
  private root: THREE.Mesh | null = null; private rootMat = glowMat(new THREE.Color()); private rootK = 0;
  private frontLight = new THREE.PointLight(0xff9a50, 0, 18, 2); private hud = document.createElement('div'); private hudKey = ''; private label = document.createElement('div'); private voice = document.createElement('div');
  private pins: { kind: 'idea' | Hide; el: HTMLDivElement }[] = []; private wasHeld = false; private heal = 0; private ideaFly = 0; private flyFrom = new THREE.Vector3(); private ideaK = 0;
  private voiceKey = ''; private shot = new URLSearchParams(location.search).has('shot');
  constructor(private terrain: Terrain, public powers: TimePowers, private ev: () => number) {}

  /** trampled ground along the line and round the chest (scatter + grass skip it); call before the first scatter update */
  static clears(terrain: Terrain) { const P = buildPath(terrain), out: { x: number; z: number; r: number }[] = [];
    for (let s = 0; s < Math.min(P.len, 640); s += 6) { const p = at(P, s); out.push({ x: p.x, z: p.z, r: 4.2 }); }
    out.push({ x: E4_VIEW.at[0] + 4, z: E4_VIEW.at[1] + 1, r: 4 }); return out; }

  static async load(terrain: Terrain, powers: TimePowers, ev: () => number) {
    const c = new HiddenIdea(terrain, powers, ev); const P = c.P = buildPath(terrain);
    const [track, un, w1, w2, chest, watch, spanner, plane, tape] = await Promise.all([trackMeshes(P, terrain), Unmaking.load(CHAINS.rail), loadModel('era2_cart'), loadModel('era2_cart'),
      loadModel('plank_chest'), loadModel('pocket_watch'), loadModel('spanner'), loadModel('hand_plane'), loadModel('tape_measure')]);
    c.group.add(track); c.un = un; c.loco = un.models[0];
    // the loco (model +x = smokebox, wheels either side of z = -1.45) and the cart it unmakes into, both centred on the track
    if (un.shadow) un.shadow.visible = false;
    const lc = c.loco.box.getCenter(new THREE.Vector3()); c.loco.root.position.x -= lc.x; c.loco.root.position.z -= -1.45;
    const cart = un.models[1]; cart.root.scale.setScalar(1.2); const cc = cart.box.getCenter(new THREE.Vector3()).multiplyScalar(1.2);
    cart.root.position.set(-cc.x, -cart.box.min.y * 1.2, 0.96);
    un.group.position.y = SLEEPER_TOP + 0.012 + RAIL_H; c.holder.add(un.group); c.group.add(c.holder);
    // wheels turn about their own axle centre (the movers' pivots are not on the axle)
    un.group.updateMatrixWorld(true);
    for (const [k, o] of Object.entries(c.loco.movers)) if (k.startsWith('wheel') && o.parent) { const ctr = new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3()); o.parent.worldToLocal(ctr);
      c.wheels.push({ o, r: 0.625, c: ctr, p0: o.position.clone(), q0: o.quaternion.clone() }); }
    // two wagons: the valley's old carts, coupled behind (scaled to the gauge)
    for (const m of [w1, w2]) { const g = new THREE.Group(); m.root.scale.setScalar(1.2); m.root.position.set(-cc.x, SLEEPER_TOP + 0.012 + RAIL_H - m.box.min.y * 1.2, 0.96); g.add(m.root); c.group.add(g); c.wagons.push({ g, m }); }
    // the inventor's chest by the line, her tools on the lid
    const [vx, vz] = E4_VIEW.at; let sCam = 0, bd = 1e9; for (let k = 0; k < P.p.length; k++) { const d = Math.hypot(P.p[k].x - vx, P.p[k].z - vz); if (d < bd) { bd = d; sCam = P.s[k]; } }
    c.sCam = sCam; const cp = at(P, sCam + 5.5), rt = new THREE.Vector3().crossVectors(tanAt(P, sCam + 5.5), new THREE.Vector3(0, 1, 0)).normalize();
    const cx = cp.x - rt.x * 3.4, cz = cp.z - rt.z * 3.4; c.chest.set(cx, terrain.heightAt(cx, cz), cz);
    chest.root.position.copy(c.chest).add(new THREE.Vector3(0, -chest.box.min.y - 0.03, 0)); chest.root.rotation.y = 0.35; c.group.add(chest.root);
    const lid = c.chest.y + chest.box.max.y - 0.03;
    const put = (m: Model, dx: number, dz: number, yaw: number) => { const o = m.root; o.position.set(cx + dx, lid - m.box.min.y, cz + dz); o.rotation.y = yaw; c.group.add(o); return o; };
    put(watch, -0.12, 0.04, 0.6); put(spanner, 0.1, -0.08, -0.3); put(plane, -0.32, -0.1, 1.2); put(tape, 0.24, 0.1, 2.2);
    // the idea: her watch-gear as an Echo of light, hidden until found
    const ig = watch.root.clone(true); ig.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.material = c.ideaMat; m.castShadow = m.receiveShadow = false; } });
    const wc = watch.box.getCenter(new THREE.Vector3()); ig.position.set(-wc.x, -wc.y, -wc.z); ig.rotation.set(0, 0, 0); c.idea = new THREE.Group(); c.idea.add(ig); c.idea.scale.setScalar(9); c.idea.visible = false;
    ig.position.set(-wc.x, -wc.y, -wc.z); c.group.add(c.idea);
    // PAST: the valley's roots, a thread down into the ground running back toward Ama's camp; FUTURE: Highward's ghost
    const toCamp = new THREE.Vector3(CAMP.x - cx, 0, CAMP.z - cz).normalize();
    c.pastAt.set(vx + 8, 0, vz - 2.2); c.pastAt.y = terrain.heightAt(c.pastAt.x, c.pastAt.z);
    const camY = terrain.heightAt(vx, vz); c.sky.set(vx + 640, camY + 330, vz - 30);
    { const pts: THREE.Vector3[] = []; for (let k = 0; k <= 24; k++) { const u = k / 24, d = u * Math.hypot(CAMP.x - c.pastAt.x, CAMP.z - c.pastAt.z);
        const x = c.pastAt.x + toCamp.x * d + Math.sin(u * 17) * 3, z = c.pastAt.z + toCamp.z * d + Math.cos(u * 13) * 3; pts.push(new THREE.Vector3(x, terrain.heightAt(x, z) + 0.12 - 0.5 * Math.sin(u * Math.PI) * 0, z)); }
      c.root = thread(pts, 0.09, c.rootMat); c.group.add(c.root); }
    // light under the hot front
    c.group.add(c.frontLight);
    // UI: objective (ch4 style), choice label, the inventor's voice
    Object.assign(c.hud.style, { position: 'fixed', left: '16px', top: '14px', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6', maxWidth: '62vw' });
    Object.assign(c.label.style, { position: 'fixed', left: '6%', right: '6%', bottom: '17%', textAlign: 'center', color: '#ffe7c0', font: '600 15px system-ui', letterSpacing: '.07em', textShadow: '0 0 10px #000, 0 0 14px #c60', pointerEvents: 'none', opacity: '0', transition: 'opacity .3s', zIndex: '5' });
    Object.assign(c.voice.style, { position: 'fixed', left: '8%', right: '8%', bottom: '26%', textAlign: 'center', color: '#f6eedf', font: 'italic 500 16px Georgia, serif', textShadow: '0 1px 8px #000, 0 0 2px #000', pointerEvents: 'none', opacity: '0', transition: 'opacity .6s', zIndex: '5' });
    if (!c.shot) document.body.append(c.hud, c.label, c.voice);
    for (const kind of ['idea', 'past', 'future'] as const) { const d = document.createElement('div'); d.append(document.createTextNode(''));
      Object.assign(d.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#ffe9c8', font: '600 12px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000, 0 0 12px #c60', pointerEvents: 'auto', zIndex: '5', whiteSpace: 'nowrap', touchAction: 'none', padding: '8px 10px 16px', display: 'none' });
      const dot = document.createElement('i'); Object.assign(dot.style, { position: 'absolute', left: '50%', bottom: '0', width: '1px', height: '12px', background: 'rgba(255,233,200,.85)' }); d.appendChild(dot);
      d.addEventListener('pointerdown', (ev) => { ev.stopPropagation(); if (kind === 'idea') c.find(); else c.choose(kind); });
      if (!c.shot) document.body.appendChild(d); c.pins.push({ kind, el: d }); }
    // the train: loco front 96 m up the line from the camera, coming west at 9 m/s on its first run
    c.trainS = sCam + 42; c.front = sCam - 4; c.place();
    // Highward's ghost (7 MB) streams in after the valley is up: it is only needed at the choice
    void loadModel('hw_lift_hull').then((h) => { const g = h.root; g.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.material = c.hullMat; m.castShadow = m.receiveShadow = false; } });
      const hc = h.box.getCenter(new THREE.Vector3()); g.position.set(-hc.x, -hc.y, -hc.z); const w = new THREE.Group(); w.add(g); w.scale.setScalar(2.2); w.position.copy(c.sky); w.rotation.y = -0.5; c.group.add(w); c.hull = w; }).catch(() => { /* the pin still reads */ });
    return c;
  }

  /** while held, a tap on the chest finds the idea; a tap near the sky ghost / the root picks where to hide it */
  pick(ray: THREE.Ray) { if (this.powers.scale > 0.3 || this.hidden) return false;
    if (!this.found) { if (ray.distanceToPoint(this.chest.clone().add(new THREE.Vector3(0, 0.4, 0))) < 1.1) { this.find(); return true; } return false; }
    const dS = ray.distanceToPoint(this.sky), dP = ray.distanceToPoint(this.pastAt);
    if (dS < this.sky.distanceTo(ray.origin) * 0.12) { this.choose('future'); return true; }
    if (dP < Math.max(2.5, this.pastAt.distanceTo(ray.origin) * 0.12)) { this.choose('past'); return true; }
    return false; }
  // a tap with the other finger must not end the Hold (the view releases Hold on any pointerup): restore it after
  private keepHold() { addEventListener('pointerup', () => { this.powers.holding = true; }, { once: true }); }
  find() { if (this.powers.scale > 0.3 || this.found || this.hidden) return; this.found = true; this.ideaK = 0; kick(0.25, 'rgba(255,200,120,.5)'); this.keepHold(); }
  choose(k: Hide) { if (this.powers.scale > 0.3 || !this.found || this.hidden) return; this.aim = k; this.keepHold(); }

  /** train placement: loco front at arc length trainS heading west, wagons coupled behind */
  private place() {
    const P = this.P, up = new THREE.Vector3(0, 1, 0), a = new THREE.Vector3(), b = new THREE.Vector3(), x = new THREE.Vector3(), z = new THREE.Vector3(), M = new THREE.Matrix4();
    const set = (g: THREE.Object3D, s0: number, len: number) => { at(P, s0, a); at(P, s0 + len, b); x.subVectors(a, b).normalize(); z.crossVectors(x, up).normalize(); const y = new THREE.Vector3().crossVectors(z, x);
      M.makeBasis(x, y, z); g.quaternion.setFromRotationMatrix(M); g.position.copy(a).lerp(b, 0.5); };
    set(this.holder, this.trainS, 7.7); let s = this.trainS + 7.7 + 0.35;
    for (const w of this.wagons) { set(w.g, s, 4.95); s += 4.95 + 0.35; }
  }

  private setUn(t: number) { const A = (this.un as any).anim; if (!A) return; A.t = t; A.out.uCut.value = Math.min(1, t * 1.4); A.inn.uCut.value = Math.max(0, 1 - (t - 0.25) * 1.4);
    this.loco.root.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.castShadow = t < 0.5; }); this.un.models[1].root.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.castShadow = t >= 0.5; }); }
  private get unT() { return (this.un as any).anim?.t ?? (this.un.step > 0 ? 1 : 0); }

  update(dt: number, dtReal: number) {
    const held = this.powers.scale < 0.3, e = Math.pow(2, -this.ev()); this.t += dtReal; unmakeGlow.value = e;
    // --- the cut and the train (world time: Hold stops all of it)
    if (!this.hidden || this.hidden === 'future') {
      if (!this.contact) { this.front += 10 * dt; if (this.front >= this.trainS - 0.6) { this.contact = true; this.front = this.trainS - 0.6; this.un.unmake(); kick(0.6, 'rgba(255,170,90,.45)'); } }
      if (this.contact) { this.trainV = Math.max(0, this.trainV - 6 * dt);
        const t = this.unT; if (this.un.busy) this.setUn(this.hidden === 'future' ? Math.min(1, t + dt / 2) : Math.min(0.6, t + dt / 2 * (t < 0.38 ? 1 : 0.03)));
        if (this.unT >= 1 && this.un.busy) { this.un.update(1); }
        if (this.hidden === 'future') { this.front += 26 * dt; } else this.front = Math.min(this.front, this.trainS - 0.6); }
    } else {   // PAST: the idea was always here; the line was never cut. The front runs back west, rails re-forming behind it
      this.heal += dt; if (this.heal > 0.9) this.front = Math.max(-3, this.front - 34 * dt);
      if (this.un.busy || this.un.step > 0) { if (this.heal > 0.5) this.setUn(Math.max(0, this.unT - dt / 1.6)); if (this.unT <= 0 && this.un.busy) { this.un.models[1].root.visible = false; (this.un as any).anim = null; } }
      if (this.heal > 2.2) this.trainV = Math.min(8, this.trainV + 3 * dt);
    }
    this.trainS -= this.trainV * dt;
    if (this.trainS < 6) this.trainS = 6;
    this.dist += this.trainV * dt; { const R = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -this.dist / 0.625);
      for (const w of this.wheels) { w.o.position.copy(w.p0).sub(w.c).applyQuaternion(R).add(w.c); w.o.quaternion.copy(R).multiply(w.q0); } }
    this.place();
    // the cut's glow and light
    const live = this.front > -2 && this.front < this.P.len; cutU.uFront.value = this.front; cutU.uHot.value = live ? 1 : 0;
    if (live) { at(this.P, Math.max(this.front, 0), this.frontLight.position); this.frontLight.position.y += 0.6; }
    this.frontLight.intensity = live ? 60 * e * (0.8 + 0.2 * Math.sin(this.t * 40)) : 0;
    // --- the idea and where it goes
    if (this.idea) { this.idea.visible = this.found && this.ideaFly < 1;
      if (this.found) { this.ideaK = Math.min(1, this.ideaK + dtReal * 1.5); const home = this.chest.clone().add(new THREE.Vector3(0, 1.0 + 1.0 * this.ideaK, 0));
        if (!this.hidden) { this.idea.position.copy(home); if (this.aim) { const to = (this.aim === 'future' ? this.sky : this.pastAt).clone().sub(home).normalize(); this.idea.position.addScaledVector(to, 0.35 * (0.6 + 0.4 * Math.sin(this.t * 3))); } }
        else { this.ideaFly = Math.min(1, this.ideaFly + dtReal / (this.hidden === 'future' ? 2.6 : 1.1)); const u = this.ideaFly * this.ideaFly; const to = this.hidden === 'future' ? this.sky : this.pastAt.clone().add(new THREE.Vector3(0, -1.5, 0));
          this.idea.position.lerpVectors(this.flyFrom, to, u); this.idea.scale.setScalar(9 * (this.hidden === 'future' ? 1 + u * 30 : 1 - u * 0.7)); }
        this.idea.rotation.y += dtReal * 0.8; this.idea.rotation.x = 1.1 + Math.sin(this.t * 0.7) * 0.15; }
      this.ideaMat.color.setRGB(2.4, 1.5, 0.5).multiplyScalar(e * 1.4); this.ideaMat.opacity = this.ideaK * (0.75 + 0.25 * Math.sin(this.t * 4)); }
    // Highward's ghost: faint until the idea is found, bright once the idea lives there
    const hk = this.hidden === 'future' ? 0.25 + 0.5 * this.ideaFly : this.found ? (this.aim === 'future' ? 0.32 : 0.2) : 0.1;
    this.hullMat.opacity += (hk - this.hullMat.opacity) * Math.min(1, dtReal * 2); this.hullMat.color.setRGB(0.35, 0.55, 1.0).multiplyScalar(e * 2.5);
    // the root into the past: glows when chosen, runs bright toward the camp once the idea sinks
    this.rootK += ((this.hidden === 'past' ? 1 : this.aim === 'past' && !this.hidden ? 0.45 : this.found && !this.hidden ? 0.15 : 0) - this.rootK) * Math.min(1, dtReal * 2.5);
    this.rootMat.opacity = this.rootK; this.rootMat.color.setRGB(2.0, 1.1, 0.4).multiplyScalar(e * 1.4);
    // --- release with a hiding place chosen: commit
    if (this.wasHeld && !held && this.found && this.aim && !this.hidden) { this.hidden = this.aim; this.flyFrom.copy(this.idea!.position);
      kick(this.hidden === 'past' ? 0.7 : 0.5, this.hidden === 'past' ? 'rgba(255,190,110,.55)' : 'rgba(160,200,255,.5)');
      const p = this.hidden === 'future' ? this.holder.position : this.pastAt; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', kind: 'e4_' + this.hidden, x: p.x, y: p.y, z: p.z } })); }
    if (this.hidden && !this.doneSent && (this.endT += dtReal) > (this.hidden === 'past' ? 8.5 : 7.5)) { this.doneSent = true; dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e4', outcome: this.hidden } })); }
    // --- pins (ch4 style): the chest while held; then PAST / FUTURE
    if (this.camera) { const placed: [number, number][] = [];
      for (const { kind, el } of this.pins) {
        const show = held && !this.hidden && (kind === 'idea' ? !this.found : this.found);
        el.style.display = show ? 'block' : 'none'; if (!show) continue;
        const wp = kind === 'idea' ? this.chest.clone().add(new THREE.Vector3(0, 0.75, 0)) : kind === 'future' ? this.sky.clone().add(new THREE.Vector3(0, 50, 0)) : this.pastAt.clone().add(new THREE.Vector3(0, 0.4, 0));
        const p = wp.project(this.camera), behind = p.z > 1, sx = behind ? -Math.sign(p.x || 1) : p.x, edge = behind || Math.abs(sx) > 0.7, cx = THREE.MathUtils.clamp(sx, -0.7, 0.7);
        const name = kind === 'idea' ? 'HER IDEA' : NAMES[kind]; const on = kind !== 'idea' && this.aim === kind;
        el.firstChild!.textContent = (edge && sx < 0 ? '\u2039 ' : '') + name + (kind === 'past' && !edge ? ' \u2193' : kind === 'future' && !edge ? ' \u2191' : '') + (edge && sx > 0 ? ' \u203a' : '');
        let x = (cx * 0.5 + 0.5) * innerWidth, y = (-THREE.MathUtils.clamp(behind ? 0.1 : p.y, -0.62, 0.75) * 0.5 + 0.5) * innerHeight;
        for (let k = 0; k < 4 && placed.some(([px, py]) => Math.abs(px - x) < 110 && Math.abs(py - y) < 30); k++) y -= 32; placed.push([x, y]);
        el.style.left = `${x}px`; el.style.top = `${y}px`; el.style.color = on ? '#ffd890' : '#ffe9c8'; el.style.fontSize = on || kind === 'idea' ? '15px' : '13px'; }
    }
    this.label.textContent = this.aim ? LABEL[this.aim] : ''; this.label.style.opacity = held && this.aim && !this.hidden ? '1' : '0';
    // the inventor's voice, as lines on screen
    const stall = this.contact && !held && !this.hidden && this.unT >= 0.37;
    const vk = this.hidden ? 'end' + this.hidden : held && this.found ? 'found' : held ? 'held' : stall ? 'stall' : this.t < 6 ? 'open' : '';
    if (vk !== this.voiceKey) { this.voiceKey = vk;
      const L: Record<string, string> = { open: '\u201cFirst run. No horse, no sail. Only her gears, counting the miles.\u201d', held: '\u201cIf they come for the engine, they are after the idea. It is in my chest.\u201d',
        stall: 'HOLD', found: '\u201cHide it where they cannot cut it. Before me, or long after.\u201d', endpast: '\u201cThen it was never mine. It was always the valley\u2019s.\u201d', endfuture: '\u201cLet the line go. Someone up there will find it.\u201d' };
      this.voice.textContent = L[vk] ?? ''; this.voice.style.opacity = L[vk] ? '1' : '0';
      Object.assign(this.voice.style, vk === 'stall' ? { font: '700 22px system-ui', letterSpacing: '.3em', color: '#ffd27a' } : { font: 'italic 500 16px Georgia, serif', letterSpacing: '0', color: '#f6eedf' }); }
    if (vk === 'stall') this.voice.style.opacity = String(0.55 + 0.45 * Math.sin(this.t * 6));
    // objective
    const step = this.hidden ? 3 : this.found && held ? (this.aim ? 2.5 : 2) : held ? 1 : 0, key = `${step}${this.hidden ?? ''}${this.aim ?? ''}`;
    if (key !== this.hudKey) { this.hudKey = key; const mk = (i: number, t: string) => `${step > i ? '\u25c6' : '\u25c7'} ${t}`;
      this.hud.innerHTML = 'THE HIDDEN IDEA<br>' + [mk(0, 'hold the cut'), mk(1, 'find her idea by the line'), mk(2, 'hide it: past or future, then let go')].join('<br>')
        + (this.hidden ? `<br><br>${this.hidden === 'past' ? 'hidden in the past' : 'hidden in the future'}` : ''); }
    this.wasHeld = held;
  }
}
