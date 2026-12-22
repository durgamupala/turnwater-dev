import { kick } from '../juice';
import * as THREE from 'three';
import { loadModel, url } from '../assets';
import { Flipbook, BoltMesh, strikeEnvelope, FLASH_EV } from '../fx';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { Terrain } from '../world/terrain';
import type { TimePowers } from '../opening/uninvent';
import { ValleyEcho, type RootSite } from './valleyEcho';
import { CAMP } from '../world/camp';

// Chapter 1 "Root", 6:00-15:00 of the beat sheet: three places fire could still be born. Each is a short open area
// with its own hazard that Hold (time stop) gets you through; reaching its heart shows the ghost of the moment fire
// would be found there. Goals are places and needs, never items. Order is free.
//   lightning_tree (ridge): gusts shove you off the crest unless time is held
//   flint_stream: thin ice cracks under you if you stand still on the water (back to the bank)
//   steam_vent: jets fire every few seconds; a live jet throws you back, a held one is safe to pass
// The ghost moments use frozen models: the stream's struck stone = hand_axe, the vent's drill = era1_pump_drill.
type SiteState = { site: RootSite; found: boolean; ghost: THREE.Object3D | null; t: number };
const RADIUS = 60, HEART = 7;
// the struck tree's flash: ~0.6 s of return strokes; the storm cell that makes it sits over the crest (full within
// CELL_IN m of the tree, gone past CELL_OUT): the sun goes in and the sky closes to a dark cloud base as you near it.
// Once the tree has been struck the cell spreads (to ~2x the reach) and stays: the strikes repeat while you are near
const DUR = 0.62, CELL_IN = 300, CELL_OUT = 520;
const NAMES: Record<RootSite['kind'], string> = { lightning_tree: 'THE STRUCK TREE', flint_stream: 'THE SPARKING STREAM', steam_vent: 'THE WARM VENT' };

