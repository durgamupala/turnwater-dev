import { kick } from '../juice';
import * as THREE from 'three';
import type { Model } from '../assets';
import type { Terrain } from '../world/terrain';
import type { TimePowers } from '../opening/uninvent';
import type { Camp } from '../world/camp';
import { CAMP } from '../world/camp';

// Chapter 5 "The Forgetting" (launch cut of the beat sheet's 25 minutes). The Unturner starts cutting memory: the band's
// things fade out of the camp as the people who made them forget how. He stands outside time, so Hold only SLOWS the
// cut; while time is held, a tap on a fading thing (or its pin) keeps it. Three waves, faster and wider each time, then the
// beat sheet's choice: one last cut takes two things at once and only one can be kept, the knapping stones (how to
// make blades) or the bone flute (the band's songs). Everything shown is the camp's own frozen pipeline models (camp.ts);
// the fade is a shader on their own materials (no new art), the dust is points.
type Item = { id: string; m: Model; name: string; u: { cut: { value: number }; edge: { value: THREE.Color } }; state: 'idle' | 'fading' | 'kept' | 'lost';
  speed: number; restore: number; pts: Float32Array; th: Float32Array; pin: HTMLDivElement; top: number; centre: THREE.Vector3 };
const NAMES: Record<string, string> = { drying_rack_fish: 'FISH RACK', windbreak_hide: 'WINDBREAK', quern: 'GRINDING STONE', hide_tent: 'TENT', hand_axe: 'HAND AXE',
  water_skin: 'WATER SKIN', knapping_kit: 'KNAPPING STONES', bone_flute: 'BONE FLUTE' };
const WAVES: { ids: string[]; secs: number }[] = [
  { ids: ['drying_rack_fish'], secs: 8 },
  { ids: ['windbreak_hide', 'quern'], secs: 7 },
  { ids: ['hide_tent', 'hand_axe', 'water_skin'], secs: 6.5 },
  { ids: ['knapping_kit', 'bone_flute'], secs: 10 },   // the choice: keep one
];
const HELD_SLOW = 0.14;   // Hold slows the Unturner's cut to this fraction (he is outside time)
const RESTORE_S = 1.4;

// "hash without sine" (Dave Hoskins), the same in GLSL and JS so the dust leaves from the edge the shader is eating
const fr = (x: number) => x - Math.floor(x);
function hash3(x: number, y: number, z: number) { let a = fr(x * 0.1031), b = fr(y * 0.1031), c = fr(z * 0.1031); const d = a * (c + 31.32) + b * (b + 31.32) + c * (a + 31.32); a += d; b += d; c += d; return fr((a + b) * c); }
function vnoise(x: number, y: number, z: number) { const ix = Math.floor(x), iy = Math.floor(y), iz = Math.floor(z), fx = x - ix, fy = y - iy, fz = z - iz;
  const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy), sz = fz * fz * (3 - 2 * fz); const L = (a: number, b: number, t: number) => a + (b - a) * t;
  const h = (i: number, j: number, k: number) => hash3(ix + i, iy + j, iz + k);
  return L(L(L(h(0, 0, 0), h(1, 0, 0), sx), L(h(0, 1, 0), h(1, 1, 0), sx), sy), L(L(h(0, 0, 1), h(1, 0, 1), sx), L(h(0, 1, 1), h(1, 1, 1), sx), sy), sz); }
const GLSL_NOISE = `
float twHs(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float twN(vec3 x){ vec3 i = floor(x), f = fract(x), s = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(twHs(i), twHs(i + vec3(1,0,0)), s.x), mix(twHs(i + vec3(0,1,0)), twHs(i + vec3(1,1,0)), s.x), s.y),
             mix(mix(twHs(i + vec3(0,0,1)), twHs(i + vec3(1,0,1)), s.x), mix(twHs(i + vec3(0,1,1)), twHs(i + vec3(1,1,1)), s.x), s.y), s.z); }`;
