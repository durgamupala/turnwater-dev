import type { Kit } from '../missions';
import { near } from '../near';
import type { Input, Sim } from '../sim';
import { height, KNOLL, mid, wayX, wide, X, type Way } from './plan';
import { ride } from './ride';
import { LOOK, scout } from './scout';
import { way } from './way';
import { pens, talkers } from './pens';
import { Drive, hyp } from './state';
/** what the test player does here (lab/first/m28/play.ts) */ export type Bot = (part: string, o: { WAY: string; RING: string; good: boolean }) => { to?: { x: number; z: number; r: number } | null; yaw?: number; pitch?: number; aim?: boolean; glass?: boolean; duck?: boolean; peace?: boolean; v?: number; press?: RegExp } | null;
/** everything of mission 28 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const D = new Drive(S); Object.assign(S.parts, pens(D), ride(D), scout(D), way(D)); void k;
  let rest = 0, n = 0; const step = S.step.bind(S);
  S.step = (dt: number, i: Input) => { if (!S.phase.startsWith('p_28_')) { step(dt, i); return; } const h = D.herd, e0 = S.ev.length; h.press = []; step(dt, i); if (!S.phase.startsWith('p_28_')) return; const w = dt * S.slow, y = S.you;
    /* a bang among cattle */ for (let q = Math.min(e0, S.ev.length); q < S.ev.length; q++) { const v = S.ev[q]; if (v.k === 'myshot') h.shock(y.x, y.z, 24 * D.loud, 0.16 * D.loud); else if (v.k === 'blast' && v.p) h.shock(v.p.x, v.p.z, 34, 0.55); else if (v.k === 'shot' && v.p && D.loud > 1) h.shock(v.p.x, v.p.z, 12, 0.05); }
    rest = Math.min(rest + w, 0.1); while (rest >= 1 / 30) { rest -= 1 / 30; h.step(1 / 30); if (++n % 8 === 0) h.count(); } D.after(w);
    { /* the end of the world on foot */ const u = y.x - mid(y.z), W = wide(y.z) + 3; if (!D.H.mine && Math.abs(u) > W) { S.solids.move(y, 0.3, -Math.sign(u) * (Math.abs(u) - W), 0); D.edge(); } if (y.z < -60) { y.z = -60; D.edge(); } }
    D.shops.step(S, w, !S.part?.still && !D.H.mine && S.phase === 'p_28_pens'); if (S.offers.length > 3) S.offers.length = 3; if (S.offers.length && !S.offer) S.offer = { k: 'part', s: S.offers[0].s }; };
  near(S, 'p_28_', talkers, ['p_28_pens', 'p_28_night', 'p_28_share', 'p_28_scout']);
  const bot: Bot = (p, o) => { const y = S.you, h = D.herd; if (p === 'ride') { const g = S.goal.at, fight = g && /riders|Get|Chase/.test(S.goal.s); if (fight) return { to: { x: g.x, z: g.z - 9, r: 7 }, press: /SEND/ }; const z = h.cz - h.spread * 1.0 - 6; return { to: { x: h.cx + 14 * Math.sin(S.t * 0.2), z, r: 5 }, v: 0.6, press: /SEND/ }; } if (p === 'scout') { const up = hyp(y.x - KNOLL.x, y.z - KNOLL.z) < 12.9, k = (['gorge', 'guns', 'bog'] as Way[]).find((q) => !D.noted.has(q)); if (up && k && S.goal.s.startsWith('Look')) { const e = S.eye(), q = LOOK[k](); return { to: null, yaw: Math.atan2(q.x - e.x, q.z - e.z), pitch: Math.atan2(q.y - e.y, hyp(q.x - e.x, q.z - e.z)), aim: true, duck: o.good, peace: true }; } return !D.noted.has(o.WAY as Way) ? { press: /^$/ } : { press: new RegExp(o.WAY === 'guns' ? 'GUN' : o.WAY.toUpperCase()) }; }
    if (p === 'way') { const st = D.stuck[0]; if (D.rope) { const b = D.rope.b; return { to: { x: wayX(D.way, b.z), z: b.z + 40, r: 1 }, v: 0.6 }; } if (S.goal.at && /Pull|last/.test(S.goal.s)) return { press: /ROPE/ }; void st; return { to: { x: h.cx, z: h.cz - h.spread * 0.8, r: 5 }, v: 0.8, press: /ROPE/ }; } return null; };
  const ground = (x: number, z: number) => (Math.abs(x - X) < 400 ? height(x, z) : 0); return { D, ground, bot: bot as Bot | null }; }
void hyp;