export class RootChapter {
  group = new THREE.Group(); states: SiteState[] = []; private hud = document.createElement('div'); private msg = document.createElement('div');
  private msgT = 0; private iceT = 0; private safe = new THREE.Vector3(); private ghostMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.3, 0.75, 0.25), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
  private jets: THREE.Mesh[] = []; private jetMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false });
  // the struck tree's moment: the effects pipeline's lightning (passes its footage bar), struck point on the tree
  private sparks: Flipbook | null = null; private sparkLight = new THREE.Color(); private sparkT = 0;
  private bolt: Flipbook | null = null; private boltLight = new THREE.Color(); private flash = new THREE.PointLight(0xd8dcff, 0, 0, 2); private boltT = 0; private bolt3: BoltMesh | null = null;
  /** storm cell over the struck tree 0-1 and the return stroke's scene flash 0-1 (views/world.ts dims sun + sky by the
   *  one and lifts the frame's exposure by the other) */
  cell = 0; flash01 = 0; private cellInit = false; private dome: THREE.Mesh;
  constructor(private terrain: Terrain, private powers: TimePowers, private ev: () => number) {
    // the cell's cloud base: a dome round the camera, dark grey-blue, lumpy (projected onto a flat base), lighter at the
    // horizon where the sky beyond the cell still shows
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(20000, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, transparent: true, depthWrite: false, fog: false, premultipliedAlpha: true,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { uCol: { value: new THREE.Color() }, uK: { value: 0 } },
      vertexShader: 'varying vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform vec3 uCol; uniform float uK; varying vec3 vD;
        float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
        void main() { vec3 d = normalize(vD); vec2 p = d.xz / max(d.y, 0.05) * 1.6; float n = 0.0, a = 0.5;
          for (int i = 0; i < 5; i++) { n += vn(p) * a; p = p * 2.03 + 3.1; a *= 0.5; }
          float k = uK * smoothstep(-0.02, 0.16, d.y) * (0.86 + 0.14 * n);
          vec3 c = uCol * (0.45 + 1.1 * n) * mix(1.5, 0.75, smoothstep(0.0, 0.5, d.y));
          gl_FragColor = vec4(c * k, k); }` }));
    this.dome.renderOrder = -10; this.dome.frustumCulled = false; this.dome.visible = false; this.group.add(this.dome);
  }

  static async load(terrain: Terrain, powers: TimePowers, ev: () => number) {
    const c = new RootChapter(terrain, powers, ev);
    for (const site of ValleyEcho.findSites(terrain)) {
      const s: SiteState = { site, found: false, ghost: null, t: 0 }; c.states.push(s);
      const id = site.kind === 'flint_stream' ? 'hand_axe' : site.kind === 'steam_vent' ? 'era1_pump_drill' : null;
      if (id) { const g = (await loadModel(id)).root.clone(true); g.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.material = c.ghostMat; }); g.scale.setScalar(site.kind === 'flint_stream' ? 2 : 4); g.position.copy(site.pos).add(new THREE.Vector3(0, site.kind === 'flint_stream' ? 0.6 : 1.2, 0)); g.visible = false; c.group.add(g); s.ghost = g; }
      if (site.kind === 'steam_vent') for (let k = 0; k < 5; k++) { // a line of vents across the approach
        const a = k / 5 * Math.PI * 2, p = site.pos.clone().add(new THREE.Vector3(Math.cos(a) * 16, 0, Math.sin(a) * 16)); p.y = terrain.heightAt(p.x, p.z);
        const j = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 1.6, 9, 12, 1, true), c.jetMat); j.position.copy(p).add(new THREE.Vector3(0, 4.5, 0)); j.userData.phase = k * 1.3; c.group.add(j); c.jets.push(j); }
    }
    const tree = c.states.find((s) => s.site.kind === 'lightning_tree')!.site.pos; let treeTop = tree.y + 10;
    // the lone tree on the crest (scatter pipeline scan), the one the storm will strike
    try { const g = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url('scatter/island_tree_01.glb'))).scene;
      g.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = m.receiveShadow = true; if (/LOD[12]$/.test(m.name)) m.visible = false; } }); g.position.copy(tree).add(new THREE.Vector3(0, -0.15, 0)); c.group.add(g); g.updateMatrixWorld(true);
      const top = new THREE.Box3().setFromObject(g).max.y; if (Number.isFinite(top) && top > tree.y + 2 && top < tree.y + 40) treeTop = top; } catch { /* the strike still reads without it */ }
    try { const path = await (await fetch(url('fx/lightning_strike_bolt.json'))).json(); // the main channel's lowest point = where it strikes
      const low = path.segments.filter((g: any) => g.main).reduce((m: any, g: any) => (g.b[2] < m.b[2] ? g : m)); c.bolt = await Flipbook.load(url('fx/'), 'lightning_strike', c.boltLight, low.b[0]);
      c.bolt.mesh.position.copy(tree); c.bolt.t = 1e9; c.group.add(c.bolt.mesh); (c.bolt.mesh.material as THREE.Material).visible = false;
      // drawn as the pipeline's 3D channel (the card blurs into a column up close, where the player stands when it strikes),
      // its strike point on the crown's top; the card keeps the timing and the sound
      c.bolt3 = new BoltMesh(path, 11); c.bolt3.group.position.set(tree.x, treeTop, tree.z); c.group.add(c.bolt3.group);
      c.flash.position.set(tree.x, treeTop + 25, tree.z); c.group.add(c.flash); } catch { c.bolt = null; }
    // the sparking stream's moment: flint struck on the ghost stone, the effects pipeline's flint_sparks (strike point
    // 0.9 m left of the card's pivot, 0.4 m up: fx note from the effects thread)
    const st = c.states.find((s) => s.site.kind === 'flint_stream')!;
    try { c.sparks = await Flipbook.load(url('fx/'), 'flint_sparks', c.sparkLight, -0.9); c.sparks.mesh.position.copy(st.site.pos).add(new THREE.Vector3(0, 0.6 - 0.4, 0)); c.sparks.t = 1e9; c.group.add(c.sparks.mesh); } catch { c.sparks = null; }
    // the river walk (beat 1:00-4:00): a salmon frozen under a sheet of ice on a still, shallow stretch near the camp
    // (frozen frozen_fish_under_ice: ice + fish only, the river supplies the bed)
    // Shore ice: the sheet lies against a bank (long side along it, as shelf ice forms), top flush with the water,
    // under open sky; the ice casts no shadow (clear), only the fish does.
    try { const D = (x: number, z: number) => terrain.waterAt(x, z) - terrain.heightAt(x, z);
      let best: { p: THREE.Vector3; yaw: number } | null = null, bs = 1e9;
      const ring = [[14, 0], [-14, 0], [0, 14], [0, -14], [10, 10], [-10, -10], [10, -10], [-10, 10], [0, 0]];
      for (let a = 0; a < 64; a++) for (let d = 8; d <= 160; d += 2) { const x = CAMP.river.x + Math.cos(a / 64 * Math.PI * 2) * d, z = CAMP.river.z + Math.sin(a / 64 * Math.PI * 2) * d;
        const dep = D(x, z); if (!(dep > 0.2 && dep < 0.6)) continue;
        const gx = D(x + 1, z) - D(x - 1, z), gz = D(x, z + 1) - D(x, z - 1), gl = Math.hypot(gx, gz); if (gl < 1e-3) continue;
        const bx = -gx / gl, bz = -gz / gl, tx = -bz, tz = bx;            // b: toward the bank, t: along it
        if (!(D(x + bx * 1.2, z + bz * 1.2) > 0.03 && D(x + bx * 2.4, z + bz * 2.4) < 0.03)) continue;
        if ([[-1.1, 1.5], [-1.1, -1.5], [0.9, 1.5], [0.9, -1.5]].some(([u, v]) => D(x + bx * u + tx * v, z + bz * u + tz * v) < 0.08)) continue;
        if (ring.some(([u, v]) => terrain.coverAt(x + u, z + v).woods > 0.08)) continue;
        const sc = Math.abs(dep - 0.35) + d * 0.003; if (sc < bs) { bs = sc; best = { p: new THREE.Vector3(x, terrain.waterAt(x, z), z), yaw: Math.atan2(bx, bz) }; } }
      if (best) { const ice = await loadModel('frozen_fish_under_ice'); ice.root.position.copy(best.p).add(new THREE.Vector3(0, -ice.box.max.y + 0.012, 0)); ice.root.rotation.y = best.yaw;
        ice.root.traverse((o) => { if ((o as THREE.Mesh).isMesh && !/fish/i.test(o.name + ((o as THREE.Mesh).material as THREE.Material).name)) o.castShadow = false; });
        c.group.add(ice.root); (c as any).ice = { ...best.p, yaw: best.yaw }; } } catch { /* the walk reads without it */ }
    const bq = new URLSearchParams(location.search).get('bolt'); if (bq && c.bolt) { c.states[0].found = true; c.bolt.t = Number(bq); }
    const sq = new URLSearchParams(location.search).get('spark'); if (sq && c.sparks) { c.states[1].found = true; c.sparks.t = Number(sq); }   // shots: ?bolt=<s>&hold
    Object.assign(c.hud.style, { position: 'fixed', left: '16px', top: 'calc(env(safe-area-inset-top) + 14px)', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6' });
    Object.assign(c.msg.style, { position: 'fixed', left: '0', right: '0', top: 'max(38%, calc(env(safe-area-inset-top) + 128px))', textAlign: 'center', color: '#ffe9c0', font: '600 22px system-ui', letterSpacing: '.1em', textShadow: '0 0 14px #c80', pointerEvents: 'none', opacity: '0', transition: 'opacity .5s', zIndex: '5' });
    document.body.append(c.hud, c.msg); c.drawHud(); return c;
  }
  get done() { return this.states.every((s) => s.found); }
  // where to go: each unfound site wears a screen pin with its distance (off screen it waits at the edge with an arrow),
  // so the walk between sites always has a heading (engagement review: 200-800 m walks with no marker)
  camera: THREE.Camera | null = null; private pins: HTMLDivElement[] = [];
  private drawPins(pos: THREE.Vector3) {
    if (!this.camera) return;
    if (!this.pins.length) for (const s of this.states) { const d = document.createElement('div'); d.textContent = NAMES[s.site.kind];
      Object.assign(d.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#ffe9c0', font: '600 12px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000, 0 0 12px #a60', pointerEvents: 'none', zIndex: '5', whiteSpace: 'nowrap', textAlign: 'center' });
      document.body.appendChild(d); this.pins.push(d); }
    for (let i = 0; i < this.states.length; i++) { const s = this.states[i], pin = this.pins[i], dist = Math.hypot(pos.x - s.site.pos.x, pos.z - s.site.pos.z);
      if (s.found || dist < HEART + 4) { pin.style.display = 'none'; continue; }
      const p = s.site.pos.clone().add(new THREE.Vector3(0, 6, 0)).project(this.camera);
      const behind = p.z > 1, sx = behind ? -Math.sign(p.x || 1) : p.x, edge = behind || Math.abs(sx) > 0.6, cx = THREE.MathUtils.clamp(sx, -0.6, 0.6);
      pin.style.display = 'block'; pin.style.left = `${(cx * 0.5 + 0.5) * innerWidth}px`; pin.style.top = `${(-THREE.MathUtils.clamp(behind ? 0.2 : p.y, -0.5, 0.6) * 0.5 + 0.5) * innerHeight}px`;
      const m = dist > 950 ? `${(dist / 1000).toFixed(1)} km` : `${Math.round(dist / 10) * 10} m`;
      pin.innerHTML = `${edge && sx < 0 ? '\u2039 ' : ''}${NAMES[s.site.kind]}${edge && sx > 0 ? ' \u203a' : ''}<br><span style="font-size:11px;opacity:.8">${m}</span>`; }
    // pins never overlap: one that would sit on an earlier one steps up two lines
    const placed: [number, number][] = []; for (const pin of this.pins) { if (pin.style.display === 'none') continue; const x = parseFloat(pin.style.left); let y = parseFloat(pin.style.top);
      for (let k = 0; k < 4 && placed.some(([px, py]) => Math.abs(px - x) < 150 && Math.abs(py - y) < 34); k++) y -= 36; pin.style.top = `${y}px`; placed.push([x, y]); }
  }
  private say(t: string) { this.msg.textContent = t; this.msg.style.opacity = '1'; this.msgT = 3.5; }
  private drawHud() { this.hud.innerHTML = 'FIND WHERE FIRE CAN STILL BEGIN<br>' + this.states.map((s) => `${s.found ? '◆' : '◇'} ${NAMES[s.site.kind].toLowerCase()}`).join('<br>'); }

  /** pos: the walker (eye) position, moved here by hazards; dt in world time (0 while held), dtReal for the HUD */
  update(pos: THREE.Vector3, dt: number, dtReal: number) {
    const held = this.powers.scale < 0.3; const t = performance.now() / 1000; this.drawPins(pos);
    { const ts = this.states[0].site.pos, d = Math.hypot(pos.x - ts.x, pos.z - ts.z), want = 1 - THREE.MathUtils.smoothstep(d, this.states[0].found ? CELL_IN * 2.2 : CELL_IN, this.states[0].found ? CELL_OUT * 1.8 : CELL_OUT);
      this.cell = this.cellInit ? this.cell + (want - this.cell) * Math.min(1, dtReal * 0.6) : want; this.cellInit = true;
      this.dome.visible = this.cell > 0.002; if (this.camera) this.dome.position.copy(this.camera.position);
      const m = this.dome.material as THREE.ShaderMaterial; m.uniforms.uK.value = 0.93 * this.cell; m.uniforms.uCol.value.setRGB(0.085, 0.09, 0.1).multiplyScalar(Math.pow(2, -this.ev())); }
    if ((this.msgT -= dtReal) < 0) this.msg.style.opacity = '0';
    for (const j of this.jets) { const live = Math.sin(t * 1.6 + j.userData.phase) > 0.2; j.userData.live = live && !held; this.jetMat.opacity = held ? 0.25 : 0.4; j.visible = live; j.scale.y = held ? 1 : 0.8 + 0.2 * Math.sin(t * 9 + j.userData.phase); }
    if (this.sparks) { const st = this.states[1]; this.sparkLight.setScalar(2 * Math.pow(2, -this.ev())); this.sparks.update(dt); this.sparks.mesh.visible = !this.sparks.done;
      if (st.found && Math.hypot(pos.x - st.site.pos.x, pos.z - st.site.pos.z) < 60 && (this.sparkT += dt) > 2.4) { this.sparkT = 0; this.sparks.play(); } }
    if (this.bolt) { // additive radiance: display value x3 at the frame's exposure (pi/E = 2^EV)
      this.boltLight.setScalar(3 * Math.pow(2, -this.ev())); this.bolt.update(dt); const env = strikeEnvelope(this.bolt.t, DUR); this.bolt.mesh.visible = false; this.flash01 = env.flash;
      if (this.bolt3) { this.bolt3.visible = env.channel > 0; this.bolt3.radiance = 10 * Math.pow(2, -this.ev() - FLASH_EV * env.flash) * env.channel; if (this.camera) this.bolt3.face(this.camera.position, 1.4); }
      this.flash.intensity = 5e4 * Math.pow(2, -this.ev()) * env.flash;
      const tree = this.states[0]; if (tree.found && Math.hypot(pos.x - tree.site.pos.x, pos.z - tree.site.pos.z) < 400 && (this.boltT += dt) > 9) { this.boltT = 0; this.bolt.play(); } }
    for (const s of this.states) {
      const d = Math.hypot(pos.x - s.site.pos.x, pos.z - s.site.pos.z);
      if (s.ghost) { s.ghost.visible = s.found; if (s.found) { s.t += dtReal; this.ghostMat.opacity = 0.55 + 0.2 * Math.sin(s.t * 3); s.ghost.rotation.y += dtReal * 0.4; } }
      if (s.found || d > RADIUS) continue;
      if (s.site.kind === 'lightning_tree' && !held && d > HEART) { // gusts along the crest
        const g = Math.max(0, Math.sin(t * 0.9) * Math.sin(t * 2.3)); if (g > 0.4) { pos.x += Math.cos(t * 0.2) * g * 3 * dt; pos.z += Math.sin(t * 0.2) * g * 3 * dt; if (g > 0.85) this.say('THE WIND — HOLD TIME'); }
      }
      if (s.site.kind === 'flint_stream') {
        const wet = this.terrain.waterAt(pos.x, pos.z) > this.terrain.heightAt(pos.x, pos.z);
        if (!wet) this.safe.copy(pos); else if (!held && (this.iceT += dt) > 2.2) { this.iceT = 0; pos.x = this.safe.x; pos.z = this.safe.z; this.say('THE ICE GIVES — HOLD TIME TO CROSS'); }
        if (!wet) this.iceT = 0;
      }
      if (s.site.kind === 'steam_vent') for (const j of this.jets) if (j.userData.live && Math.hypot(pos.x - j.position.x, pos.z - j.position.z) < 2.2) {
        const a = Math.atan2(pos.z - s.site.pos.z, pos.x - s.site.pos.x); pos.x += Math.cos(a) * 4; pos.z += Math.sin(a) * 4; this.say('STEAM — HOLD TIME TO PASS'); }
      if (d < HEART) { s.found = true; s.t = 0; kick(s.site.kind === 'lightning_tree' ? 0.9 : 0.45, s.site.kind === 'lightning_tree' ? '#e8eeff' : '#ffd9a0'); if (s.site.kind === 'lightning_tree' && this.bolt) { this.bolt.play(); this.boltT = 0; } this.say(NAMES[s.site.kind]); this.drawHud(); if (this.done) { setTimeout(() => this.say('NIGHT IS COMING'), 3800); setTimeout(() => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'ch1' } })), 7600); } }
    }
  }
}
