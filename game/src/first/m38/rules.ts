import type { Kit } from '../missions';
import type { Foe, Sim } from '../sim';
import { Shops } from '../shop';
import { captains } from './captains';
import { cells } from './cells';
import { inShip, UP, X } from './plan';
import { reeds } from './reeds';
import { rise } from './rise';
import { river } from './river';
import { at, hyp, live, Ship, V } from './ship';
/** everything of mission 38 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  const T = new Ship(S, k), on = () => S.phase.startsWith('p_38_'); for (const [id, p] of Object.entries({ ...reeds(T), ...cells(T), ...rise(T), ...river(T), ...captains(T) })) S.parts[id] = T.part(p);
  /* from deck to deck by the stairs, from ship to ship by the planks */ const go = S.go.bind(S); S.go = (f, x, z, dt, slide = false) => { if (!on()) return go(f, x, z, dt, slide); const far = (q: number) => q > 7.2; if (T.other && far(f.z) !== far(z)) { const a = Math.abs(f.x - X + 6) < Math.abs(f.x - X - 10) ? -6 : 10, lined = Math.abs(f.x - X - a) < 0.35; const r = lined ? far(f.z) ? 5.2 : 9.4 : far(f.z) ? 9.4 : 5.2; const t = f.tx, u = f.tz; go(f, X + a, lined || Math.abs(f.z - r) < 0.5 ? (far(f.z) ? 5.2 : 9.4) : r, dt, true); f.tx = t; f.tz = u; return false; } if (!T.flow.on(f.x, f.z) || T.other && far(f.z)) return go(f, x, z, dt, slide); const you = Math.abs(x - S.you.x) + Math.abs(z - S.you.z) < 3, h = you ? S.you.y : f.y, l = hyp(x - f.x, z - f.z); if (l < 0.24 && Math.abs(h - f.y) < 0.6) return true; T.push(f); const w = T.flow.next(f, V(x, h, z)); if (!w) return l < 2.5; const last = Math.abs(w.x - x) + Math.abs(w.z - z) < 0.01, t = f.tx, u = f.tz, p = f.path, q = f.seen, r = go(f, w.x, w.z, dt, true); f.tx = t; f.tz = u; f.path = p; f.seen = q; return last && r; };
  const fl = S.floor.bind(S); S.floor = (f) => (on() ? S.solids.floor(f.x, f.z, f.y + 0.1) : fl(f));
  const shops = new Shops([{ id: 'm38', name: 'THE COOK', at: at(17.4, UP, 0), on: at(18.1, UP + 1.0, 0), goods: ['tea', 'roll', 'pie', 'lemon', 'gloves', 'plate'], reach: 2, open: () => T.hour !== 'night' && !live(S).some((f) => hyp(f.x - S.you.x, f.z - S.you.z) < 26) }]); S.hooks.push((_s, dt) => { if (on()) shops.step(S, dt, !T.riding && !T.seat && !S.offers.length && S.phase !== 'p_38_end'); });
  const held = new Map<Foe, { x: number; z: number; t: number }>(), step = S.step.bind(S); S.step = (dt, i) => { if (!on()) { step(dt, i); return; } const y = S.you; if (T.moving(dt * S.slow)) { const mx = i.mx, my = i.my; T.input = { mx, my }; i.jump = false; if (T.riding) i.mx = i.my = 0; const p = { x: y.x, y: y.y, z: y.z }; if (!T.riding) { const real = S.part; void real; } step(dt, i); Object.assign(y, p, { vy: 0, air: 0, peak: p.y }); return; }
    step(dt, i); for (const l of [S.foes, S.pals]) for (const f of l) { if (f.st !== 'fly' && f.st !== 'climb' && !f.mind) { const h = T.feet.get(f) ?? f.y, g = S.solids.floor(f.x, f.z, h + 0.1); f.y = h + Math.max(-9 * dt, Math.min(7 * dt, g - h)); } T.feet.set(f, f.y); }
    for (const f of S.foes) { if (!f.side || f.mind || f.st !== 'run') { held.delete(f); continue; } const h = held.get(f); if (!h || hyp(h.x - f.x, h.z - f.z) > 0.25) held.set(f, { x: f.x, z: f.z, t: S.t }); else if (S.t - h.t > 1.5 || S.t < h.t) { held.delete(f); f.path = []; f.st = 'aim'; f.t = 0; } }
    /* whoever gets into the river is pulled out again */ if (!T.riding && !inShip(y.x, y.z, -0.5) && !(T.other && y.z > 6 && y.z < 15.8 && y.y > 3) && y.y < 2.6) { T.snd('splash', 1, V(y.x, 0, y.z)); Object.assign(y, { x: X - 1, y: UP, z: 3.4, vy: 0, air: 0, peak: UP }); S.say('Four feet of cold water. Three people pull you back on board.'); } };
  return { T, shops: shops.list }; }