/** 0..1, the cut value at which this point goes: top first, broken up by noise (scale = the thing's size) */
const keep = (lx: number, ly: number, lz: number, h: number, f: number) => 1 - (0.5 * vnoise(lx * f, ly * f, lz * f) + 0.5 * Math.min(1, Math.max(0, ly / h)));

/** dust: soft points that drift up and fade (display-relative colour) */
export class Dust {
  N = 2400; pos = new Float32Array(this.N * 3); vel = new Float32Array(this.N * 3); life = new Float32Array(this.N); col = new Float32Array(this.N * 3); next = 0;
  geo = new THREE.BufferGeometry(); mat: THREE.ShaderMaterial; points: THREE.Points;
  constructor() {
    this.geo.setAttribute('position', new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage));
    this.geo.setAttribute('life', new THREE.BufferAttribute(this.life, 1).setUsage(THREE.DynamicDrawUsage));
    this.geo.setAttribute('tint', new THREE.BufferAttribute(this.col, 3).setUsage(THREE.DynamicDrawUsage));
    this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { e: { value: 1 }, px: { value: 600 } },
      vertexShader: `attribute float life; attribute vec3 tint; varying float vL; varying vec3 vC; uniform float px;
        void main(){ vL = life; vC = tint; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = life > 0.0 ? clamp(px * 0.016 / -mv.z, 1.5, 16.0) : 0.0; }`,
      fragmentShader: `varying float vL; varying vec3 vC; uniform float e;
        void main(){ if (vL <= 0.0) discard; vec2 d = gl_PointCoord - 0.5; float r = dot(d, d) * 4.0; if (r > 1.0) discard;
          float a = (1.0 - r) * (1.0 - r) * min(1.0, vL * 1.6); gl_FragColor = vec4(vC * e * a, 1.0); }` });
    this.points = new THREE.Points(this.geo, this.mat); this.points.frustumCulled = false; this.points.renderOrder = 3;
  }
  emit(p: THREE.Vector3, c: THREE.Color, up = 1) { const i = this.next; this.next = (this.next + 1) % this.N; const r = () => Math.random() - 0.5;
    this.pos.set([p.x, p.y, p.z], i * 3); this.vel.set([r() * 0.3, (0.25 + Math.random() * 0.55) * up, r() * 0.3], i * 3); this.life[i] = 1.6 + Math.random() * 1.4; this.col.set([c.r, c.g, c.b], i * 3); }
  update(dt: number, t: number) { for (let i = 0; i < this.N; i++) { if (this.life[i] <= 0) continue; this.life[i] -= dt; const k = i * 3;
      // a slow drift toward the river (the valley's evening air), with a small curl so the dust doesn't rise in straight lines
      this.vel[k] += (Math.sin(t * 1.3 + i) * 0.25 - 0.08) * dt; this.vel[k + 2] += Math.cos(t * 1.1 + i * 0.7) * 0.25 * dt;
      this.pos[k] += this.vel[k] * dt; this.pos[k + 1] += this.vel[k + 1] * dt; this.pos[k + 2] += this.vel[k + 2] * dt; }
    (this.geo.attributes.position as THREE.BufferAttribute).needsUpdate = true; (this.geo.attributes.life as THREE.BufferAttribute).needsUpdate = true; (this.geo.attributes.tint as THREE.BufferAttribute).needsUpdate = true; }
}

/** Make a frozen model fadeable: its own materials (cloned) discard below the cut, grey toward it and glow on the edge (edge
 *  colour display-relative x twE = 2^-ev, set each frame through root.userData.twE). Also returns surface points + the cut value
 *  each goes at, so dust can leave from the edge the shader is eating. Used by ch5 (forgetting) and ch6 (building in). */
