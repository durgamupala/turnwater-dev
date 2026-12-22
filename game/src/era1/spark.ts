import { kick } from '../juice';
import * as THREE from 'three';
import { loadModel, url } from '../assets';
import { FallingTree } from './fallTree';
import { Flipbook, BoltMesh, strikeEnvelope, FLASH_EV } from '../fx';
import type { Terrain } from '../world/terrain';
import type { TimePowers } from '../opening/uninvent';
import { CAMP } from '../world/camp';

// Chapter 4 "The Spark", 0:25-3:10 of the beat sheet: under the green-black storm a bolt forks across the valley; Hold
// catches it mid-strike, and while time is held you choose where it lands: the old tree, the band's wood store (a fire
// that lasts: winter fuel burns) or Ama's clay pit (the fire won't last, but the bowls will bake). Release and it strikes.
// Frozen models: wood_store, clay_pit (with its raw bowls); the bolt is the effects pipeline's lightning_strike.
export type Target = 'old_tree' | 'wood_store' | 'clay_pit';
// one flash: ~0.9 s of strokes (a long multi-stroke flash: long enough to see and catch on a phone)
const DUR = 0.9;
const NAMES: Record<Target, string> = { old_tree: 'OLD TREE', wood_store: 'WOOD STORE', clay_pit: 'CLAY PIT' };
const LABEL: Record<Target, string> = { old_tree: 'THE OLD TREE', wood_store: 'THE WOOD STORE: FIRE THAT LASTS, WINTER FUEL LOST', clay_pit: 'THE CLAY PIT: THE FIRE DIES, THE BOWLS BAKE' };

