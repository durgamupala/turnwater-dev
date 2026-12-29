import * as THREE from 'three';
import type { Use } from '../contract';
import type { MakeScene } from '../game';
import { WAYS } from '../map';
/* Carrying Theo home. The ordinary way: two hands, a slow walk, nobody speaks */
export const make: MakeScene = (g) => {
  const P = g.people, th = P.get('theo')!, jo = P.get('jonas')!, ma = P.get('maia')!, ad = P.get('adam')!; let k = 0, on = false, leg = 1, dir = 0; const trail: THREE.Vector3[] = []; th.move('lie'); th.yaw = Math.PI; jo.move('kneel'); g.room('theo', -9); g.goal = null; g.pace = 1.4;
  const S = { over: false,
    step: (dt: number) => {
      const y = g.you.pos; if (!on) return; k = Math.min(1, k + dt / 1.6); g.pace = k < 1 ? 0 : 0.55; g.you.move('carry'); jo.move('carry'); th.move('stand'); th.flat = k; g.room('jonas', -9); g.room('maia', -9); if (!trail.length || trail[0].distanceTo(y) > 0.05) trail.unshift(y.clone()); if (trail.length > 80) trail.pop();
      /* he lies between you and Jonas, along the way you have come */ const back = (d: number) => { let l = d; for (let i = 1; i < trail.length; i++) { const e = trail[i].distanceTo(trail[i - 1]); if (e >= l) return trail[i - 1].clone().lerp(trail[i], l / e); l -= e; } return new THREE.Vector3(y.x + Math.sin(dir) * l, y.y, y.z + Math.cos(dir) * l); }; if (trail.length < 3) dir = Math.atan2(27.2 - y.x, -19.6 - y.z); const a = back(0.35), b = back(2.05); th.pos.lerp(b.clone().lerp(a, 0.02), Math.min(1, dt * 5)); jo.pos.lerp(b.addScaledVector(b.clone().sub(a).normalize(), 0.12), Math.min(1, dt * 5)); const w = Math.atan2(a.x - jo.pos.x, a.z - jo.pos.z); jo.yaw = w; th.yaw = w + Math.PI; const side = new THREE.Vector3(Math.cos(w), 0, -Math.sin(w)); ma.pos.lerp(th.pos.clone().lerp(y, 0.4).addScaledVector(side, -0.62), Math.min(1, dt * 3)); ma.yaw = w;
      if (k >= 1) { if (y.x > 44 || ad.pos.x > 30 || y.x > 30) { if (g.go('adam', 48.9, -20.4, 0.95, dt)) { g.open('lane_door', true); } } } if (y.x > 47.6) { g.dark = Math.min(1, g.dark + dt / 1.2); if (g.dark >= 1) S.over = true; }
    },
    uses: (): Use[] => [{ id: 'theo', deed: 'LIFT', at: new THREE.Vector3(27.5, 0.6, -19.25), reach: 2.2, on: () => !on, act: () => { on = true; } }],
    robot: (_dt: number, r: Parameters<ReturnType<MakeScene>['robot']>[1]) => { if (!on) { if (g.t > 0.5) S.uses()[0].act(); return; } const w = WAYS.S6; if (k >= 1 && leg < w.length && r.to(...w[leg], 0.25)) leg++; } };
  return S;
};
