import * as THREE from 'three';
import { loadModel, type Model } from '../assets';
import type { Terrain } from './terrain';

// Ama's band's camp, era I: frozen pipeline models only, set on the real ground of the valley. The site (found with
// tools/game/probe.mjs on the region maps): flat meadow 45 m from the river, woods on most sides for fuel and shelter.
export const CAMP = { x: 277, z: -440, river: { x: 232, z: -440 }, clear: 11 };

interface Placed { id: string; x: number; z: number; yaw: number; scale?: number; anim?: RegExp; planted?: boolean; sink?: number }

// lab b_scans: ?scans shows free real-object scans in place of three hand-made camp items (tools/scan_intake)
const SCANS: Record<string, string> = new URLSearchParams(location.search).has('scans') ? { quern: 'scan_quern', reed_basket: 'scan_basket', water_skin: 'scan_jug' } : {};

const r = (a: number, d: number): [number, number] => [CAMP.x + Math.cos(a) * d, CAMP.z + Math.sin(a) * d];
function layout(): Placed[] {
  const P: Placed[] = [];
  // three tents in an arc, doors toward the hearth space and the river
  [-0.9, 0, 0.9].forEach((a, i) => { const [x, z] = r(Math.PI + a * 0.8 + 0.3, 7.5 + i % 2); P.push({ id: 'hide_tent', x, z, yaw: Math.atan2(CAMP.x - x, CAMP.z - z) }); });
  // everyday things where people sit and work
  const small: [string, number, number][] = [['quern', 0.4, 2.4], ['reed_basket', 1.2, 2.8], ['reed_basket', 1.5, 3.4], ['water_skin', -0.6, 2.2], ['hand_axe', 2.4, 1.6], ['carved_ladle', -1.3, 1.9], ['bone_flute', 2.9, 2.6], ['era1_pump_drill', -2.2, 3.1]];
  small.forEach(([id, a, d], i) => { const [x, z] = r(a, d); P.push({ id, x, z, yaw: i * 1.7 }); });
  // the offering stone at the edge, toward the woods
  { const [x, z] = r(0.2 + Math.PI, 13); P.push({ id: 'offering_stone', x, z, yaw: 0.4 }); }   // far side of the camp: up close in the ch1 opening it read as a plain grey box
  // the dugout drawn up on the bank, bow to the water
  P.push({ id: 'era1_dugout_oak', x: CAMP.river.x + 6, z: CAMP.river.z + 2, yaw: Math.PI / 2 + 0.15 });
  // horses and goats grazing out on the meadow
  [[2.6, 70], [2.8, 78], [2.45, 86]].forEach(([a, d], i) => { const [x, z] = r(a, d); P.push({ id: 'wild_horse', x, z, yaw: a + 1.2 * i, anim: /graze|eat|idle/i }); });
  [[-1.2, 32], [-1.05, 36], [-1.35, 38], [-1.15, 41]].forEach(([a, d], i) => { const [x, z] = r(a, d); P.push({ id: 'wild_goat', x, z, yaw: 2.1 * i, anim: /graze|eat|idle/i }); });
  // wild oxen (aurochs_ox, POSTLAUNCH-grade) out on the river flats, grazing / lying, and red deer at the wood edge (PRELAUNCH: 30 m+ only)
  [[3.3, 95, /graze/i], [3.4, 104, /graze/i], [3.2, 110, /lie_rest|ruminate/i]].forEach(([a, d, anim], i) => { const [x, z] = r(a as number, d as number); P.push({ id: 'aurochs_ox', x, z, yaw: 1.3 + 2.4 * i, anim: anim as RegExp }); });
  [[1.9, 62, /graze/i], [1.95, 66, /alert|idle/i]].forEach(([a, d, anim], i) => { const [x, z] = r(a as number, d as number); P.push({ id: 'red_deer', x, z, yaw: 0.6 + 2.2 * i, anim: anim as RegExp }); });
  // camp dressing (buildings pipeline): the cold stone fire pit at the centre, windbreaks on the open east side (lee to the tents),
  // a drying rack by the tents. Planted posts: set at ground height.
  const face = (x: number, z: number) => Math.atan2(CAMP.x - x, CAMP.z - z);   // model -y (three +z) toward the camp
  P.push({ id: 'stone_fire_pit', x: CAMP.x, z: CAMP.z, yaw: 0.3, sink: 0 });   // factory pit (21 Dec) carries its own soil disc with the stones bedded in   // Poly Haven CC0 scan (Sebastian Platen), cold
  for (const [id, a, d] of [['windbreak_brush', 0.15, 10.5], ['windbreak_hide', 0.75, 10.5], ['drying_rack', 1.55, 9], ['drying_rack_fish', -0.75, 9.5], ['knapping_kit', 0.6, 8.6]] as [string, number, number][]) {
    const [x, z] = r(a, d); P.push({ id, x, z, yaw: face(x, z), planted: true }); }
  return P;
}

export class Camp {
  group = new THREE.Group(); models: Model[] = []; mixers: THREE.AnimationMixer[] = [];
  /** resolves once the far things (dugout, herds) have streamed in after the scene is on screen */
  rest: Promise<void> = Promise.resolve();
  private async place(terrain: Terrain, p: ReturnType<typeof layout>[number]) {
    const id = SCANS[p.id] ?? p.id;
    const m = await loadModel(id).catch((e) => { console.warn('camp: skip', p.id, e.message); return null; }); if (!m) return;
    const g = m.root; g.rotation.y = p.yaw;
    // stand on the ground: lowest point of the model on the highest ground under its footprint
    const hw = Math.max(m.size.x, m.size.z) / 2; let gy = -Infinity;
    for (const [dx, dz] of [[0, 0], [hw, 0], [-hw, 0], [0, hw], [0, -hw]]) gy = Math.max(gy, terrain.heightAt(p.x + dx * 0.7, p.z + dz * 0.7));
    g.position.set(p.x, (p.planted ? gy : gy - m.box.min.y - Math.min(0.04, hw * 0.05)) - (p.sink ?? 0), p.z);
    if (m.gltf.animations.length) {
      const mx = new THREE.AnimationMixer(g); const clip = m.gltf.animations.find((a) => p.anim?.test(a.name)) ?? m.gltf.animations[0];
      const act = mx.clipAction(clip); act.time = Math.random() * clip.duration; act.play(); this.mixers.push(mx);
    }
    // phones: things out on the meadow (>30 m from the hearth) cast no sun shadow: each cascade drew every herd animal again
    if (matchMedia('(pointer: coarse)').matches && Math.hypot(p.x - CAMP.x, p.z - CAMP.z) > 30) g.traverse((o) => { o.castShadow = false; });
    this.group.add(g); this.models.push(m);
  }
  static async load(terrain: Terrain) {
    const c = new Camp(); const L = layout(), near = L.filter((p) => Math.hypot(p.x - CAMP.x, p.z - CAMP.z) < 20);
    for (const p of near) await c.place(terrain, p);
    // first load = the camp itself; the dugout and the herds out on the meadow stream in behind it
    c.far = L.filter((p) => !near.includes(p)); c.terrain = terrain;
    return c;
  }
  private far: ReturnType<typeof layout> = []; private terrain!: Terrain; private started = false;
  /** call once the scene is on screen (or at once for captures) */
  startRest() { if (this.started) return this.rest; this.started = true;
    this.rest = (async () => { for (const p of this.far) await this.place(this.terrain, p); })(); return this.rest;
  }
  update(dt: number) { for (const m of this.mixers) m.update(dt); }
}
