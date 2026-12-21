import * as THREE from 'three';
import { loadModel, type Model } from '../assets';
import { kick } from '../juice';
import { unmakeGlow, type TimePowers } from '../opening/uninvent';
import type { Terrain } from '../world/terrain';
import type { Look, Sky } from '../look';
import { audio } from '../audio/audio';

// Era V "Bright Wire", opening chapter "The Unbuilt Machine". The inventor's glider (frozen era5_glider) stands on the
// lip of the east ridge above the river meadow; her bicycle, tool chest, spanner and tape lie where she left them. She is
// never seen: her voice is the caption line. Choose her daring design (long wings, steep launch: fast, soars on the
// ridge wind, stalls if pulled too hard) or the safe one (stable, slow, a short hop), then fly it: a point-mass glider
// (lift/drag polar, stall with hysteresis, ridge lift from the real slope, ground effect, touchdown). Hold freezes the
// world mid-air while you re-point the nose (a limited charge). Mid-flight the Unturner's cut reaches the wingtips and
// the wing unmakes inward (a span-wise dissolve with a hot edge), costing lift; land in the meadow before it reaches you.
// A crash (or the wing unmade to its paper ancestor) rewinds to the last good moment.
//   ?view=world&ch=e5   test hook window.__e5   tw:complete {id:'e5', outcome:'daring'|'safe'}
export type Design = 'daring' | 'safe';
/** the launch crest C and the landing meadow M (x, z) */
export const E5_SITE = { C: [-601, -648], M: [10, -870] } as const;
/** e5's sun, in degrees from the line of flight (crest to meadow), clockwise seen from above: side light from ahead-right */
export const E5_SUN = 70;
/** turn the sky, its light probe and the sun together about the vertical so the low sun stands at `rel` degrees from the
 *  line of flight (the valley's real bearing is free: the flight would otherwise run down-sun and flatten every hill) */
export function e5Sun(sky: Sky, scene: THREE.Scene, rel: number) {
  const f = new THREE.Vector2(10 - -601, -870 - -648).normalize(), r = new THREE.Vector2(-f.y, f.x), a = THREE.MathUtils.degToRad(rel);
  const h = f.clone().multiplyScalar(Math.cos(a)).addScaledVector(r, Math.sin(a)); const el = Math.asin(THREE.MathUtils.clamp(sky.sunDir.y, -1, 1));
  sky.sunDir.set(h.x * Math.cos(el), Math.sin(el), h.y * Math.cos(el));
  const az = THREE.MathUtils.degToRad(sky.data.sun_azimuth_deg); const rot = Math.atan2(-Math.sin(az), -Math.cos(az)) - Math.atan2(h.y, h.x);   // as hall.ts: the glow sits on the sun
  scene.environmentRotation.y = scene.backgroundRotation.y = rot;
}
interface Spec { span: number; S: number; CD0: number; k: number; CLa: number; aStall: number; aTrim: number; aMin: number; aMax: number; kStab: number; kStall: number; kRoll: number; vLaunch: number; cutTime: number }
const SPEC: Record<Design, Spec> = {
  // long wings: aspect ratio ~9, L/D ~12; stalls at 12 deg, and the stick reaches past it
  daring: { span: 1.24, S: 16, CD0: 0.036, k: 0.042, CLa: 5.0, aStall: 0.21, aTrim: 0.1, aMin: -0.04, aMax: 0.34, kStab: 2.2, kStall: 0.5, kRoll: 2.2, vLaunch: 13.5, cutTime: 50 },
  // short wings: L/D ~7, strong pitch stability, the stick cannot reach the stall
  safe: { span: 1, S: 14, CD0: 0.058, k: 0.066, CLa: 4.5, aStall: 0.26, aTrim: 0.12, aMin: 0.0, aMax: 0.21, kStab: 4, kStall: 2, kRoll: 1.6, vLaunch: 10.5, cutTime: 46 },
};
const A0 = -0.035, MASS = 100, RHO = 1.225, G = 9.81, WIND = 3, HOLD_MAX = 6;
const LAND_R = 300;   // the meadow: touch down gently within this of its centre
type Phase = 'intro' | 'choose' | 'launch' | 'fly' | 'roll' | 'landed' | 'crash' | 'rewind' | 'done';
interface Snap { p: THREE.Vector3; v: THREE.Vector3; th: number; ph: number; cut: number; t: number; stalled: boolean }

