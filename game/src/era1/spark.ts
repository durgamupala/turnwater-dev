import * as THREE from 'three';
import { loadModel, url } from '../assets';
import { FallingTree } from './fallTree';
import { Flipbook, BoltMesh } from '../fx';
import type { Terrain } from '../world/terrain';
import type { TimePowers } from '../opening/uninvent';
import { CAMP } from '../world/camp';

// Chapter 4 "The Spark", 0:25-3:10 of the beat sheet: under the green-black storm a bolt forks across the valley; Hold
// catches it mid-strike, and while time is held you choose where it lands: the old tree, the band's wood store (a fire
// that lasts: winter fuel burns) or Ama's clay pit (the fire won't last, but the bowls will bake). Release and it strikes.
// Frozen models: wood_store, clay_pit (with its raw bowls); the bolt is the effects pipeline's lightning_strike.
export type Target = 'old_tree' | 'wood_store' | 'clay_pit';
const LABEL: Record<Target, string> = { old_tree: 'THE OLD TREE', wood_store: 'THE WOOD STORE: FIRE THAT LASTS, WINTER FUEL LOST', clay_pit: 'THE CLAY PIT: THE FIRE DIES, THE BOWLS BAKE' };

export class SparkChapter {
  group = new THREE.Group(); targets: { kind: Target; pos: THREE.Vector3; root: THREE.Object3D | null }[] = [];
  aim: Target = 'old_tree'; struck: Target | null = null; private bolt: Flipbook | null = null; private bolt3: BoltMesh | null = null; private boltLight = new THREE.Color();
  private flash = new THREE.PointLight(0xcfd8ff, 0, 0, 2); private ring = new THREE.Mesh(new THREE.RingGeometry(2.2, 2.6, 48), new THREE.MeshBasicMaterial({ color: new THREE.Color(2, 1.2, 0.4), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
  private hud = document.createElement('div'); private hudKey = '';
  private label = document.createElement('div'); private wasHeld = false; private t = 0; private gap = 0; private lowX = 0;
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
    const path = await (await fetch(url('fx/lightning_strike_bolt.json'))).json();
    c.lowX = path.segments.filter((g: any) => g.main).reduce((m: any, g: any) => (g.b[2] < m.b[2] ? g : m)).b[0];
    c.bolt = await Flipbook.load(url('fx/'), 'lightning_strike', c.boltLight, c.lowX); c.bolt.t = 1e9; c.group.add(c.bolt.mesh, c.flash);
    // close up (tens of metres) the flipbook card blurs: draw the pipeline's own 3D channel, keep the flipbook's timing
    c.bolt3 = new BoltMesh(path); c.group.add(c.bolt3.group); (c.bolt.mesh.material as THREE.Material).visible = false;
    c.ring.rotation.x = -Math.PI / 2; c.group.add(c.ring);
    Object.assign(c.label.style, { position: 'fixed', left: '0', right: '0', bottom: '16%', textAlign: 'center', color: '#e8f0ff', font: '600 17px system-ui', letterSpacing: '.08em', textShadow: '0 0 12px #48f', pointerEvents: 'none', opacity: '0', transition: 'opacity .3s', zIndex: '5' });
    document.body.appendChild(c.label);
    // objective, same place and style as chapter 1's
    Object.assign(c.hud.style, { position: 'fixed', left: '16px', top: '14px', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6' });
    document.body.appendChild(c.hud);
    c.setAim('old_tree'); c.bolt.play(); c.bolt.t = 0.12;   // the strike is already falling when the chapter opens: hold to catch it
    return c;
  }
  private target() { return this.targets.find((t) => t.kind === this.aim)!; }
  setAim(k: Target) { this.aim = k; const p = this.target().pos; this.bolt?.mesh.position.copy(p); this.bolt3?.group.position.copy(p); this.flash.position.copy(p).add(new THREE.Vector3(0, 40, 0)); this.ring.position.copy(p).add(new THREE.Vector3(0, 0.15, 0)); this.label.textContent = LABEL[k]; }
  /** while time is held, a tap near a target (screen ray) re-aims the frozen bolt there */
  pick(ray: THREE.Ray) { if (this.powers.scale > 0.3 || this.struck) return false;
    let best: Target | null = null, bd = 1e9; for (const t of this.targets) { const d = ray.distanceToPoint(t.pos); if (d < Math.max(6, t.pos.distanceTo(ray.origin) * 0.08) && d < bd) { bd = d; best = t.kind; } }
    if (best) this.setAim(best); return !!best; }
  // the clay pit's payoff: the fire dies in the rain, but the bowls come out fired (frozen clay_bowl_fired beside the pit)
  private async bake() { const p = this.targets.find((t) => t.kind === 'clay_pit')!.pos; const m = await loadModel('clay_bowl_fired');
    for (let i = 0; i < 3; i++) { const b = m.root.clone(true), a = i * 2.1 + 0.4, x = p.x + Math.cos(a) * 1.6, z = p.z + Math.sin(a) * 1.6;
      b.position.set(x, this.terrain.heightAt(x, z) - m.box.min.y, z); b.rotation.y = a * 1.3; this.group.add(b); }
    this.fired = true; }
  fired = false; birch: FallingTree | null = null;
  update(dt: number, dtReal: number) {
    if (!this.bolt) return; const held = this.powers.scale < 0.3; this.t += dtReal;
    this.boltLight.setScalar(3 * Math.pow(2, -this.ev())); this.bolt.update(dt);
    const live = !this.bolt.done; this.bolt.mesh.visible = live;
    if (this.bolt3) { this.bolt3.visible = live; this.bolt3.radiance = 8 * Math.pow(2, -this.ev()); }
    this.flash.intensity = live ? 2e4 * Math.pow(2, -this.ev()) * (1 - Math.min(1, this.bolt.t * 2.5)) : 0;
    (this.ring.material as THREE.MeshBasicMaterial).opacity = held && live ? 0.6 + 0.3 * Math.sin(this.t * 6) : 0;
    this.label.style.opacity = held && live && !this.struck ? '1' : '0';
    if (this.wasHeld && !held && live && !this.struck) { this.struck = this.aim; if (this.aim === 'clay_pit') void this.bake(); if (this.aim === 'old_tree') this.birch?.fall(); }   // released: it lands where you aimed
    if (this.bolt.done && !this.struck && (this.gap += dt) > 3.5) { this.gap = 0; this.setAim('old_tree'); this.bolt.play(); }   // not caught: the storm strikes again
    const step = this.struck ? 2 : held && live ? 1 : 0, key = `${step}${this.struck ?? ''}`;
    if (key !== this.hudKey) { this.hudKey = key; const mk = (i: number, t: string) => `${step > i ? '◆' : '◇'} ${t}`;
      this.hud.innerHTML = 'CATCH THE LIGHTNING<br>' + [mk(0, 'hold the bolt as it falls'), mk(1, 'tap where it lands: tree, wood store or clay pit')].join('<br>')
        + (this.struck ? `<br><br>${LABEL[this.struck].toLowerCase()}` : ''); }
    this.birch?.update(dt); this.wasHeld = held;
  }
}
