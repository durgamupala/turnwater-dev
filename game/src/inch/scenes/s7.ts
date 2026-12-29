import * as THREE from 'three';
import type { Use } from '../contract';
import type { MakeScene } from '../game';
import { TITLE } from '../ui/title';
/* The letter. Only its first line can be read */
type Phase = 'give' | 'read' | 'burn' | 'title';
export const make: MakeScene = (g) => {
  const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), ad = g.people.get('adam')!, env = g.find('envelope')!, let_ = g.find('letter')!; let at = 0; let_.visible = false; ad.move('give'); g.eye.yaw = -0.75; g.pace = 1.4; const mat = new THREE.MeshStandardMaterial({ color: 0xe9e2cf, side: THREE.DoubleSide, emissive: 0xffa040, emissiveIntensity: 0 }); (let_ as THREE.Mesh).material = mat;
  const S = { over: false, phase: 'give' as Phase,
    step: (dt: number) => { at += dt; g.sound.keep('river', g.dark > 0.9 ? 0 : 0.7, V(-40, -30, 118)); g.sound.keep('fire', g.dark > 0.9 ? 0 : 0.8, V(-38.6, 1, 106.2)); const y = g.you; ad.look(V(y.pos.x, 1.6, y.pos.z)); if (S.phase === 'give') { env.position.copy(ad.hand('right')).add(V(0, 0.06, 0)); g.talk('S7.adam.1'); return; } env.visible = false; /* you read it with your own eyes, then stand behind yourself again */ g.own = Math.max(0, Math.min(1, g.own + (S.phase === 'read' ? dt : -dt) / 0.7)); if (S.phase === 'read') g.eye.pitch += (-0.42 - g.eye.pitch) * Math.min(1, dt * 4); if (S.phase === 'read' || S.phase === 'burn') { const f = V(Math.sin(y.yaw), 0, Math.cos(y.yaw)), to = S.phase === 'read' ? y.pos.clone().addScaledVector(f, 0.42).setY(1.32) : V(-38.6, 1.12, 106.2); y.reach.left = S.phase === 'read' ? to.clone() : null; y.reach.right = to.clone(); let_.visible = true; let_.position.lerp(to, Math.min(1, dt * 6)); let_.rotation.set(-0.5, y.yaw + Math.PI, 0); if (S.phase === 'read' && at > 1) { g.talk('S7.letter.1'); if (at > 3.2) g.talk('S7.you.1'); } }
      if (S.phase === 'burn') { mat.emissiveIntensity = Math.min(1.5, at * 0.9); let_.scale.set(1, Math.max(0.05, 1 - Math.max(0, at - 1) / 2.6), 1); g.dark = Math.max(0, Math.min(1, (at - 2.4) / 1.2)); if (at > 4) { S.phase = 'title'; at = 0; g.title(true); } } else if (S.phase === 'title') { g.dark = 1; for (const t of TITLE.steps) if (at > t && at - dt <= t) g.sound.play('step'); if (at > TITLE.end) S.over = true; } },
    uses: (): Use[] => [{ id: 'envelope', deed: 'OPEN', at: V(-40.6, 1.3, 106.4), reach: 2, on: () => S.phase === 'give' && at > 1.2, act: () => { S.phase = 'read'; at = 0; g.sound.play('envelope'); g.still = true; let_.position.copy(env.position); } }, { id: 'brazier', deed: 'BURN', at: V(-38.6, 1, 106.2), reach: 2.2, on: () => S.phase === 'read' && at > 3.4, act: () => { S.phase = 'burn'; at = 0; g.sound.play('burn', V(-38.6, 1.1, 106.2)); } }],
    robot: (_dt: number, r: Parameters<ReturnType<MakeScene>['robot']>[1]) => { void r; const u = S.uses(); if (u[0].on() && at > 3) u[0].act(); else if (u[1].on() && at > 6) u[1].act(); }, free: () => mat.dispose() };
  return S;
};
