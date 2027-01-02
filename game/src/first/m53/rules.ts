import type { Kit } from '../missions';
import type { Foe, Input, Sim } from '../sim';
import { day } from './day';
import { late } from './late';
import { night } from './night';
import { hyp, V } from './plan';
import { Mint } from './state';
/** everything of mission 53 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const M = new Mint(S, k), K = S.solids, in_ = () => M.on; for (const [id, p] of Object.entries({ ...day(M), ...night(M), ...late(M) })) S.parts[id] = M.part(p);
  const go = S.go.bind(S); S.go = (f, x, z, dt, slide = false) => { const w0 = in_() ? M.flow : null; if (!w0 || !w0.on(f.x, f.z)) return go(f, x, z, dt, slide); const l = hyp(x - f.x, z - f.z), you = hyp(x - S.you.x, z - S.you.z) < 3, h = you ? S.you.y : f.y; if (l < 0.24 && Math.abs(h - f.y) < 0.6) return true; const w = w0.next(f, V(x, h, z)); if (!w) return l < 2.5; const last = Math.abs(w.x - x) + Math.abs(w.z - z) < 0.01, t = f.tx, u = f.tz, p = f.path, q = f.seen, r = go(f, w.x, w.z, dt, true); f.tx = t; f.tz = u; f.path = p; f.seen = q; return last && r; };
  const fl = S.floor.bind(S); S.floor = (f) => (in_() ? K.floor(f.x, f.z, f.y + 0.1) : fl(f)); const feet = (dt: number) => { for (const l of [S.foes, S.pals]) for (const f of l as Foe[]) { if (f.st !== 'fly' && f.st !== 'climb') { const h = M.feet.get(f) ?? f.y, g = K.floor(f.x, f.z, h + 0.1); f.y = h + Math.max(-9 * dt, Math.min(7 * dt, g - h)); } M.feet.set(f, f.y); } };
  /* where the press covers a shot, the finger asks and the stroke lets go; asked twice, he shoots at once */ const step = S.step.bind(S); let was = false; S.step = (dt, i: Input) => { if (!in_()) return step(dt, i); let j = i; if (M.waits && S.you.gun === 'rifle') { const press = i.fire && !was; if (press) M.asked = M.press.T + 0.3; M.asked = Math.max(0, M.asked - dt); const p = M.press, now = p.t < 0.4 || p.T - p.t < 0.1; j = { ...i, fire: M.asked > 0 && now, aim: i.aim || M.asked > 0 }; const n = S.you.ammo; step(dt, j); if (S.you.ammo < n) M.asked = 0; } else { M.asked = 0; step(dt, i); } was = i.fire; feet(dt); };
  return { M }; }
