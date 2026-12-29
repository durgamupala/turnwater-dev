import * as THREE from 'three';
import type { MakeScene } from '../game';
import { Stage, V, clamp, see } from './stage21';
/* S24.6, after the forty: the workshop, seven in the morning. Two cups on the sill, a broom, nobody. Nothing to do: that is the point. Far off, by the river, one light */
type Phase = 'cups' | 'broom' | 'light' | 'end';
export const make: MakeScene = (g) => {
  const s = new Stage(g, 'seven'), CUPS = V(54.7, 1.0, -23.36), FAR = V(93.6, 6.35, -66.9); let at = 0, black = 1.4; g.own = 1; g.still = true; g.noSend = true; g.eye.yaw = Math.PI / 2; g.eye.pitch = -0.1;
  const broom = new THREE.Group(); { const h = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.013, 1.25, 10), s.mat(0x9a7a52)), k = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.08, 10), s.mat(0x4a3a28)), b = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.12, 0.3, 26, 3).scale(1, 1, 0.55), s.mat(0x8f7440)); { const p = b.geometry.getAttribute('position'); for (let i = 0; i < p.count; i++) if (i % 2) { p.setX(i, p.getX(i) * 0.86); p.setZ(i, p.getZ(i) * 0.86); } b.geometry.computeVertexNormals(); } h.position.y = 0.86; k.position.y = 0.31; b.position.y = 0.15; broom.add(h, k, b); broom.name = 'broom'; for (const m of [h, k, b]) m.castShadow = m.receiveShadow = true; s.root.add(broom); } broom.position.set(54.52, 0, -22.28); broom.rotation.set(0, 0, -0.1);
  /* one light by the river */ const far = new THREE.Mesh(new THREE.SphereGeometry(0.27, 14, 10), new THREE.MeshBasicMaterial({ color: 0xffb765, fog: false })); far.name = 'far_light'; far.position.copy(FAR); s.root.add(far);
  const S = { over: false, phase: 'cups' as Phase,
    step: (dt: number) => { const go = (p: Phase) => { S.phase = p; at = 0; }; at += dt; s.step(dt); black = Math.max(0, black - dt * 0.6); g.goal = null;
      /* seven o'clock */ if (S.phase !== 'end') for (let i = 0; i < 7; i++) { const t = 0.8 + i * 1.25; if (g.t >= t && g.t - dt < t) g.sound.play('bell', V(80, 24, 3.6), 0.5); }
      if (S.phase === 'cups') { see(g, CUPS.x, CUPS.y, CUPS.z, dt, 1.4); if (at > 4) go('broom'); }
      else if (S.phase === 'broom') { see(g, 54.5, 0.8, -22.2, dt, 1.3); if (at > 3) go('light'); }
      else if (S.phase === 'light') { see(g, FAR.x, FAR.y - 4, FAR.z + 2, dt, 1.2); /* the eye goes to it */ g.eye.wantFov = Math.max(46, 72 - at * 7); if (at > 5) go('end'); }
      else { black = Math.max(black, clamp(at / 1.6) + dt); if (at > 2.2) S.over = true; }
      g.dark = clamp(black); far.scale.setScalar(1 + Math.sin(g.t * 5) * 0.06); },
    things: () => s.list, robot: () => undefined, free: () => { g.own = 0; g.eye.wantFov = null; s.free(); } };
  return S;
};
