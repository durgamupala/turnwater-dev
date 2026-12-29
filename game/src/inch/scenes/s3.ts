import * as THREE from 'three';
import type { Use } from '../contract';
import type { MakeScene } from '../game';
import { Robot } from '../robot';
import { ThreeBall } from '../three';
/* Three-ball in the yard. All rules are in three.ts; here they get bodies */
export const make: MakeScene = (g) => {
  const T = new ThreeBall(g.h, (l) => g.say(l), Math.random, (k, at, v) => g.sound.play(k, at ? new THREE.Vector3(at.x, at.y, at.z) : undefined, v)), theo = g.people.get('theo')!, adam = g.people.get('adam')!, maia = g.people.get('maia')!; g.pace = 2.6;
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.14, 0.07, 18), new THREE.MeshStandardMaterial({ color: 0x3f3a34 })); cap.name = 'cap'; cap.castShadow = true; cap.visible = false; g.world.add(cap); maia.pos.y = 0.55; maia.move('sit'); let robot: Robot | null = null, capOn = true; const at = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  const S = { over: false,
    step: (dt: number) => {
      if (g.thumbs.idle > 0.8) g.eye.pitch += (-0.06 - g.eye.pitch) * Math.min(1, dt * 1.5); /* the yard stays level when you leave the view alone */ g.eye.wantDist = 3.5; g.eye.wantSide = g.cam.aspect < 0.8 ? 1.05 : 1.25; g.eye.addPitch = g.cam.aspect < 0.8 ? -0.13 : -0.05; T.step(dt); for (const [b, p] of [[T.theo, theo], [T.adam, adam]] as const) { p.pos.set(b.x, 0, b.z); p.yaw = b.yaw; p.move(b.act === 'wind' ? 'aim' : b.act === 'run' || b.act === 'stand' ? (b.act === 'run' ? 'run' : 'stand') : b.act, { once: b.at < dt * 1.5 }); p.look(at(g.you.pos.x, 1.5, g.you.pos.z)); b.has.forEach((f, i) => { const o = g.find(f.id); if (!o) return; const q = p.hand((b.act === 'wind' ? i === 0 : i === 1) ? 'right' : 'left'); o.position.copy(q); o.visible = true; }); p.held = b.has.map((f) => g.find(f.id)!).filter(Boolean); }
      maia.look(at(g.you.pos.x, 1.5, g.you.pos.z)); g.h.targets = T.bros.map((b) => ({ id: b.id, p: T.chest(b), r: 0.6 })); g.blink = T.blink; g.score = T.phase === 'game' || T.phase === 'rest' ? [T.you, T.them] : null; g.goal = T.phase === 'one' || T.phase === 'two' ? 'Catch what they throw' : null;
      if (T.cap && capOn) { capOn = false; cap.visible = true; cap.position.set(T.cap.x, 0.035, T.cap.z); } if (!T.cap && T.phase === 'game') cap.visible = false; if (T.phase === 'end') S.over = true;
    },
    uses: (): Use[] => { const y = g.you.pos, free = !g.h.hand.right.has, ball = free && !g.h.fist ? g.h.things.find((f) => f.state === 'rest' && Math.hypot(f.p.x - y.x, f.p.z - y.z) < 1.5) : undefined; return [
      { id: 'throw', deed: 'THROW', at: at(y.x, 1.4, y.z), reach: 9, on: () => !!g.h.fist, act: () => { g.h.hurl(); g.you.move('throw', { once: true }); } }, { id: ball?.id ?? 'ball', deed: 'TAKE', at: ball ? at(ball.p.x, ball.p.y, ball.p.z) : y, reach: 1.6, on: () => !!ball, act: () => { if (ball) g.h.take(ball); } },
      { id: 'again', deed: 'AGAIN', at: y, reach: 99, on: () => T.phase === 'rest', act: () => T.ask() }, { id: 'soup_pot', deed: 'TAKE', at: at(60.2, 0.9, -30.4), reach: 2, on: () => T.phase === 'rest', act: () => T.enough() }, { id: 'yard_gate', deed: 'OPEN', at: at(62.4, 1, -17), reach: 1.4, on: () => T.phase === 'rest', act: () => T.enough() } ]; },
    robot: (dt: number, r: Parameters<ReturnType<MakeScene>['robot']>[1]) => { if (T.phase === 'rest' && T.at > 1.2) { if (T.again < 1) T.ask(); else T.enough(); return; } if (T.phase === 'soup' || T.phase === 'hello') return; robot ??= new Robot('good', g.h, g.thumbs, T, Math.random); robot.step(dt); void r; },
    free: () => { cap.geometry.dispose(); g.world.remove(cap); }, T };
  return S;
};
