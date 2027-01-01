import { spare } from '../spare';
import { tx, tz } from './hill';
import type { Kit } from '../missions';
import type { Foe, Input, Sim } from '../sim';
import { named } from '../named';
import { dark } from './dark';
import { day } from './day';
import { HALF, RING, WATER, X, Z } from './hill';
import { SHOPS } from './hand';
import { home } from './house';
import { Horde } from './horde';
import { mine } from './mine';
import { soup, Supper } from './soup';
import { Dig, hyp, V } from './state';
import { talk } from './talk';
import { tower } from './tower';
const NAMES_: [string, string][] = [['Go to the door', 'Kitchen door'], ['Ring the bell', 'The bell'], ['Take the whole pot', 'The pot'], ['Go and see who', 'Down there'], ['Get soup', 'The pot']];
/** everything of mission 16 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const HOME = home(S.solids), M = new Dig(S), H = new Horde(M), { pit, parts: low } = mine(M), T = tower(M, H), C = new Supper(), cast = S.solids.ray.bind(S.solids), hill = (x: number, z: number) => z > 150;
  S.solids.ray = (o, d, max, thick = 0, all = false) => { const q = cast(o, d, max, thick, all); if (o.x < 1100 || !hill(o.x, o.z)) return q; const t = M.hill.ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const ground = (x: number, z: number) => (hill(x, z) ? M.hill.y(x, z) : pit.on ? pit.g.floor(x, z) : 0);
  Object.assign(S.parts, day(M, H), dark(M, H), low, T.parts, soup(M, H, C, HOME, k.done));
  const chat = talk(M, S), step = S.step.bind(S); let told = -99; S.step = (dt: number, i: Input) => { const q = S.you; if (S.phase.startsWith('p_16_') && !hill(q.x, q.z) && pit.on && q.vy > 0 && !q.climb) { const h = pit.head(q.x, q.z); if (q.y + q.vy * dt * 2.2 > h) q.vy = Math.max(0, Math.min(q.vy, (h - q.y) / dt / 2.2)); } step(dt, i); if (!S.phase.startsWith('p_16_')) return; chat(dt * S.slow); named(S, NAMES_); const y = S.you, u = y.x - X, v = y.z - Z; if (!hill(y.x, y.z)) { apart(S); return; }
    /* down in the valley five hundred people wait: that's as far as he gets */ const r = hyp(u, v), say = (s: string) => { if (S.t - told > 8 || S.t < told) { told = S.t; S.say(s); } }; if (r > RING - 1 && v < HALF + 2) { const q = (RING - 1) / r; y.x = X + u * q; y.z = Z + v * q; say('The river, and behind it five hundred fires. Not today.'); }
    /* over the cliff: cold water, and the rope at the well wall */ if (y.y < WATER + 0.9 && v > HALF) { S.ev.push({ k: 'sound', s: 'splash', n: 1 }, { k: 'fade' }); y.vy = 0; y.climb = null; y.stun = 0; const hp = y.hp; M.stand(X - 14, Z + 9, Math.PI, y.gun === 'hammer' ? 'hammer' : 'rifle'); y.hp = Math.max(20, hp - 15); S.say('The lake’s cold. Goran pulls you up on the rope. “Finished bathing?”'); }
    else if (v > HALF + 4 && Math.abs(u) < 90 && y.air === 0 && y.y > WATER + 1) { S.solids.move(y, 0.3, 0, dt * 3); } /* the kitchen door opens and closes from both sides, as long as nobody fights for it */ { if (HOME.door.off && ['p_16_down', 'p_16_dark', 'p_16_tower', 'p_16_under'].includes(String(S.phase))) { HOME.door.off = false; HOME.leaf.off = true; M.hill.ver++; } const d = HOME.door, far = hyp(y.x - d.x, y.z - d.z), ok = S.phase === 'p_16_dig' && !M.plan && !H.up.length; if (S.phase === 'p_16_dig' && ok && far < 1.9 && S.offers.length < 3 && ((d.x - y.x) * Math.sin(y.yaw) + (d.z - y.z) * Math.cos(y.yaw)) / (far || 1) > 0.5) { S.offers.unshift({ s: d.off ? 'CLOSE DOOR' : 'OPEN DOOR', go: () => { if (d.off && S.solids.touches(y.x, y.z, y.y, 0.05) || Math.abs(y.z - d.z) < 0.4 && Math.abs(y.x - d.x) < 1) { S.solids.move(y, 0.3, 0, y.z > d.z ? 0.5 : -0.5); } d.off = !d.off; HOME.leaf.off = !d.off; M.hill.ver++; S.ev.push({ k: 'sound', s: 'wood', n: 0.6 }); } }); S.offer = { k: 'part', s: S.offers[0].s }; } } SHOPS.step(S, dt * S.slow, false); for (const f of S.foes) free(S, f, dt); for (const f of S.pals) free(S, f, dt); apart(S); };
  spare(S, 'p_16_', { inside: /./, let: (s) => M.all.some((q) => Math.hypot(tx(q.t) - s.to.x, tz(q.t) - s.to.z) < 1) });
  const flood = S.solids.ground; void flood; return { M, H, pit, T, C, HOME, ground, V }; }
