import { kick } from '../juice';
import * as THREE from 'three';
import type { Model } from '../assets';
import type { Terrain } from '../world/terrain';
import type { TimePowers } from '../opening/uninvent';
import type { Camp } from '../world/camp';
import { CAMP } from '../world/camp';
import { Dust } from './forgetting';

// Chapter 7 "Weather of Ages" (launch cut; no flood: the owner turned down water missions). A storm wall marches down the
// valley onto the camp (rain thickening from first drops). Gusts tear the band's things loose and throw them across the meadow; Hold stops the world, so the
// rain hangs in the air as drops (the chapter's shot) and anything in flight hangs with it; a tap on a flying thing (or its
// pin) pulls it home and pegs it down. The storm turns at its height: move the camp up to the ridge tonight, or stay and
// guard the winter stores (one last gust comes for the tent). Camp things are the camp's own frozen models; the rain,
// and the sheet lightning are shaders (no new art).
type Thing = { id: string; m: Model; name: string; home: THREE.Vector3; homeQ: THREE.Quaternion; state: 'home' | 'shake' | 'fly' | 'lost' | 'back' | 'pegged';
  t: number; v: THREE.Vector3; w: THREE.Vector3; size: number; pin: HTMLDivElement; from?: THREE.Vector3; fromQ?: THREE.Quaternion };
const NAMES: Record<string, string> = { windbreak_hide: 'WINDBREAK', windbreak_brush: 'BRUSH SCREEN', drying_rack: 'MEAT RACK', drying_rack_fish: 'FISH RACK', reed_basket: 'BASKET', hide_tent: 'TENT', water_skin: 'WATER SKIN', knapping_kit: 'KNAPPING STONES' };
const GUSTS: string[][] = [['windbreak_hide'], ['reed_basket', 'water_skin'], ['drying_rack_fish', 'windbreak_brush', 'reed_basket'], ['hide_tent']];   // the tent only if you stay
const WALL_S = 5;   // s for the storm to build from first drops to full rain

class Rain {
  mesh: THREE.Mesh; u = { uCam: { value: new THREE.Vector3() }, uT: { value: 0 }, uBox: { value: new THREE.Vector3(34, 22, 34) }, uWind: { value: new THREE.Vector3(3.5, -9.5, 1.2) }, uLen: { value: 1 }, uE: { value: 1 }, uK: { value: 0 } };
  constructor(n: number) {
    const g = new THREE.InstancedBufferGeometry(); const q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv);
    const seed = new Float32Array(n * 4); for (let i = 0; i < n * 4; i++) seed[i] = Math.random(); g.setAttribute('seed', new THREE.InstancedBufferAttribute(seed, 4)); g.instanceCount = n;
    const mat = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false,
      vertexShader: `attribute vec4 seed; uniform vec3 uCam, uBox, uWind; uniform float uT, uLen, uK; varying vec2 vUv; varying float vF;
        void main(){ vUv = uv; vF = uLen;
          if (seed.w > uK) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
          vec3 p = seed.xyz * uBox + uWind * uT * (0.85 + 0.3 * seed.w); p = mod(p - uCam + uBox * 0.5, uBox) - uBox * 0.5 + uCam;
          vec3 v = normalize(uWind); vec3 tc = normalize(uCam - p); vec3 side = normalize(cross(v, tc));
          float d = distance(uCam, p), W = mix(0.02 + d * 0.0026, 0.006 + d * 0.0016, uLen), L = mix(W * 1.3, 0.05 * length(uWind), uLen);
          vec3 wp = p + v * position.y * L + side * position.x * W;
          gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0); }`,
      fragmentShader: `uniform float uE; varying vec2 vUv; varying float vF;
        void main(){ float streak = 1.0 - abs(vUv.x * 2.0 - 1.0), drop = max(0.0, 1.0 - length(vUv * 2.0 - 1.0)); float a = mix(drop * drop * 1.6, streak, vF); if (a <= 0.01) discard;
          float glint = 1.0 + (1.0 - vF) * 2.6 + (1.0 - vF) * pow(drop, 6.0) * 6.0;   // a held drop: a bright bead with a hot centre
          gl_FragColor = vec4(vec3(0.85, 0.9, 1.0) * uE * glint, min(1.0, a * mix(1.0, 0.55, vF))); }` });
    this.mesh = new THREE.Mesh(g, mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 5;
  }
}

