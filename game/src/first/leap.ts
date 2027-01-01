import type { P3, Sim } from './sim';
import { local } from '../foot/solids';
import { DECK, LADDERS, land, POST, rung, RUNG, SILL } from './world';
/* Off the ground: a jump, up onto whatever he can reach, up a ladder that leans there, and down again. Whoever steps off the edge on purpose falls, and a deep fall hurts.
   For every mission: it asks the solids and nothing else. FEET (hud.ts) says what the feet would do now. */
const hyp = Math.hypot, clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v)), ease = (k: number) => k * k * (3 - 2 * k);
export interface Climb { k: 'ledge' | 'ladder'; t: number; T: number; a: P3; b: P3; /** how high he has to reach */ h: number; ladder: number }
export type Feet = 'DUCK' | 'UP' | 'JUMP' | 'CLIMB';
/** metres: what he steps over with a jump, what he can pull himself up to, a fall that hurts, one that knocks him down */
export const JUMP = 4.5, REACH = 2.35, HURTS = 2.4;
const MOVING = /door|leaf|gate|postern|_open|handcart|counter|till/;
/** the edge before him that he can get up on: where his feet will stand, or nothing */
export function ledge(S: Sim): P3 | null {
  const y = S.you, s = S.solids, dx = Math.sin(y.yaw), dz = Math.cos(y.yaw); if (y.full || y.gun === 'mg') return null;
  let top = -1, at = 0; for (let k = 0.32; k < 0.95 && top < 0; k += 0.1) { const x = y.x + dx * k, z = y.z + dz * k; for (const q of s.near(x, z, 0.02)) { if (q.eye || q.y1 < y.y + 0.42 || q.y1 > y.y + REACH || q.y0 > y.y + 1.2 || MOVING.test(q.id ?? '')) continue; const c = Math.cos(q.turn), n = Math.sin(q.turn), a = (x - q.x) * c - (z - q.z) * n, b = (x - q.x) * n + (z - q.z) * c; if (Math.abs(a) <= q.hx && Math.abs(b) <= q.hz && q.y1 > top) { top = q.y1; at = k; } } }
  if (top < 0) return null; /* a rail is only stepped over: he comes down on the far side of it */
  for (const more of [0.22, 0.32, 0.12, 0.45, 0.62]) { const x = y.x + dx * (at + more), z = y.z + dz * (at + more), g = Math.max(s.floor(x, z, top), s.ground(x, z)); if (g < y.y + 0.38 && g < top - 0.3) { /* nothing to stand on there: over it */ if (top - y.y > 1.35 || s.touches(x, z, Math.max(g, top - 0.36), 0.2)) continue; return inside(S, x, top, z) ? null : { x, y: top + 0.02, z }; } if (s.touches(x, z, g, 0.18) || inside(S, x, g, z) || s.touches(y.x, y.z, g - 0.2, 0.12)) continue; return { x, y: g, z }; }
  return null;
}
const inside = (S: Sim, x: number, y: number, z: number) => { const p = { x, y, z }; return S.solids.shells.some((q) => q.out(p, 0.2, y + 0.36, y + 1.6)); };
/** the ladder at whose foot he stands, or -1 */
const foot = (S: Sim) => { const y = S.you; if (y.y > 2 || y.x > -10.4 || y.x < -13.6) return -1; return S.ladders.findIndex((l, k) => l.on && l.up >= 1 && Math.abs(LADDERS[k] - y.z) < 0.9 && !S.foes.some((f) => f.ladder === k && (f.st === 'climb' || f.st === 'hop'))); };
const can = (S: Sim) => !S.part?.still && !S.part?.perch && !S.busy && !S.dead && !S.you.fling && !S.you.climb && S.you.stun <= 0 && !S.you.full && S.you.gun !== 'mg' && !['first', 'gun', 'build', 'won', 'carry'].includes(S.phase);
/** what his feet would do now */
export function feet(S: Sim): Feet { const y = S.you; if (!can(S)) return 'DUCK'; if (!S.unseen && y.duck < 0.5 && ledge(S)) return 'CLIMB'; if (y.duck > 0.5) return 'UP'; return y.speed > 1.6 && !S.unseen ? 'JUMP' : 'DUCK'; }
/** he presses: up onto it, or off the ground */
export function leap(S: Sim) { const y = S.you; if (!can(S) || y.air > 0.02) return; const l = ledge(S); if (l) { const h = l.y - y.y; y.climb = { k: 'ledge', t: 0, T: h < 0.7 ? 0.34 : h < 1.4 ? 0.62 : 0.95, a: { x: y.x, y: y.y, z: y.z }, b: l, h, ladder: -1 }; y.holding = false; S.ev.push({ k: 'sound', s: 'grunt', n: h > 1.4 ? 0.5 : 0.25 }); return; } if (y.duck > 0.5) return; y.vy = JUMP; y.y += 0.03; y.air = 0.03; y.peak = y.y; S.ev.push({ k: 'sound', s: 'grunt', n: 0.18 }); }
/** true while he climbs: then nothing else moves him */
export function climbing(S: Sim, dt: number): boolean {
  const y = S.you, c = y.climb; y.stun = Math.max(0, y.stun - dt); if (!c) return false; c.t += dt; const u = Math.min(1, c.t / c.T); y.speed = 0; y.still = 0; y.vy = 0; y.air = 0; y.duck *= 1 - Math.min(1, dt * 9); y.lean = 0; y.aim = 0;
  if (c.k === 'ladder') { const n = RUNG.end, s = Math.min(n, u * n * 1.12), q = rung(c.ladder, s); if (u < 0.89) { y.x = q.x - 0.42; y.y = q.y - 0.25; y.z += (LADDERS[c.ladder] - y.z) * Math.min(1, dt * 8); } else { const e = ease((u - 0.89) / 0.11), o = rung(c.ladder, n); y.x = o.x - 0.42 + (c.b.x - o.x + 0.42) * e; y.y = Math.max(o.y - 0.25 + (c.b.y - o.y + 0.25) * e, c.b.y * Math.min(1, e * 1.6)); } if (Math.floor(c.t / 0.36) !== Math.floor((c.t - dt) / 0.36)) S.ev.push({ k: 'sound', s: 'wood', n: 0.35 }); }
  else { /* first up, then over: never through the edge */ const up = Math.min(1, u / 0.62), on = clamp((u - 0.45) / 0.55, 0, 1); y.y = c.a.y + (c.b.y + 0.04 - c.a.y) * ease(up); y.x = c.a.x + (c.b.x - c.a.x) * ease(on); y.z = c.a.z + (c.b.z - c.a.z) * ease(on); }
  if (u >= 1) { Object.assign(y, { x: c.b.x, y: c.b.y, z: c.b.z }); y.climb = null; y.peak = y.y; S.solids.move(y, 0.2, 0, 0); } return true;
}
/** down: how deep he fell, and what that does to him */
export function ground(S: Sim, dt: number) {
  const y = S.you, g = S.solids.floor(y.x, y.z, y.y); if (y.y > g + 0.02 || y.vy > 0) { y.air += dt; y.peak = Math.max(y.peak, y.y); y.vy -= 14 * dt; if (y.vy > 0) { /* his head stops at the ceiling */ let top = 1e9; for (const q of S.solids.near(y.x, y.z, 0.3)) if (!q.eye && !q.off && q.y0 > y.y + 1.2 && q.y0 < top) { const [u, v] = local(q, y.x, y.z); if (Math.hypot(Math.max(0, Math.abs(u) - q.hx), Math.max(0, Math.abs(v) - q.hz)) < 0.3) top = q.y0; } /* vaults too: over his head and round it, or he was squeezed out through the wall */ for (const q of S.solids.shells) for (const [u, v] of [[0, 0], [0.24, 0], [-0.24, 0], [0, 0.24], [0, -0.24]]) { const t = q.ray({ x: y.x + u, y: y.y + 1.2, z: y.z + v }, { x: 0, y: 1, z: 0 }, 1.5); if (t < 1.5) top = Math.min(top, y.y + 1.2 + t); } if (y.y + y.vy * dt > top - 1.76) { y.vy = 0; y.y = Math.max(g, Math.min(y.y, top - 1.76)); } } y.y = Math.max(g, y.y + y.vy * dt); if (y.y > g) return; } else { y.y += (g - y.y) * Math.min(1, dt * 14); if (!y.air) { y.peak = y.y; y.vy = 0; return; } }
  const deep = y.peak - g; if (y.air > 0.12) S.ev.push({ k: 'landed', n: deep, p: { x: y.x, y: g, z: y.z } }); y.vy = 0; y.air = 0; y.peak = g;
  if (deep > HURTS) { const god = y.god; y.god = 0; S.hurt((S.gear.soles ? 0.4 : 1) * clamp((deep - 1.8) * 15, 8, 60), { x: y.x, y: g, z: y.z }); y.god = Math.max(god, 1.4); if (deep > 3.4) { y.stun = 1.25; S.ev.push({ k: 'shake', n: 1.2 }); } }
}
/** outside the wall by himself: how he gets in again, and how far he can go */
export function outside(S: Sim, dt: number) {
  const y = S.you; if (y.x > -10.3 || y.y > 3 || y.y < -1.5 || S.phase === 'p_under' || S.part?.field) return; if (S.phase !== 'wall') { tooFar(S, dt); return; } const k = foot(S); if (k >= 0 && can(S)) S.offers.push({ s: 'CLIMB THE LADDER', go: () => { S.ladders[k].queue = 0; y.climb = { k: 'ladder', t: 0, T: 3.1, a: { x: y.x, y: y.y, z: y.z }, b: { x: DECK.x0 + 0.75, y: DECK.y, z: LADDERS[k] }, h: SILL, ladder: k }; y.holding = false; } });
  if (!['out', 'shut'].includes(S.wallAct)) S.goal = { s: 'Back in: the small door, or up a ladder', at: { x: -10.6, y: 1.3, z: POST.z } };
  tooFar(S, dt); void land;
}
/** nobody walks across an open field towards an army: this holds in every part of the mission, whenever the gate or the small door is open */
function tooFar(S: Sim, dt: number) { const y = S.you;
  /* nobody walks across an open field towards an army */ const far = Math.max(-40 - y.x, Math.abs(y.z) - 30); if (far > 0) { y.exposed += dt; if (y.exposed > 0.3 && y.exposed - dt <= 0.3) S.say('Too far! Every gun out there is on you. Back!'); if (y.exposed > 1.3) S.hurt((10 + far * 4) * dt, { x: y.x - 20, y: 1, z: y.z }); y.x = Math.max(-52, y.x); y.z = clamp(y.z, -38, 38); } else y.exposed = 0;
}