/** the one contact rule after everything has moved */
/** nobody stays standing in a thing: when a wall comes down under somebody, or something is built where he stands, he steps out of it to the nearest free spot */
const out = new WeakMap<object, { x: number; z: number }>(); function free(S: Sim, f: Foe, dt: number) { if (f.st === 'dead' || f.st === 'fly' || f.clip === 'Ladder' || f.clip === 'Over' || f.clip === 'Push') { out.delete(f); return; } let g = out.get(f); if (!g && S.solids.touches(f.x, f.z, f.y + 0.35, 0.1)) { for (let r = 0.3; r < 3.2 && !g; r += 0.2) for (let k = 0; k < 12 && !g; k++) { const x = f.x + Math.cos(k * 0.5236) * r, z = f.z + Math.sin(k * 0.5236) * r; if (!S.solids.touches(x, z, f.y + 0.2, 0.3)) g = { x, z }; } if (g) out.set(f, g); } if (!g) return; const d = hyp(g.x - f.x, g.z - f.z), m = Math.min(d, dt * 4.5); if (d < 0.05) { out.delete(f); return; } f.x += (g.x - f.x) / d * m; f.z += (g.z - f.z) / d * m; }
function apart(S: Sim) { const y = S.you, l = [...S.foes, ...S.pals].filter((f) => f.st !== 'dead' && f.st !== 'fly'); for (let a = 0; a < l.length; a++) { const f = l[a]; for (let b = a + 1; b < l.length; b++) { const o = l[b]; let dx = o.x - f.x, dz = o.z - f.z; if (Math.abs(dx) > 0.56 || Math.abs(dz) > 0.56 || Math.abs(f.y - o.y) > 1.2) continue; let d = hyp(dx, dz); if (d >= 0.56) continue; if (d < 0.001) { dx = 0.001; dz = 0.001 * ((a + b) % 2 ? 1 : -1); d = hyp(dx, dz); } const k = Math.min(0.09, (0.56 - d) * 0.5) / d, up = f.y > S.solids.ground(f.x, f.z) + 0.6 || o.y > S.solids.ground(o.x, o.z) + 0.6; if (up) continue; S.solids.move(f, 0.26, -dx * k, -dz * k); S.solids.move(o, 0.26, dx * k, dz * k); } if (S.part?.still || S.busy || Math.abs(f.y - y.y) > 1.3) continue; const dx = f.x - y.x, dz = f.z - y.z, d = hyp(dx, dz); if (d < 0.62 && d > 0.001) { S.solids.move(f, 0.26, dx / d * (0.62 - d), dz / d * (0.62 - d)); const e = hyp(f.x - y.x, f.z - y.z); if (e < 0.58 && e > 0.001) S.solids.move(y, 0.3, -(f.x - y.x) / e * (0.58 - e), -(f.z - y.z) / e * (0.58 - e)); } } }
