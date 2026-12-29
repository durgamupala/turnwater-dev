import * as THREE from 'three';
import type { Use } from '../contract';
import type { Fingers, MakeScene } from '../game';
import { alive } from '../moves/things';
import { CHEST, HIS, HUT, KITE, hut } from './hut21';
import { Stage, V, clamp, face, wrap } from './stage21';
/* The hut. No guards who walk in circles: everybody is asleep on his feet. You walk while his head sinks, and stand still when the belt jerks him awake */
type Phase = 'camp' | 'steps' | 'found' | 'look' | 'friend' | 'end';
const START = -7.2, NEAR = 0.15;
export const make: MakeScene = (g) => {
  const s = new Stage(g, 'hut'), h = hut(g, s, true), knife = new THREE.Group(); { const b = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.19, 0.004), s.mat(0xb7bcc0, { metalness: 0.6, roughness: 0.35 })), k = new THREE.Mesh(new THREE.BoxGeometry(0.026, 0.12, 0.02), s.mat(0x4a3422)); b.position.y = 0.155; knife.add(b, k); knife.name = 'knife'; s.root.add(knife); }
  const me = alive(g.you), guards = ['x_guard1', 'x_guard2', 'x_guard3'] as const; for (const w of guards) g.people.get(w)!.look(null); let at = 0, nod = 0, /** where he is in his short sleep, s */ cyc = 0, long = 3.4, awake = false, seen = 0, back = START, wrong = 0, count = 0, stir = 0; const looked = new Set<string>(); h.door(0.3); g.pace = 1.5; g.eye.yaw = 0; if (me) { knife.position.copy(me.hand('right')); knife.rotation.set(Math.PI / 2, 0, 0); knife.updateMatrixWorld(true); me.holds(knife, 'right'); }
  const S = { over: false, phase: 'camp' as Phase, get awake() { return awake; }, get nod() { return nod; },
    step: (dt: number) => {
      const y = g.you.pos, go = (p: Phase) => { S.phase = p; at = 0; }; at += dt; s.step(dt); g.sound.keep('wind', 0.16); g.sound.keep('fire', S.phase === 'camp' ? 0.1 : 0.3, V(1.75, 0.6, -1.7)); if (!me) knife.position.copy(g.you.hand('right')); y.x = clamp(y.x, -5, 5); y.z = Math.max(y.z, -22);
      /* his short sleep: three seconds and a bit, never more; then the belt */ cyc += dt; const wake = 1.7; if (!awake && cyc > long) { awake = true; cyc = 0; count++; g.sound.play('creak', V(HIS.x, 1.2, HIS.z)); g.sound.play('chair', V(HIS.x, 0.5, HIS.z), 0.6); if (S.phase === 'steps' && g.pull < 0.8) g.pull += 0.1; } else if (awake && cyc > wake) { awake = false; cyc = 0; long = [3.4, 2.6, 3.6, 2.3, 3.0, 2.4, 3.2, 2.5][count % 8]; } nod += ((awake ? 0 : clamp(cyc / Math.min(1.2, long * 0.5))) - nod) * Math.min(1, dt * (awake ? 16 : 5)); h.step(g.t, { nod, his: true, pull: S.phase === 'steps' ? 0.2 : 0.6 }); h.his.look(V(CHEST.x, CHEST.y - nod * 0.9, CHEST.z - nod * 0.55));
      for (const [i, w] of guards.entries()) { const p = g.people.get(w)!, d = Math.hypot(p.pos.x - y.x, p.pos.z - y.z); p.look(V(p.pos.x + Math.sin(p.yaw), 0.35 + Math.sin(g.t * 0.9 + i * 2) * 0.2, p.pos.z + Math.cos(p.yaw))); if (S.phase === 'camp' && d < 2.4 && i === stir) { stir++; g.talk(['S26.x_guard1.1', 'S26.x_guard2.1', 'S26.x_guard3.1'][i]); } }
      if (S.phase === 'camp') { g.goal = 'Get to the light'; if (y.z > START) { go('steps'); g.goal = 'Walk while his head sinks'; back = START; g.pace = 0.62; } }
      else if (S.phase === 'steps') { h.door(clamp(0.3 + (y.z + 6) * 0.25, 0.3, 1)); const v = g.thumbs.stick ? Math.hypot(g.thumbs.stick.dx, g.thumbs.stick.dy) : 0; if (awake && cyc > 0.32 && v > 12) seen += dt; else seen = Math.max(0, seen - dt * 0.6); g.goal = count > 5 ? null : awake ? 'Stand still' : 'Walk while his head sinks';
        if (seen > 0.4) { seen = 0; wrong++; h.his.yaw = HIS.yaw; g.talk(wrong % 2 ? 'S26.x_general.1' : 'S26.x_general.2'); g.sound.play('chair', V(HIS.x, 0.5, HIS.z)); g.dark = 0.85; y.z = back; y.x = 0; awake = false; cyc = 0; } g.dark = Math.max(0, g.dark - dt * 0.7); if (y.z > back + 2.6) back += 2.4; if (y.z > -3.4 && y.z < -2.4) y.x += (0 - y.x) * Math.min(1, dt * 3); if (y.z > NEAR && !awake) { go('found'); g.goal = null; g.dark = 0; } }
      else if (S.phase === 'found') { g.still = true; g.own = Math.min(1, g.own + dt * 1.4); const e = wrap(Math.atan2(CHEST.x - y.x, 2.3 - y.z) - g.eye.yaw); if (at < 2.4) { g.eye.yaw += e * Math.min(1, dt * 4); g.eye.pitch += (-0.3 - g.eye.pitch) * Math.min(1, dt * 4); } h.nora.look(g.you.pos.clone().setY(1.6)); if (at > 0.7) g.talk('S26.x_nora.1'); if (at > 2.4 && g.quiet) go('look'); }
      else if (S.phase === 'look') { /* now he looks round himself */ const A = V(Math.sin(g.eye.yaw) * Math.cos(g.eye.pitch), Math.sin(g.eye.pitch), Math.cos(g.eye.yaw) * Math.cos(g.eye.pitch)), E = g.cam.position; for (const [k, p] of [['kite', KITE], ['iron', CHEST], ['radio', V(0.3, 0.9, 1.02)], ['tooth', V(0, 0.95, 2.2)]] as const) if (p.clone().sub(E).normalize().dot(A) > 0.965 && !looked.has(k)) looked.add(k); g.pull = 0.5; if (g.thumbs.idle > 3 && at > 3) { /* whoever does not look about is shown it, slowly */ const k = !looked.has('kite') ? KITE : CHEST; const e = wrap(Math.atan2(k.x - y.x, k.z - y.z) - g.eye.yaw), p = Math.atan2(k.y - 1.62, Math.hypot(k.x - y.x, k.z - y.z)); g.eye.yaw += clamp(e, -0.5 * dt, 0.5 * dt); g.eye.pitch += clamp(p - g.eye.pitch, -0.5 * dt, 0.5 * dt); } if (looked.has('kite') && looked.has('iron') && at > 5 || at > 17) go('friend'); }
      else if (S.phase === 'friend') { g.talk('S26.you.1', 'S26.x_nora.2'); if (at > 2 && g.quiet) { go('end'); } } else if (at > 0.8) S.over = true;
      if (S.phase !== 'camp') void face;
    },
    uses: (): Use[] => [], things: () => s.list,
    robot: (_dt: number, r: Fingers) => { if (S.phase === 'camp') r.to(0, -6.9, 0.3); else if (S.phase === 'steps') { if (awake || cyc > long - 0.25) r.lift('left'); else r.to(0, 0.6, 0.1); } else r.lift('left'); },
    free: () => { me?.holds(null, 'right'); s.free(); g.own = 0; } };
  void HUT; return S;
};
