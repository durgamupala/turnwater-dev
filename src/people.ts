import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { groundHeight } from './terrain';

// The first people of the river mouth. Three bodies (tools/art/people.py), cloned into a small band; each person has
// a mind of a few lines: where they are going, what they are doing, and how they feel about the water.
export type Mood = 'calm' | 'alarm' | 'flee' | 'brace' | 'cheer';
type Person = {
  root: THREE.Object3D; mixer: THREE.AnimationMixer; acts: Record<string, THREE.AnimationAction>; clip: string;
  pos: THREE.Vector3; goal: THREE.Vector3; fire: THREE.Vector3; home: THREE.Vector3; speed: number; wait: number; yaw: number; rnd: () => number; tint: number; pinned?: THREE.Vector3;
};

const KINDS = ['man', 'woman', 'elder'];

export function makePeople(scene: THREE.Scene, homes: THREE.Vector3[], count = 12, seed = 5) {
  const people: Person[] = [];
  let mood: Mood = 'calm'; let focus = new THREE.Vector3(); let safe = new THREE.Vector3();
  let s = seed; const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  const loader = new GLTFLoader();
  const ready = Promise.all(KINDS.map((k) => loader.loadAsync(`/models/people_${k}.glb`))).then((gls) => {
    for (let i = 0; i < count; i++) {
      const gl = gls[i % gls.length];
      const root = cloneSkinned(gl.scene);
      const sc = 0.94 + rnd() * 0.1; root.scale.setScalar(sc);
      root.traverse((o) => {
        const m = o as THREE.SkinnedMesh; if (!m.isMesh) return;
        m.castShadow = true; m.frustumCulled = false;
        // each person their own dye: shift tunic/hood hue a little
        const mats = (Array.isArray(m.material) ? m.material : [m.material]).map((mm) => {
          const c = (mm as THREE.MeshStandardMaterial).clone();
          if (c.name === 'tunic' || c.name === 'hood') { const h = { h: 0, s: 0, l: 0 }; c.color.getHSL(h); c.color.setHSL((h.h + (rnd() - 0.5) * 0.08 + 1) % 1, h.s * (0.8 + rnd() * 0.4), h.l * (0.85 + rnd() * 0.3)); }
          if (c.name === 'hood') c.side = THREE.DoubleSide;
          return c;
        });
        m.material = Array.isArray(m.material) ? mats : mats[0];
      });
      const mixer = new THREE.AnimationMixer(root); const acts: Record<string, THREE.AnimationAction> = {};
      for (const clip of gl.animations) { const a = mixer.clipAction(clip); a.play(); a.weight = 0; a.time = rnd() * clip.duration; acts[clip.name] = a; }
      const home = homes[i % homes.length].clone().add(new THREE.Vector3((rnd() - 0.5) * 3, 0, (rnd() - 0.5) * 3));
      const f0 = homes[i % homes.length]; const a0 = rnd() * 6.28; const start = f0.clone().add(new THREE.Vector3(Math.cos(a0) * 2.2, 0, Math.sin(a0) * 2.2));
      const p: Person = { root, mixer, acts, clip: 'idle', pos: start.clone(), goal: start.clone(), fire: f0.clone(), home, speed: 1.2 + rnd() * 0.3, wait: rnd() * 4, yaw: rnd() * 6, rnd, tint: rnd() };
      scene.add(root); people.push(p);
    }
  });

  function pickCalmGoal(p: Person) {
    if (p.pinned) { p.goal.copy(p.pinned); p.fire.copy(p.pinned).add(new THREE.Vector3(-1, 0, 0)); p.wait = 99; return; }
    // gather round a fire (a ring outside the flames), or go about their own hut
    if (p.rnd() < 0.7) { p.fire.copy(homes[Math.floor(p.rnd() * homes.length)]); const a = p.rnd() * 6.28, r = 1.9 + p.rnd() * 0.9; p.goal.copy(p.fire).add(new THREE.Vector3(Math.cos(a) * r, 0, Math.sin(a) * r)); }
    else { p.goal.copy(p.home).add(new THREE.Vector3((p.rnd() - 0.5) * 6, 0, (p.rnd() - 0.5) * 6)); p.fire.copy(p.goal).add(new THREE.Vector3(p.rnd() - 0.5, 0, p.rnd() - 0.5)); }
    p.wait = 2 + p.rnd() * 6;
  }

  function setMood(m: Mood, at?: THREE.Vector3, refuge?: THREE.Vector3) {
    mood = m; if (at) focus.copy(at); if (refuge) safe.copy(refuge);
    for (const p of people) {
      if (m === 'flee' || (p.pinned && m !== 'calm')) { if (m !== 'flee') { p.goal.copy(p.pinned!); continue; } p.goal.copy(safe).add(new THREE.Vector3((p.rnd() - 0.5) * 8, 0, (p.rnd() - 0.5) * 8)); p.wait = 0; }
      if (m === 'calm') pickCalmGoal(p);
    }
  }

  const tmp = new THREE.Vector3();
  function update(dt: number) {
    for (const p of people) {
      let want = 'idle'; let moveSpeed = 0;
      const to = tmp.copy(p.goal).sub(p.pos); to.y = 0; const d = to.length();
      if (mood === 'calm') {
        if (d > 0.4) { want = 'walk'; moveSpeed = p.speed; }
        else if ((p.wait -= dt) < 0) pickCalmGoal(p);
      } else if (mood === 'alarm') {
        want = p.tint < 0.4 ? 'point' : 'idle';
      } else if (mood === 'flee') {
        if (d > 0.6) { want = 'run'; moveSpeed = 4.2 + p.tint; } else want = 'brace';
      } else want = mood;
      if (moveSpeed > 0) {
        to.normalize(); p.pos.addScaledVector(to, Math.min(d, moveSpeed * dt));
        const yaw = Math.atan2(to.x, to.z); let dy = yaw - p.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); p.yaw += dy * Math.min(1, dt * 8);
      } else if (mood !== 'calm') {
        const yaw = Math.atan2(focus.x - p.pos.x, focus.z - p.pos.z); let dy = yaw - p.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); p.yaw += dy * Math.min(1, dt * 4);
      }
      else if (mood === 'calm' && d <= 0.4) { const yaw = Math.atan2(p.fire.x - p.pos.x, p.fire.z - p.pos.z); let dy = yaw - p.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); p.yaw += dy * Math.min(1, dt * 3); }
      for (const q of people) { if (q === p) continue; const dx = p.pos.x - q.pos.x, dz = p.pos.z - q.pos.z, dd = dx * dx + dz * dz;
        if (dd < 0.55 && dd > 1e-6) { const k = (0.75 - Math.sqrt(dd)) * dt * 3 / Math.sqrt(dd); p.pos.x += dx * k; p.pos.z += dz * k; } }
      for (const f of homes) { const dx = p.pos.x - f.x, dz = p.pos.z - f.z, dd = Math.hypot(dx, dz); if (dd < 1.4 && dd > 1e-3) { p.pos.x = f.x + dx / dd * 1.4; p.pos.z = f.z + dz / dd * 1.4; } }
      p.pos.y = groundHeight(p.pos.x, p.pos.z);
      p.root.position.copy(p.pos); p.root.rotation.y = p.yaw;
      for (const [n, a] of Object.entries(p.acts)) a.weight += ((n === want ? 1 : 0) - a.weight) * Math.min(1, dt * 6);
      if (p.acts.walk) p.acts.walk.timeScale = moveSpeed > 0 && want === 'walk' ? moveSpeed / 1.25 : 1;
      p.mixer.update(dt);
    }
  }
  /** Keep one person at a spot (e.g. fishing at the river) until released; released, they run home. */
  function pin(i: number, at: THREE.Vector3 | null) {
    const p = people[i]; if (!p) return;
    if (at) { p.pinned = at.clone(); p.pos.copy(at); p.goal.copy(at); p.fire.copy(at).add(new THREE.Vector3(-3, 0, 0)); }
    else { p.pinned = undefined; p.goal.copy(p.home); }
  }
  return { people, ready, update, setMood, pin, get mood() { return mood; } };
}
