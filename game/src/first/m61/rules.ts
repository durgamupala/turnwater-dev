import type { Kit } from '../missions';
import type { Foe, Input, Sim } from '../sim';
import { levels } from './levels';
import { hyp, V } from './plan';
import { relief } from './relief';
import { Fort } from './state';
import { up } from './up';
/** everything of mission 61 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const M = new Fort(S, k), K = S.solids, in_ = () => M.on; for (const [id, p] of Object.entries({ ...up(M), ...levels(M), ...relief(M) })) S.parts[id] = M.part(p);
  const go = S.go.bind(S); S.go = (f, x, z, dt, slide = false) => { const w0 = in_() ? M.flow : null; if (!w0 || !w0.on(f.x, f.z)) return go(f, x, z, dt, slide); const l = hyp(x - f.x, z - f.z), you = hyp(x - S.you.x, z - S.you.z) < 3, h = you ? S.you.y : f.spots?.length ? level(f, x, z) : f.y; if (l < 0.24 && Math.abs(h - f.y) < 0.6) return true; const w = w0.next(f, V(x, h, z)); if (!w) return l < 2.5; const last = Math.abs(w.x - x) + Math.abs(w.z - z) < 0.01, t = f.tx, u = f.tz, p = f.path, q = f.seen, r = go(f, w.x, w.z, dt, true); f.tx = t; f.tz = u; f.path = p; f.seen = q; return last && r; };
  /** the landing is at 0, the gallery at 5, the court at 10: a place he may shoot from lies on the floor its z says */ const level = (f: Foe, x: number, z: number) => (M.here !== 'fort' ? f.y : z > 8.3 ? 0 : f.y > 7.5 || z < -4.4 ? 10 : f.y < 2 || f.y < 7.5 ? 5 : 10) + (void x, 0);
  const fl = S.floor.bind(S); S.floor = (f) => (in_() ? K.floor(f.x, f.z, f.y + 0.1) : fl(f)); const feet = (dt: number) => { for (const l of [S.foes, S.pals]) for (const f of l as Foe[]) { if (f.st !== 'fly' && f.st !== 'climb') { const h = M.feet.get(f) ?? f.y, g = K.floor(f.x, f.z, h + 0.1); f.y = h + Math.max(-9 * dt, Math.min(7 * dt, g - h)); } M.feet.set(f, f.y); } };
  const step = S.step.bind(S); S.step = (dt, i: Input) => { step(dt, i); if (in_()) feet(dt); };
  return { M }; }
