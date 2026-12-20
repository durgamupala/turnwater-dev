import * as THREE from 'three';
import { loadModel } from '../assets';
import type { Terrain } from '../world/terrain';
import { CAMP } from '../world/camp';

// Chapter 1 "Root" (mission doc 0:15-1:00 and 6:00): Echo over the valley. The map you explore is the future:
//  - Highward's ghost hangs where it will one day float, its roots of light pouring down into this ground;
//  - ghost moments of what the valley becomes (a rail line by the river, a glider over the meadow);
//  - the three places fire could still be born glow at the root ends; the fire root itself is grey and cut.
// Everything drawn is a frozen pipeline model (lift hull, locomotive, cart, glider) in additive light.
export type RootSite = { kind: 'lightning_tree' | 'flint_stream' | 'steam_vent'; pos: THREE.Vector3 };

const ghost = () => new THREE.MeshBasicMaterial({ color: new THREE.Color(0.35, 0.55, 1.0), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false });

// a root: tapered tube (thick at the city, fine at the ground) along a wavering path
function taperTube(pts: THREE.Vector3[], r0: number, r1: number, segs = 160) {
  const curve = new THREE.CatmullRomCurve3(pts); const g = new THREE.TubeGeometry(curve, segs, 1, 8); const p = g.attributes.position as THREE.BufferAttribute;
  const frames = curve.computeFrenetFrames(segs, false); const v = new THREE.Vector3(), c = new THREE.Vector3();
  for (let i = 0; i <= segs; i++) { const u = i / segs, r = r0 + (r1 - r0) * Math.pow(u, 0.6); curve.getPointAt(u, c);
    for (let j = 0; j <= 8; j++) { const k = i * 9 + j; v.fromBufferAttribute(p, k).sub(c).multiplyScalar(r).add(c); p.setXYZ(k, v.x, v.y, v.z); } }
  void frames; p.needsUpdate = true; return g;
}
const wobble = (pts: THREE.Vector3[], amp: number, seed: number) => pts.map((q, i) => { const u = i / (pts.length - 1), a = amp * Math.sin(u * Math.PI);
  return q.clone().add(new THREE.Vector3(Math.sin(u * 9 + seed) * a, 0, Math.cos(u * 7 + seed * 1.7) * a)); });

