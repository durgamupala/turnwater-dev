import { kick } from '../juice';
import * as THREE from 'three';
import { loadModel, url, type Model } from '../assets';
import { Flipbook } from '../fx';
import type { Terrain } from '../world/terrain';
import type { TimePowers } from '../opening/uninvent';
import { CAMP } from '../world/camp';

// Chapter 2 "The Silent Lesson", lesson one (beat sheet 0:00-1:35). At the knapping stone a flint strike throws sparks
// (effects pipeline flint_sparks, FINAL-checked footage). One spark flies longer than the rest: Hold freezes it in the
// air. In frozen time you drag tinder (frozen dry_moss, bird_nest, wood_shavings, nature thread) under where it will
// land. Each tinder shows its dryness as a colour ring; until the World Clock hands out per-item moisture these are the
// nature thread's air-dry values. Release: if tinder lies under the landing point the spark catches for one breath (an
// ember glow that fades: no smoke effect has passed the photo bar yet), then dies, "so close". No recipe is checked:
// the player sets the stage; what the band makes of it is chapter 2's later beats.
type Tinder = { id: string; m: Model; dry: number; ring: THREE.Mesh; home: THREE.Vector3 };
const DRY: Record<string, number> = { dry_moss: 0.55, bird_nest: 0.75, wood_shavings: 0.9 };   // 0 wet .. 1 bone dry
const FLIGHT = 1.1;   // s, strike to landing of the long spark

