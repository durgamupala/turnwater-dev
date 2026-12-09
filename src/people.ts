import * as THREE from 'three';
import { makeActor, BAND, type Actor } from './cast';
import { groundHeight } from './terrain';

// The first people of the river mouth. Three bodies (tools/art/people.py), cloned into a small band; each person has
// a mind of a few lines: where they are going, what they are doing, and how they feel about the water.
export type Mood = 'calm' | 'alarm' | 'flee' | 'brace' | 'cheer';
type Person = {
  root: THREE.Object3D; actor: Actor;
  pos: THREE.Vector3; goal: THREE.Vector3; fire: THREE.Vector3; home: THREE.Vector3; speed: number; wait: number; yaw: number; rnd: () => number; tint: number; pinned?: THREE.Vector3;
};


export function makePeople(scene: THREE.Scene, homes: THREE.Vector3[], count = 12, seed = 5) {
  const people: Person[] = [];
  let mood: Mood = 'calm'; let focus = new THREE.Vector3(); let safe = new THREE.Vector3();
  let s = seed; const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  // each person is a cast member (cast.ts) with their own build, cloth tint and height
  const TINTS = [0xffffff, 0xd8c8a8, 0xb8c8b0, 0xe0b8a0, 0xc0c8d8, 0xf0e0c0];
  const ready = Promise.all(Array.from({ length: count }, (_, i) => makeActor(BAND[i % BAND.length], { tint: TINTS[i % TINTS.length], scale: 0.95 + rnd() * 0.08 }))).then((actors) => {
    actors.forEach((actor, i) => {
      const root = new THREE.Group(); root.add(actor.body);
      actor.mixer.update(rnd() * 3);
      const home = homes[i % homes.length].clone().add(new THREE.Vector3((rnd() - 0.5) * 3, 0, (rnd() - 0.5) * 3));
      const f0 = homes[i % homes.length]; const a0 = rnd() * 6.28; const start = f0.clone().add(new THREE.Vector3(Math.cos(a0) * 2.2, 0, Math.sin(a0) * 2.2));
      const p: Person = { root, actor, pos: start.clone(), goal: start.clone(), fire: f0.clone(), home, speed: 1.2 + rnd() * 0.3, wait: rnd() * 4, yaw: rnd() * 6, rnd, tint: rnd() };
      scene.add(root); people.push(p);
    });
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

  // at the fire people talk, fold their arms, sit
  const IDLES = ['talk', 'idle', 'arms', 'sit', 'talk', 'idle'];
  const tmp = new THREE.Vector3();
  function update(dt: number) {
    for (const p of people) {
      let want = 'idle'; let moveSpeed = 0;
      const to = tmp.copy(p.goal).sub(p.pos); to.y = 0; const d = to.length();
      if (mood === 'calm') {
        if (d > 0.4) { want = 'walk'; moveSpeed = p.speed; }
        else { want = IDLES[Math.floor(p.tint * IDLES.length)]; if ((p.wait -= dt) < 0) pickCalmGoal(p); }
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
      p.actor.play(want, 0.3);
      if (want === 'walk') p.actor.speed('walk', moveSpeed / 1.45); if (want === 'run') p.actor.speed('run', moveSpeed / 6);
      p.actor.update(dt);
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