export class SparkChapter {
  group = new THREE.Group(); targets: { kind: Target; pos: THREE.Vector3; root: THREE.Object3D | null }[] = [];
  aim: Target = 'old_tree'; struck: Target | null = null; private bolt: Flipbook | null = null; private bolt3: BoltMesh | null = null; private boltLight = new THREE.Color();
  private flash = new THREE.PointLight(0xcfd8ff, 0, 0, 2); private ring = new THREE.Mesh(new THREE.RingGeometry(2.2, 2.6, 48), new THREE.MeshBasicMaterial({ color: new THREE.Color(2, 1.2, 0.4), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
  private hud = document.createElement('div'); private hudKey = ''; private pins: HTMLDivElement[] = []; camera: THREE.Camera | null = null; private sheet = new THREE.HemisphereLight(0xc8d4ff, 0x30302a, 0); private sheetT = 2; private sheetK = 0;
  private label = document.createElement('div'); private wasHeld = false; private t = 0; gap = 0; private nextGap = 1.6; private lowX = 0; private tops = new Map<Target, number>();
  /** the return stroke's scene flash 0-1 (views/world.ts lifts the frame's exposure by it) */ flash01 = 0;
  constructor(private terrain: Terrain, public powers: TimePowers, private ev: () => number) {}

  static async load(terrain: Terrain, powers: TimePowers, ev: () => number) {
    const c = new SparkChapter(terrain, powers, ev);
    const at = (a: number, d: number) => { const x = CAMP.x + Math.cos(a) * d, z = CAMP.z + Math.sin(a) * d; return new THREE.Vector3(x, terrain.heightAt(x, z), z); };
    const place = async (id: string, p: THREE.Vector3, yaw: number) => { const m = await loadModel(id); m.root.position.copy(p).add(new THREE.Vector3(0, -m.box.min.y - 0.02, 0)); m.root.rotation.y = yaw; c.group.add(m.root); return m.root; };
    const ws = at(-0.5, 16), cp = at(0.9, 19), tree = at(2.0, 34);
    // the old tree is the frozen silver_birch_fall (its clip throws the top toward model +x, turned here to face downhill); it goes over when the bolt is let land on it
    const dh = new THREE.Vector2(terrain.heightAt(tree.x - 10, tree.z) - terrain.heightAt(tree.x + 10, tree.z), terrain.heightAt(tree.x, tree.z - 10) - terrain.heightAt(tree.x, tree.z + 10));
    try { c.birch = await FallingTree.load(terrain, tree, Math.atan2(-dh.y, dh.x)); c.group.add(c.birch.root); if (new URLSearchParams(location.search).has('fell')) c.birch.skip(); } catch { c.birch = null; }
    c.targets = [{ kind: 'old_tree', pos: tree, root: c.birch?.root ?? null }, { kind: 'wood_store', pos: ws, root: await place('wood_store', ws, 1.1) }, { kind: 'clay_pit', pos: cp, root: await place('clay_pit', cp, -0.4) }];
    // the channel lands on the top of what it strikes (the tree's crown, the stack's top), not on the ground beside it
    for (const t of c.targets) { const top = t.root ? new THREE.Box3().setFromObject(t.root).max.y - t.pos.y : 0; c.tops.set(t.kind, THREE.MathUtils.clamp(Number.isFinite(top) ? top : 0, 0, t.kind === 'old_tree' ? 30 : 6)); }
    const path = await (await fetch(url('fx/lightning_strike_bolt.json'))).json();
    c.lowX = path.segments.filter((g: any) => g.main).reduce((m: any, g: any) => (g.b[2] < m.b[2] ? g : m)).b[0];
    c.bolt = await Flipbook.load(url('fx/'), 'lightning_strike', c.boltLight, c.lowX); c.bolt.t = 1e9; c.group.add(c.bolt.mesh, c.flash);
    // close up (tens of metres) the flipbook card blurs: draw the pipeline's own 3D channel, keep the flipbook's timing
    c.bolt3 = new BoltMesh(path); c.group.add(c.bolt3.group); (c.bolt.mesh.material as THREE.Material).visible = false;
    c.ring.rotation.x = -Math.PI / 2; c.group.add(c.ring);
    Object.assign(c.label.style, { position: 'fixed', left: '0', right: '0', bottom: '16%', textAlign: 'center', color: '#e8f0ff', font: '600 17px system-ui', letterSpacing: '.08em', textShadow: '0 0 12px #48f', pointerEvents: 'none', opacity: '0', transition: 'opacity .3s', zIndex: '5' });
    document.body.appendChild(c.label);
    // objective, same place and style as chapter 1's
    Object.assign(c.hud.style, { position: 'fixed', left: '16px', top: 'calc(env(safe-area-inset-top) + 14px)', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6' });
    document.body.appendChild(c.hud);
    // each target wears a faint ring so the three choices read from the opening view; sheet lightning lights the field
    for (const t of c.targets) { const d = document.createElement('div'); d.append(document.createTextNode(NAMES[t.kind]));
      Object.assign(d.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#e8f0ff', font: '600 12px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000, 0 0 12px #48f', pointerEvents: 'auto', zIndex: '5', whiteSpace: 'nowrap', touchAction: 'none', padding: '0 0 14px', borderBottom: '0', background: 'linear-gradient(#0000,#0000) bottom/1px 12px no-repeat' });
      const dot = document.createElement('i'); Object.assign(dot.style, { position: 'absolute', left: '50%', bottom: '0', width: '1px', height: '12px', background: 'rgba(232,240,255,.8)' }); d.appendChild(dot);
      d.addEventListener('pointerdown', (ev) => { ev.stopPropagation(); if (c.powers.scale <= 0.3 && !c.struck) c.setAim(t.kind); });   // tap the name to aim, even off screen
      document.body.appendChild(d); c.pins.push(d); }
    c.group.add(c.sheet);
    c.setAim('old_tree'); c.bolt.t = 1e3; c.gap = 2.0;   // first strike ~1.5 s after the card (gap timer fires at 3.5 s): hold to catch it
    return c;
  }
  private target() { return this.targets.find((t) => t.kind === this.aim)!; }
  setAim(k: Target) { this.aim = k; const p = this.target().pos; this.bolt?.mesh.position.copy(p); this.bolt3?.group.position.copy(p).add(new THREE.Vector3(0, this.tops.get(k) ?? 0, 0)); this.flash.position.copy(p).add(new THREE.Vector3(0, 40, 0)); this.ring.position.copy(p).add(new THREE.Vector3(0, 0.15, 0)); this.label.textContent = LABEL[k]; }
  /** while time is held, a tap near a target (screen ray) re-aims the frozen bolt there */
  pick(ray: THREE.Ray) { if (this.powers.scale > 0.3 || this.struck) return false;
    let best: Target | null = null, bd = 1e9; for (const t of this.targets) { const d = ray.distanceToPoint(t.pos); if (d < Math.max(6, t.pos.distanceTo(ray.origin) * 0.08) && d < bd) { bd = d; best = t.kind; } }
    if (best) this.setAim(best); return !!best; }
  // the clay pit's payoff: the fire dies in the rain, but the bowls come out fired (frozen clay_bowl_fired beside the pit)
  private async bake() { const p = this.targets.find((t) => t.kind === 'clay_pit')!.pos; const m = await loadModel('clay_bowl_fired');
    for (let i = 0; i < 3; i++) { const b = m.root.clone(true), a = i * 2.1 + 0.4, x = p.x + Math.cos(a) * 1.6, z = p.z + Math.sin(a) * 1.6;
      b.position.set(x, this.terrain.heightAt(x, z) - m.box.min.y, z); b.rotation.y = a * 1.3; this.group.add(b); }
    this.fired = true; }
  fired = false; birch: FallingTree | null = null; private endT = 0;
  update(dt: number, dtReal: number) {
    if (!this.bolt) return; const held = this.powers.scale < 0.3; this.t += dtReal;
    this.boltLight.setScalar(3 * Math.pow(2, -this.ev())); this.bolt.update(this.struck ? dt : dt * 0.3);   // uncaught bolts fall in slow motion (~1.3 s) so Hold can catch them
    const env = strikeEnvelope(this.bolt.t, DUR), live = this.bolt.t < DUR; this.bolt.mesh.visible = false; this.flash01 = env.flash;
    if (this.bolt3) { this.bolt3.visible = env.channel > 0; this.bolt3.radiance = 10 * Math.pow(2, -this.ev() - FLASH_EV * env.flash) * env.channel; if (this.camera) this.bolt3.face(this.camera.position, 0.25); }
    this.flash.intensity = 2e4 * Math.pow(2, -this.ev()) * env.flash;
    (this.ring.material as THREE.MeshBasicMaterial).opacity = held && live ? 0.6 + 0.3 * Math.sin(this.t * 6) : 0;
    this.label.style.opacity = held && live && !this.struck ? '1' : '0';
    if (this.wasHeld && !held && live && !this.struck) { this.struck = this.aim; kick(1, '#e8eeff'); { const p = this.target().pos; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'bolt_lands', kind: this.aim, x: p.x, y: p.y, z: p.z } })); }   // sound (src/audio)
      if (this.aim === 'clay_pit') void this.bake(); if (this.aim === 'old_tree') this.birch?.fall(); }   // released: it lands where you aimed
    if (this.struck && this.endT >= 0 && (this.endT += dtReal) > 6.5) { this.endT = -1; dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'ch4', outcome: this.struck } })); }   // story flow (src/ui/flow.ts)
    if (!live && !this.struck && !document.getElementById('hints') && (this.gap += dt) > this.nextGap) { this.gap = 0; this.nextGap = 1.4 + Math.random() * 1.2; this.setAim('old_tree'); this.bolt.play(); }   // not caught: the storm strikes again within 1.4-2.6 s
    const e = Math.pow(2, -this.ev());
    if (this.camera) for (let i = 0; i < this.pins.length; i++) { const t = this.targets[i], top = t.kind === 'old_tree' ? 9 : 2.2;
      const p = t.pos.clone().add(new THREE.Vector3(0, top, 0)).project(this.camera); const pin = this.pins[i], on = t.kind === this.aim && held && live;
      // off screen: the pin waits at the nearer edge with an arrow, so all three choices are always on screen
      const behind = p.z > 1, sx = behind ? -Math.sign(p.x || 1) : p.x, edge = behind || Math.abs(sx) > 0.62, cx = THREE.MathUtils.clamp(sx, -0.62, 0.62);
      pin.style.display = this.struck ? 'none' : 'block'; pin.style.left = `${(cx * 0.5 + 0.5) * innerWidth}px`; pin.style.top = `${(-THREE.MathUtils.clamp(behind ? 0.1 : p.y, -0.6, 0.6) * 0.5 + 0.5) * innerHeight}px`;
      pin.firstChild!.textContent = edge ? (sx < 0 ? '‹ ' : '') + NAMES[t.kind] + (sx > 0 ? ' ›' : '') : NAMES[t.kind];
      pin.style.color = on ? '#ffd890' : '#e8f0ff'; pin.style.fontSize = on ? '14px' : '12px'; }
    // labels never overlap: a pin that would sit on an earlier one steps up a line
    { const placed: [number, number][] = []; for (const pin of this.pins) { if (pin.style.display === 'none') continue; let x = parseFloat(pin.style.left), y = parseFloat(pin.style.top);
      for (let k = 0; k < 4 && placed.some(([px, py]) => Math.abs(px - x) < 105 && Math.abs(py - y) < 22); k++) y -= 24; pin.style.top = `${y}px`; placed.push([x, y]); } }
    // sheet lightning: a double flicker every 4-8 s lights the whole field for a moment (world time: Hold stops it too)
    if ((this.sheetT -= dt) < 0) { this.sheetT = 4 + Math.random() * 4; this.sheetK = 1; }
    this.sheetK = Math.max(0, this.sheetK - dt * 2.2); const fl = this.sheetK > 0.55 ? 1 : this.sheetK > 0.35 ? 0.15 : this.sheetK;
    this.sheet.intensity = 2.2 * Math.PI * e * fl;
    const step = this.struck ? 2 : held && live ? 1 : 0, key = `${step}${this.struck ?? ''}`;
    if (key !== this.hudKey) { this.hudKey = key; const mk = (i: number, t: string) => `${step > i ? '◆' : '◇'} ${t}`;
      this.hud.innerHTML = 'CATCH THE LIGHTNING<br>' + [mk(0, 'hold the bolt as it falls'), mk(1, 'tap where it lands: tree, wood store or clay pit')].join('<br>')
        + (this.struck ? `<br><br>${LABEL[this.struck].toLowerCase()}` : ''); }
    this.birch?.update(dt); this.wasHeld = held;
  }
}