export class LessonChapter {
  group = new THREE.Group(); tinder: Tinder[] = []; state: 'watch' | 'frozen' | 'caught' = 'watch'; caughtOn: string | null = null;
  private sparks: Flipbook | null = null; private sparkLight = new THREE.Color(); private t = 0; private flyT = -1;
  private S = new THREE.Vector3(); L = new THREE.Vector3(); private spark: THREE.Mesh; private sparkL = new THREE.PointLight(0xffb060, 0, 3, 2);
  private ember = new THREE.PointLight(0xff7a30, 0, 1.5, 2); private glow: THREE.Mesh; private emberT = -1;
  private mark: THREE.Mesh; private msg = document.createElement('div'); private msgT = 0; private grab: Tinder | null = null; private halo!: THREE.Mesh;
  constructor(private terrain: Terrain, public powers: TimePowers, private ev: () => number) {
    this.spark = new THREE.Mesh(new THREE.SphereGeometry(0.012, 8, 6), new THREE.MeshBasicMaterial({ color: new THREE.Color(6, 3.2, 1.1) }));
    this.glow = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 0.9, 0.25), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    this.mark = new THREE.Mesh(new THREE.RingGeometry(0.16, 0.2, 40), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 1.0, 0.4), transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide }));
    this.mark.rotation.x = -Math.PI / 2;
  }
  private ground(x: number, z: number) { return new THREE.Vector3(x, this.terrain.heightAt(x, z), z); }

  static async load(terrain: Terrain, powers: TimePowers, ev: () => number) {
    const c = new LessonChapter(terrain, powers, ev);
    // the knapping place: just off the hearth space, toward the river (people come later: the strike is shown by its sparks)
    const a = Math.PI + 0.55, kx = CAMP.x + Math.cos(a) * 5, kz = CAMP.z + Math.sin(a) * 5;
    c.S.copy(c.ground(kx, kz)).add(new THREE.Vector3(0, 0.25, 0));
    c.L.copy(c.ground(kx + 0.95, kz + 0.35));
    try { c.sparks = await Flipbook.load(url('fx/'), 'flint_sparks', c.sparkLight, -0.9); c.sparks.mesh.position.copy(c.S).add(new THREE.Vector3(0, -0.2, 0)); c.sparks.t = 1e9; c.group.add(c.sparks.mesh); } catch { c.sparks = null; }
    // tinder where it would be found: moss on the shaded ground, a fallen nest by the woods side, shavings by the work stone
    const spots: [string, number, number][] = [['dry_moss', -1.9, 1.15], ['bird_nest', 2.2, 1.3], ['wood_shavings', -0.7, 0.85]]   // within arm's reach on a phone screen;
    for (const [id, ang, d] of spots) {
      try { const m = await loadModel(id); const x = kx + Math.cos(a + ang) * d, z = kz + Math.sin(a + ang) * d;
        const t: Tinder = { id, m, dry: DRY[id], home: c.ground(x, z), ring: new THREE.Mesh(new THREE.RingGeometry(0.75, 0.9, 40), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide })) };
        const r = Math.max(m.size.x, m.size.z) / 2; t.ring.scale.setScalar((r + 0.12) / 0.75); t.ring.rotation.x = -Math.PI / 2;
        t.ring.userData.base = new THREE.Color(0.25 + 0.35 * t.dry, 0.3 + 0.12 * t.dry, 0.45 - 0.38 * t.dry);   // wet cold blue .. dry warm gold (display-relative)
        m.root.userData.tinder = t; c.put(t, t.home); c.group.add(m.root, t.ring); c.tinder.push(t);
      } catch { /* a missing item just isn't offered */ }
    }
    c.halo = new THREE.Mesh(new THREE.SphereGeometry(0.07, 12, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.4, 0.6, 0.15), transparent: true, opacity: 0.6, depthWrite: false, blending: THREE.AdditiveBlending })); c.spark.add(c.halo);
    c.group.add(c.spark, c.sparkL, c.ember, c.glow, c.mark); c.spark.visible = false;
    Object.assign(c.msg.style, { position: 'fixed', left: '0', right: '0', top: 'max(16%, calc(env(safe-area-inset-top) + 128px))', textAlign: 'center', color: '#ffe9c0', font: '600 22px system-ui', letterSpacing: '.1em', textShadow: '0 0 14px #c80', pointerEvents: 'none', opacity: '0', transition: 'opacity .5s', zIndex: '5' });
    document.body.appendChild(c.msg);
    // objective, same place and style as chapters 1 and 4
    Object.assign(c.hud.style, { position: 'fixed', left: '16px', top: 'calc(env(safe-area-inset-top) + 14px)', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6' });
    document.body.appendChild(c.hud);
    const q = new URLSearchParams(location.search);
    if (q.has('fly')) c.flyT = Number(q.get('fly'));      // shots/tests: the long spark already in the air
    const put = q.get('place'); if (put) for (const id of put.split(',')) { const t = c.tinder.find((k) => k.id === id); if (t) c.put(t, c.L.clone().add(new THREE.Vector3((Math.random() - 0.5) * 0.1, 0, (Math.random() - 0.5) * 0.1))); }
    return c;
  }
  /** set a tinder item on the ground at p (lowest point on the ground) */
  private put(t: Tinder, p: THREE.Vector3) { const g = this.ground(p.x, p.z); t.m.root.position.set(g.x, g.y - t.m.box.min.y - 0.005, g.z); t.ring.position.set(g.x, g.y + 0.02, g.z); }
  private say(s: string) { this.msg.textContent = s; this.msg.style.opacity = '1'; this.msgT = 2.6; }
  get frozen() { return this.powers.scale < 0.3; }

  /** frozen time: grab a tinder item under the screen ray (returns true to keep the look-drag off) */
  grabAt(ray: THREE.Ray) { if (!this.frozen || this.state === 'caught') return false; let best: Tinder | null = null, bd = 1e9;
    for (const t of this.tinder) { const c = t.m.root.position.clone().add(new THREE.Vector3(0, t.m.size.y / 2, 0)); const d = ray.distanceToPoint(c); const lim = Math.max(0.25, Math.max(t.m.size.x, t.m.size.z) * 0.8);
      if (d < lim && d < bd) { bd = d; best = t; } }
    this.grab = best; return !!best; }
  /** drag: the item follows the ray's hit on the ground */
  dragTo(ray: THREE.Ray) { if (!this.grab) return; const p = ray.origin.clone(), d = ray.direction.clone().multiplyScalar(0.05);
    for (let i = 0; i < 800; i++) { p.add(d); if (p.y < this.terrain.heightAt(p.x, p.z)) break; }
    if (p.distanceTo(this.S) < 30) this.put(this.grab, p); }
  drop() { this.grab = null; }
  get dragging() { return !!this.grab; }

  private hud = document.createElement('div'); private hudKey = '';
  update(dt: number, dtReal: number) {
    { const step = this.state === 'caught' ? 3 : this.state === 'frozen' ? 1 : 0, key = String(step);
      if (key !== this.hudKey) { this.hudKey = key; const mk = (i: number, t: string) => `${step > i ? '◆' : '◇'} ${t}`;
        this.hud.innerHTML = 'THE SILENT LESSON<br>' + [mk(0, 'hold the long spark in the air'), mk(1, 'drag the driest tinder under it'), mk(2, 'let go and catch the ember')].join('<br>'); } }
    this.t += dt; const e = Math.pow(2, -this.ev()); this.sparkLight.setScalar(3 * e);
    if (this.msgT > 0 && (this.msgT -= dtReal) <= 0) this.msg.style.opacity = '0';
    // the strike: a shower every 2.6 s while the lesson is open; every second strike throws the long spark
    if (this.sparks) { this.sparks.update(dt); }
    if (this.state === 'watch') {
      if (this.flyT < 0 && this.t > 2.6) { this.t = 0; this.sparks?.play(); this.flyT = 0; }
    }
    // the long spark: a low arc from the stone to the landing point; its flight runs on world time, so Hold stops it
    if (this.flyT >= 0) {
      this.flyT += dt; const u = Math.min(1, this.flyT / FLIGHT); const p = this.S.clone().lerp(this.L, u); p.y += Math.sin(u * Math.PI) * 0.45;
      this.spark.position.copy(p); this.spark.visible = true; this.sparkL.position.copy(p); this.sparkL.intensity = 0.6 * e * (1 - u * 0.6);
      if (this.frozen && this.state === 'watch') { this.state = 'frozen'; this.say('THE SPARK HANGS. SET WHAT IT WILL FALL ON'); }
      if (u >= 1) { this.flyT = -1; this.spark.visible = false; this.sparkL.intensity = 0; this.land(); }
    }
    // UI marks and the spark are display-relative colours: scale by the frame's exposure so they read the same at any light
    (this.spark.material as THREE.MeshBasicMaterial).color.setRGB(3, 1.6, 0.55).multiplyScalar(e); (this.halo.material as THREE.MeshBasicMaterial).color.setRGB(0.5, 0.22, 0.06).multiplyScalar(e);
    (this.mark.material as THREE.MeshBasicMaterial).color.setRGB(0.6, 0.42, 0.2).multiplyScalar(e); (this.glow.material as THREE.MeshBasicMaterial).color.setRGB(1.2, 0.45, 0.12).multiplyScalar(e);
    for (const t of this.tinder) (t.ring.material as THREE.MeshBasicMaterial).color.copy(t.ring.userData.base).multiplyScalar(e);
    const show = this.frozen && this.state !== 'caught' ? 1 : 0;
    (this.mark.material as THREE.MeshBasicMaterial).opacity += (show * 0.7 - (this.mark.material as THREE.MeshBasicMaterial).opacity) * Math.min(1, dtReal * 6);
    this.mark.position.set(this.L.x, this.L.y + 0.02, this.L.z);
    for (const t of this.tinder) { const mt = t.ring.material as THREE.MeshBasicMaterial; mt.opacity += ((this.state === 'caught' ? 0 : show ? 0.6 : 0.45) - mt.opacity) * Math.min(1, dtReal * 6); }
    // one breath: the ember glow swells and dies
    if (this.emberT >= 0) { this.emberT += dt; const k = this.emberT < 0.6 ? this.emberT / 0.6 : Math.max(0, 1 - (this.emberT - 0.6) / 1.6);
      this.ember.intensity = 0.5 * e * k; (this.glow.material as THREE.MeshBasicMaterial).opacity = 0.8 * k;
      if (this.emberT > 2.2) { this.emberT = -1; this.say('IT CAUGHT. SOMEONE SAW.'); const on = this.caughtOn ?? undefined; setTimeout(() => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'ch2', outcome: on } })), 3200); } }
  }
  private land() {
    if (this.state === 'watch') return;   // never frozen: just another spark dying on cold ground
    const near = this.tinder.filter((t) => Math.hypot(t.m.root.position.x - this.L.x, t.m.root.position.z - this.L.z) < Math.max(0.12, Math.max(t.m.size.x, t.m.size.z) * 0.45));
    if (near.length) { const best = near.sort((a, b) => b.dry - a.dry)[0]; this.state = 'caught'; this.emberT = 0; kick(0.7, '#ff9a40'); this.caughtOn = best.id;
      const p = best.m.root.position.clone(); p.y += best.m.size.y * 0.6; this.ember.position.copy(p); this.glow.position.copy(p); }
    else { this.state = 'watch'; this.say('IT DIES ON COLD GROUND. HOLD THE NEXT ONE'); }
  }
}
