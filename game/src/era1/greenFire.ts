import { kick } from '../juice';
import * as THREE from 'three';
import { loadModel, type Model } from '../assets';
import type { Terrain } from '../world/terrain';
import type { TimePowers } from '../opening/uninvent';
import type { Camp } from '../world/camp';
import type { Tribe } from '../world/tribe';
import { CAMP } from '../world/camp';
import { Dust } from './forgetting';

// Chapter "Green Fire" (?ch=8; plays after Weather of Ages, before Ripple). The storm tore the riverbank open and Ama
// brings a green stone to the hearth: malachite, copper ore. Real numbers: a wood fire's coals sit near 700-900 C,
// copper runs at 1085 C. Three real levers took people there (crucible smelting, about 5000 BC on Earth): charcoal
// (burns hotter than wood), a fired clay bowl (holds the ore in the heart of the coals; the bead collects in it) and
// forced air (a skin bag squeezed as a bellows). The walker can't speak to her: Hold time, tap a thing, and it is set
// down where she will find it. With the skin in place she pumps, and taps in time with her squeezes are good breaths.
// Ama stays at mid distance (14 m; the player can't walk nearer than 11 m: launch rule for her close-ups).
// Camp things are frozen pipeline models; the fire is glow, light and embers only (no flame sheet: campfire is held).
type LeverId = 'charcoal' | 'bowl' | 'skin';
type Lever = { id: LeverId; name: string; m: Model; size: number; state: 'idle' | 'gliding' | 'set' | 'used'; t: number; from: THREE.Vector3; to: THREE.Vector3; use: THREE.Vector3; pin: HTMLDivElement };
const CU_MELT = 1085, CLOCK = 100, WIN_S = 6, BEAT = 1.1;
const HEARTH = new THREE.Vector3(CAMP.x, 0, CAMP.z);
const at = (a: number, d: number) => new THREE.Vector3(CAMP.x + Math.cos(a) * d, 0, CAMP.z + Math.sin(a) * d);
const AMA_FROM = at(Math.PI - 0.8, 6.5), SPOT_A = Math.PI - 0.5, PLAYER_A = -0.5;

/** colour of glowing coals at a temperature (C): dull red at 650, orange at 900, yellow-white past 1150 */
function glow(T: number, out = new THREE.Color()) {
  const k = THREE.MathUtils.clamp((T - 550) / 750, 0, 1);
  return out.setRGB(1.0, 0.18 + 0.62 * k * k, 0.03 + 0.5 * Math.pow(k, 3));
}

