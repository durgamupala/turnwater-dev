import { through } from '../through';
import type { Kit } from '../missions';
import { Nav, walkers } from '../m2/nav';
import type { Foe, Sim } from '../sim';
import { last } from './last';
import { mid } from './mid';
import { build, ground, hold, hyp, level, onLedge, ray, W, X } from './plan';
import { Pass } from './state';
import { up } from './up';
/** everything of mission 25 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { build(S.solids); const cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const steep = (x: number, z: number): [number, number] => { const g = ground(x, z); if (z < -W - 0.5 || z > 23.3) return [9, 0]; for (const [a, b] of [[0.7, 0], [-0.7, 0], [0, 0.7], [0, -0.7]]) if (Math.abs(ground(x + a, z + b) - g) > 0.95) return [9, 0]; return [0, 0]; }, nav = new Nav(S.solids, { y: ground, steep }, [X - 204, X + 144, -18, 24]); walkers(S, nav);
  const M = new Pass(S, nav), go = S.go.bind(S); /* deep snow holds everybody back */ S.go = (f: Foe, x, z, dt, slide) => (f.x > 1100 && M.on ? go(f, x, z, dt * M.drag(f.x, f.z), slide) : go(f, x, z, dt, slide)); Object.assign(S.parts, up(M), mid(M), last(M, k)); through(S, 'p_25_', () => !!M.tool || M.rail !== null || S.you.full || !!S.busy);
  let told = -99; const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on, x0 = y.x, z0 = y.z; if (on && (M.tool || M.job)) { i.fire = false; i.jump = false; } step(dt, i); if (!M.on || S.dead) return; if (on && !y.climb && !y.air && !S.busy && hyp(y.x - x0, y.z - z0) < 1) { const q = M.drag(x0, z0, M.shoes); y.x = x0 + (y.x - x0) * q; y.z = z0 + (y.z - z0) * q; y.speed *= q; } if (M.tool || M.job) y.gun = 'hammer'; else if (y.gun === 'hammer') y.gun = 'rifle'; y.full = M.tool === 'ball' && !M.job; M.step(dt * S.slow, i); M.tidy(); const day = S.phase === 'p_25_day' || S.phase === 'p_25_hold'; const n = S.offers.length; M.shops.step(S, dt * S.slow, day && !S.busy && !M.job && !M.tool); if (S.offers.length > n) S.offers = S.offers.slice(n); if (hold(y) && (S.t - told > 12 || S.t < told)) { told = S.t; const u = y.x - X; S.say(u > 130 ? 'Over there it goes down to the rest of the world. Your sledges stand across it. Not yet.' : u < -195 ? 'Back there is the valley, and five hundred hungry people in it. The only way out is up.' : y.z < 0 ? 'The slope lets go under your boots, and you slide back. Nobody climbs that. It climbs on you.' : 'Rock. Straight up.'); } void level; void onLedge; };
  return { M, nav }; }
