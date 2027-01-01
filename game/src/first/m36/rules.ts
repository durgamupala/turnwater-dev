import type { Kit } from '../missions';
import type { Foe, Sim } from '../sim';
import { Shops } from '../shop';
import { after } from './after';
import { duel } from './duel';
import { inTower, RAILS, SHAFT, TOWER, X } from './plan';
import { swap } from './swap';
import { more } from './more';
import { Plumb } from './plumb';
import { hyp, live, Town, V } from './town';
/** everything of mission 36 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  const T = new Town(S, k), B = new Plumb(T), on = () => S.phase.startsWith('p_36_'); for (const [id, p] of Object.entries({ ...duel(T, B), ...swap(T, B), ...more(T, B), ...after(T, B) })) S.parts[id] = T.part(p);
  const lamp = S.solids.add({ x: X + 51.6, z: 0, hx: 1.7, hz: 1.7, round: 1.7, y0: 0, y1: 1.5, turn: 0, id: 'lamp', off: true }); T.lampOn = (v) => { lamp.off = !v; T.flow.look(V(X + 51.6, 0, 0), 3); };
  const go = S.go.bind(S); S.go = (f, x, z, dt, slide = false) => { if (!on() || !T.flow.on(f.x, f.z) || f.y > 1.2) return go(f, x, z, dt, slide); const l = hyp(x - f.x, z - f.z); if (l < 0.24) return true; const w = T.flow.next(f, V(x, 0, z)); if (!w) return l < 2.5; const last = Math.abs(w.x - x) + Math.abs(w.z - z) < 0.01, t = f.tx, u = f.tz, p = f.path, q = f.seen, r = go(f, w.x, w.z, dt, true); f.tx = t; f.tz = u; f.path = p; f.seen = q; return last && r; };
  const fl = S.floor.bind(S); S.floor = (f) => (on() ? S.solids.floor(f.x, f.z, f.y + 0.1) : fl(f));
  const shops = new Shops([{ id: 'm36', name: 'GLASSMAKERS’ CUPBOARD', at: V(X + 62.2, 0, 0), on: V(X + 63.2, 1.0, 0), goods: ['tea', 'roll', 'plate', 'mag', 'stock', 'gloves', 'pie'], reach: 2, open: () => S.phase === 'p_36_works' && !live(S).some((f) => hyp(f.x - S.you.x, f.z - S.you.z) < 30) }, { id: 'm36b', name: 'LAMPS', at: V(X - 38, 0, -8.4), on: V(X - 38, 1.0, -9.4), goods: ['tea', 'roll', 'plate', 'gloves', 'lemon', 'pie'], reach: 2, open: () => true }]); S.hooks.push((_s, dt) => { if (on()) shops.step(S, dt, !T.riding && !S.offers.length); });
  const held = new Map<Foe, { x: number; z: number; t: number }>(); let told = -99; const step = S.step.bind(S); S.step = (dt, i) => { if (!on()) { step(dt, i); return; } const y = S.you; if (T.moving(dt * S.slow)) { i.mx = i.my = 0; i.jump = i.duck = false; const p = { x: y.x, y: y.y, z: y.z }; step(dt, i); Object.assign(y, p, { vy: 0, air: 0, peak: p.y }); return; }
    const was: [Foe, number][] = []; for (const l of [S.foes, S.pals]) for (const f of l) if (!f.mind) was.push([f, f.y]); step(dt, i); for (const [f, h] of was) if (f.st !== 'fly' && f.st !== 'climb' && !f.mind) { const g = S.solids.floor(f.x, f.z, h + 0.1); f.y = h + Math.max(-9 * dt, Math.min(7 * dt, g - h)); }
    for (const f of S.foes) { if (!f.side || f.mind || f.st !== 'run') { held.delete(f); continue; } const h = held.get(f); if (!h || hyp(h.x - f.x, h.z - f.z) > 0.25) held.set(f, { x: f.x, z: f.z, t: S.t }); else if (S.t - h.t > 1.5 || S.t < h.t) { held.delete(f); f.path = []; f.st = 'aim'; f.t = 0; } }
    /* the edge in the west: the road belongs to the two towns */ if (y.x < X - 91 || y.x < X - 69 && Math.abs(y.z) > 15) { y.x = Math.max(X - 91, y.x); y.z = Math.max(-15, Math.min(15, y.z)); y.climb = null; if (S.t - told > 9 || S.t < told) { told = S.t; S.say('Out there two thousand people are watching you. The town is the other way.'); } }
    /* in the tower nobody falls into the well from higher than it was meant */ if (inTower(y.x, y.z) && !T.riding && y.y > 2 && Math.abs(y.x - SHAFT.x) < SHAFT.r - 0.35 && Math.abs(y.z - SHAFT.z) < SHAFT.r - 0.35 && y.y < TOWER.top - 0.5) { const a = y.x - SHAFT.x, b = y.z - SHAFT.z; if (Math.abs(a) > Math.abs(b)) y.x = SHAFT.x + Math.sign(a) * (SHAFT.r + 0.3); else y.z = SHAFT.z + Math.sign(b) * (SHAFT.r + 0.3); y.y = S.solids.floor(y.x, y.z, y.y + 0.6); y.vy = 0; } };
  void RAILS; return { T, B, shops: shops.list };
}