export class GreenFireChapter {
  group = new THREE.Group(); levers: Lever[] = []; camera: THREE.Camera | null = null; done = false;
  heat = 650; hot = 0; clock = CLOCK; result: 'bead' | 'cold' | null = null; good = 0;
  private t = 0; private tribe: { tribe: Tribe | null } | null = null; private amaT = 0;
  private dust = new Dust(); private coal: THREE.Mesh; private light = new THREE.PointLight(0xff8030, 0, 12, 1.6);
  private stone: THREE.Mesh; private bead: THREE.Mesh; private halo: THREE.Sprite; private ring = document.createElement('div');
  private hud = document.createElement('div'); private bar = document.createElement('div'); private msg = document.createElement('div'); private msgT = 0; private hudKey = '';
  private beatT = 0; private tapped = false; private greenT = 0; private endT = -1; private idleT = 0; private sayNo = 0;
  // Ama's script: arrive -> drop (stone into the fire) -> tend; for each lever set down: fetch -> back -> tend|pump
  private amaState: 'wait' | 'arrive' | 'drop' | 'tend' | 'fetch' | 'use' | 'back' | 'done' = 'wait'; private amaK = 0; private job: Lever | null = null;
  private spot = at(SPOT_A, 1.25); stoneIn = false;
  constructor(private terrain: Terrain, public powers: TimePowers, private ev: () => number) {
    const y = terrain.heightAt(HEARTH.x, HEARTH.z); HEARTH.y = y; this.spot.y = terrain.heightAt(this.spot.x, this.spot.z);
    this.coal = new THREE.Mesh(new THREE.CircleGeometry(0.5, 40).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uC: { value: new THREE.Color() }, uT: { value: 0 }, uK: { value: 0.6 }, uG: { value: 0 } },
      vertexShader: `varying vec2 vP; void main(){ vP = position.xz * 2.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform vec3 uC; uniform float uT, uK, uG; varying vec2 vP;
        float h(vec2 p){ vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
        float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
        void main(){ float r = length(vP); if (r > 1.0) discard;
          float cells = n(vP * 7.0 + uT * 0.15) * 0.6 + n(vP * 15.0 - uT * 0.3) * 0.4, crack = smoothstep(0.35, 0.75, cells);
          float a = (1.0 - smoothstep(0.35, 1.0, r)) * (0.25 + 0.75 * crack) * uK * (0.85 + 0.15 * sin(uT * 9.0 + cells * 6.0));
          vec3 c = mix(uC, vec3(0.25, 1.0, 0.45), uG * smoothstep(0.2, 0.8, n(vP * 4.0 + uT)));
          gl_FragColor = vec4(c * a, 1.0); }` }));
    this.coal.position.copy(HEARTH).add(new THREE.Vector3(0, 0.13, 0)); this.coal.renderOrder = 4;
    this.light.position.copy(HEARTH).add(new THREE.Vector3(0, 0.6, 0));
    this.stone = new THREE.Mesh(new THREE.IcosahedronGeometry(0.045, 1), new THREE.MeshStandardMaterial({ color: new THREE.Color(0.05, 0.42, 0.22), roughness: 0.35, emissive: new THREE.Color(0.02, 0.25, 0.1) }));
    this.bead = new THREE.Mesh(new THREE.SphereGeometry(0.03, 16, 12), new THREE.MeshStandardMaterial({ color: new THREE.Color(0.95, 0.62, 0.5), metalness: 1, roughness: 0.25, emissive: new THREE.Color() }));
    // heat glow: a soft additive bloom over the coals whose size and brightness follow the heat (dull ember at 650 C,
    // a white-hot ball past 1100 C); drawn once into a small radial texture
    { const cv = document.createElement('canvas'); cv.width = cv.height = 64; const g = cv.getContext('2d')!, gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.25, 'rgba(255,255,255,.45)'); gr.addColorStop(0.6, 'rgba(255,255,255,.1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
      this.halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
      this.halo.position.copy(HEARTH).add(new THREE.Vector3(0, 0.35, 0)); this.halo.renderOrder = 6; }
    this.stone.visible = false; this.bead.visible = false;
    this.group.add(this.coal, this.halo, this.light, this.dust.points, this.stone, this.bead);
  }

  static async load(terrain: Terrain, powers: TimePowers, ev: () => number, camp: Camp, tribe: { tribe: Tribe | null } | null) {
    const c = new GreenFireChapter(terrain, powers, ev); c.tribe = tribe;
    const css = (el: HTMLElement, s: Partial<CSSStyleDeclaration>) => Object.assign(el.style, s);
    const g = (p: THREE.Vector3) => p.clone().setY(terrain.heightAt(p.x, p.z));
    // where the things lie at the start: on the player's side of the hearth, in view, a few metres apart
    const side = new THREE.Vector3(Math.cos(SPOT_A + Math.PI / 2), 0, Math.sin(SPOT_A + Math.PI / 2));
    const near = (k: number) => g(c.spot.clone().addScaledVector(side, k));
    const mk = async (id: LeverId, name: string, model: Model, lie: THREE.Vector3, use: THREE.Vector3, size: number) => {
      const box = new THREE.Box3().setFromObject(model.root), s = box.getSize(new THREE.Vector3()), k = size / Math.max(s.x, s.y, s.z, 1e-3);
      if (model.root.parent !== c.group && !camp.models.includes(model)) { model.root.scale.multiplyScalar(k); c.group.add(model.root); }
      model.root.position.copy(lie); model.root.updateMatrixWorld(true);
      const b3 = new THREE.Box3().setFromObject(model.root); model.root.position.y += lie.y - b3.min.y;
      const pin = document.createElement('div'); pin.textContent = name;
      css(pin, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#ffe2a8', font: '600 13px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000, 0 0 12px #000', zIndex: '5', whiteSpace: 'nowrap', touchAction: 'none', padding: '10px 10px 16px', display: 'none' });
      const L: Lever = { id, name, m: model, size: Math.max(...new THREE.Box3().setFromObject(model.root).getSize(new THREE.Vector3()).toArray()), state: 'idle', t: 0, from: new THREE.Vector3(), to: use.clone(), use, pin };
      pin.addEventListener('pointerdown', (e) => { e.stopPropagation(); c.take(L); }); document.body.appendChild(pin); c.levers.push(L); return L;
    };
    const P = at(PLAYER_A, 14);
    const lieAt = (k: number, d: number) => g(HEARTH.clone().lerp(P, d).addScaledVector(side, k));
    const [bowl, wood] = await Promise.all([loadModel('clay_bowl_fired'), loadModel('wood_store')]);
    // charcoal: the storm-felled wood, burnt black (the lightning tree's limbs); the same frozen wood stack, charred
    wood.root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const mm = (Array.isArray(m.material) ? m.material : [m.material]).map((x) => { const q = (x as THREE.MeshStandardMaterial).clone(); q.color?.multiplyScalar(0.2); q.roughness = 1; return q; }); m.material = Array.isArray(m.material) ? mm : mm[0]; });
    await mk('charcoal', 'CHARCOAL', wood, lieAt(-2.6, 0.4), near(-1.1), 0.75);
    await mk('bowl', 'CLAY BOWL', bowl, lieAt(2.6, 0.5), HEARTH.clone().add(new THREE.Vector3(0, 0.08, 0)), 0.32);
    const skin = camp.models.find((m) => m.id === 'water_skin');
    if (skin) await mk('skin', 'WATER SKIN', skin, lieAt(3.4, 0.25), near(0.85), skin.size ? Math.max(skin.size.x, skin.size.y, skin.size.z) : 0.5);
    css(c.hud, { position: 'fixed', left: '16px', top: 'calc(env(safe-area-inset-top) + 14px)', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6' });
    css(c.bar, { position: 'fixed', left: '16px', top: 'calc(env(safe-area-inset-top) + 160px)', width: '190px', height: '30px', pointerEvents: 'none', zIndex: '5', font: '600 11px system-ui', color: '#f4ecd8', textShadow: '0 1px 3px #000' });
    css(c.msg, { position: 'fixed', left: '6%', right: '6%', top: 'max(27%, calc(env(safe-area-inset-top) + 200px))', textAlign: 'center', color: '#fbeed8', font: '600 18px system-ui', letterSpacing: '.08em', textShadow: '0 0 14px #000, 0 1px 4px #000', pointerEvents: 'none', opacity: '0', transition: 'opacity .5s', zIndex: '5' });
    css(c.ring, { position: 'fixed', left: '0', top: '0', width: '60px', height: '60px', marginLeft: '-30px', marginTop: '-30px', borderRadius: '50%', border: '2px solid rgba(255,214,150,.9)', boxShadow: '0 0 12px rgba(255,170,80,.7)', pointerEvents: 'none', zIndex: '5', display: 'none' });
    document.body.append(c.hud, c.bar, c.msg, c.ring);
    return c;
  }
  /** where the player stands: across the hearth from Ama, 14 m back (she stays at mid distance) */
  start() { const p = at(PLAYER_A, 14); p.y = this.terrain.heightAt(p.x, p.z); const d = HEARTH.clone().sub(p); return { pos: p, yaw: Math.atan2(-d.x, -d.z), pitch: -0.06 }; }
  /** the walker never goes nearer than 11 m to the hearth (keeps Ama at mid distance) */
  clamp(pos: THREE.Vector3) { const d = new THREE.Vector2(pos.x - HEARTH.x, pos.z - HEARTH.z), L = d.length(); if (L < 11) { d.multiplyScalar(11 / Math.max(L, 1e-3)); pos.x = HEARTH.x + d.x; pos.z = HEARTH.z + d.y; } }

  private say(s: string, secs = 3) { this.msg.textContent = s; this.msg.style.opacity = '1'; this.msgT = secs; }
  get held() { return this.powers.scale < 0.3; }
  get has() { const u = (id: LeverId) => this.levers.some((l) => l.id === id && l.state === 'used'); return { charcoal: u('charcoal'), bowl: u('bowl'), skin: u('skin') }; }
  get pumping() { return this.has.skin && this.amaState === 'tend' && !this.done; }

  /** a tap in the world: while held it sets a thing down by Ama; otherwise, with the skin in use, it is a breath in time */
  tap(ray: THREE.Ray) {
    if (this.held) { let best: Lever | null = null, bd = 1e9;
      for (const l of this.levers) { if (l.state !== 'idle') continue; const p = l.m.root.position.clone().add(new THREE.Vector3(0, l.size * 0.3, 0)), d = ray.distanceToPoint(p), lim = Math.max(0.9, p.distanceTo(ray.origin) * 0.07); if (d < lim && d < bd) { bd = d; best = l; } }
      if (best) this.take(best); return; }
    if (this.pumping) this.breathe();
  }
  take(l: Lever) {
    if (l.state !== 'idle' || this.done) return; if (!this.held) { this.say('HOLD TIME FIRST. SHE MUST NOT SEE YOU', 2); return; }
    l.state = 'gliding'; l.t = 0; l.from.copy(l.m.root.position); const tgt = l.id === 'bowl' ? this.spot.clone().lerp(HEARTH, -0.9) : l.use.clone(); tgt.y = this.terrain.heightAt(tgt.x, tgt.z); l.to.copy(tgt);
    kick(0.35, 'rgba(255,214,140,.35)'); this.idleT = 0; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'thing_caught', what: l.id } }));
    this.say(`${l.name}: SET DOWN WHERE SHE WILL FIND IT`, 2.2);
  }
  private breathe() {
    const ph = this.beatT / BEAT, off = Math.min(ph, 1 - ph) * BEAT; if (this.tapped) return; this.tapped = true;
    const good = (1 - ph) * BEAT < 0.24 || ph * BEAT < 0.06; void off; this.heat += good ? 70 : 12; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'breath', good } })); if (good) { try { navigator.vibrate?.(15); } catch { /* */ } } if (good) { this.good++; kick(0.12, 'rgba(255,170,80,.25)'); for (let i = 0; i < 18; i++) this.dust.emit(HEARTH.clone().add(new THREE.Vector3((Math.random() - 0.5) * 0.6, 0.2, (Math.random() - 0.5) * 0.6)), glow(this.heat + 150), 2.2); }
    this.ring.style.borderColor = good ? 'rgba(255,240,190,1)' : 'rgba(255,255,255,.35)';
  }

  update(dt: number, dtReal: number) {
    this.t += dtReal; const e = Math.pow(2, -this.ev());
    if (this.msgT > 0 && (this.msgT -= dtReal) <= 0) this.msg.style.opacity = '0';
    const tr = this.tribe?.tribe ?? null, ama = tr?.ama() ?? null; this.amaT += dtReal;
    // Ama: wait for her to stream in (25 s at most; then the fire tends itself)
    if (this.amaState === 'wait') {
      if (ama && tr) { ama.path = undefined; ama.root.position.copy(AMA_FROM).setY(this.terrain.heightAt(AMA_FROM.x, AMA_FROM.z)); tr.setRole(ama, 'walk', 0.01); this.amaState = 'arrive';
        this.stone.visible = true; this.say('AMA FOUND A GREEN STONE IN THE TORN RIVERBANK', 3.4); }
      else if (this.amaT > 25) { this.amaState = 'drop'; this.amaK = 0; } }
    const goTo = (p: THREE.Vector3) => { if (!ama) return true; const r = ama.root.position, d = new THREE.Vector3(p.x - r.x, 0, p.z - r.z), L = d.length(); if (L < 0.25) return true;
      const want = Math.atan2(d.x, d.z); let dy = want - ama.root.rotation.y; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); ama.root.rotation.y += dy * Math.min(1, dt * 5);
      r.x += Math.sin(ama.root.rotation.y) * 1.15 * dt; r.z += Math.cos(ama.root.rotation.y) * 1.15 * dt; r.y = this.terrain.heightAt(r.x, r.z); return false; };
    const face = (p: THREE.Vector3) => { if (!ama) return; const r = ama.root.position, want = Math.atan2(p.x - r.x, p.z - r.z); let dy = want - ama.root.rotation.y; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); ama.root.rotation.y += dy * Math.min(1, dt * 4); };
    const hand = () => ama ? ama.root.position.clone().add(new THREE.Vector3(Math.sin(ama.root.rotation.y) * 0.3, 0.95, Math.cos(ama.root.rotation.y) * 0.3)) : HEARTH.clone().add(new THREE.Vector3(0, 0.5, 0));
    switch (this.amaState) {
      case 'arrive': this.stone.position.copy(hand()); if (goTo(this.spot)) { this.amaState = 'drop'; this.amaK = 0; if (tr && ama) tr.setRole(ama, 'stir'); } break;
      case 'drop': face(HEARTH); this.amaK += dt; this.stone.visible = true;
        this.stone.position.copy(hand().lerp(HEARTH.clone().add(new THREE.Vector3(0, 0.12, 0)), THREE.MathUtils.smoothstep(this.amaK, 0.6, 1.4)));
        if (this.amaK > 1.4) { this.stoneIn = true; this.amaState = 'tend'; this.greenT = 4.5; kick(0.35, 'rgba(90,255,150,.25)'); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'fire_ignite', x: HEARTH.x, y: HEARTH.y, z: HEARTH.z } }));
          this.say('COPPER BURNS GREEN. SHE HAS NEVER SEEN THAT', 3); setTimeout(() => { if (!this.done && this.levers.every((l) => l.state === 'idle')) this.say('A WOOD FIRE CAN\u2019T MELT IT. HOLD TIME, AND PUT SOMETHING WHERE SHE WILL FIND IT', 4.5); }, 3400); } break;
      case 'tend': face(HEARTH); { const next = this.levers.find((l) => l.state === 'set'); if (next) { this.job = next; this.amaState = 'fetch'; if (tr && ama) tr.setRole(ama, 'walk'); } } break;
      case 'fetch': { const l = this.job!; const p = l.m.root.position.clone(); const dir = this.spot.clone().sub(p).setY(0).normalize(); if (goTo(p.clone().addScaledVector(dir, 0.55))) { this.amaState = 'use'; this.amaK = 0; if (tr && ama) tr.setRole(ama, 'stir'); } } break;
      case 'use': { const l = this.job!; face(l.m.root.position); this.amaK += dt; if (this.amaK > 1.2) { l.state = 'used'; l.t = 0; l.from.copy(l.m.root.position); l.to.copy(l.use); this.applied(l); this.amaState = 'back'; if (tr && ama) tr.setRole(ama, 'walk'); } } break;
      case 'back': if (goTo(this.spot)) { this.amaState = 'tend'; if (tr && ama) tr.setRole(ama, 'stir'); } break;
    }
    if (!ama && this.amaState === 'tend') { const next = this.levers.find((l) => l.state === 'set'); if (next) { next.state = 'used'; next.t = 0; next.from.copy(next.m.root.position); this.applied(next); } }
    // things: glide while held (real time, gold trail), then move into use when she takes them
    for (const l of this.levers) { const R = l.m.root;
      if (l.state === 'gliding') { l.t += dtReal / 1.0; const u = Math.min(1, l.t), s = u * u * (3 - 2 * u); const p = l.from.clone().lerp(l.to, s); p.y += Math.sin(s * Math.PI) * 0.9; R.position.copy(p);
        if (Math.random() < 0.8) this.dust.emit(p.clone().add(new THREE.Vector3(0, l.size * 0.3, 0)), new THREE.Color(1.4, 0.95, 0.35), 0.2); if (u >= 1) { l.state = 'set'; l.from.copy(l.to); } }
      else if (l.state === 'used' && l.t < 1) { l.t += dt / 0.8; const u = Math.min(1, l.t), s = u * u * (3 - 2 * u); R.position.copy(l.from.clone().lerp(l.use, s)); R.position.y += Math.sin(s * Math.PI) * 0.3; }
    }
    const skin = this.levers.find((l) => l.id === 'skin');
    // the fire: coals settle toward what the fuel and the bowl allow; breaths push past it and fall back
    const h = this.has, base = (h.charcoal ? 900 : 700) + (h.bowl ? 40 : 0), cap = h.charcoal ? 1320 : 960;
    if (!this.done) { this.heat += (base - this.heat) * Math.min(1, dt * 0.35); this.heat = Math.min(this.heat, cap); if (this.stoneIn) this.clock -= dt; }   // the clock runs once the stone is in
    // the bellows: Ama squeezes every BEAT s; her own squeezes are weak, a tap in time with one is a real breath
    if (this.pumping) { this.beatT += dt; if (this.beatT >= BEAT) { this.beatT -= BEAT; if (!this.tapped) this.heat += 8; this.tapped = false; this.ring.style.borderColor = 'rgba(255,214,150,.9)'; }
      if (skin) { const sq = Math.max(0, 1 - Math.abs(this.beatT / BEAT - 0.5) * 2); skin.m.root.scale.y = (skin.m.root.userData.sy ??= skin.m.root.scale.y) * (1 - 0.22 * Math.pow(Math.max(0, Math.cos((this.beatT / BEAT) * Math.PI * 2)), 4)); void sq; }
      if (this.camera) { const p = HEARTH.clone().add(new THREE.Vector3(0, 0.3, 0)).project(this.camera), ph = this.beatT / BEAT, sz = 26 + 110 * (1 - ph);
        Object.assign(this.ring.style, { display: p.z < 1 ? 'block' : 'none', left: `${(p.x * 0.5 + 0.5) * innerWidth}px`, top: `${(-p.y * 0.5 + 0.5) * innerHeight}px`, width: `${sz}px`, height: `${sz}px`, marginLeft: `${-sz / 2}px`, marginTop: `${-sz / 2}px`, opacity: `${0.35 + 0.65 * ph}` }); } }
    else this.ring.style.display = 'none';
    // copper: WIN_S seconds past the melting point with the bowl in the coals gathers a bead
    if (!this.done && this.stoneIn && this.heat >= CU_MELT) { this.hot += dt; if (this.hot >= WIN_S && h.bowl) this.finish('bead'); }
    if (!this.done && this.clock <= 0) this.finish('cold');
    // nudges when nothing happens for a while
    if (!this.done && this.stoneIn && !this.held) { this.idleT += dt; if (this.idleT > 12) { this.idleT = 0; this.hint(); } }
    // look: coal glow, light, embers, the green flare
    const col = glow(this.heat), cu = this.coal.material as THREE.ShaderMaterial; this.greenT = Math.max(0, this.greenT - dt);
    cu.uniforms.uC.value.copy(col).multiplyScalar(e * (1.2 + Math.max(0, this.heat - 700) / 260)); cu.uniforms.uT.value += dt; cu.uniforms.uK.value = 0.55 + 0.45 * Math.min(1, (this.heat - 600) / 600); cu.uniforms.uG.value = Math.min(1, this.greenT / 1.5);
    { const k = THREE.MathUtils.clamp((this.heat - 620) / 600, 0, 1), fl = 0.92 + 0.08 * Math.sin(this.t * 11) * Math.sin(this.t * 4.3);
      this.halo.scale.setScalar((0.9 + 3.2 * k * k) * fl); (this.halo.material as THREE.SpriteMaterial).color.copy(col).lerp(new THREE.Color(0.3, 1, 0.5), Math.min(1, this.greenT / 1.5) * 0.7).multiplyScalar(e * (0.5 + 3.0 * k * k));
      this.coal.scale.setScalar(1 + 0.35 * k); }
    this.light.color.copy(col).lerp(new THREE.Color(0.3, 1, 0.5), Math.min(1, this.greenT / 1.5) * 0.6); this.light.intensity = e * Math.PI * (3 + Math.max(0, this.heat - 650) / 70) * (0.9 + 0.1 * Math.sin(this.t * 13));
    if (Math.random() < dt * (6 + Math.max(0, this.heat - 650) / 25)) this.dust.emit(HEARTH.clone().add(new THREE.Vector3((Math.random() - 0.5) * 0.7, 0.15, (Math.random() - 0.5) * 0.7)), this.greenT > 0 ? new THREE.Color(0.3, 1.6, 0.6) : glow(this.heat + 100).multiplyScalar(1.6), 1.6);
    if (this.greenT > 0 && Math.random() < 0.6) this.dust.emit(HEARTH.clone().add(new THREE.Vector3((Math.random() - 0.5) * 0.4, 0.25, (Math.random() - 0.5) * 0.4)), new THREE.Color(0.25, 1.8, 0.7), 2.4);
    this.dust.update(dt, this.t); this.dust.mat.uniforms.e.value = e; this.dust.mat.uniforms.px.value = innerHeight * (window.devicePixelRatio || 1);
    if (this.stoneIn) { const bowl = this.levers.find((l) => l.id === 'bowl'); this.stone.position.copy(h.bowl && bowl ? bowl.m.root.position.clone().add(new THREE.Vector3(0, 0.07, 0)) : HEARTH.clone().add(new THREE.Vector3(0, 0.1, 0)));
      (this.stone.material as THREE.MeshStandardMaterial).emissive.copy(glow(this.heat)).multiplyScalar(e * Math.max(0, (this.heat - 650) / 600)); this.stone.visible = !this.bead.visible; }
    if (this.bead.visible) { const k = Math.max(0, 1 - (this.endT) / 3.5); (this.bead.material as THREE.MeshStandardMaterial).emissive.copy(glow(1150)).multiplyScalar(e * 3 * k); }
    // pins on the things (bright while time is held: that is when the walker can move them)
    if (this.camera) for (const l of this.levers) { const pin = l.pin; if (l.state !== 'idle' || this.done || !this.stoneIn) { pin.style.display = 'none'; continue; } pin.style.opacity = this.held ? '1' : '0.6';
      const p = l.m.root.position.clone().add(new THREE.Vector3(0, l.size * 0.9 + 0.2, 0)).project(this.camera); if (p.z > 1) { pin.style.display = 'none'; continue; }
      pin.style.display = 'block'; pin.style.left = `${THREE.MathUtils.clamp((p.x * 0.5 + 0.5) * innerWidth, 60, innerWidth - 60)}px`; pin.style.top = `${(-p.y * 0.5 + 0.5) * innerHeight}px`; }
    if (this.endT >= 0 && this.endT < 1e8 && (this.endT += dtReal) > 5) { this.endT = 1e9; const used = this.levers.filter((l) => l.state === 'used').length;
      dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'ch8', outcome: `${this.result}-${used}-${this.good}` } })); }
    // HUD + heat bar
    const step = this.done ? 3 : this.levers.some((l) => l.state === 'used') ? 2 : this.stoneIn ? 1 : 0, T = Math.round(this.heat / 5) * 5, key = `${step}${T}${Math.ceil(this.clock / 5)}${this.pumping}`;
    if (key !== this.hudKey) { this.hudKey = key; const mk = (i: number, s: string) => `${step > i ? '\u25c6' : '\u25c7'} ${s}`;
      this.hud.innerHTML = 'GREEN FIRE<br>' + [mk(0, 'the green stone'), mk(1, 'a fire hotter than any before'), mk(2, 'copper')].join('<br>')
        + (this.stoneIn && step < 2 ? '<br><span style="color:#ffd89a">Hold, then tap a thing to give it to Ama</span>' : this.pumping ? '<br><span style="color:#ffd89a">Tap as the ring closes on the fire</span>' : '') + `<br><span style="opacity:.92;font-weight:500">the coals die in ${Math.max(0, Math.ceil(this.clock))} s</span>`;
      const f = (v: number) => `${THREE.MathUtils.clamp((v - 500) / 900, 0, 1) * 100}%`, c = glow(this.heat);
      this.bar.innerHTML = `<div style="display:flex;justify-content:space-between"><span>HEAT ${T} \u00b0C</span><span style="opacity:.8">copper runs ${CU_MELT}</span></div>`
        + `<div style="position:relative;height:6px;margin-top:4px;border-radius:3px;background:rgba(255,255,255,.18)"><div style="position:absolute;left:0;top:0;bottom:0;width:${f(this.heat)};border-radius:3px;background:rgb(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0})"></div>`
        + `<div style="position:absolute;left:${f(CU_MELT)};top:-4px;bottom:-4px;width:2px;background:#fff"></div></div>`; }
  }
  private applied(l: Lever) {
    if (l.id === 'charcoal') { this.say('CHARCOAL BURNS HOTTER THAN WOOD', 2.6); for (let i = 0; i < 40; i++) this.dust.emit(HEARTH.clone().add(new THREE.Vector3((Math.random() - 0.5) * 0.8, 0.2, (Math.random() - 0.5) * 0.8)), new THREE.Color(1.8, 0.7, 0.15), 2.5); }
    if (l.id === 'bowl') this.say('THE BOWL HOLDS THE STONE IN THE HEART OF THE COALS', 2.8);
    if (l.id === 'skin') { this.say('AN EMPTY SKIN, SQUEEZED, IS A BELLOWS. TAP WITH HER SQUEEZES', 3.4); this.beatT = 0; }
    kick(0.15, 'rgba(255,190,110,.25)'); this.idleT = 0;
  }
  private hint() { const h = this.has; if (this.sayNo++ > 6) return;
    const miss = !h.charcoal ? 'WOOD BURNS TOO COOL' : !h.bowl ? 'THE GREEN STONE IS LOST IN THE ASH. IT NEEDS SOMETHING TO HOLD IT' : !h.skin ? 'THE FIRE NEEDS MORE AIR THAN SHE CAN BLOW' : 'TAP WITH HER SQUEEZES, AS THE RING CLOSES';
    this.say(miss + (h.charcoal && h.bowl && h.skin ? '' : '. HOLD TIME'), 3.6); }
  private finish(r: 'bead' | 'cold') {
    this.done = true; this.result = r; this.endT = 0; this.ring.style.display = 'none';
    if (r === 'bead') { const bowl = this.levers.find((l) => l.id === 'bowl')!; this.bead.position.copy(bowl.m.root.position).add(new THREE.Vector3(0, 0.08, 0)); this.bead.visible = true; this.stone.visible = false;
      kick(0.4, 'rgba(255,200,120,.45)'); this.say('COPPER. THE FIRST METAL ON VEYRA', 4.5); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'copper' } }));
      const tr = this.tribe?.tribe, ama = tr?.ama(); if (tr && ama) tr.setRole(ama, 'talk'); }
    else this.say('THE COALS GO GREY. THE GREEN STONE IS ONLY A STONE AGAIN', 4.5);
  }
}
