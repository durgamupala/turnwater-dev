import * as THREE from 'three';
import type { Use } from '../contract';
import type { MakeScene } from '../game';
import { WAYS } from '../map';
import { Carry, Sink, standing } from '../moves/pair';
import { alive } from '../moves/things';
/* Carrying Theo home. The ordinary way: two hands, a slow walk, nobody speaks */
export const make: MakeScene = (g) => {
  const P = g.people, th = P.get('theo')!, jo = P.get('jonas')!, ma = P.get('maia')!, ad = P.get('adam')!; let k = 0, on = false, leg = 1, dir = 0; const trail: THREE.Vector3[] = []; th.move('lie'); th.yaw = Math.PI; jo.move('kneel'); g.room('theo', -9); g.goal = 'Take Theo home'; g.pace = 1.4;
  const me = alive(g.you), hTheo = alive(th), hJonas = alive(jo), whole = !!(me && hTheo && hJonas), stood = whole ? standing(hTheo!) : null; let carry: Carry | null = null; if (whole) { new Sink(hTheo!, { x: 27.5, z: -18.9 }, 1); for (let i = 0; i < 5; i++) hTheo!.step(1 / 30); }
  /** Adam goes ahead and opens; at the door it grows dark */ const goOn = (dt: number) => { const y = g.you.pos; if (k >= 1) { { g.room('adam', -9); if (g.go('adam', 48.9, -20.4, 0.95, dt)) { g.open('lane_door', true); } } } if (y.x > 47.6) { g.dark = Math.min(1, g.dark + dt / 1.2); if (g.dark >= 1) S.over = true; } };
  const S = { over: false,
    step: (dt: number) => {
      const y = g.you.pos; /* behind the door the soup still boils */ g.sound.keep('soup', Math.max(0, Math.min(1, (y.x - 39) / 7)), new THREE.Vector3(50.6, 1, -20.4)); /* you see whom you carry, not only your own back */ if (whole && on) { g.eye.wantSide = 1.75; g.eye.wantDist = 3.5; } if (!on) return; if (whole) { if (!carry) { carry = new Carry(me!, hTheo!, hJonas!, stood!, Math.PI, -1); g.still = g.led = true; /* she steps back and gives the men room */ alive(ma)?.go([new THREE.Vector3(ma.pos.x + 0.35, 0, ma.pos.z - 0.38)], { yaw: ma.yaw }); for (const w of ['theo', 'jonas', 'maia'] as const) g.room(w, -9); } carry.step(dt); k = carry.free ? 1 : 0; if (carry.free) g.still = false; g.pace = 0.68; if (k) { /* Maia walks at his side */ const L = th.pos, w = g.you.yaw, sx = Math.cos(w), sz = -Math.sin(w), s = (ma.pos.x - L.x) * sx + (ma.pos.z - L.z) * sz > 0 ? 1 : -1; g.go('maia', L.x + sx * s * 0.72, L.z + sz * s * 0.72, 0.9, dt, 0.15); } goOn(dt); return; } k = Math.min(1, k + dt / 1.6); g.pace = k < 1 ? 0 : 0.55; g.you.move('carry'); jo.move('carry'); th.move('stand'); th.flat = k; g.room('jonas', -9); g.room('maia', -9); if (!trail.length || trail[0].distanceTo(y) > 0.05) trail.unshift(y.clone()); if (trail.length > 80) trail.pop();
      /* he lies between you and Jonas, along the way you have come */ const back = (d: number) => { let l = d; for (let i = 1; i < trail.length; i++) { const e = trail[i].distanceTo(trail[i - 1]); if (e >= l) return trail[i - 1].clone().lerp(trail[i], l / e); l -= e; } return new THREE.Vector3(y.x + Math.sin(dir) * l, y.y, y.z + Math.cos(dir) * l); }; if (trail.length < 3) dir = Math.atan2(27.2 - y.x, -19.6 - y.z); const a = back(0.35), b = back(2.05); th.pos.lerp(b.clone().lerp(a, 0.02), Math.min(1, dt * 5)); jo.pos.lerp(b.addScaledVector(b.clone().sub(a).normalize(), 0.12), Math.min(1, dt * 5)); const w = Math.atan2(a.x - jo.pos.x, a.z - jo.pos.z); jo.yaw = w; th.yaw = w + Math.PI; const side = new THREE.Vector3(Math.cos(w), 0, -Math.sin(w)); ma.pos.lerp(th.pos.clone().lerp(y, 0.4).addScaledVector(side, -0.62), Math.min(1, dt * 3)); ma.yaw = w;
      goOn(dt);
    },
    uses: (): Use[] => [{ id: 'theo', deed: 'LIFT', at: new THREE.Vector3(27.5, 0.6, -19.25), reach: 2.2, on: () => !on, act: () => { on = true; } }],
    robot: (_dt: number, r: Parameters<ReturnType<MakeScene>['robot']>[1]) => { if (!on) { if (g.t > 0.5) S.uses()[0].act(); return; } const w = WAYS.S6; if (k >= 1 && leg < w.length && r.to(...w[leg], 0.25)) leg++; }, free: () => { carry?.end(); g.led = false; } };
  return S;
};
