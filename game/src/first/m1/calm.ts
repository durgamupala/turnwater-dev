import type { Foe, Sim } from '../sim';
import type { Town } from '../town';
import { FACE, room } from '../../inch/things/doors';
/* A HOUSE IS SAFE (Raju, 1 Jan, 21:44 Dubai: attacks should be less, none of their shells after the gate is broken, "because they are coming into house also"). Whoever comes up the street stays in the street: soldiers go as far as the doorstep and no further. Not meant: those who were hiding in a house from the beginning (houses.ts, the bakery), they have a mind or a place of their own until they're out. */
export const homes = (town: () => Town | null) => {
  let boxes: { x0: number; x1: number; s: number; z0: number; z1: number }[] | null = null; const was = new Map<Foe, { x: number; z: number }>();
  const find = (x: number, z: number, m = 0) => boxes!.find((b) => x > b.x0 - m && x < b.x1 + m && z * b.s > b.z0 - m && z * b.s < b.z1 + m);
  return {
    /** is this spot in one of the town's rooms? */ at(x: number, z: number) { if (!boxes) { const T = town(); if (!T) return false; boxes = T.houses.map((h) => { const r = room(h.o); return { x0: h.o.x + r.u0, x1: h.o.x + r.u1, s: h.o.side, z0: FACE + h.o.back - 0.05, z1: FACE + h.o.back + r.d1 }; }); } return !!find(x, z); },
    step(S: Sim) {
      if (/^p_\d/.test(S.phase)) return; if (S.phase === 'nest' || S.phase === 'inside') { was.clear(); return; }
      for (const f of S.foes) { if (!f.side || f.own === 'house' || f.zone === 'house' || f.zone === 'field' || f.st === 'dead' || f.st === 'fly' || f.st === 'yield' || f.y > 2) { was.delete(f); continue; }
        if (!this.at(f.x, f.z)) { const w = was.get(f); if (w) { w.x = f.x; w.z = f.z; } else was.set(f, { x: f.x, z: f.z }); continue; }
        const w = was.get(f); if (!w || f.mind) continue; /* back on the doorstep, and there he waits with his rifle */ (globalThis as { held?: (f: Foe) => void }).held?.(f); f.x = w.x; f.z = w.z; f.path = []; f.tx = w.x; f.tz = Math.sign(w.z) * Math.min(Math.abs(w.z), 5.2); if (f.st === 'run') { f.st = 'cover'; f.t = 0; } }
      if (was.size > 400) was.clear();
    },
  };
};
