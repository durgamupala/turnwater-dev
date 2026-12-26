import type { Clip, Crowd } from '../next/crowd';
import type { Solid } from './ground';
/* One rule for everything the men do: what comes to a surface stops there. Their movements are recordings and know nothing of the street, so after the movement
   is chosen and before it is drawn, every man's rifle, knees, boots, hands and head are held against the things beside him, and he stands back just as far as
   the one that reaches furthest needs. Behind cover he takes that place once, for all he does there: crouching, loading, rising, throwing, going down again. */
/** what of him can touch something: the bone, and a point on it (metres, as he stands with his arms out). 23 is the rifle, z to the muzzle */
const TIPS: readonly (readonly [number, number, number, number])[] = [[23, 0, -0.05, -0.36], [23, 0, 0, -0.1], [23, 0, -0.07, 0.05], [23, 0, 0, 0.22], [23, 0, 0, 0.42], [23, 0, 0, 0.62], [23, 0, 0, 0.8], [14, 0, 1.62, 0.14], [14, 0, 1.75, 0.16], [4, 0, 1.3, 0.17], [1, 0, 0.98, 0.16], [8, 0.84, 1.45, 0], [12, -0.84, 1.45, 0], [7, 0.52, 1.43, -0.02], [11, -0.52, 1.43, -0.02], [15, 0.11, 0.55, 0.07], [19, -0.11, 0.55, 0.07], [18, 0.1, 0.05, 0.2], [22, -0.1, 0.05, 0.2]];
/** metres of air between him and the thing */ const AIR = 0.035;
export class Feel {
  constructor(private crowd: Crowd) {} private sets = new Map<string, Float32Array>();
  /** where all his tips come to in these movements, in his own space, thinned: only those that no other of the same height goes beyond */
  reach(clips: readonly Clip[]): Float32Array { const key = clips.join(); let o = this.sets.get(key); if (o) return o; const best = new Map<string, number[]>(); for (const c of clips) for (const p of this.crowd.tips(c, TIPS)) { const a = Math.round(Math.atan2(p[0], p[2]) * 5), k = `${Math.floor(p[1] * 12)} ${a}`, was = best.get(k); if (!was || Math.hypot(p[0], p[2]) > Math.hypot(was[0], was[2])) best.set(k, p); } this.sets.set(key, (o = new Float32Array([...best.values()].flat()))); return o; }
  /** and at this moment */
  now(id: number): Float32Array { return new Float32Array(this.crowd.tipsNow(id, TIPS).flat()); }
  /** how far, and which way, he has to stand back from `list` at (x, z), turned to `a`: metres */
  back(P: Float32Array, x: number, z: number, a: number, size: number, list: readonly Solid[], out: [number, number]): [number, number] {
    out[0] = out[1] = 0; const S = Math.sin(a), C = Math.cos(a);
    for (let round = 0; round < 2; round++) for (const s of list) {
      const X = x + out[0], Z = z + out[1], t = s.turn ?? 0, c = Math.cos(t), n = Math.sin(t), dx = X - s.x, dz = Z - s.z, u = dx * c - dz * n, v = dx * n + dz * c, eu = Math.abs(u) - s.hx, ev = Math.abs(v) - s.hz; if (eu > 1.7 || ev > 1.7) continue;
      const sideU = eu > ev, h = sideU ? s.hx : s.hz, w = sideU ? s.hz : s.hx, g = Math.sign(sideU ? u : v) || 1; let need = 0;   /* he stands before this side of it */
      for (let i = 0; i < P.length; i += 3) { if (P[i + 1] * size > s.y1 + 0.01) continue; const px = dx + (P[i] * C + P[i + 2] * S) * size, pz = dz + (P[i + 2] * C - P[i] * S) * size, pu = px * c - pz * n, pv = px * n + pz * c; if (Math.abs(sideU ? pv : pu) > w + 0.02) continue; const deep = h + AIR - (sideU ? pu : pv) * g; if (deep > need && deep < 1.6) need = deep; }
      if (need > 0) { if (sideU) { out[0] += c * g * need; out[1] -= n * g * need; } else { out[0] += n * g * need; out[1] += c * g * need; } }
    } return out;
  }
}
