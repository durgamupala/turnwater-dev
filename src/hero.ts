import * as THREE from 'three';
import { makeActor, type Actor } from './cast';
import { groundHeight } from './terrain';
import type { Rewindable } from './powers';

// The Walker: the player. A traveller out of Veyra's future, in a deep-current coat with a warm amber lining, and a
// thread of light at the wrists that brightens when time bends. Third-person camera that stays behind and a little
// above, turns with the stick, and keeps the ground out of the lens.

export type Blocker = { x: number; z: number; r: number };
export function makeHero(scene: THREE.Scene, kind: 'woman' | 'man' = 'woman') {
  const root = new THREE.Group(); scene.add(root);
  const pos = new THREE.Vector3(); let yaw = 0, speed = 0;
  const glowMat = new THREE.MeshBasicMaterial({ color: 0xffb04a, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false });
  const halo = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.018, 6, 48).rotateX(Math.PI / 2), glowMat); halo.position.y = 0.05; root.add(halo);
  const light = new THREE.PointLight(0xffa040, 0, 6, 2); light.position.y = 1.2; root.add(light);
  let actor: Actor | null = null;
  const ready = makeActor('walker').then((ac) => { actor = ac; root.add(ac.body); });
  let pose: string | null = null; // a held pose (point, cheer, brace) overrides locomotion
  const camYaw = { v: 0 }; let camPitch = 0.32; const camPos = new THREE.Vector3(); let camInit = false;
  let glow = 0; let locked = false;
  const occluders: THREE.Object3D[] = []; const ray = new THREE.Raycaster();

  function update(dt: number, move: { x: number; y: number }, blockers: Blocker[], camera: THREE.PerspectiveCamera, look: number, lookPitch: number, aim?: THREE.Vector3 | null, frame?: THREE.Vector3 | null) {
    camYaw.v += look; camPitch = THREE.MathUtils.clamp(camPitch + lookPitch, 0.08, 0.9);
    // stick is camera-relative
    const m = Math.min(1, Math.hypot(move.x, move.y));
    const want = m * 6.2;
    speed += (want - speed) * Math.min(1, dt * 8);
    if (m > 0.05) {
      const fwd = camYaw.v + Math.PI - Math.atan2(move.x, move.y);
      let d = fwd - yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); yaw += d * Math.min(1, dt * 10);
    } else if (aim) {
      const fy = Math.atan2(aim.x - pos.x, aim.z - pos.z); let d = fy - yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); yaw += d * Math.min(1, dt * 5);
    }
    if (speed > 0.05 && !locked) {
      const ox = pos.x, oz = pos.z;
      pos.x += Math.sin(yaw) * speed * dt; pos.z += Math.cos(yaw) * speed * dt;
      // the shore and the edge of the valley stop the Walker (no walking into the river or the sea)
      if (groundHeight(pos.x, pos.z) < 0.55 || Math.abs(pos.x - 20) > 110 || pos.z < -150 || pos.z > 90) {
        // slide along the shore instead of sticking
        if (groundHeight(pos.x, oz) >= 0.55 && Math.abs(pos.x - 20) <= 110) pos.z = oz;
        else if (groundHeight(ox, pos.z) >= 0.55 && pos.z > -150 && pos.z < 90) pos.x = ox;
        else { pos.x = ox; pos.z = oz; }
      }
      for (const b of blockers) { const dx = pos.x - b.x, dz = pos.z - b.z, d = Math.hypot(dx, dz); if (d < b.r && d > 1e-4) { pos.x = b.x + dx / d * b.r; pos.z = b.z + dz / d * b.r; } }
    }
    pos.y = groundHeight(pos.x, pos.z);
    root.position.copy(pos); root.rotation.y = yaw;
    // animation blend: idle / walk / run, or a held pose
    const loco = pose || (speed < 0.3 ? 'idle' : speed < 2.4 ? 'walk' : speed < 4.6 ? 'jog' : 'run');
    if (actor) {
      actor.play(loco, 0.22);
      actor.speed('walk', THREE.MathUtils.clamp(speed / 1.45, 0.6, 1.6)); actor.speed('jog', THREE.MathUtils.clamp(speed / 3.6, 0.7, 1.3)); actor.speed('run', THREE.MathUtils.clamp(speed / 6.0, 0.7, 1.2));
      actor.update(dt);
    }
    glowMat.opacity = glow * 0.8; light.intensity = glow * 1.2; halo.scale.setScalar(1 + Math.sin(performance.now() * 0.006) * 0.05);
    // camera: behind the Walker, auto-turning toward the walking direction when the player is not looking around
    if (Math.abs(look) < 1e-4 && speed > 1.5 && m > 0.2) {
      const behind = yaw + Math.PI; let d = behind - camYaw.v; d = Math.atan2(Math.sin(d), Math.cos(d)); camYaw.v += d * Math.min(1, dt * 0.9);
    }
    // framing a threat: swing behind the Walker so the threat is ahead, pull back and look between them
    let dist = 7.2, up = 1.3;
    const target = new THREE.Vector3(pos.x, pos.y + up, pos.z);
    if (frame && Math.abs(look) < 1e-4) {
      const fy = Math.atan2(frame.x - pos.x, frame.z - pos.z) + Math.PI; let d = fy - camYaw.v; d = Math.atan2(Math.sin(d), Math.cos(d)); camYaw.v += d * Math.min(1, dt * 1.6);
      const gap = Math.hypot(frame.x - pos.x, frame.z - pos.z);
      dist = THREE.MathUtils.clamp(8 + gap * 0.45, 8, 20);
      target.lerp(frame, 0.6);
      camPitch += (0.14 - camPitch) * Math.min(1, dt * 1.5);
    }
    const want3 = target.clone().add(new THREE.Vector3(Math.sin(camYaw.v) * Math.cos(camPitch) * dist, Math.sin(camPitch) * dist, Math.cos(camYaw.v) * Math.cos(camPitch) * dist));
    const floor = groundHeight(want3.x, want3.z) + 0.8; if (want3.y < floor) want3.y = floor;
    // keep the lens out of huts: pull in along the boom until clear
    for (const b of blockers) {
      const dx = want3.x - b.x, dz = want3.z - b.z; if (Math.hypot(dx, dz) < b.r + 0.6) {
        for (let k = 0.9; k > 0.15; k -= 0.05) { const px = target.x + (want3.x - target.x) * k, pz = target.z + (want3.z - target.z) * k; if (Math.hypot(px - b.x, pz - b.z) > b.r + 0.6) { want3.x = px; want3.z = pz; want3.y = target.y + (want3.y - target.y) * k; break; } }
      }
    }
    // anything solid between the Walker and the lens (huts, racks, towers): bring the lens in front of it
    if (occluders.length) {
      const dir = want3.clone().sub(target); const len = dir.length(); dir.divideScalar(len);
      ray.set(target, dir); ray.far = len;
      const hit = ray.intersectObjects(occluders, true)[0];
      if (hit) want3.copy(target).addScaledVector(dir, Math.max(1.2, hit.distance - 0.4));
    }
    if (!camInit) { camPos.copy(want3); camInit = true; }
    camPos.lerp(want3, Math.min(1, dt * 6));
    camera.position.copy(camPos); camera.lookAt(target);
  }
  const rew: Rewindable = {
    save: () => [pos.x, pos.z, yaw],
    load: (s) => { const a = s as number[]; pos.x = a[0]; pos.z = a[1]; yaw = a[2]; speed = 0; },
  };
  return {
    root, ready, update, rew, pos, camYaw, occluders,
    get yaw() { return yaw; }, set yaw(v: number) { yaw = v; },
    place(x: number, z: number, y: number, camBehind = true) { pos.set(x, groundHeight(x, z), z); yaw = y; if (camBehind) camYaw.v = y + Math.PI; camInit = false; },
    setPose(p: string | null) { pose = p; },
    setGlow(g: number) { glow = g; },
    lock(l: boolean) { locked = l; if (l) speed = 0; },
  };
}
export type Hero = ReturnType<typeof makeHero>;