export function makeFade(m: Model, edge: THREE.Color) {
    const u = { cut: { value: 0 }, edge: { value: edge.clone() } };
    const box = new THREE.Box3().setFromObject(m.root), centre = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3());
    const h = Math.max(0.05, size.y), f = 6 / Math.max(0.3, Math.max(size.x, size.y, size.z)) * 1.5, base = new THREE.Vector3(centre.x, box.min.y, centre.z);
    const ub = { twCut: u.cut, twEdge: u.edge, twBase: { value: base }, twH: { value: h }, twF: { value: f }, twE: { value: 1 } };
    const swap = (mt: THREE.Material) => { const n = mt.clone() as THREE.MeshStandardMaterial;
      n.onBeforeCompile = (s) => { Object.assign(s.uniforms, ub);
        s.vertexShader = 'varying vec3 twW;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n twW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
        s.fragmentShader = 'varying vec3 twW; uniform float twCut, twH, twF, twE; uniform vec3 twEdge, twBase;\n' + GLSL_NOISE + '\n' + s.fragmentShader
          .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
            vec3 twL = twW - twBase; float twK = 1.0 - (0.5 * twN(twL * twF) + 0.5 * clamp(twL.y / twH, 0.0, 1.0));
            float twC = twCut * 1.06 - 0.02; if (twK < twC) discard; float twEd = twCut > 0.0 ? 1.0 - smoothstep(0.0, 0.03, twK - twC) : 0.0;`)
          .replace('#include <color_fragment>', `#include <color_fragment>
            float twG = twCut > 0.0 ? 1.0 - smoothstep(0.0, 0.2, twK - twC) : 0.0; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11))) * vec3(0.75, 0.85, 1.1), twG * 0.85);`)
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += twEdge * twE * twEd * twEd * 0.3;'); };
      n.customProgramCacheKey = () => 'twForget' + mt.uuid; return n; };
    m.root.traverse((o) => { const me = o as THREE.Mesh; if (!me.isMesh) return; me.material = Array.isArray(me.material) ? me.material.map(swap) : swap(me.material); });
    (m.root.userData as any).twE = ub.twE;
    // points on the surface (vertices, world space) with the cut value each one goes at, for the dust
    const P: number[] = [], T: number[] = [], v = new THREE.Vector3(); m.root.updateMatrixWorld(true);
    m.root.traverse((o) => { const me = o as THREE.Mesh; if (!me.isMesh || (o.parent as THREE.LOD)?.isLOD && (o.parent as THREE.LOD).levels[0]?.object !== o) return;
      const pa = me.geometry.attributes.position; const step = Math.max(1, Math.floor(pa.count / 900));
      for (let i = 0; i < pa.count; i += step) { v.fromBufferAttribute(pa, i).applyMatrix4(me.matrixWorld); P.push(v.x, v.y, v.z); T.push(keep(v.x - base.x, v.y - base.y, v.z - base.z, h, f)); } });
    return { u, pts: new Float32Array(P), th: new Float32Array(T), top: box.max.y + 0.25, centre, E: ub.twE };
}

const COLD = new THREE.Color(0.08, 0.35, 1.8), WARM = new THREE.Color(1.8, 0.75, 0.12), DUST = new THREE.Color(0.06, 0.13, 0.42), GOLD = new THREE.Color(0.22, 0.14, 0.05);

export class ForgettingChapter {
  /** for 1.6 s after a wave starts the view turns toward the first fading thing (world.ts) */
  lookAt: THREE.Vector3 | null = null; lookT = 0;
  group = new THREE.Group(); items: Item[] = []; wave = -1; choice: string | null = null; camera: THREE.Camera | null = null; done = false;
  private dust = new Dust(); private cold = new THREE.PointLight(0x9cc0ff, 0, 9, 2); private t = 0; private gap = 2.2; private endT = -1;
  private hud = document.createElement('div'); private hudKey = ''; private msg = document.createElement('div'); private msgT = 0;
  constructor(private terrain: Terrain, public powers: TimePowers, private ev: () => number) {}

  static async load(terrain: Terrain, powers: TimePowers, ev: () => number, camp: Camp) {
    const c = new ForgettingChapter(terrain, powers, ev);
    const want = new Set(WAVES.flatMap((w) => w.ids)); const tents: Model[] = [];
    for (const m of camp.models) if (want.has(m.id)) { if (m.id === 'hide_tent') { tents.push(m); continue; } if (!c.items.some((i) => i.id === m.id)) c.items.push(c.prep(m)); }
    // the tent that fades is the one nearest the knapping place side (the middle of the arc), so it reads from the hearth
    if (tents.length) c.items.push(c.prep(tents[Math.min(1, tents.length - 1)]));
    c.group.add(c.dust.points, c.cold);
    const css = (el: HTMLElement, s: Partial<CSSStyleDeclaration>) => Object.assign(el.style, s);
    css(c.hud, { position: 'fixed', left: '16px', top: 'calc(env(safe-area-inset-top) + 14px)', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6' });
    css(c.msg, { position: 'fixed', left: '6%', right: '6%', top: 'max(19%, calc(env(safe-area-inset-top) + 128px))', textAlign: 'center', color: '#dce8ff', font: '600 19px system-ui', letterSpacing: '.09em', textShadow: '0 0 14px #36a, 0 1px 4px #000', pointerEvents: 'none', opacity: '0', transition: 'opacity .5s', zIndex: '5' });
    document.body.append(c.hud, c.msg);
    const q = new URLSearchParams(location.search); if (q.has('wave')) { c.wave = Number(q.get('wave')) - 1; c.gap = 0.2; }
    return c;
  }
  /** the fade lives in the thing's own materials (cloned, so the camp's other copies stay whole) */
  private prep(m: Model): Item {
    const { u, pts: P, th: T, top, centre } = makeFade(m, COLD);
    const pin = document.createElement('div'); pin.textContent = NAMES[m.id] ?? m.id.toUpperCase();
    Object.assign(pin.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#dce8ff', font: '600 13px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000, 0 0 12px #48f',
      zIndex: '5', whiteSpace: 'nowrap', touchAction: 'none', padding: '10px 10px 16px', display: 'none' });
    const it: Item = { id: m.id, m, name: NAMES[m.id] ?? m.id, u, state: 'idle', speed: 0, restore: 0, pts: P, th: T, pin, top, centre };
    pin.addEventListener('pointerdown', (e) => { e.stopPropagation(); this.tryKeep(it); });
    document.body.appendChild(pin); return it;
  }
  private say(s: string, secs = 2.8) { this.msg.textContent = s; this.msg.style.opacity = '1'; this.msgT = secs; }
  get held() { return this.powers.scale < 0.3; }
  get final() { return this.wave === WAVES.length - 1; }
  /** a tap on the screen: keep the fading thing nearest the ray */
  pick(ray: THREE.Ray) { let best: Item | null = null, bd = 1e9;
    for (const it of this.items) { if (it.state !== 'fading') continue; const d = ray.distanceToPoint(it.centre), lim = Math.max(1.2, it.centre.distanceTo(ray.origin) * 0.09); if (d < lim && d < bd) { bd = d; best = it; } }
    if (best) this.tryKeep(best); return !!best; }
  tryKeep(it: Item) {
    if (it.state !== 'fading' || this.done) return;
    if (!this.held) { this.say('HOLD TIME FIRST. ONLY HELD TIME REACHES A MEMORY', 2.2); return; }
    it.state = 'kept'; it.restore = it.u.cut.value; it.u.edge.value.copy(WARM); kick(0.35, 'rgba(255,214,140,.55)');
    dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'memory_kept', x: it.centre.x, y: it.centre.y, z: it.centre.z } }));
    if (this.final) { this.choice = it.id === 'knapping_kit' ? 'blades' : 'songs';
      for (const o of this.items) if (o !== it && o.state === 'fading') o.speed *= 5;   // the other goes, fast
      this.say(it.id === 'knapping_kit' ? 'THE KNAPPING STONES STAY. THE SONGS GO' : 'THE FLUTE STAYS. HOW TO MAKE BLADES GOES', 3.6); }
    else this.say(`${it.name} REMEMBERED`, 1.8);
  }
  private startWave() {
    this.wave++; const w = WAVES[this.wave];
    for (const id of w.ids) { const it = this.items.find((i) => i.id === id && i.state === 'idle'); if (!it) continue;
      it.state = 'fading'; it.speed = 1 / w.secs; it.u.edge.value.copy(COLD); it.m.root.traverse((o) => { o.castShadow = false; }); }
    const first = this.items.find((i) => i.state === 'fading'); if (first) { this.lookAt = first.centre; this.lookT = 1.6; }
    kick(0.25, 'rgba(150,190,255,.35)');
    dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'forget_wave', wave: this.wave } }));
    this.say(this.final ? 'ONE LAST CUT TAKES TWO. YOU CAN KEEP ONLY ONE' : this.wave === 0 ? 'THE FISH RACK IS BEING FORGOTTEN. HOLD TIME' : this.wave === 1 ? 'TWO AT ONCE. LOOK AROUND' : 'THREE. HE IS FASTER NOW', this.final ? 4 : 2.6);
  }
  get kept() { return this.items.filter((i) => i.state === 'kept' && !WAVES[WAVES.length - 1].ids.includes(i.id)).length; }
  get lost() { return this.items.filter((i) => i.state === 'lost').length; }

  update(dt: number, dtReal: number) {
    this.t += dtReal; const e = Math.pow(2, -this.ev()), slow = HELD_SLOW + (1 - HELD_SLOW) * this.powers.scale;
    if (this.msgT > 0 && (this.msgT -= dtReal) <= 0) this.msg.style.opacity = '0';
    const live = this.items.filter((i) => i.state === 'fading');
    // waves: the next one starts a breath after the last thing of this one is kept or gone
    if (!this.done && !live.length && !this.items.some((i) => i.state === 'kept' && i.restore > 0)) {
      if (this.wave >= WAVES.length - 1) { if (this.endT < 0) { this.endT = 0; this.done = true; } }
      else if ((this.gap -= dtReal) <= 0) { this.gap = 2.6; this.startWave(); } }
    if (this.endT >= 0 && this.endT < 1e8 && (this.endT += dtReal) > 4.5) { this.endT = 1e9;
      const out = `${this.choice ?? 'none'}-${this.kept}`; dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'ch5', outcome: out } })); }
    for (const it of this.items) {
      const E = (it.m.root.userData as any).twE as { value: number }; E.value = e;
      if (it.state === 'fading') { const before = it.u.cut.value; it.u.cut.value = Math.min(1, before + it.speed * slow * dtReal);
        // dust from the edge the shader is eating right now (same noise): one point per crossing vertex, at most 40 a frame
        let n = 0; for (let k = 0; k < it.th.length && n < 90; k++) { const th = it.th[k]; if (th >= before * 1.06 - 0.02 && th < it.u.cut.value * 1.06 - 0.02) { this.dust.emit(new THREE.Vector3(it.pts[k * 3], it.pts[k * 3 + 1], it.pts[k * 3 + 2]), DUST); n++; } }
        if (it.u.cut.value >= 1) { it.state = 'lost'; it.m.root.visible = false; kick(0.4, 'rgba(90,120,200,.35)'); this.say(`${it.name}: FORGOTTEN`, 2); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'memory_lost' } })); } }
      else if (it.state === 'kept' && it.restore > 0) {   // the kept thing grows back from where the cut had reached, warm edge
        it.restore = Math.max(0, it.restore - dtReal / RESTORE_S); it.u.cut.value = it.restore;
        if (Math.random() < 0.6) for (let j = 0; j < 6; j++) { const k = Math.floor(Math.random() * (it.th.length)); this.dust.emit(new THREE.Vector3(it.pts[k * 3], it.pts[k * 3 + 1], it.pts[k * 3 + 2]), GOLD, 0.5); }
        if (it.restore <= 0) it.m.root.traverse((o) => { o.castShadow = true; }); }
    }
    this.dust.update(dt + dtReal * 0.15, this.t); this.dust.mat.uniforms.e.value = e; this.dust.mat.uniforms.px.value = innerHeight * (window.devicePixelRatio || 1);
    // the Unturner's cold light leans over the first fading thing
    const f = live[0]; this.cold.intensity = f ? (1 + Math.sin(this.t * 7) * 0.35) * e * 1.2 : 0; if (f) this.cold.position.copy(f.centre).add(new THREE.Vector3(0, 0.4, 0));
    // pins: every fading thing, edge arrows when off screen; tap a pin to keep it
    if (this.camera) for (const it of this.items) { const pin = it.pin; if (it.state !== 'fading') { pin.style.display = 'none'; continue; }
      const p = new THREE.Vector3(it.centre.x, it.top, it.centre.z).project(this.camera); const behind = p.z > 1, sx = behind ? -Math.sign(p.x || 1) : p.x, edge = behind || Math.abs(sx) > 0.8;
      const cx = THREE.MathUtils.clamp(sx, -0.8, 0.8), cy = THREE.MathUtils.clamp(behind ? 0 : p.y, -0.55, 0.6);
      pin.style.display = 'block'; pin.textContent = edge ? (sx < 0 ? '‹ ' : '') + it.name + (sx > 0 ? ' ›' : '') : it.name;
      const hw = pin.offsetWidth / 2 + 6; pin.style.left = `${THREE.MathUtils.clamp((cx * 0.5 + 0.5) * innerWidth, hw, innerWidth - hw)}px`; pin.style.top = `${(-cy * 0.5 + 0.5) * innerHeight}px`;
      const a = 1 - it.u.cut.value; pin.style.color = this.held ? '#ffe2a8' : `rgba(220,232,255,${0.55 + 0.45 * a})`; }
    // pins never overlap: one that would sit on an earlier one steps down a line (they are tap targets)
    { const placed: [number, number, number][] = []; for (const it of this.items) { const pin = it.pin; if (pin.style.display === 'none') continue; const x = parseFloat(pin.style.left), w = pin.offsetWidth; let y = parseFloat(pin.style.top);
      for (let k = 0; k < 5 && placed.some(([px, py, pw]) => Math.abs(px - x) < (pw + w) / 2 + 4 && Math.abs(py - y) < 36); k++) y += 38; pin.style.top = `${y}px`; placed.push([x, y, w]); } }
    if (this.lookT > 0) this.lookT -= dtReal;
    const step = this.done ? 3 : this.final ? 2 : this.wave >= 0 ? 1 : 0, key = `${step}${this.held ? 'h' : ''}${this.kept}${this.lost}${this.choice}`;
    if (key !== this.hudKey) { this.hudKey = key; const mk = (i: number, s: string) => `${step > i ? '◆' : '◇'} ${s}`;
      this.hud.innerHTML = 'THE FORGETTING<br>' + [mk(0, 'hold time when something fades'), mk(1, 'tap it to keep it'), mk(2, 'the last cut: keep blades or songs')].join('<br>')
        + `<br><span style="opacity:.92;font-weight:500">kept ${this.kept} \u00b7 forgotten ${this.lost}</span>`; }
  }
  /** where to stand: inside the camp ring, the first fading thing ahead */
  static start(terrain: Terrain): { pos: THREE.Vector3; yaw: number; pitch: number } {
    const rx = CAMP.x + Math.cos(-0.75) * 9.5, rz = CAMP.z + Math.sin(-0.75) * 9.5, x = CAMP.x + (rx - CAMP.x) * 0.45 + 1.2, z = CAMP.z + (rz - CAMP.z) * 0.45 - 0.6;
    return { pos: new THREE.Vector3(x, terrain.heightAt(x, z), z), yaw: Math.atan2(-(rx - x), -(rz - z)), pitch: -0.05 };
  }
}