export class GliderChapter {
  group = new THREE.Group(); phase: Phase = 'intro'; design: Design | null = null; spec = SPEC.safe;
  /** where the view stands (world.ts keeps terrain / scatter / sound centred here) */
  eye = new THREE.Vector3(); still = new THREE.Vector3();
  // flight state
  p = new THREE.Vector3(); v = new THREE.Vector3(); th = 0; ph = 0; alpha = 0; stalled = false; cut = 0; cutOn = false; t = 0; ft = 0;
  hold = HOLD_MAX; stick = new THREE.Vector2(); auto = false; rewinds = 0; crashes = 0; why = '';
  L = new THREE.Vector3(); M = new THREE.Vector3(); C = new THREE.Vector3(); private wdir = new THREE.Vector3(); private yaw0 = 0;
  private glider = new THREE.Group(); private body = new THREE.Group(); private level = new THREE.Group(); private levelAng = 0; private lv = 0; private underRest = 1.2; private underFly = 1; private model: Model | null = null; private paper: THREE.Object3D | null = null;
  private halfSpan = 4.8; private under = 1.2; private cutU = { uCut: { value: 0 }, uC: { value: new THREE.Vector3() }, uAx: { value: new THREE.Vector3(1, 0, 0) }, uHalf: { value: 4.8 }, uGlow: unmakeGlow, uT: { value: 0 } };
  private snaps: Snap[] = []; private snapT = 0; private rw: { from: number; to: number; k: number } | null = null; private crashT = 0;
  private camPos = new THREE.Vector3(); private camLook = new THREE.Vector3(); private camInit = false; private head = 0; private roll = 0;
  private embers: THREE.Points | null = null; private trails: THREE.LineSegments | null = null; private emberAge: Float32Array = new Float32Array(0); private emberVel: THREE.Vector3[] = []; private emberI = 0;
  // HUD
  private hud = document.createElement('div'); private cap = document.createElement('div'); private capK = document.createElement('div'); private capT = document.createElement('div');
  private warn = document.createElement('div'); private pin = document.createElement('div'); private bar = document.createElement('div'); private barFill = document.createElement('i');
  private ring = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); private arc = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
  private pick = document.createElement('div'); private stickEl = document.createElement('div'); private knobEl = document.createElement('div'); private coach = document.createElement('div');
  private capQ: { text: string; ms: number }[] = []; private capUntil = 0; private hudKey = ''; private said = new Set<string>(); private shot = new URLSearchParams(location.search).has('shot');
  private touch: { id: number; x0: number; y0: number; x: number; y: number } | null = null; private keys = new Set<string>(); private endT = 0; private landedAt = 0;
  camera: THREE.PerspectiveCamera | null = null;
  /** extra trees planted for the view (world.ts, src/era5/valley.ts): an obstacle like the region's own woods */
  treeAt: ((x: number, z: number) => number) | null = null;
  constructor(private terrain: Terrain, public powers: TimePowers, private ev: () => number, private look: Look) {}

  static async load(terrain: Terrain, powers: TimePowers, ev: () => number, look: Look, canvas: HTMLElement) {
    const c = new GliderChapter(terrain, powers, ev, look);
    c.site();
    const [gl, bike, chest, span, tape] = await Promise.all(['era5_glider', 'era5_bicycle', 'plank_chest', 'spanner', 'tape_measure'].map((id) => loadModel(id).catch(() => null)));
    if (!gl) throw new Error('era5_glider missing');
    c.model = gl;
    // the pipeline model: span along z, nose along +x (checked against its photo sheet); centre it, nose to -z, span to x
    const ctr = gl.box.getCenter(new THREE.Vector3()); gl.root.position.copy(ctr).negate(); const inner = new THREE.Group(); inner.add(gl.root); inner.rotation.y = Math.PI / 2;
    c.level.add(inner); c.body.add(c.level); c.glider.add(c.body); c.group.add(c.glider);
    // the model rests on one wingtip, as these machines are left on the ground (wing rolled 17 deg): level it to fly
    c.levelAng = Math.atan2(gl.size.y * 0.97, gl.size.z); c.halfSpan = gl.size.z / 2; c.underRest = ctr.y - gl.box.min.y;
    c.level.rotation.z = c.levelAng; c.level.updateMatrixWorld(true); c.underFly = -new THREE.Box3().setFromObject(c.level).min.y; c.level.rotation.z = 0; c.under = c.underRest;
    c.makeDissolve(gl.root);
    // the inventor's things, on the flat of the crest behind the launch
    const right = new THREE.Vector3(Math.cos(c.yaw0), 0, -Math.sin(c.yaw0)), back = new THREE.Vector3(Math.sin(c.yaw0), 0, Math.cos(c.yaw0));
    const put = (m: Model | null, side: number, bk: number, yaw: number, tilt = 0, on?: THREE.Object3D) => {
      if (!m) return null; const x = c.C.x + right.x * side + back.x * bk, z = c.C.z + right.z * side + back.z * bk;
      const g = new THREE.Group(); m.root.position.y = -m.box.min.y; g.add(m.root); g.rotation.set(0, c.yaw0 + yaw, tilt, 'YXZ');
      if (on) { const top = new THREE.Box3().setFromObject(on).max.y; g.position.set(x, top, z); } else g.position.set(x, terrain.heightAt(x, z) - 0.03, z);
      // sit on the slope: tip the group by the ground's lean
      if (!on) { const n = terrain.normalAt(x, z); g.quaternion.premultiply(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), n)); }
      c.group.add(g); g.updateMatrixWorld(true); return g;
    };
    const ch = put(chest, -6.5, 5, 0.4);
    put(span, -6.4 + 0.15, 5 - 0.1, 1.2, 0, ch ?? undefined); put(tape, -6.8, 4.7, -0.6, 0, ch ?? undefined);
    // the bicycle lies on its side in the grass (no stand on these machines)
    if (bike) { const g = put(bike, 6.5, 6.5, -0.9); if (g) { g.children[0].rotation.x = Math.PI / 2 - 0.05; g.children[0].position.y = 0.01; } }
    // embers shed from the unmaking front (additive points, display-relative colour)
    const N = 260, geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3)); geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(N * 3), 3));
    c.emberAge = new Float32Array(N).fill(9); c.emberVel = Array.from({ length: N }, () => new THREE.Vector3());
    // sparks, not smoke: a hard bright core a few pixels across (the old soft 0.6 m sprite read as cotton puffs), each
    // with a short streak behind it (its motion against the camera, ~1/12 s) drawn as an additive line
    const dot = document.createElement('canvas'); dot.width = dot.height = 16; { const g = dot.getContext('2d')!, gr = g.createRadialGradient(8, 8, 0, 8, 8, 8); gr.addColorStop(0, '#fff'); gr.addColorStop(0.22, 'rgba(255,255,255,.95)'); gr.addColorStop(0.4, 'rgba(255,255,255,.12)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 16, 16); }
    c.embers = new THREE.Points(geo, new THREE.PointsMaterial({ map: new THREE.CanvasTexture(dot), vertexColors: true, size: 0.34, transparent: true, opacity: 1, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
    c.embers.frustumCulled = false; c.group.add(c.embers);
    const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 6), 3)); tg.setAttribute('color', new THREE.BufferAttribute(new Float32Array(N * 6), 3));
    c.trails = new THREE.LineSegments(tg, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
    c.trails.frustumCulled = false; c.group.add(c.trails);
    c.resetToLaunch(); c.ui(canvas);
    void loadModel('paper_glider').catch(() => null);   // the unmade form, ready before it is needed
    audio.preload(['amb/highward_wind', 'sfx/gust', 'sfx/unmake', 'sfx/boom']);
    return c;
  }

  /** the launch: an open crest 150 m above the river meadow, 650 m off, the slope falling away in front (terrain search, 21 Dec) */
  private site() {
    const T = this.terrain; this.C.set(E5_SITE.C[0], 0, E5_SITE.C[1]); this.M.set(E5_SITE.M[0], 0, E5_SITE.M[1]);
    const d = new THREE.Vector3().subVectors(this.M, this.C).setY(0).normalize();
    this.yaw0 = Math.atan2(-d.x, -d.z); this.wdir.copy(d).negate();   // the valley breeze blows up the slope, into her face
    // the lip: walk forward from the crest to where the slope steepens
    const c = this.C.clone(); for (let k = 0; k < 40; k++) { if (T.normalAt(c.x, c.z).y < 0.96) break; c.addScaledVector(d, 2); }
    this.L.copy(c); this.L.y = T.heightAt(c.x, c.z); this.C.y = T.heightAt(this.C.x, this.C.z); this.M.y = T.heightAt(this.M.x, this.M.z);
  }
  private ground(x: number, z: number) { return this.terrain.heightAt(x, z); }

  private resetToLaunch() {
    const f = new THREE.Vector3(-Math.sin(this.yaw0), 0, -Math.cos(this.yaw0));
    this.p.copy(this.C).addScaledVector(f, -1.5); this.p.y = this.ground(this.p.x, this.p.z) + this.under; this.v.set(0, 0, 0);
    this.th = 0; this.ph = 0; this.cut = 0; this.cutOn = false; this.stalled = false; this.ft = 0; this.snaps = []; this.setCut(0); this.pose();
  }

  // ------------------------------------------------------------------ the wing's unmaking (span-wise dissolve)
  private makeDissolve(root: THREE.Object3D) {
    const u = this.cutU;
    root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return;
      const mats = (Array.isArray(m.material) ? m.material : [m.material]).map((mt) => { const c = (mt as THREE.MeshStandardMaterial).clone(); const prev = c.onBeforeCompile;
        c.onBeforeCompile = (sh, r) => { prev?.call(c, sh, r); Object.assign(sh.uniforms, u);
          sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSpW;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvSpW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
          sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
            varying vec3 vSpW; uniform float uCut, uHalf, uGlow, uT; uniform vec3 uC, uAx;
            float spN(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); float n = dot(i, vec3(1.0, 57.0, 113.0));
              vec4 a = fract(sin(vec4(n, n+1.0, n+57.0, n+58.0)) * 43758.5453), b = fract(sin(vec4(n+113.0, n+114.0, n+170.0, n+171.0)) * 43758.5453);
              vec4 m = mix(a, b, f.z); vec2 k = mix(m.xy, m.zw, f.y); return mix(k.x, k.y, f.x); }`)
            .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
            // the cut eats the wing from both tips toward the middle, a ragged burning front
            float spS = abs(dot(vSpW - uC, uAx)) / max(uHalf, 0.01);
            // ragged: two octaves of noise drawn along the span, the coarse one slowly crawling so the front flickers
            float spF = (1.0 - uCut) - spS + (spN(vSpW * 2.3 + vec3(0.0, uT * 0.7, 0.0)) - 0.5) * 0.17 + (spN(vSpW * 9.0 - vec3(uT * 2.1)) - 0.5) * 0.07;
            if (uCut > 0.0005 && spF < 0.0) discard;
            float spOn = step(0.0005, uCut), spE = (1.0 - smoothstep(0.0, 0.045, spF)) * spOn, spC = (1.0 - smoothstep(0.02, 0.2, spF)) * spOn;`)
            .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
            // behind the hot rim the fabric chars (dark), at the rim it burns orange to amber; display-relative (uGlow), red channel kept
            // under ~2.6 so the view transform never takes it to white
            diffuseColor.rgb *= 1.0 - 0.85 * spC;
            float spFl = 0.8 + 0.2 * spN(vSpW * 5.0 + vec3(uT * 6.0));
            totalEmissiveRadiance += mix(vec3(1.0, 0.24, 0.03), vec3(1.0, 0.52, 0.12), spE * spE) * uGlow * (2.5 * spE * spFl + 0.35 * spC);`); };
        c.customProgramCacheKey = () => 'e5span2'; return c; });
      m.material = Array.isArray(m.material) ? mats : mats[0]; });
  }
  private setCut(k: number) { this.cutU.uCut.value = k <= 0 ? 0 : 0.04 + k * 0.96 * 0.8; }   // k 1 = the front reaches the struts (0.2 of the half span left)

  // ------------------------------------------------------------------ input
  private ui(canvas: HTMLElement) {
    const font = 'system-ui, -apple-system, Segoe UI, sans-serif';
    Object.assign(this.hud.style, { position: 'fixed', left: '16px', top: 'calc(14px + env(safe-area-inset-top))', color: '#f4ecd8', font: `600 14px ${font}`, textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6', maxWidth: '62vw' });
    Object.assign(this.cap.style, { position: 'fixed', left: '50%', bottom: 'calc(156px + env(safe-area-inset-bottom))', transform: 'translateX(-50%)', width: 'min(86vw, 520px)', textAlign: 'center', pointerEvents: 'none', zIndex: '5', opacity: '0', transition: 'opacity .45s' });
    Object.assign(this.capK.style, { font: `650 10.5px ${font}`, letterSpacing: '.34em', color: '#e9c27a', textShadow: '0 1px 6px #000', marginBottom: '5px' }); this.capK.textContent = 'THE INVENTOR';
    Object.assign(this.capT.style, { font: `italic 550 17px/1.42 Georgia, 'Times New Roman', serif`, color: '#fbf3e2', textShadow: '0 1px 3px #000, 0 0 18px rgba(0,0,0,.85)' });
    this.cap.append(this.capK, this.capT);
    Object.assign(this.warn.style, { position: 'fixed', left: '0', right: '0', top: '34%', textAlign: 'center', font: `750 20px ${font}`, letterSpacing: '.16em', color: '#ffd2a0', textShadow: '0 0 14px #c40, 0 1px 3px #000', pointerEvents: 'none', zIndex: '5', opacity: '0', transition: 'opacity .2s', whiteSpace: 'pre-line' });
    Object.assign(this.pin.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#eaf4ff', font: `650 12px ${font}`, letterSpacing: '.14em', textShadow: '0 0 6px #000, 0 1px 3px #000', pointerEvents: 'none', zIndex: '5', whiteSpace: 'nowrap', padding: '0 0 14px', display: 'none', textAlign: 'center' });
    const pl = document.createElement('i'); Object.assign(pl.style, { position: 'absolute', left: '50%', bottom: '0', width: '1px', height: '12px', background: 'rgba(234,244,255,.85)' }); this.pin.append(document.createElement('span'), pl);
    Object.assign(this.bar.style, { position: 'fixed', left: '16px', top: 'calc(118px + env(safe-area-inset-top))', width: '150px', height: '6px', borderRadius: '3px', background: 'rgba(0,0,0,.45)', boxShadow: '0 0 0 1px rgba(255,200,140,.35)', pointerEvents: 'none', zIndex: '5', display: 'none' });
    Object.assign(this.barFill.style, { display: 'block', height: '100%', width: '100%', borderRadius: '3px', background: 'linear-gradient(90deg,#ff7a2a,#ffd38a)' }); this.bar.append(this.barFill);
    const bl = document.createElement('span'); bl.textContent = 'WING'; Object.assign(bl.style, { position: 'absolute', left: '158px', top: '-6px', font: `650 10.5px ${font}`, letterSpacing: '.22em', color: '#ffd9b0', textShadow: '0 1px 3px #000' }); this.bar.append(bl);
    // the Hold charge: a ring drawn over world.ts's Hold button (same place and size)
    this.ring.setAttribute('viewBox', '0 0 84 84'); Object.assign(this.ring.style, { position: 'fixed', right: '24px', bottom: '24px', width: '84px', height: '84px', pointerEvents: 'none', zIndex: '6', transform: 'rotate(-90deg)', display: 'none' });
    this.arc.setAttribute('cx', '42'); this.arc.setAttribute('cy', '42'); this.arc.setAttribute('r', '40'); this.arc.setAttribute('fill', 'none'); this.arc.setAttribute('stroke', '#9fd3ff'); this.arc.setAttribute('stroke-width', '3.5'); this.arc.setAttribute('stroke-linecap', 'round');
    this.arc.setAttribute('stroke-dasharray', String(2 * Math.PI * 40)); this.ring.append(this.arc);
    Object.assign(this.coach.style, { position: 'fixed', left: '0', right: '0', bottom: 'calc(40px + env(safe-area-inset-bottom))', textAlign: 'center', font: `600 13px ${font}`, letterSpacing: '.06em', color: 'rgba(255,248,235,.9)', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', opacity: '0', transition: 'opacity .4s', padding: '0 110px 0 20px' });
    for (const [d, r] of [[this.stickEl, 46], [this.knobEl, 18]] as const) Object.assign(d.style, { position: 'fixed', width: `${r * 2}px`, height: `${r * 2}px`, marginLeft: `${-r}px`, marginTop: `${-r}px`, borderRadius: '50%', border: '2px solid rgba(255,255,255,0.5)', background: 'rgba(20,30,40,0.16)', pointerEvents: 'none', display: 'none', zIndex: '4' });
    document.body.append(this.hud, this.cap, this.warn, this.pin, this.bar, this.ring, this.coach, this.stickEl, this.knobEl);
    // the choice: two cards, the cost of each said plainly (no buttons in ?shot captures; tests call __e5.choose)
    Object.assign(this.pick.style, { position: 'fixed', left: '50%', bottom: 'calc(28px + env(safe-area-inset-bottom))', transform: 'translateX(-50%)', width: 'min(92vw, 560px)', display: 'none', gap: '10px', zIndex: '7', opacity: '0', transition: 'opacity .5s' });
    const card = (d: Design, title: string, line: string) => { const b = document.createElement('button');
      Object.assign(b.style, { flex: '1', minHeight: '112px', borderRadius: '16px', padding: '12px 12px', textAlign: 'left', border: d === 'daring' ? '1px solid rgba(255,190,110,.75)' : '1px solid rgba(190,220,255,.6)', background: d === 'daring' ? 'linear-gradient(180deg,rgba(70,36,8,.82),rgba(30,16,4,.88))' : 'linear-gradient(180deg,rgba(14,32,52,.82),rgba(6,14,26,.88))', color: '#fff6e8', font: `600 13px/1.38 ${font}`, touchAction: 'manipulation', cursor: 'pointer' });
      b.innerHTML = `<div style="font:750 15px ${font};letter-spacing:.2em;color:${d === 'daring' ? '#ffc477' : '#bfe0ff'};margin-bottom:6px">${title}</div><div style="opacity:.9">${line}</div>`;
      b.addEventListener('pointerdown', (e) => e.stopPropagation()); b.addEventListener('click', (e) => { e.stopPropagation(); audio.ui('confirm'); this.choose(d); }); return b; };
    this.pick.append(card('daring', 'DARING', 'Her long wings and the steep drop. Fast. Rides the ridge wind, but stalls if you pull too hard.'),
      card('safe', 'SAFE', 'Short wings, gentle start. Steady and slow. A short hop down to the meadow.'));
    if (!this.shot) document.body.append(this.pick);
    // touch: a drag anywhere on the view is the stick (down = pull the nose up, sideways = bank). Keyboard: arrows / WASD.
    addEventListener('pointerdown', (e) => { if (e.target !== canvas || this.phase === 'intro' || this.phase === 'choose' || this.phase === 'done') return;
      e.stopImmediatePropagation(); if (this.touch) return; this.touch = { id: e.pointerId, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY }; }, true);
    addEventListener('pointermove', (e) => { if (this.touch?.id === e.pointerId) { this.touch.x = e.clientX; this.touch.y = e.clientY; e.stopImmediatePropagation(); } }, true);
    const up = (e: PointerEvent) => { if (this.touch?.id === e.pointerId) this.touch = null; };
    addEventListener('pointerup', up, true); addEventListener('pointercancel', up, true);
    addEventListener('keydown', (e) => this.keys.add(e.code)); addEventListener('keyup', (e) => this.keys.delete(e.code)); addEventListener('blur', () => this.keys.clear());
  }
  private readStick() {
    const k = this.keys, s = this.stick.set(0, 0);
    if (this.touch) { const R = Math.min(90, innerWidth * 0.22); s.set((this.touch.x - this.touch.x0) / R, (this.touch.y - this.touch.y0) / R); }
    if (k.has('ArrowLeft') || k.has('KeyA')) s.x -= 1; if (k.has('ArrowRight') || k.has('KeyD')) s.x += 1;
    if (k.has('ArrowDown') || k.has('KeyS')) s.y += 1; if (k.has('ArrowUp') || k.has('KeyW')) s.y -= 1;
    s.x = THREE.MathUtils.clamp(s.x, -1, 1); s.y = THREE.MathUtils.clamp(s.y, -1, 1);
    if (this.auto) this.autopilot();
    const show = !!this.touch && !this.shot; this.stickEl.style.display = this.knobEl.style.display = show ? 'block' : 'none';
    if (show) { const R = Math.min(90, innerWidth * 0.22); this.stickEl.style.left = `${this.touch!.x0}px`; this.stickEl.style.top = `${this.touch!.y0}px`; this.knobEl.style.left = `${this.touch!.x0 + s.x * R * 0.5}px`; this.knobEl.style.top = `${this.touch!.y0 + s.y * R * 0.5}px`; }
  }
  /** test pilot: bank toward the meadow, fly at trim, push when stalled, flare at the ground */
  private autopilot() {
    const to = new THREE.Vector3().subVectors(this.M, this.p).setY(0); const hv = new THREE.Vector3(this.v.x, 0, this.v.z);
    const err = Math.atan2(hv.x * to.z - hv.z * to.x, hv.x * to.x + hv.z * to.z);   // >0: the meadow lies to the right
    const agl = this.p.y - this.under - this.ground(this.p.x, this.p.z);
    this.stick.x = agl < 12 ? 0 : THREE.MathUtils.clamp(err * 2, -0.7, 0.7);
    const high = this.p.y - this.M.y - to.length() * 0.22;
    this.stick.y = this.stalled ? -1 : agl < 4 ? 0.5 : agl < 25 && this.v.y < -5 ? 0.6 : this.cutOn && high > 0 ? -0.5 : this.cutOn ? -0.2 : 0;
  }

  // ------------------------------------------------------------------ story beats
  say(text: string, ms = 3800, once?: string) { if (once) { if (this.said.has(once)) return; this.said.add(once); } if (this.phase !== 'intro' && this.phase !== 'choose') { this.capQ = []; this.capUntil = 0; } this.capQ.push({ text, ms }); }   // in flight the newest line matters
  choose(d: Design) {
    if (this.phase !== 'choose' && this.phase !== 'intro') return; this.design = d; this.spec = SPEC[d];
    this.pick.style.opacity = '0'; setTimeout(() => { this.pick.style.display = 'none'; }, 500);
    this.body.scale.set(this.spec.span, 1, 1); this.halfSpan = (this.model!.size.z / 2) * this.spec.span;
    this.capQ = []; this.capUntil = 0;
    this.say(d === 'daring' ? 'The long wings, then. Run her off the edge, and don\u2019t pull hard: she bites.' : 'The short wings. Let her go and she will find the meadow by herself.', 3400);
    this.phase = 'launch'; this.t = 0; void audio.sfx('gust', { gain: 0.5 });
  }

  /** tests only: run the simulation faster than the frame clock */
  warp = 1;
  update(dt: number, dtReal: number) {
    if (!this.model) return; dt *= this.warp; dtReal *= this.warp; this.t += dtReal; const e = Math.pow(2, -this.ev()); unmakeGlow.value = e; this.cutU.uT.value = this.t;
    const held = this.powers.scale < 0.5;
    // world.ts's Hold button only shows while she flies (the choice cards sit where it is)
    this.holdBtn ??= Array.from(document.querySelectorAll('button')).find((b) => b.textContent === 'Hold') ?? null;
    if (this.holdBtn) this.holdBtn.style.visibility = this.phase === 'fly' || this.phase === 'launch' || this.phase === 'crash' || this.phase === 'rewind' ? 'visible' : 'hidden';
    // Hold: a limited charge (6 s), refilling slowly; only flight can spend it
    if (this.phase === 'fly' && this.powers.holding && !this.wasHolding && this.hold < 0.5) this.powers.holding = false;   // an empty charge needs a moment to refill
    if (this.phase === 'fly' && this.powers.holding) { this.hold = Math.max(0, this.hold - dtReal); if (this.hold <= 0) { this.powers.holding = false; this.say('No more time to hold. Fly her.', 2400, 'empty'); } }
    else this.hold = Math.min(HOLD_MAX, this.hold + dtReal * (this.phase === 'fly' ? 0.12 : 1));
    if (this.phase !== 'fly' && this.phase !== 'launch' && this.powers.holding && this.phase !== 'intro' && this.phase !== 'choose') this.powers.holding = false;
    this.wasHolding = this.powers.holding; this.readStick();
    if (this.phase === 'intro') { if (this.t > 0.4) this.say('Twelve years of drawings. Nobody has flown her. Today she leaves the paper.', 4200, 'i1');
      if (this.t > 0.4) this.say('Long wings ride the ridge wind and bite if you pull too hard. Short wings come down safe. Which do I build?', 5200, 'i2');
      if (this.t > 5.2) { this.phase = 'choose'; if (!this.shot) { this.pick.style.display = 'flex'; requestAnimationFrame(() => { this.pick.style.opacity = '1'; }); } } }
    else if (this.phase === 'launch') this.launch(dt);
    else if (this.phase === 'fly') this.fly(dt, dtReal, held);
    else if (this.phase === 'roll') this.rollOut(dt);
    else if (this.phase === 'crash') { this.crashT += dtReal; if (this.paper) this.fallPaper(dt); if (this.crashT > (this.paper ? 2.2 : 1.4)) this.startRewind(); }
    else if (this.phase === 'rewind') this.rewinding(dtReal);
    else if (this.phase === 'landed') { this.endT += dtReal; if (this.endT > 5.5 && this.phase === 'landed') { this.phase = 'done'; dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e5', outcome: this.design } })); } }
    if (this.phase === 'rewind' || this.phase === 'crash') this.look.hold = Math.max(this.look.hold, this.phase === 'rewind' ? 0.85 : Math.min(1, this.crashT * 1.5));
    this.pose(); this.embersUpdate(dt);
    this.hudUpdate(e, held, dtReal);
    // the wind in the wires, by airspeed (the valley bed plays under it)
    const air = this.phase === 'fly' || this.phase === 'launch' ? this.v.length() : this.phase === 'roll' ? this.v.length() * 0.4 : 0;
    audio.bed('highward_wind', Math.min(0.9, 0.08 + air / 26) * (this.phase === 'intro' || this.phase === 'choose' ? 0.35 : 1) + 0.0001, 0.6);
    // the valley's sound follows in jumps (its footsteps only count short moves), and stays put once she is down
    if (this.eye.distanceTo(this.still) > 6 && this.phase !== 'roll' && this.phase !== 'landed' && this.phase !== 'done') this.still.copy(this.eye);
  }

  private launch(dt: number) {
    // the run off the lip: she rolls down the slope on her skid, gathering speed, then the ground drops away
    const f = new THREE.Vector3(-Math.sin(this.yaw0), 0, -Math.cos(this.yaw0)); const s = this.spec;
    const sp = Math.min(s.vLaunch, this.v.length() + dt * (this.design === 'daring' ? 6.5 : 4.5));
    this.p.addScaledVector(f, sp * dt); const g = this.ground(this.p.x, this.p.z) + this.under;
    const gAhead = this.ground(this.p.x + f.x * 3, this.p.z + f.z * 3) + this.under, slope = (g - gAhead) / 3;
    this.v.copy(f).multiplyScalar(sp); this.v.y = -slope * sp; this.p.y = g;
    this.th = -Math.atan(slope) + s.aTrim * 0.5; this.ph = 0;
    if (sp >= s.vLaunch - 0.01 && this.t > 1.2 && this.ground(this.p.x + f.x * 8, this.p.z + f.z * 8) < g - this.under - 1.6) { this.phase = 'fly'; this.ft = 0; this.th = -Math.atan(slope) + s.aTrim; this.v.y += 0.6; kick(0.25);
      this.say(this.design === 'daring' ? 'She\u2019s up! Along the slope the hill breathes upward: ride it.' : 'She\u2019s flying! Drag to steer her. Down to the meadow by the river.', 3600, 'up'); }
  }

  private wind(p: THREE.Vector3, agl: number, out: THREE.Vector3) {
    // the valley breeze up the east face: horizontal WIND m/s, lifted by the slope it climbs (ridge lift), fading with height
    const T = this.terrain, e = 24; const gx = (T.heightAt(p.x + e, p.z) - T.heightAt(p.x - e, p.z)) / (2 * e), gz = (T.heightAt(p.x, p.z + e) - T.heightAt(p.x, p.z - e)) / (2 * e);
    const up = THREE.MathUtils.clamp(WIND * 1.25 * (gx * this.wdir.x + gz * this.wdir.z), -0.9, 2.6) * Math.exp(-Math.max(0, agl) / 75);
    const gust = Math.sin(this.ft * 0.9) * 0.25 + Math.sin(this.ft * 2.3 + 1) * 0.15;
    return out.copy(this.wdir).multiplyScalar(WIND * 0.5).setY(up + gust);   // a light breeze over the meadow, stronger where the slope lifts it
  }
  private forces(acc: THREE.Vector3) {
    const s = this.spec, w = this.wind(this.p, this.agl(), new THREE.Vector3()); const va = this.v.clone().sub(w), V = Math.max(0.5, va.length());
    const fwd = va.clone().divideScalar(V); const gam = Math.asin(THREE.MathUtils.clamp(fwd.y, -1, 1)); this.alpha = this.th - gam;
    if (!this.stalled && this.alpha > s.aStall) { this.stalled = true; this.dropDir = Math.random() < 0.5 ? -1 : 1; kick(0.35); }
    else if (this.stalled && this.alpha < s.aStall - 0.06) this.stalled = false;
    const CLmax = s.CLa * (s.aStall - A0); let CL = this.stalled ? CLmax * 0.5 : Math.max(-0.3, s.CLa * (this.alpha - A0));
    const area = s.S * (1 - 0.4 * this.cut);   // the burning wing loses area and, worse, its clean shape (drag)
    const h = Math.max(0.05, this.agl()) / (this.halfSpan * 2), ge = (16 * h) ** 2 / (1 + (16 * h) ** 2);   // ground effect on induced drag
    const CD = s.CD0 + s.k * CL * CL * ge + (this.stalled ? 0.3 : 0) + this.cut * 0.18; const q = 0.5 * RHO * V * V * area;
    const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0)); if (right.lengthSq() < 1e-6) right.set(1, 0, 0); right.normalize();
    const upP = new THREE.Vector3().crossVectors(right, fwd); const liftDir = upP.multiplyScalar(Math.cos(this.ph)).addScaledVector(right, Math.sin(this.ph));
    acc.copy(liftDir).multiplyScalar(q * CL / MASS).addScaledVector(fwd, -q * CD / MASS); acc.y -= G; return gam;
  }
  private dropDir = 1;
  agl() { return this.p.y - this.under - this.ground(this.p.x, this.p.z); }

  private fly(dt: number, dtReal: number, held: boolean) {
    const s = this.spec; this.ft += dt;
    // while time is held the machine hangs still and you turn her nose and wings by hand (the stall fix)
    if (held) { this.th += this.stick.y * 0.9 * dtReal; this.ph += this.stick.x * 1.1 * dtReal; this.ph = THREE.MathUtils.clamp(this.ph, -0.8, 0.8);
      this.th = THREE.MathUtils.clamp(this.th, -1.0, 0.9);  const va = this.v.clone().sub(this.wind(this.p, this.agl(), new THREE.Vector3())); this.alpha = this.th - Math.asin(THREE.MathUtils.clamp(va.y / Math.max(0.5, va.length()), -1, 1));
      if (this.stalled && this.alpha < s.aStall - 0.06) this.stalled = false; }
    const n = Math.min(12, Math.ceil(dt / (1 / 120))), h = dt / Math.max(1, n); const acc = new THREE.Vector3();
    for (let i = 0; i < n; i++) {
      const gam = this.forces(acc); this.v.addScaledVector(acc, h); this.p.addScaledVector(this.v, h);
      // pitch: the tail weathervanes the nose toward the commanded angle of attack; stalled, it answers slowly
      const pull = this.stick.y, aC = pull > 0 ? s.aTrim + pull * (s.aMax - s.aTrim) : s.aTrim + pull * (s.aTrim - s.aMin);
      const flare = this.agl() < 7 && !this.stalled && this.v.y < -1.5 ? 0.1 * (1 - this.agl() / 7) : 0;   // she flares a little by herself
      this.th += (gam + aC + flare - this.th) * (this.stalled ? s.kStall : s.kStab) * h;
      const phC = this.stick.x * 0.62; this.ph += (phC - this.ph) * s.kRoll * h + (this.stalled && this.design === 'daring' ? this.dropDir * 0.55 * h : 0);
      this.ph = THREE.MathUtils.clamp(this.ph, -1.0, 1.0);
      if (this.cutOn) { this.cut = Math.min(1, this.cut + h / s.cutTime); }
      if (this.contact()) return;
    }
    this.setCut(this.cut);
    // the Unturner: once she is well away from the ridge, the cut catches up with the machine
    if (!this.cutOn && this.ft > (this.design === 'daring' ? 15 : 12)) { this.cutOn = true; kick(0.55, 'rgba(255,130,40,.35)');
      dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: this.p.x, y: this.p.y, z: this.p.z } }));
      this.say('The wingtips! Something is unmaking her. Get her down to the meadow, fast. Hold stops it, for a while.', 4800, 'cut'); }
    if (this.stalled) this.say(this.design === 'daring' ? 'She\u2019s stalling! Hold time, push her nose down, then let go.' : 'Ease off. Let her nose come down.', 3000, 'stall' + Math.floor(this.ft / 8));
    if (this.cut > 0.55) this.say('Half the wing is gone. Down, now!', 2600, 'half');
    // snapshots for Rewind (world time)
    if ((this.snapT += dt) > 0.1) { this.snapT = 0; this.snaps.push({ p: this.p.clone(), v: this.v.clone(), th: this.th, ph: this.ph, cut: this.cut, t: this.ft, stalled: this.stalled }); if (this.snaps.length > 400) this.snaps.shift(); }
    if (this.cut >= 1) this.unmade();
    // keep her in the valley: past the edge the breeze turns her back (rarely reached)
    if (Math.hypot(this.p.x - this.M.x, this.p.z - this.M.z) > 1500) this.crash('She flew out of the valley.');
  }

  private contact() {
    const gy = this.ground(this.p.x, this.p.z), agl = this.p.y - this.under - gy;
    const tipLow = this.p.y - Math.abs(Math.sin(this.ph)) * this.halfSpan - 0.2 - gy;
    const T = this.terrain; const wood = Math.max(T.coverAt(this.p.x, this.p.z).woods, this.treeAt ? this.treeAt(this.p.x, this.p.z) : 0);
    if (wood > 0.4 && agl < 12 && this.ft > 2) { this.crash('Into the trees.'); return true; }
    if (agl > 0.05 && tipLow > 0) return false;
    if (this.ft < 2.5 && Math.hypot(this.p.x - this.C.x, this.p.z - this.C.z) < 80) { this.p.y = gy + this.under; this.v.y = Math.max(this.v.y, -1); this.ph *= 0.5; return false; }   // still running off the lip
    if (T.waterAt(this.p.x, this.p.z) > gy - 0.05) { this.crash('Into the river.'); return true; }
    const vs = -this.v.y, hs = Math.hypot(this.v.x, this.v.z);
    if (tipLow <= 0 && Math.abs(this.ph) > 0.3) { this.crash('A wingtip caught the ground.'); return true; }
    if (vs > 5.5 || hs > 21) { this.crash('Too hard. She broke.'); return true; }
    // touchdown: on the meadow it is a landing; anywhere else, the wrong place
    const dM = Math.hypot(this.p.x - this.M.x, this.p.z - this.M.z), n = T.normalAt(this.p.x, this.p.z);
    if (dM > LAND_R || n.y < 0.93) { this.crash(dM > LAND_R ? 'Down, but not in the meadow.' : 'Down on the slope.'); return true; }
    this.p.y = gy + this.under; this.v.y = 0; this.phase = 'roll'; kick(0.3); void audio.sfx('fs_grass', { gain: 0.8 }); return true;
  }
  private rollOut(dt: number) {
    const hv = new THREE.Vector3(this.v.x, 0, this.v.z), sp = hv.length(); const ns = Math.max(0, sp - dt * 3.2);
    if (sp > 1e-3) this.v.copy(hv.multiplyScalar(ns / sp)); this.p.addScaledVector(this.v, dt); this.p.y = this.ground(this.p.x, this.p.z) + this.under;
    this.ph += (0 - this.ph) * Math.min(1, dt * 3); this.th += (0.04 - this.th) * Math.min(1, dt * 2);
    if (ns < 0.2) { this.phase = 'landed'; this.landedAt = this.t; this.endT = 0; this.v.set(0, 0, 0); this.setCut(this.cut);
      kick(0.2, 'rgba(255,236,200,.25)');
      this.say(this.cut > 0.4 ? 'She flew. What\u2019s left of her flew. I will build her again, and better.' : 'She flew! Did you see her? She flew!', 5000, 'end'); }
  }
  private crash(why: string) {
    if (this.phase !== 'fly') return; this.phase = 'crash'; this.crashT = 0; this.crashes++; this.why = `${why} (${(-this.v.y).toFixed(1)} m/s down, ${Math.hypot(this.v.x, this.v.z).toFixed(1)} along)`; this.v.multiplyScalar(0.15);
    kick(0.9, 'rgba(255,240,220,.5)'); void audio.sfx('boom', { bus: 'power', gain: 0.6 });
    this.say(why + ' Again: I can turn this back.', 2400);
  }
  private unmade() {
    // the cut reached the struts: the machine is now what came before it, a folded paper toy the size of a man
    if (this.phase !== 'fly') return; this.crash('The cut took her. She is paper again.');
    void loadModel('paper_glider').then((m) => { if (this.phase !== 'crash') return; const g = new THREE.Group(); m.root.position.copy(m.box.getCenter(new THREE.Vector3())).negate();
      const inner = new THREE.Group(); inner.add(m.root); inner.rotation.y = Math.PI / 2; g.add(inner); g.scale.setScalar(30); g.position.copy(this.p); g.quaternion.copy(this.glider.quaternion);
      this.group.add(g); this.paper = g; this.glider.visible = false; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: this.p.x, y: this.p.y, z: this.p.z } })); }).catch(() => {});
  }
  private fallPaper(dt: number) { const g = this.paper!; g.position.y = Math.max(this.ground(g.position.x, g.position.z) + 0.6, g.position.y - dt * 4); this.p.y = g.position.y; g.rotation.z += dt * 1.3; g.rotation.x += dt * 0.6; }
  private startRewind() {
    // the last good moment: 3 s or more before the fall, flying clean, well above ground
    const end = this.snaps.length - 1; let to = 0;
    for (let i = end; i >= 0; i--) { const s = this.snaps[i]; if (this.ft - s.t >= 4 && !s.stalled && s.v.y > -4.5 && s.v.length() < 20 && s.p.y - this.ground(s.p.x, s.p.z) > 25 && s.cut < 0.7) { to = i; break; } }
    if (this.paper) { this.group.remove(this.paper); this.paper = null; } this.glider.visible = true;
    this.phase = 'rewind'; this.rw = { from: Math.max(0, end), to, k: 0 }; this.rewinds++; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'rewind' } }));
    void audio.sfx('power_release', { bus: 'power', gain: 0.6, rate: 0.7 });
  }
  private rewinding(dtReal: number) {
    const R = this.rw!; R.k = Math.min(1, R.k + dtReal / 1.3); const f = R.from + (R.to - R.from) * (1 - (1 - R.k) ** 2);
    const i = Math.floor(f), j = Math.min(this.snaps.length - 1, i + 1), u = f - i, a = this.snaps[i], b = this.snaps[j];
    if (!a) { this.resetToLaunch(); this.phase = 'launch'; this.t = 0; return; }
    this.p.lerpVectors(a.p, b.p, u); this.v.lerpVectors(a.v, b.v, u); this.th = a.th + (b.th - a.th) * u; this.ph = a.ph + (b.ph - a.ph) * u; this.setCut(a.cut + (b.cut - a.cut) * u);
    if (R.k >= 1) { const s = this.snaps[R.to]; this.snaps.length = R.to + 1; this.p.copy(s.p); this.v.copy(s.v); this.th = s.th; this.ph = s.ph; this.ft = s.t; this.stalled = false;
      // mercy: the cut gives back a little each time time is turned
      this.cut = Math.max(0, s.cut - 0.2); this.setCut(this.cut); this.phase = 'fly'; this.rw = null; this.hold = Math.max(this.hold, 3);
      this.say(this.cut > 0.3 ? 'Again. Nose down, straight for the meadow: speed beats the cut.' : 'Again. Gently, this time.', 3000); }
  }

  private pose() {
    // resting on a tip until the run starts, then level
    const lvT = this.phase === 'intro' || this.phase === 'choose' ? 0 : 1; this.lv += (lvT - this.lv) * Math.min(1, 0.05 + (this.phase === 'launch' ? 0.08 : 1));
    this.level.rotation.z = this.lv * this.levelAng; this.under = this.underRest + (this.underFly - this.underRest) * this.lv;
    const va = this.v.lengthSq() > 0.01 ? this.v : new THREE.Vector3(-Math.sin(this.yaw0), 0, -Math.cos(this.yaw0));
    const yaw = Math.atan2(-va.x, -va.z); this.glider.position.copy(this.p); this.glider.rotation.set(this.th, yaw, -this.ph, 'YXZ');
    this.glider.updateMatrixWorld(true);
    // the unmaking front's frame: the span axis and the middle of the wing in world space
    this.cutU.uC.value.copy(this.p); this.cutU.uAx.value.set(1, 0, 0).applyQuaternion(this.glider.quaternion); this.cutU.uHalf.value = this.halfSpan;
    this.eye.copy(this.camPos.lengthSq() > 0 ? this.camPos : this.p);
  }

  private embersUpdate(dt: number) {
    // a trail of embers streaming off the burning front: born hot amber at the wing's ragged edge, left behind in the
    // airflow (they keep less of her speed), cooling to red and fading; colours display-relative, never past orange
    if (!this.embers) return; const geo = this.embers.geometry, pos = geo.attributes.position as THREE.BufferAttribute, col = geo.attributes.color as THREE.BufferAttribute; const k = this.cutU.uCut.value, LIFE = 1.5;
    if (k > 0.001 && this.phase === 'fly' && dt > 0) { const ax = this.cutU.uAx.value; const n = Math.min(14, Math.ceil(dt * 150)); for (let s = 0; s < n; s++) { const i = this.emberI++ % this.emberAge.length; const side = s % 2 ? 1 : -1;
      const at = this.p.clone().addScaledVector(ax, side * this.halfSpan * (1 - k) * (0.93 + Math.random() * 0.09)).add(new THREE.Vector3((Math.random() - 0.5) * 0.9, (Math.random() - 0.5) * 0.2, (Math.random() - 0.5) * 0.9)).addScaledVector(this.v, -Math.random() * dt);
      pos.setXYZ(i, at.x, at.y, at.z); this.emberAge[i] = Math.random() * 0.2; this.emberVel[i].copy(this.v).multiplyScalar(0.45 + Math.random() * 0.3).addScaledVector(ax, side * Math.random() * 1.2).add(new THREE.Vector3((Math.random() - 0.5) * 1.4, 0.4 + Math.random() * 1.2, (Math.random() - 0.5) * 1.4)); } }
    const e = Math.pow(2, -this.ev()); const tp = this.trails!.geometry.attributes.position as THREE.BufferAttribute, tc = this.trails!.geometry.attributes.color as THREE.BufferAttribute;
    for (let i = 0; i < this.emberAge.length; i++) { this.emberAge[i] += dt; const u = this.emberAge[i] / LIFE; if (u >= 1) { pos.setXYZ(i, 0, -1e4, 0); tp.setXYZ(i * 2, 0, -1e4, 0); tp.setXYZ(i * 2 + 1, 0, -1e4, 0); continue; }
      const vl = this.emberVel[i]; vl.y += dt * 0.6; vl.multiplyScalar(1 - dt * 0.5);
      const x = pos.getX(i) + vl.x * dt, y = pos.getY(i) + vl.y * dt, z = pos.getZ(i) + vl.z * dt; pos.setXYZ(i, x, y, z);
      // cooling: hot amber-orange at birth, through orange to a dull red; display-relative, red channel kept under ~0.9
      // (no white at any exposure), a fast flicker; the streak runs back along its motion against the glider
      const b = (1 - u) ** 1.3 * e * (0.7 + Math.random() * 0.45); const r = 0.85 * b, g = (0.4 * (1 - u) ** 1.5 + 0.04) * b, bl = 0.03 * (1 - u) * b;   // dimmer than one spark could be: they pile up at the front (additive), and a pile must stay orange
      col.setXYZ(i, r, g, bl); const L = 0.09; tp.setXYZ(i * 2, x, y, z); tp.setXYZ(i * 2 + 1, x - (vl.x - this.v.x) * L, y - (vl.y - this.v.y) * L, z - (vl.z - this.v.z) * L);
      tc.setXYZ(i * 2, r * 0.8, g * 0.8, bl * 0.8); tc.setXYZ(i * 2 + 1, 0, 0, 0); }
    pos.needsUpdate = true; col.needsUpdate = true; tp.needsUpdate = true; tc.needsUpdate = true;
  }

  // ------------------------------------------------------------------ the camera (world.ts hands the view over to it)
  place(camera: THREE.PerspectiveCamera) {
    this.camera = camera; const a = innerWidth / innerHeight, portrait = a < 0.8;
    const fovT = portrait ? (this.phase === 'intro' || this.phase === 'choose' || this.phase === 'landed' || this.phase === 'done' ? 66 : 58) : 52; this.fovS = this.fovS ? this.fovS + (fovT - this.fovS) * Math.min(1, Math.min(0.1, (performance.now() - (this.lastNow || performance.now())) / 1000) * 1.5) : fovT; camera.fov = this.fovS; camera.aspect = a; camera.near = 0.3; camera.updateProjectionMatrix();
    const dtR = Math.min(0.1, (performance.now() - (this.lastNow || performance.now())) / 1000); this.lastNow = performance.now();
    const f0 = new THREE.Vector3(-Math.sin(this.yaw0), 0, -Math.cos(this.yaw0)); let want: THREE.Vector3, at: THREE.Vector3, k = 3.2, rollT = 0;
    if (this.phase === 'intro' || this.phase === 'choose') {
      // a slow crane round the machine on the lip, the valley and river opening up behind her
      const an = -0.62 + Math.min(1, this.t / 16) * 0.42; const r = portrait ? 16 : 13;
      const dir = f0.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI + an);
      want = this.p.clone().addScaledVector(dir, r); want.y = Math.max(this.p.y + 5.5, this.ground(want.x, want.z) + 2.5);
      at = this.p.clone().addScaledVector(f0, 3.5); at.y -= 1.6; k = this.camInit ? 2 : 1e3;
    } else if (this.phase === 'landed' || this.phase === 'done') {
      // she has stopped: swing round to her side, low, the valley and the crest she came from behind her
      const back = Math.atan2(this.C.x - this.p.x, this.C.z - this.p.z), an = back + 1.1 - Math.min(1, (this.t - this.landedAt) / 6) * 0.45;
      const dir = new THREE.Vector3(Math.sin(an), 0, Math.cos(an)); const r = portrait ? 15 : 12;
      want = this.p.clone().addScaledVector(dir, r); want.y = Math.max(this.p.y + 2.2, this.ground(want.x, want.z) + 1.7); at = this.p.clone().add(new THREE.Vector3(0, 1.2, 0)); k = 0.9;
    } else {
      // chase: behind and a little above, on the line of flight, leaning into her bank
      const hv = new THREE.Vector3(this.v.x, 0, this.v.z); if (hv.lengthSq() > 0.5) { const hd = Math.atan2(-hv.x, -hv.z); let d = hd - this.head; d = Math.atan2(Math.sin(d), Math.cos(d)); this.head += d * Math.min(1, dtR * 2.5); }
      else this.head = this.yaw0;
      if (!this.camInit || this.phase === 'launch' && this.t < 0.05) this.head = this.yaw0;
      const fw = new THREE.Vector3(-Math.sin(this.head), 0, -Math.cos(this.head)), rt = new THREE.Vector3(-fw.z, 0, fw.x);
      // portrait: a low three-quarter chase, far enough back that her wingspan fills about two thirds of the width (the
      // near wing larger, the far one receding), her below the middle so the land she flies into fills the frame above
      const tanH = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * a, span = this.halfSpan * 2;
      const D = portrait ? THREE.MathUtils.clamp(span / (0.72 * 2 * tanH), 12, 30) * (this.cutOn ? 0.92 : 1) : 13.5 - (this.cutOn ? 2 : 0);
      const H = portrait ? D * (0.22 + THREE.MathUtils.clamp(-this.th, 0, 0.35) * 0.6) : 5.6, side = portrait ? D * 0.1 : 0;   // diving: the camera rises with her pitch so the wing shows its face, not its edge
      want = this.p.clone().addScaledVector(fw, -D).addScaledVector(rt, side); want.y += H + (this.phase === 'crash' ? 4 : 0); want.y = Math.max(want.y, this.ground(want.x, want.z) + 1.8);
      at = portrait ? this.p.clone().addScaledVector(fw, D * 0.9).addScaledVector(rt, -side * 0.3) : this.p.clone().addScaledVector(fw, 9);
      at.y += (portrait ? D * 0.16 : 0.6) + Math.min(0, this.v.y) * 0.4; k = this.phase === 'rewind' ? 8 : 3.5; rollT = this.ph * 0.35;
    }
    if (!this.camInit) { this.camPos.copy(want); this.camLook.copy(at); this.camInit = true; }
    const s = 1 - Math.exp(-dtR * k); this.camPos.lerp(want, s); this.camLook.lerp(at, Math.min(1, s * 1.5)); this.roll += (rollT - this.roll) * Math.min(1, dtR * 3);
    camera.position.copy(this.camPos); camera.up.set(0, 1, 0); camera.lookAt(this.camLook); camera.rotateZ(-this.roll);
    this.eye.copy(this.camPos);
  }
  private lastNow = 0; private fovS = 0; private wasHolding = false; private holdBtn: HTMLButtonElement | null | undefined;

  // ------------------------------------------------------------------ HUD
  private hudUpdate(e: number, held: boolean, dtReal: number) {
    // captions: one at a time, each for its time
    if (performance.now() > this.capUntil) { const n = this.capQ.shift(); if (n) { this.capT.textContent = n.text; this.cap.style.opacity = this.shot ? '0' : '1'; this.capUntil = performance.now() + n.ms; } else this.cap.style.opacity = '0'; }
    const flying = this.phase === 'fly' || this.phase === 'launch' || this.phase === 'crash' || this.phase === 'rewind' || this.phase === 'roll';
    const step = this.phase === 'intro' || this.phase === 'choose' ? 0 : this.phase === 'landed' || this.phase === 'done' ? 3 : 1;
    const dM = Math.hypot(this.p.x - this.M.x, this.p.z - this.M.z);
    const key = `${step}${this.design}`;
    if (key !== this.hudKey) { this.hudKey = key; const mk = (i: number, t: string) => `${step > i ? '\u25c6' : '\u25c7'} ${t}`;
      this.hud.innerHTML = 'THE UNBUILT MACHINE<br>' + [mk(0, this.design ? `${this.design === 'daring' ? 'the daring' : 'the safe'} design` : 'choose her design'), mk(1, 'fly her off the ridge'), mk(2, 'land in the meadow by the river')].join('<br>'); }
    // the meadow pin (edge arrow when off screen)
    if (this.camera && flying && this.phase !== 'roll') { const p = this.M.clone().setY(this.M.y + 6).project(this.camera); const behind = p.z > 1; const sx = behind ? -Math.sign(p.x || 1) : p.x;
      const edge = behind || Math.abs(sx) > 0.8 || p.y > 0.8 || p.y < -0.7; const cx = THREE.MathUtils.clamp(sx, -0.8, 0.8), cy = THREE.MathUtils.clamp(behind ? -0.2 : p.y, -0.55, 0.62);
      this.pin.style.display = 'block'; this.pin.style.left = `${(cx * 0.5 + 0.5) * innerWidth}px`; this.pin.style.top = `${(-cy * 0.5 + 0.5) * innerHeight}px`;
      (this.pin.firstChild as HTMLElement).innerHTML = `${edge && sx < 0 ? '\u2039 ' : ''}MEADOW${edge && sx > 0 ? ' \u203a' : ''}<br><span style="font-weight:500;letter-spacing:.06em;opacity:.85">${Math.round(dM / 10) * 10} m</span>`; }
    else this.pin.style.display = 'none';
    // wing left, once the cut is on
    this.bar.style.display = this.cutOn && flying && !this.shot ? 'block' : 'none'; this.barFill.style.width = `${Math.round((1 - this.cut) * 100)}%`;
    if (this.cutOn && flying) { this.bar.title = 'wing'; }
    // stall / hold coaching
    let w = ''; if (this.phase === 'fly') { if (this.stalled && held) w = 'PUSH THE NOSE DOWN\nthen let go'; else if (this.stalled) w = this.design === 'daring' ? 'STALL\nhold time \u00b7 nose down' : 'STALL\nnose down';
      else if (held) w = 'TIME HELD\nlet go to fly'; else if (this.agl() < 9 && this.v.y < -2.6) w = 'PULL UP GENTLY'; else if (this.agl() < 12 && Math.abs(this.ph) > 0.2) w = 'LEVEL THE WINGS'; }
    else if (this.phase === 'rewind') w = 'REWIND';
    this.warn.textContent = w; this.warn.style.opacity = w && !this.shot ? '1' : '0';
    this.warn.style.color = w === 'REWIND' || w.startsWith('TIME') ? '#cfe6ff' : '#ffd2a0'; this.warn.style.textShadow = w === 'REWIND' || w.startsWith('TIME') ? '0 0 14px #38f, 0 1px 3px #000' : '0 0 14px #c40, 0 1px 3px #000';
    this.ring.style.display = this.phase === 'fly' && !this.shot ? 'block' : 'none';
    this.arc.setAttribute('stroke-dashoffset', String(2 * Math.PI * 40 * (1 - this.hold / HOLD_MAX))); this.arc.setAttribute('stroke', this.hold < 1.5 ? '#ff9a6a' : '#9fd3ff');
    const coach = this.phase === 'fly' && this.ft < 7 ? (matchMedia('(pointer: coarse)').matches ? 'Drag to steer \u00b7 drag down to lift her nose' : 'Arrows / WASD: \u2190 \u2192 bank, \u2193 nose up, \u2191 nose down \u00b7 Space holds time') : '';
    if (this.coach.textContent !== coach) this.coach.textContent = coach; this.coach.style.opacity = coach && !this.shot ? '1' : '0';
    void e; void dtReal;
  }

  /** test hooks */
  get state() { return { phase: this.phase, design: this.design, agl: +this.agl().toFixed(1), speed: +this.v.length().toFixed(1), alpha: +(this.alpha * 57.3).toFixed(1), stalled: this.stalled, cut: +this.cut.toFixed(2), hold: +this.hold.toFixed(1), toMeadow: Math.round(Math.hypot(this.p.x - this.M.x, this.p.z - this.M.z)), rewinds: this.rewinds, why: this.why, ft: +this.ft.toFixed(1), p: this.p.toArray().map(Math.round) }; }
}