export class ValleyEcho {
  group = new THREE.Group(); sites: RootSite[] = [];
  private ghostMat = ghost(); private rootMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.25, 0.68, 0.18), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false });
  private cutMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.35, 0.35, 0.38), transparent: true, opacity: 0, depthWrite: false, fog: false });
  private siteMats: THREE.MeshBasicMaterial[] = []; private glider: THREE.Object3D | null = null; private tram: THREE.Object3D | null = null; private t = 0; private k = 0;

  // the three fire sites, found on the real landform around the camp
  static findSites(t: Terrain): RootSite[] {
    let best = { h: -1e9, x: 0, z: 0 }, stream = { s: 1e9, x: 0, z: 0 }, vent = { s: -1, x: 0, z: 0 };
    for (let a = 0; a < 64; a++) for (let d = 120; d <= 450; d += 15) {   // 120-450 m (engagement review: 200-800 m walks were minutes of nothing)
      const x = CAMP.x + Math.cos(a / 64 * Math.PI * 2) * d, z = CAMP.z + Math.sin(a / 64 * Math.PI * 2) * d;
      if (Math.abs(x) > t.half - 60 || Math.abs(z) > t.half - 60) continue;
      const h = t.heightAt(x, z), w = t.waterAt(x, z) - h;
      if (h > best.h && w < -1e3) best = { h, x, z };                                // ridge: the highest dry ground
      if (w > 0 && w < 0.35 && Math.abs(d - 240) < stream.s) stream = { s: Math.abs(d - 240), x, z };   // a shallow stream bed
      const n = t.normalAt(x, z); const slope = 1 - n.y; if (w < -1e3 && slope > vent.s) vent = { s: slope, x, z };   // the steepest bank: the cave of steam
    }
    const v = (p: { x: number; z: number }) => new THREE.Vector3(p.x, Math.max(t.heightAt(p.x, p.z), t.waterAt(p.x, p.z)), p.z);   // on the water where the stream runs
    // launch build: the warm vent waits for a steam effect that passes its photo bar (?vent shows the WIP site)
    const out: RootSite[] = [{ kind: 'lightning_tree', pos: v(best) }, { kind: 'flint_stream', pos: v(stream.s < 1e9 ? stream : CAMP.river) }];
    if (new URLSearchParams(location.search).has('vent')) out.push({ kind: 'steam_vent', pos: v(vent) });
    return out;
  }

  static async load(t: Terrain) {
    const e = new ValleyEcho(); e.sites = ValleyEcho.findSites(t);
    const asGhost = (o: THREE.Object3D) => { o.traverse((c) => { const m = c as THREE.Mesh; if (m.isMesh) { m.material = e.ghostMat; m.castShadow = m.receiveShadow = false; } }); return o; };
    const camp = new THREE.Vector3(CAMP.x, t.heightAt(CAMP.x, CAMP.z), CAMP.z);
    // Highward: a district of lift hulls 2 km above the valley floor (the frozen hw_lift_hull, real size)
    const hull = await loadModel('hw_lift_hull'); const hw = new THREE.Group(); hw.position.set(camp.x, camp.y + 2000, camp.z);
    const ring = [[0, 0, 0, 1.6], [150, 40, 20, 1.2], [-130, -20, 90, 1.1], [40, 60, -160, 1.3], [-60, -60, -120, 1], [190, -30, -110, 0.9], [-200, 30, -20, 1]];
    for (const [x, y, z, s] of ring) { const g = asGhost(hull.root.clone(true)); g.position.set(x, y, z); g.scale.setScalar(s * 2.2); g.rotation.y = x * 0.01; hw.add(g); }
    e.group.add(hw);
    // the sky-tram (frozen hw_skytram_cabin, photo-passed) shuttling on its rope between the two nearest hulls, at the hulls' scale
    try { const tr = asGhost((await loadModel('hw_skytram_cabin')).root.clone(true)); tr.scale.setScalar(2.2); hw.add(tr); e.tram = tr; } catch { /* the city reads without it */ }
    // roots: from the city down into each fire site and the camp; the fire root (to the camp) is grey and cut
    let seed = 0;
    const root = (to: THREE.Vector3, mat: THREE.Material, cut = false) => {
      seed += 1.3;
      const top = hw.position.clone().add(new THREE.Vector3((to.x - camp.x) * 0.05, -40, (to.z - camp.z) * 0.05));
      const mid = new THREE.Vector3((top.x + to.x) / 2, (top.y + to.y) / 2 + 120, (top.z + to.z) / 2);
      const pts = wobble(new THREE.QuadraticBezierCurve3(top, mid, to.clone().add(new THREE.Vector3(0, 0.5, 0))).getPoints(160), 60, seed);
      const add = (g: THREE.BufferGeometry, m: THREE.Material) => e.group.add(new THREE.Mesh(g, m));
      if (!cut) add(taperTube(pts, 14, 1.2), mat);
      else { // cut: the upper root ends in frayed light, the lower stub is dead grey
        add(taperTube(pts.slice(0, 96), 14, 4), e.rootMat); add(taperTube(pts.slice(106), 3.2, 1.2, 56), mat); }
      // rootlets: where a root meets the ground it splays into fine threads that run into the soil
      if (!cut) for (let k = 0; k < 6; k++) { const a = k / 6 * Math.PI * 2 + seed, L = 14 + 8 * Math.sin(k * 3.1 + seed);
        const s0 = pts[150], s1 = to.clone().add(new THREE.Vector3(Math.cos(a) * L * 0.5, 2, Math.sin(a) * L * 0.5)), s2 = to.clone().add(new THREE.Vector3(Math.cos(a) * L, -1, Math.sin(a) * L));
        add(taperTube([s0, s1, s2], 0.9, 0.15, 24), mat); }
    };
    root(camp, e.cutMat, true);
    for (const s of e.sites) {
      root(s.pos, e.rootMat);
      const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 1.3, 0.4), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }); e.siteMats.push(m);
      const beacon = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 3.5, 60, 16, 1, true), m); beacon.position.copy(s.pos).add(new THREE.Vector3(0, 30, 0)); e.group.add(beacon);
    }
    // ghost moments: a rail line along the river (locomotive + cart), a glider over the meadow
    const loco = asGhost((await loadModel('era4_locomotive')).root.clone(true)), cart = asGhost((await loadModel('era2_cart')).root.clone(true));
    const rx = CAMP.river.x - 30, rz = CAMP.river.z + 60; loco.position.set(rx, t.heightAt(rx, rz), rz); loco.rotation.y = 0.3;
    cart.position.set(rx + 8, t.heightAt(rx + 8, rz - 12), rz - 12); cart.rotation.y = 0.3; e.group.add(loco, cart);
    e.glider = asGhost((await loadModel('era5_glider')).root.clone(true)); e.group.add(e.glider); e.baseY = camp.y;
    e.strength = 0; return e;
  }
  set strength(k: number) {
    this.k = k; this.group.visible = k > 0.01;
    this.ghostMat.opacity = 0.4 * k; this.rootMat.opacity = 0.85 * k; this.cutMat.opacity = 0.7 * k;
    this.siteMats.forEach((m, i) => { m.opacity = k * (0.35 + 0.15 * Math.sin(this.t * 2 + i * 2)); });
  }
  update(dt: number) {
    this.t += dt; this.strength = this.k;
    // the tram runs hull 0 -> hull 1 and back (90 s a leg), hanging below the line between their keels
    if (this.tram) { const u = 0.5 - 0.5 * Math.cos(this.t * Math.PI / 90), a = new THREE.Vector3(0, -55, 0), b = new THREE.Vector3(150, -15, 20);
      this.tram.position.lerpVectors(a, b, u); this.tram.position.y -= Math.sin(u * Math.PI) * 12; this.tram.rotation.y = -Math.atan2(b.z - a.z, b.x - a.x); }
    // the glider circles the meadow 70 m up, banked into the turn
    if (this.glider) { const a = this.t * 0.08; this.glider.position.set(CAMP.x + Math.cos(a) * 160, this.baseY + 70, CAMP.z + Math.sin(a) * 160); this.glider.rotation.set(0, -a, -0.25); }
  }
  private baseY = 0;
}
