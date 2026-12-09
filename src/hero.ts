import * as THREE from 'three';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { gltf, asset } from './loader';
import { groundHeight } from './terrain';
import type { Rewindable } from './powers';

// The Walker: the player. A traveller out of Veyra's future, in a deep-current coat with a warm amber lining, and a
// thread of light at the wrists that brightens when time bends. Third-person camera that stays behind and a little
// above, turns with the stick, and keeps the ground out of the lens.
const DYE: Record<string, [number, number]> = { tunic: [0x14384c, 0.65], hood: [0x0b2a3c, 0.7], wrap: [0xc9822c, 0.6] };

export type Blocker = { x: number; z: number; r: number };
export function makeHero(scene: THREE.Scene, kind: 'woman' | 'man' = 'woman') {
  const root = new THREE.Group(); scene.add(root);
  const pos = new THREE.Vector3(); let yaw = 0, speed = 0;
  let mixer: THREE.AnimationMixer | null = null; const acts: Record<string, THREE.AnimationAction> = {};
  const glowMat = new THREE.MeshBasicMaterial({ color: 0xffb04a, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false });
  const halo = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.018, 6, 48).rotateX(Math.PI / 2), glowMat); halo.position.y = 0.05; root.add(halo);
  const light = new THREE.PointLight(0xffa040, 0, 6, 2); light.position.y = 1.2; root.add(light);
  const ready = gltf().loadAsync(asset(`models/people_${kind}.glb`)).then((gl) => {
    const body = cloneSkinned(gl.scene); body.scale.setScalar(1.0);
    body.traverse((o) => {
      const m = o as THREE.SkinnedMesh; if (!m.isMesh) return;
      m.castShadow = true; m.frustumCulled = false;
      const mats = (Array.isArray(m.material) ? m.material : [m.material]).map((mm) => {
        const c = (mm as THREE.MeshStandardMaterial).clone(); const d = DYE[c.name];
        if (d) { c.color.set(d[0]); c.roughness = d[1]; }
        if (c.name === 'hood') c.side = THREE.DoubleSide;
        return c;
      });
      m.material = Array.isArray(m.material) ? mats : mats[0];
    });
    root.add(body);
    mixer = new THREE.AnimationMixer(body);
    for (const clip of gl.animations) { const a = mixer.clipAction(clip); a.play(); a.weight = clip.name === 'idle' ? 1 : 0; acts[clip.name] = a; }
  });
  let pose: string | null = null; // a held pose (point, cheer, brace) overrides locomotion
  const camYaw = { v: 0 }; let camPitch = 0.32; const camPos = new THREE.Vector3(); let camInit = false;
  let glow = 0;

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
    if (speed > 0.05) {
      pos.x += Math.sin(yaw) * speed * dt; pos.z += Math.cos(yaw) * speed * dt;
      for (const b of blockers) { const dx = pos.x - b.x, dz = pos.z - b.z, d = Math.hypot(dx, dz); if (d < b.r && d > 1e-4) { pos.x = b.x + dx / d * b.r; pos.z = b.z + dz / d * b.r; } }
    }
    pos.y = groundHeight(pos.x, pos.z);
    root.position.copy(pos); root.rotation.y = yaw;
    // animation blend: idle / walk / run, or a held pose
    const loco = pose || (speed < 0.3 ? 'idle' : speed < 3.2 ? 'walk' : 'run');
    for (const [n, a] of Object.entries(acts)) a.weight += ((n === loco ? 1 : 0) - a.weight) * Math.min(1, dt * 8);
    if (acts.walk) acts.walk.timeScale = Math.max(0.6, speed / 1.3); if (acts.run) acts.run.timeScale = Math.max(0.7, speed / 5.2);
    mixer?.update(dt);
    glowMat.opacity = glow * 0.8; light.intensity = glow * 6; halo.scale.setScalar(1 + Math.sin(performance.now() * 0.006) * 0.05);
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
    if (!camInit) { camPos.copy(want3); camInit = true; }
    camPos.lerp(want3, Math.min(1, dt * 6));
    camera.position.copy(camPos); camera.lookAt(target);
  }
  const rew: Rewindable = {
    save: () => [pos.x, pos.z, yaw],
    load: (s) => { const a = s as number[]; pos.x = a[0]; pos.z = a[1]; yaw = a[2]; speed = 0; },
  };
  return {
    root, ready, update, rew, pos, camYaw,
    get yaw() { return yaw; }, set yaw(v: number) { yaw = v; },
    place(x: number, z: number, y: number, camBehind = true) { pos.set(x, groundHeight(x, z), z); yaw = y; if (camBehind) camYaw.v = y + Math.PI; camInit = false; },
    setPose(p: string | null) { pose = p; },
    setGlow(g: number) { glow = g; },
  };
}
export type Hero = ReturnType<typeof makeHero>;
