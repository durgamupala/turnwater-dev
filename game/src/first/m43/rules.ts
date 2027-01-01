import type { Kit } from '../missions';
import type { Part } from '../part';
import type { Foe, Sim } from '../sim';
import { Shops } from '../shop';
import { day1 } from './day1';
import { day2 } from './day2';
import { day3 } from './day3';
import { Hill, live } from './hill';
import { BACK, clamp, cut, ground, hyp, land, ray, SIDE, STORE, TOP, V, X } from './plan';
/** how feet, shots and everybody's way go on this hill; also for another mission that borrows it */
export function ways(S: Sim, H: Hill, on: () => boolean) { const K = S.solids;
  /* the ground is real here: shots end in it, feet stand on it */ const g0 = K.ground.bind(K), r0 = K.ray.bind(K), here = (x: number, z: number) => on() && !H.inside && x > X - 300 && x < X + 300 && z > -130; K.ground = (x, z) => (here(x, z) ? ground(x, z) : g0(x, z)); K.ray = (o, d, max, thick = 0, all = false) => { const q = r0(o, d, max, thick, all); if (!here(o.x, o.z)) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const low = (p: { x: number; y: number; z: number }) => cut(p.x - X, p.z) > 0 && p.y < land(p.x, p.z) - 0.6;
  /** from above into a trench one jumps anywhere; out of it by a ramp, or over the edge */ const edge = (x: number, z: number, f: Foe) => { let b: [number, number] | null = null, m = 1e9; for (const [u, v] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) for (let q = 0.5; q < 4; q += 0.5) { const a = x + u * q, c = z + v * q; if (cut(a - X, c)) continue; const px = x + u * (q + 0.5), pz = z + v * (q + 0.5), d = hyp(px - f.x, pz - f.z); if (d < m && !cut(px - X, pz)) { m = d; b = [px, pz]; } break; } return b; };
  const go = S.go.bind(S); S.go = (f, x, z, dt, slide = false) => { if (!on() || H.inside || !H.flow.on(f.x, f.z)) return go(f, x, z, dt, slide); const y = S.you, me = Math.abs(x - y.x) + Math.abs(z - y.z) < 0.02, l = hyp(x - f.x, z - f.z); if (l < 0.22 && (!me || Math.abs(f.y - y.y) < 1)) return true; const fl = low(f), tl = me ? low(y) : cut(x - X, z) > 0; let w: { x: number; z: number } | null = { x, z };
    if (!fl && tl) { const e = edge(x, z, f); if (e && hyp(e[0] - f.x, e[1] - f.z) > 0.9 && l > 2.2) w = H.flow.next(f, V(e[0], land(e[0], e[1]), e[1])) ?? { x, z }; } else if (fl && !tl) { if (S.R() < dt * 0.9 && H.up(f, { x, z })) return false; w = H.flow.next(f, V(x, K.floor(x, z, land(x, z) + 0.2), z)) ?? { x, z }; } else if (H.flow.on(x, z)) { const h = me ? y.y : K.floor(x, z, ground(x, z) + 0.2); w = H.flow.next(f, V(x, h, z)); if (!w && l < 2.5) return true; w ??= { x, z }; }
    const last = Math.abs(w.x - x) + Math.abs(w.z - z) < 0.01, t = f.tx, u = f.tz, p = f.path, q = f.seen, r = go(f, w.x, w.z, dt, true); f.tx = t; f.tz = u; f.path = p; f.seen = q; return last && r; };
  const fl = S.floor.bind(S); S.floor = (f) => (on() ? K.floor(f.x, f.z, f.y + 0.1) : fl(f));
  const held = new Map<Foe, { x: number; z: number; t: number }>(), step = S.step.bind(S); let told = -99; S.step = (dt, i) => { if (!on()) { step(dt, i); return; } const y = S.you; H.input = { mx: i.mx, my: i.my, fire: i.fire }; if (H.moving()) { i.jump = false; i.mx = i.my = 0; i.duck = false; if (S.part?.ui && !S.part.ui.includes('hp_')) i.fire = false; step(dt, i); H.moving(); feet(dt); return; }
    step(dt, i); /* the part may have moved him somewhere else */ if (!on()) return; feet(dt); if (H.inside) return; /* the edges */ const a = y.x - X, hi = H.far; if (y.z > hi || Math.abs(a) > SIDE - 1.2 || y.z < BACK + 1) { const was = y.z; y.z = clamp(y.z, BACK + 1, hi); y.x = X + clamp(a, 1.2 - SIDE, SIDE - 1.2); if (was > hi && (S.t - told > 9 || S.t < told)) { told = S.t; S.say('Further down there’s nothing to hide behind, and a lot of people who can see you. Back up.'); } } };
  const feet = (dt: number) => { for (const l of [S.foes, S.pals]) for (const f of l) { if (f.st !== 'fly' && f.st !== 'climb' && !f.mind) { const h = H.feet.get(f) ?? f.y, g = K.floor(f.x, f.z, h + 0.1); f.y = h + Math.max(-9 * dt, Math.min(7 * dt, g - h)); } H.feet.set(f, f.y); }
    for (const l of [S.foes, S.pals]) for (const f of l) { if (f.mind || f.st !== 'run') { held.delete(f); continue; } const h = held.get(f); if (!h || hyp(h.x - f.x, h.z - f.z) > 0.25) held.set(f, { x: f.x, z: f.z, t: S.t }); else if (S.t - h.t > 1.5 || S.t < h.t) { held.delete(f); f.path = []; if (H.inside || !H.up(f, f.side ? S.you : { x: f.tx, z: f.tz })) { f.st = 'aim'; f.t = 0; } } } };
}
/** everything of mission 43 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  const H = new Hill(S, k), on = () => S.phase.startsWith('p_43_');
  for (const [id, p] of Object.entries({ ...day1(H), ...day2(H), ...day3(H) })) S.parts[id] = H.part(p as Part);
  const shops = new Shops([{ id: 'm43', name: 'THE STORE', at: V(X + STORE.a - 0.2, TOP, STORE.z - 0.6), on: V(X + STORE.a + 0.2, TOP + 1.0, STORE.z + 1), goods: ['tea', 'roll', 'pie', 'lemon', 'gloves', 'plate', 'mag', 'stock'], reach: 2.6, open: () => !live(S).some((f) => hyp(f.x - S.you.x, f.z - S.you.z) < 26) }]); S.hooks.push((_s, dt) => { if (on()) shops.step(S, dt, !H.seat && !H.inside && !S.offers.length && S.phase !== 'p_43_plan'); });
  ways(S, H, on); return { H, shops: shops.list };
}
