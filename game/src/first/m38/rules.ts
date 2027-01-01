import type { Kit } from '../missions';
import type { Foe, Sim } from '../sim';
import { Shops } from '../shop';
import { captains } from './captains';
import { cells } from './cells';
import { DECKS, inShip, STAIRS, UP, wide, X } from './plan';
import { more } from './more';
import { reeds } from './reeds';
import { rise } from './rise';
import { river } from './river';
import { at, clamp, hyp, live, Ship, V } from './ship';
/** how feet and everybody's way go on this ship; also for another mission that borrows her */
export function ways(S: Sim, T: Ship, on: () => boolean) {
  /* from deck to deck by the stairs, from ship to ship by the planks */ const go = S.go.bind(S); S.go = (f, x, z, dt, slide = false) => { if (!on()) return go(f, x, z, dt, slide); const far = (q: number) => q > 7.2; if (T.other && far(f.z) !== far(z)) { const a = Math.abs(f.x - X + 6) < Math.abs(f.x - X - 10) ? -6 : 10, lined = Math.abs(f.x - X - a) < 0.35; const r = lined ? far(f.z) ? 5.2 : 9.4 : far(f.z) ? 9.4 : 5.2; const t = f.tx, u = f.tz; go(f, X + a, lined || Math.abs(f.z - r) < 0.5 ? (far(f.z) ? 5.2 : 9.4) : r, dt, true); f.tx = t; f.tz = u; return false; } if (!T.flow.on(f.x, f.z) || T.other && far(f.z)) return go(f, x, z, dt, slide); const you = Math.abs(x - S.you.x) + Math.abs(z - S.you.z) < 3, h = you ? S.you.y : f.y, l = hyp(x - f.x, z - f.z); if (l < 0.24 && Math.abs(h - f.y) < 0.6) return true; T.push(f); const w = T.flow.next(f, V(x, h, z)); if (!w) return l < 2.5; const last = Math.abs(w.x - x) + Math.abs(w.z - z) < 0.01, t = f.tx, u = f.tz, p = f.path, q = f.seen, r = go(f, w.x, w.z, dt, true); f.tx = t; f.tz = u; f.path = p; f.seen = q; return last && r; };
  const fl = S.floor.bind(S); S.floor = (f) => (on() ? S.solids.floor(f.x, f.z, f.y + 0.1) : fl(f));
  const held = new Map<Foe, { x: number; z: number; t: number }>(), step = S.step.bind(S); S.step = (dt, i) => { if (!on()) { step(dt, i); return; } const y = S.you; if (T.moving(dt * S.slow)) { const mx = i.mx, my = i.my; T.input = { mx, my }; i.jump = false; if (T.riding) i.mx = i.my = 0; const p = { x: y.x, y: y.y, z: y.z }; if (!T.riding) { const real = S.part; void real; } step(dt, i); if (!on()) return; Object.assign(y, p, { vy: 0, air: 0, peak: p.y }); feet(dt); return; }
    step(dt, i); /* the part may have moved him somewhere else */ if (!on()) return; feet(dt);
    /* whoever gets into the river is pulled out again */ if (!T.riding && !inShip(y.x, y.z, -0.5) && !(T.other && y.z > 6 && y.z < 15.8 && y.y > 3) && y.y < 2.6) { T.snd('splash', 1, V(y.x, 0, y.z)); Object.assign(y, { x: X - 1, y: UP, z: 3.4, vy: 0, air: 0, peak: UP }); S.say('Four feet of cold water. Three people pull you back on board.'); } }; const feet = (dt: number) => { for (const l of [S.foes, S.pals]) for (const f of l) { if (f.st !== 'fly' && f.st !== 'climb' && !f.mind) { const h = T.feet.get(f) ?? f.y, g = S.solids.floor(f.x, f.z, h + 0.1); f.y = h + Math.max(-9 * dt, Math.min(7 * dt, g - h)); } /* nobody steps off a deck or a plank into the gap */ if (T.other && f.st !== 'fly' && f.st !== 'dead' && f.z > 5.9 && !T.splash.some((q) => q.f === f)) { const a = f.x - X, p = Math.abs(a + 6) < 0.75 ? -6 : Math.abs(a - 10) < 0.75 ? 10 : null; if (f.z < 8.55 && p !== null) { f.x = X + clamp(a, p - 0.38, p + 0.38); if (f.y < UP - 0.05) f.y = UP; } else if (f.z < 7.2) f.z = Math.min(f.z, wide(a) - 0.3); else { f.z = clamp(f.z, 8.55, 15.15); f.x = X + clamp(a, -13.6, 13.6); } if (f.y < UP) f.y = UP; } /* on a stair they keep to the middle, one behind the other */ if (f.st === 'run' || f.st === 'aim') for (const q of STAIRS) { const a = f.x - X, lo = Math.min(q.a, q.to) - 0.9, hi = Math.max(q.a, q.to) + 0.9, c = (q.z0 + q.z1) / 2; if (a > lo && a < hi && f.z > q.z0 - 0.25 && f.z < q.z1 + 0.25 && f.y > DECKS[q.lv] + 0.1 && f.y < DECKS[q.lv + 1] + 0.05) f.z += clamp(clamp(f.z, c - 0.3, c + 0.3) - f.z, -1.6 * dt, 1.6 * dt); } T.feet.set(f, f.y); }
    for (const f of S.foes) { if (!f.side || f.mind || f.st !== 'run') { held.delete(f); continue; } const h = held.get(f); if (!h || hyp(h.x - f.x, h.z - f.z) > 0.25) held.set(f, { x: f.x, z: f.z, t: S.t }); else if (S.t - h.t > 1.5 || S.t < h.t) { held.delete(f); f.path = []; f.st = 'aim'; f.t = 0; } }
  };
}
/** everything of mission 38 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  const T = new Ship(S, k), on = () => S.phase.startsWith('p_38_'); for (const [id, p] of Object.entries({ ...reeds(T), ...cells(T), ...rise(T), ...river(T), ...more(T, () => (T.keep.order[0] ? 'p_38_nets' : 'p_38_guns')), ...captains(T) })) S.parts[id] = T.part(p);
  const shops = new Shops([{ id: 'm38', name: 'THE COOK', at: at(17.4, UP, 0), on: at(18.1, UP + 1.0, 0), goods: ['tea', 'roll', 'pie', 'lemon', 'gloves', 'plate'], reach: 2, open: () => T.hour !== 'night' && !live(S).some((f) => hyp(f.x - S.you.x, f.z - S.you.z) < 26) }]); S.hooks.push((_s, dt) => { if (on()) shops.step(S, dt, !T.riding && !T.seat && !S.offers.length && S.phase !== 'p_38_end'); });
  ways(S, T, on); return { T, shops: shops.list }; }
