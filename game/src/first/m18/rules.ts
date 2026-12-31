import { apart } from '../m2/apart';
import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import type { Sim } from '../sim';
import { Blade } from './blade';
import { dusk } from './dusk';
import { gap } from './gap';
import { hut } from './hut';
import { BOX, HER, height, lane, ray, SIDE, slope, X } from './plan';
import { siege } from './siege';
import { start } from './start';
import { Old } from './state';
/** everything of mission 18 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  const M = new Old(S), B = new Blade(M), cast = S.solids.ray.bind(S.solids), move = S.solids.move.bind(S.solids);
  S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; }; S.solids.move = (p, r, dx, dz, tall) => ((p as unknown) === S.you && M.H.fixed ? false : move(p, r, dx, dz, tall));
  /* two flights over one another: each only counts for whoever is near its height */ const floor = S.solids.floor.bind(S.solids); S.solids.floor = (x, z, y) => { const h = floor(x, z, y); if (x < 1100) return h; const s = slope(x, z); return s !== null && s > h && s <= y + 0.36 ? s : h; };
  const nav = new Nav(S.solids, { y: height, steep: (_x, z) => (Math.abs(z) > SIDE - 0.5 ? [2, 0] : [0, 0]) }, [BOX[0], BOX[1], BOX[2], BOX[3]]); walkers(S, nav);
  /* the shared contact rule asks for the name of a part of mission 2 */ const like = Object.create(S, { phase: { get: () => 'p_2_like' } }) as Sim; let told = -99, back = 0;
  const step = S.step.bind(S); S.step = (dt, i) => { const on = S.phase.startsWith('p_18_'); if (on && M.H.fixed) i.jump = false; step(dt, i); if (!on) return; const y = S.you, d = dt * S.slow; M.step(d); B.step(d, i); if ((M.arms === 'sword' || M.broom) && !M.H.fixed) y.gun = 'hammer';
    /* the storm lets nobody in on foot, and it says so */ if (!M.H.fixed && !M.over) { const u = y.x - X, a = u < -70 ? (-70 - u) / 5 : 0; if (a > 0) { S.solids.move(y, 0.3, Math.min(5.2, a * 6) * dt, (lane(u) - y.z) * 0.1 * dt); if (S.t - told > 9 || S.t < told) { told = S.t; S.say('The storm leans on you like a cow. You don’t get in there on foot.'); } } if (Math.abs(y.z) > SIDE - 1.6 && (S.t - back > 12 || S.t < back)) { back = S.t; S.say('Blackthorn, three men high. Behind it there’s more blackthorn. They planted it themselves.'); } }
    if (/hut|dusk/.test(S.phase)) { const n = S.offers.length; M.shops.step(S, d, !S.busy && !y.full && !B.alive()); if (S.offers.length > n) S.offers = S.offers.slice(n); } else M.shops.step(S, d, false);
    /* no horse under the open hut's eaves; and two that are caught in each other are led apart along the lane */ const l = M.H.horses; for (const h of l) { if (!h.on) continue; const a = h.x - X - HER.u, b = h.z - HER.z, ea = HER.hx + 1.15 - Math.abs(a), eb = HER.hz + 1.15 - Math.abs(b); if (ea > 0 && eb > 0) { if (ea < eb) h.x += Math.sign(a) * ea; else h.z += (b < 0 ? -1 : 1) * eb; } for (const o of l) if (o.id > h.id && o.on && Math.abs(o.x - h.x) < 0.9 && Math.abs(o.z - h.z) < 0.9) { const k = (o.x >= h.x ? 1 : -1) * 0.07; S.solids.move(h, 0.6, -k, 0); S.solids.move(o, 0.6, k, 0); } }
    apart(like, M.H); for (const [f, h] of M.high) { if (f.st === 'dead' || f.st === 'fly') { if (!S.foes.includes(f) && !S.pals.includes(f)) M.high.delete(f); continue; } f.y = h; } };
  const parts = { ...start(M, B, nav), ...hut(M, B), ...dusk(M, B), ...siege(M, B), ...gap(M, B, k) }, FREE = ['far', 'x', 'mark', 'top', 'hp', 'stick', 'duck', 'stop', 'use', 'pz'], GUN = [...FREE, 'fire']; /* a sword has no button to shoot */ for (const p of Object.values(parts)) if (!('ui' in p)) Object.defineProperty(p, 'ui', { get: () => (M.arms === 'sword' || M.arms === 'none' || M.broom ? FREE : GUN) }); Object.assign(S.parts, parts); return { M, B, nav };
}
