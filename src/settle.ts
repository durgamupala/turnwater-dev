import * as THREE from 'three';
import { CAMP, groundHeight } from './terrain';
import { matFor } from './inventions';
import { craftedForm } from './forms';
import type { Future } from './moments';
import { makePeople } from './people';

// Your People: Ama's band, the people you saved, keep living after the chapter. They grow while you are away (real
// hours, stored on the phone), build longhouses beside their tents, open fields, and use what they invented. Later
// (January) the World Clock server raids and trades between players' settlements across time.
export type Home = { founded: number; invention: string | null; word: string | null; visits: number };
const KEY = 'tw_home';
export function loadHome(): Home | null { try { const s = localStorage.getItem(KEY); return s ? JSON.parse(s) : null; } catch { return null; } }
export function foundHome(f: Future | null) {
  const h = loadHome() || { founded: Date.now(), invention: null, word: null, visits: 0 };
  if (f) { h.invention = f.need; h.word = f.their_word; }
  localStorage.setItem(KEY, JSON.stringify(h)); return h;
}
/** Growth from real time: a new person every 40 minutes at first, slowing as they settle; a home for every four. */
export function growth(h: Home, now = Date.now()) {
  const hours = Math.max(0, (now - h.founded) / 3.6e6);
  const pop = Math.min(64, 11 + Math.floor(hours * 1.5 / (1 + hours / 48)));
  const homes = Math.min(14, Math.floor((pop - 9) / 4) + 1), fields = Math.min(6, Math.floor(pop / 12));
  // when the next person arrives
  let mins = 0; for (let m = 1; m < 60 * 48; m++) { const hh = hours + m / 60; if (Math.min(64, 11 + Math.floor(hh * 1.5 / (1 + hh / 48))) > pop) { mins = m; break; } }
  return { pop, homes, fields, nextMins: mins, days: Math.floor(hours / 24) };
}

export function makeSettlement(scene: THREE.Scene, h: Home, best: Future | null) {
  const g = new THREE.Group(); scene.add(g);
  const G = growth(h);
  const rnd = (() => { let a = 91; return () => { a = (a * 1664525 + 1013904223) >>> 0; return a / 4294967296; }; })();
  const pine = matFor('pine'), oak = matFor('oak');
  const thatch = new THREE.MeshStandardMaterial({ color: 0x5e4c2e, roughness: 1 });
  const doors: THREE.Vector3[] = [];
  let placed = 0;
  for (let i = 0; i < 40 && placed < G.homes; i++) {
    const a = i * 2.39996 + 0.3, r = 19 + (i % 3) * 3.5 + rnd() * 2; const x = CAMP.x + Math.cos(a) * r, z = CAMP.z + Math.sin(a) * r;
    if (groundHeight(x, z) < 1.0 || x > 40) continue; // dry, flat ground west of the scree
    const o = new THREE.Group(); const W = 3.6, H = 2.2, L = 5.5 + rnd() * 2.5;
    const walls = new THREE.Mesh(new THREE.BoxGeometry(W, H, L), pine); walls.position.y = H / 2; o.add(walls);
    for (const sgn of [-1, 1]) { const rf = new THREE.Mesh(new THREE.BoxGeometry(W * 0.62, 0.2, L + 0.7), thatch); rf.position.set(sgn * W * 0.24, H + 0.88, 0); rf.rotation.z = -sgn * 0.82; o.add(rf); }
    for (const zz of [-L / 2, L / 2]) for (const xx of [-W / 2, W / 2]) { const post = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.14, H + 0.3, 8), oak); post.position.set(xx, (H + 0.3) / 2, zz); o.add(post); }
    o.position.set(x, groundHeight(x, z) - 0.05, z); o.rotation.y = Math.atan2(CAMP.x - x, CAMP.z - z) + Math.PI;
    o.traverse((m) => { if ((m as THREE.Mesh).isMesh) (m as THREE.Mesh).castShadow = (m as THREE.Mesh).receiveShadow = true; });
    g.add(o); placed++;
    doors.push(new THREE.Vector3(x + (CAMP.x - x) / r * 4, 0, z + (CAMP.z - z) / r * 4));
  }
  doors.forEach((d) => (d.y = groundHeight(d.x, d.z)));
  const soil = new THREE.MeshStandardMaterial({ color: 0x4a3626, roughness: 1 }), crop = new THREE.MeshStandardMaterial({ color: 0x6f7a2e, roughness: 0.9 });
  for (let f = 0; f < G.fields; f++) {
    const x = CAMP.x - 34 + (f % 3) * 12, z = CAMP.z - 20 + Math.floor(f / 3) * 18;
    for (let r2 = 0; r2 < 8; r2++) { const zz = z + r2 * 1.6; const s = new THREE.Mesh(new THREE.BoxGeometry(10, 0.16, 0.8), r2 % 2 ? soil : crop); s.position.set(x, groundHeight(x, zz) + 0.05, zz); s.receiveShadow = true; g.add(s); }
  }
  // what they invented, in use round the camp
  const w = best?.snaps[best.snaps.length - 1]?.works[0];
  if (best && w) for (let i = 0; i < Math.min(8, 1 + Math.floor(G.pop / 8)); i++) {
    const a = rnd() * 6.28, r = 6 + rnd() * 10; const x = CAMP.x + Math.cos(a) * r, z = CAMP.z + Math.sin(a) * r;
    const o = craftedForm(best.need, w.design, best.need === 'tower' ? 0.22 : 2.5); o.position.set(x, groundHeight(x, z), z); o.rotation.y = rnd() * 6; g.add(o);
    if (best.need === 'tower') break;
  }
  // the newcomers (the first eleven already live round the fires)
  const extra = Math.min(16, G.pop - 11);
  const band = extra > 0 && doors.length ? makePeople(scene, doors, extra, 23) : null;
  return { group: g, G, band, update(dt: number) { band?.update(dt); } };
}