export class StormChapter {
  group = new THREE.Group(); things: Thing[] = []; gust = -1; choice: 'move' | 'stay' | null = null; camera: THREE.Camera | null = null; done = false;
  wind = new THREE.Vector3(1, 0, 0.3).normalize(); lookAt: THREE.Vector3 | null = null; lookT = 0;
  private rain = new Rain(24000); private wallT = 0; private dust = new Dust(); private t = 0; private gap = 1.5; private endT = -1; private gustT = 0;
  private sheet = new THREE.HemisphereLight(0xc8d4ff, 0x30302a, 0); private sheetT = 3; private sheetK = 0;
  private hud = document.createElement('div'); private hudKey = ''; private msg = document.createElement('div'); private msgT = 0; private asked = false;
  constructor(private terrain: Terrain, public powers: TimePowers, private ev: () => number, private fog: THREE.FogExp2 | null) {}

  static async load(terrain: Terrain, powers: TimePowers, ev: () => number, camp: Camp, fog: THREE.FogExp2 | null) {
    const c = new StormChapter(terrain, powers, ev, fog);
    // the storm comes up the valley from the open side (the direction with the longest clear ground), so the wall reads
    let best = -1; for (let a = 0; a < 32; a++) { const an = a / 32 * 6.283; let d = 0; for (; d < 700; d += 20) { const x = CAMP.x + Math.cos(an) * d, z = CAMP.z + Math.sin(an) * d; if (terrain.coverAt(x, z).woods > 0.35 || Math.abs(x) > terrain.half - 40 || Math.abs(z) > terrain.half - 40) break; }
      if (d > best) { best = d; c.wind.set(-Math.cos(an), 0, -Math.sin(an)); } }
    const want = new Set(GUSTS.flat()); const taken = new Map<string, number>();
    for (const m of camp.models) { if (!want.has(m.id)) continue; const n = taken.get(m.id) ?? 0; if (n >= (m.id === 'reed_basket' ? 2 : 1)) continue; taken.set(m.id, n + 1); c.things.push(c.prep(m)); }
    c.group.add(c.rain.mesh, c.dust.points, c.sheet);
    const css = (el: HTMLElement, s: Partial<CSSStyleDeclaration>) => Object.assign(el.style, s);
    css(c.hud, { position: 'fixed', left: '16px', top: 'calc(env(safe-area-inset-top) + 14px)', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6' });
    css(c.msg, { position: 'fixed', left: '6%', right: '6%', top: 'max(19%, calc(env(safe-area-inset-top) + 128px))', textAlign: 'center', color: '#e6eefc', font: '600 19px system-ui', letterSpacing: '.09em', textShadow: '0 0 14px #000, 0 1px 4px #000', pointerEvents: 'none', opacity: '0', transition: 'opacity .5s', zIndex: '5' });
    document.body.append(c.hud, c.msg);
    const q = new URLSearchParams(location.search); if (q.has('rain')) { c.wallT = WALL_S; } if (q.has('gust')) { c.wallT = WALL_S; c.gust = Number(q.get('gust')) - 1; c.gap = 0.3; }
    return c;
  }
  private prep(m: Model): Thing {
    const pin = document.createElement('div'); pin.textContent = NAMES[m.id] ?? m.id.toUpperCase();
    Object.assign(pin.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#ffe2a8', font: '600 13px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000, 0 0 12px #000',
      zIndex: '5', whiteSpace: 'nowrap', touchAction: 'none', padding: '10px 10px 16px', display: 'none' });
    const box = new THREE.Box3().setFromObject(m.root), size = box.getSize(new THREE.Vector3());
    const th: Thing = { id: m.id, m, name: NAMES[m.id] ?? m.id, home: m.root.position.clone(), homeQ: m.root.quaternion.clone(), state: 'home', t: 0, v: new THREE.Vector3(), w: new THREE.Vector3(), size: Math.max(size.x, size.y, size.z), pin };
    pin.addEventListener('pointerdown', (e) => { e.stopPropagation(); this.grab(th); }); document.body.appendChild(pin); return th;
  }
  private say(s: string, secs = 2.6) { this.msg.textContent = s; this.msg.style.opacity = '1'; this.msgT = secs; }
  get held() { return this.powers.scale < 0.3; }
  private centre(th: Thing) { return th.m.root.position.clone().add(new THREE.Vector3(0, th.size * 0.4, 0)); }
  pick(ray: THREE.Ray) { let best: Thing | null = null, bd = 1e9;
    for (const th of this.things) { if (th.state !== 'shake' && th.state !== 'fly') continue; const p = this.centre(th), d = ray.distanceToPoint(p), lim = Math.max(1.2, th.size * 0.7, p.distanceTo(ray.origin) * 0.09); if (d < lim && d < bd) { bd = d; best = th; } }
    if (best) this.grab(best); return !!best; }
  /** pull a loose thing home and peg it down */
  grab(th: Thing) { if (th.state !== 'shake' && th.state !== 'fly') return; th.state = 'back'; th.t = 0; th.from = th.m.root.position.clone(); th.fromQ = th.m.root.quaternion.clone();
    kick(0.4, 'rgba(255,214,140,.4)'); this.say(`${th.name}: SAVED`, 1.6); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'thing_caught', what: th.id } })); }
  private startGust() {
    this.gust++; const ids = GUSTS[this.gust]; let first: Thing | null = null;
    for (const id of ids) { const th = this.things.find((t) => t.id === id && t.state === 'home'); if (!th) continue; th.state = 'shake'; th.t = 0; first ??= th; }
    if (first) { this.lookAt = first.home.clone(); this.lookT = 1.4; }
    this.gustT = 3; kick(0.35); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'gust', n: this.gust } }));
    this.say(this.gust === 0 ? 'THE WIND TEARS THE WINDBREAK LOOSE. TAP IT' : this.gust === 3 ? 'THE LAST GUST. THE TENT' : this.gust === 2 ? 'THREE AT ONCE. HOLD TIME' : 'HOLD TIME. THE RAIN STOPS WITH IT', 2.8);
  }
  private ask() {
    this.asked = true; const o = document.createElement('div');
    Object.assign(o.style, { position: 'fixed', inset: '0', zIndex: '40', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', padding: '28px', textAlign: 'center',
      background: 'radial-gradient(ellipse at 50% 55%,rgba(6,8,11,.6),rgba(6,8,11,.86))', color: '#f6eedf', font: '500 16px system-ui', opacity: '0', transition: 'opacity .5s' });
    const btn = (t: string, s: string, pri: boolean) => `<button style="display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:62px;width:min(86vw,360px);margin-top:12px;border-radius:16px;border:${pri ? '0' : '1px solid rgba(255,240,215,.35)'};background:${pri ? 'linear-gradient(180deg,#f3d79a,#d9a952)' : 'rgba(20,18,14,.6)'};color:${pri ? '#1b1307' : '#f6eedf'};font:650 15px system-ui"><b style="letter-spacing:.08em">${t}</b><span style="font-size:12px;opacity:.75;margin-top:3px">${s}</span></button>`;
    o.innerHTML = `<div style="font:700 26px system-ui;margin-bottom:10px">The storm turns</div><div style="max-width:26em;line-height:1.5;opacity:.92;margin-bottom:16px">The wind is swinging round onto the open side of the camp. The worst is still coming, and it will come tonight.</div>${btn('MOVE TO THE RIDGE', 'carry everything up in the dark; nothing left to guard', true)}${btn('STAY AND GUARD THE STORES', 'one more gust, and it is coming for the tent', false)}`;
    o.addEventListener('pointerdown', (e) => e.stopPropagation()); this.paused = true;
    const go = (move: boolean) => { o.style.opacity = '0'; setTimeout(() => o.remove(), 500); this.paused = false; this.choice = move ? 'move' : 'stay'; this.gap = move ? 0 : 1.2;
      if (move) { this.say('THEY CARRY THE CAMP UP TO THE RIDGE', 3.2); this.done = true; this.endT = 0; } };
    const bs = o.querySelectorAll('button'); bs[0].addEventListener('click', () => go(true)); bs[1].addEventListener('click', () => go(false));
    document.body.append(o); requestAnimationFrame(() => { o.style.opacity = '1'; });
  }
  paused = false;
  get pegged() { return this.things.filter((t) => t.state === 'pegged').length; }
  get lost() { return this.things.filter((t) => t.state === 'lost').length; }

  update(dt: number, dtReal: number) {
    this.t += dtReal; const e = Math.pow(2, -this.ev()); if (this.paused) dt = 0;
    if (this.msgT > 0 && (this.msgT -= dtReal) <= 0) this.msg.style.opacity = '0';
    if (this.lookT > 0) this.lookT -= dtReal;
    // the wall closes on the camp, then the rain is everywhere; Hold freezes the rain (drops hang) along with everything else
    this.wallT += dt; const wk = Math.min(1, this.wallT / WALL_S);
    const rk = 0.08 + 0.92 * THREE.MathUtils.smoothstep(wk, 0.1, 1.0);
    const r = this.rain.u; r.uK.value = rk; r.uT.value += dt; r.uE.value = e; r.uLen.value = this.powers.scale; r.uWind.value.set(this.wind.x * 4, -9.5, this.wind.z * 4);
    if (this.camera) r.uCam.value.copy(this.camera.position);
    if (this.fog) { if (this.fog0 < 0) this.fog0 = this.fog.density; this.fog.density = this.fog0 + rk * 1 / 520; }
    if (wk >= 1 && !this.done && !this.paused) {
      const busy = this.things.some((t) => t.state === 'shake' || t.state === 'fly' || t.state === 'back');
      if (!busy) { if (this.gust === 2 && !this.asked) { if ((this.gap -= dt) <= 0) this.ask(); }
        else if (this.gust === 3 || (this.gust === 2 && this.choice === 'move')) { if (!this.done) { this.done = true; this.endT = 0; } }
        else if ((this.gap -= dt) <= 0) { this.gap = 1.8; this.startGust(); } } }
    // gusts: loose things rock, tear free and tumble downwind; world time, so Hold stops them mid-air
    const g = this.gustT > 0 ? 1 : 0.3; this.gustT -= dt;
    for (const th of this.things) {
      const R0 = th.m.root;
      if (th.state === 'shake') { th.t += dt; const a = Math.sin(th.t * 22) * 0.05 * Math.min(1, th.t * 2);
        R0.quaternion.copy(th.homeQ).premultiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(this.wind.z, 0, -this.wind.x), a)); R0.position.copy(th.home);
        if (th.t > 1.1) { th.state = 'fly'; th.t = 0; const s = 1 / Math.sqrt(Math.max(0.3, th.size)); th.v.copy(this.wind).multiplyScalar(4 * s + 3).add(new THREE.Vector3(0, 2 * s + 3, 0));
          th.w.set(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).multiplyScalar(5 * s); R0.traverse((o) => { o.castShadow = false; }); } }
      else if (th.state === 'fly') { th.t += dt; th.v.y -= 9.8 * 0.55 * dt; th.v.addScaledVector(this.wind, 6 * g * dt);   // drag-heavy: hides and brush sail
        R0.position.addScaledVector(th.v, dt); const dq = new THREE.Quaternion().setFromEuler(new THREE.Euler(th.w.x * dt, th.w.y * dt, th.w.z * dt)); R0.quaternion.premultiply(dq);
        const gy = this.terrain.heightAt(R0.position.x, R0.position.z); if (R0.position.y < gy && th.v.y < 0) { R0.position.y = gy; th.state = 'lost'; R0.traverse((o) => { o.castShadow = true; }); kick(0.4); this.say(`${th.name}: LOST TO THE STORM`, 1.8); } }
      else if (th.state === 'back') { th.t += dtReal / 1.1; const u = Math.min(1, th.t), s = u * u * (3 - 2 * u);
        const p = th.from!.clone().lerp(th.home, s); p.y += Math.sin(s * Math.PI) * 1.2; R0.position.copy(p); R0.quaternion.copy(th.fromQ!).slerp(th.homeQ, s);
        if (Math.random() < 0.7) this.dust.emit(p.clone().add(new THREE.Vector3(0, th.size * 0.3, 0)), new THREE.Color(0.22, 0.14, 0.05), 0.3);
        if (u >= 1) { th.state = 'pegged'; R0.traverse((o) => { o.castShadow = true; }); } }
    }
    this.dust.update(dt + dtReal * 0.1, this.t); this.dust.mat.uniforms.e.value = e; this.dust.mat.uniforms.px.value = innerHeight * (window.devicePixelRatio || 1);
    // sheet lightning (world time: Hold stops it too)
    if ((this.sheetT -= dt) < 0) { this.sheetT = 5 + Math.random() * 5; this.sheetK = 1; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'thunder_far' } })); }
    this.sheetK = Math.max(0, this.sheetK - dt * 2.2); const fl = this.sheetK > 0.55 ? 1 : this.sheetK > 0.35 ? 0.15 : this.sheetK; this.sheet.intensity = 1.6 * Math.PI * e * fl;
    // pins on everything loose or in flight (edge arrows when off screen); tap a pin to pull it home
    if (this.camera) { const placed: [number, number, number][] = [];
      for (const th of this.things) { const pin = th.pin; if (th.state !== 'shake' && th.state !== 'fly') { pin.style.display = 'none'; continue; }
        const p = this.centre(th).add(new THREE.Vector3(0, th.size * 0.6, 0)).project(this.camera); const behind = p.z > 1, sx = behind ? -Math.sign(p.x || 1) : p.x, edge = behind || Math.abs(sx) > 0.8;
        pin.style.display = 'block'; pin.textContent = edge ? (sx < 0 ? '‹ ' : '') + th.name + (sx > 0 ? ' ›' : '') : th.name;
        const hw = pin.offsetWidth / 2 + 6, x = THREE.MathUtils.clamp((THREE.MathUtils.clamp(sx, -0.8, 0.8) * 0.5 + 0.5) * innerWidth, hw, innerWidth - hw); let y = (-THREE.MathUtils.clamp(behind ? 0 : p.y, -0.55, 0.6) * 0.5 + 0.5) * innerHeight;
        for (let k = 0; k < 5 && placed.some(([px, py, pw]) => Math.abs(px - x) < (pw + pin.offsetWidth) / 2 + 4 && Math.abs(py - y) < 36); k++) y += 38;
        pin.style.left = `${x}px`; pin.style.top = `${y}px`; placed.push([x, y, pin.offsetWidth]); } }
    if (this.endT >= 0 && this.endT < 1e8 && (this.endT += dtReal) > 4) { this.endT = 1e9;
      dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'ch7', outcome: `${this.choice ?? 'stay'}-${this.pegged}-${this.lost}` } })); }
    const step = this.done ? 3 : this.asked ? 2 : this.gust >= 0 ? 1 : 0, key = `${step}${this.pegged}${this.lost}`;
    if (key !== this.hudKey) { this.hudKey = key; const mk = (i: number, s: string) => `${step > i ? '◆' : '◇'} ${s}`;
      this.hud.innerHTML = 'WEATHER OF AGES<br>' + [mk(0, 'the storm reaches the camp'), mk(1, 'catch what the wind throws'), mk(2, 'the storm turns: ridge or stores')].join('<br>')
        + `<br><span style="opacity:.92;font-weight:500">saved ${this.pegged} \u00b7 lost ${this.lost}</span>`; }
  }
  private fog0 = -1;
  /** where to stand: beside the camp's loose things, across the wind, so what it throws crosses the screen (not over your
   *  head); of the two sides take the one with nothing standing between you and them (a tent edge filled the frame) */
  start(): { pos: THREE.Vector3; yaw: number; pitch: number } {
    const c = new THREE.Vector3(); for (const t of this.things) c.add(t.home); if (this.things.length) c.divideScalar(this.things.length); else c.set(CAMP.x, 0, CAMP.z);
    const w = this.wind; let best = -1, out = { pos: new THREE.Vector3(), yaw: 0, pitch: 0.12 };
    for (const sd of [1, -1]) { const px = w.z * sd, pz = -w.x * sd, x = c.x + px * 7.5, z = c.z + pz * 7.5;
      const P = new THREE.Vector2(x, z); let clear = 1e9;
      for (const t of this.things) { const H = new THREE.Vector2(t.home.x, t.home.z), d = P.distanceTo(H); if (d < 6) clear = Math.min(clear, d); }
      if (this.terrain.coverAt(x, z).woods > 0.35) clear -= 5;
      if (clear > best) { best = clear; out = { pos: new THREE.Vector3(x, this.terrain.heightAt(x, z), z), yaw: Math.atan2(px, pz), pitch: 0.0 }; } }
    return out;
  }
}
