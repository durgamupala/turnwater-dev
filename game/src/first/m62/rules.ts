import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import { near } from '../near';
import type { Foe, Sim } from '../sim';
import { spare } from '../spare';
import { land } from '../world';
import { days } from './days';
import { fight } from './fight';
import { one } from './one';
import { night } from './night';
import { down } from './down';
import { build, ground, LAND, LEAVES, LV, SEA, X, type Lev } from './plan';
import { Sill } from './state';
import { CHAT } from './chat';
export const under = (x: number, z: number) => (x > 1100 ? ground(x, z) : x < -9.5 ? land(x, z) : 0);
/** everything of mission 62 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { spare(S, 'p_62_', { inside: /./ }); build(S.solids); const q = S.solids, mine = () => String(S.phase).startsWith('p_62_');
  /** each floor has its own plan of ways; holes and steps aren't on it */ const plan = (l: Lev, b: [number, number, number, number]) => new Nav(q, { y: () => LV[l], steep: (x, z) => (Math.abs(q.floor(x, z, LV[l]) - LV[l]) > 0.3 || l !== 'Y' && l !== 'D' && Math.abs(x - X) < 28 && z > -0.5 ? [2, 0] : [0, 0]) }, b), navs = { D: plan('D', [X - 38, X + 38, -30, 0]), C: plan('C', [X - 38.5, X + 38.5, -18.5, 0]), B: plan('B', [X - 38.5, X + 38.5, -18.5, 0]), A: plan('A', [X - 38.5, X + 38.5, -18.5, 0]), Y: plan('Y', [X - 38.5, X + 38.5, LAND - 8, 0]) };
  const both = { box: [X - 39, X + 39, LAND - 8, 1], next: (who: Foe, x: number, z: number, t: number): [number, number] => navs[Sill.lev(who.y)].next(who, x, z, t) } as unknown as Nav; walkers(S, both);
  const level = (f: Foe, y0: number) => { if (f.x > 1100 && f.st !== 'fly' && f.st !== 'dead' && !f.late) f.y = q.floor(f.x, f.z, y0 + 0.1); }; { const go = S.go.bind(S); S.go = (f, x, z, dt, slide) => { const y0 = f.y, r = go(f, x, z, dt, slide); if (mine()) level(f, y0); return r; }; const o = S as unknown as { man(f: Foe, dt: number): void }, man = o.man.bind(S); o.man = (f, dt) => { const y0 = f.y; man(f, dt); if (mine()) level(f, y0); }; const fl = S.floor.bind(S); S.floor = (f) => (mine() ? q.floor(f.x, f.z, f.y + 0.1) : fl(f)); }
  const M = new Sill(S, navs); Object.assign(S.parts, one(M), days(M), night(M), fight(M), down(M, k)); near(S, 'p_62_', CHAT, ['p_62_deep']);
  let since = 99; const start = S.start.bind(S), hurt = S.hurt.bind(S); S.start = (p) => { start(p); since = 0; if (M.on) good = { x: S.you.x, y: S.you.y, z: S.you.z }; if (M.on) for (const l of LEAVES) l.k = l.open ? 1 : 0; }; S.hurt = (n, from) => hurt(M.on ? n * Math.min(1, 0.3 + since * since / 320) : n, from);
  /* dried peas in their cartridges */ const shoot = S.shootAt.bind(S); S.shootAt = (f, ...a) => { if (M.on && f.own === 'guard' && M.has('peas') && S.R() < 0.5) { M.noise.push({ s: 'clickpea', n: 0.9, p: { x: f.x, y: f.y + 1.4, z: f.z } }); if (M.said('peas') === false) M.once('peas', 'Click. The guard looks at his rifle. A dried pea rolls out of it.'); return; } shoot(f, ...a); };
  /* nobody of ours, and nobody on his round, can be killed here */ const kill = S.kill.bind(S); S.kill = (f, ...a) => { if (mine() && f.side === 0) { f.hp = 900; return; } kill(f, ...a); };
  let told = -99, good = { x: X, y: LV.B, z: -2.6 }; const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on && (M.job || S.busy || M.cable || M.game)) { i.jump = false; i.fire = false; i.mx = i.my = 0; } const empty = on && (!!S.part?.bare || !!M.job || !!M.cable || !!M.game); if (empty) { i.fire = false; y.gun = 'hammer'; } else if (on && y.gun === 'hammer' && M.armed) y.gun = 'rifle'; M.inp = i; since += dt; step(dt, i); if (!M.on || S.dead) return; M.step(dt * S.slow); M.doorHere(); if (S.offers.length && S.offer?.k !== 'part' && S.offer?.k !== 'hit') S.offer = { k: 'part', s: S.offers[0].s };
    const u = y.x - X, tell = (s: string) => { if (S.t - told > 12 || S.t < told) { told = S.t; S.say(s); } }; if (!y.air && M.cage.s && y.z > 1) good = { x: y.x, y: y.y, z: y.z }; if (!y.air && !M.cable && !M.fly && y.y > -1 && y.z < 0.8 && Math.abs(q.floor(y.x, y.z, y.y) - y.y) < 0.03 && (y.y > 1 || y.z < 0 || Math.abs(y.x - X - 27) < 9)) good = { x: y.x, y: y.y, z: y.z }; /* over the edge: there's a net of old sails, and somebody pulls */ if (!M.fly && !S.part?.perch && y.y < good.y - 9 && y.y < 0 && u < 90) { M.fell(good); }
    if (u < 90 && y.z < LAND + 6 && y.y > 19) { S.solids.move(y, 0.3, 0, LAND + 6 - y.z); tell('Over there begins the land, and four hundred pairs of boots. You’d be one pair.'); } void SEA; };
  return { M, navs }; }
