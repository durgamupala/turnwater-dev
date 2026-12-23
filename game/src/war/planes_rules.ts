/* DAY 5, THE PLANES: their planes fire along a line on the street, and you see the line before the bullets come. Move it off your neighbours and onto the soldiers.
   Only the rules: no drawing, no clock of its own, so bots can play it (lab/warmap/bots_planes.ts). Metres; -z is up the street, the cellar is at the near end. */
export const TOP = -34, END = 6, HATCH = 2.3, SIDE = 5.6, PASS = 42;
export type FolkState = 'knock' | 'run' | 'held' | 'duck' | 'safe' | 'hurt' | 'taken';
export interface Folk { id: number; name: string; x: number; z: number; vx: number; vz: number; state: FolkState; /** seconds in this state */ t: number; /** the soldier who has them */ by: number; speed: number; from: number }
export interface Foe { id: number; x: number; z: number; vx: number; vz: number; state: 'come' | 'lead' | 'down'; t: number; has: number; out: number }
export interface Line { id: number; /** where it crosses the far and the near end */ a: number; b: number; /** seconds until the first bullet */ t: number; of: number; /** half its width */ w: number; big: boolean; /** where the bullets are now, once they fall */ z: number; pair: number; /** the player has moved it */ moved: boolean; hits: number; harm: number; crash: number | null; side: number }
export type Event = { k: 'knock' | 'run' | 'safe' | 'freed' | 'loose' | 'duck'; f: Folk } | { k: 'grab' | 'taken'; f: Folk; e: Foe } | { k: 'hurt'; f: Folk; l: Line } | { k: 'foe'; e: Foe; l: Line | null } | { k: 'line' | 'fire' | 'passed'; l: Line } | { k: 'crash'; x: number; z: number; l: Line; m: Line; n: number } | { k: 'over'; won: boolean };
/** where neighbours hide, and where the soldiers come in */
export const DOORS: [x: number, z: number][] = [[-6.9, -19], [7.0, -16], [-5.2, -10.2], [5.2, -21.6], [5.2, -7.0], [3.3, -28.8], [-6.6, -4.4]], LANES: [x: number, z: number][] = [[-10, -26.5], [10.5, -27], [-4.2, -37]];
const ROUND: [x: number, z: number, r: number][] = [[-.6, -12.2, 2.15], [-6.3, -8.2, 1.7], [6.3, -5.2, 1.7], [6.3, -20.2, 1.7], [-6, -22.5, .4], [5.9, -14.5, .4], [-5.9, -3.5, .4]];
export const NAMES = ['Ada', 'Osric', 'Lena', 'Ruth', 'Jory', 'Mina', 'Otto', 'Old Tove', 'Edda', 'Bram'], MOST = 4;
const hyp = Math.hypot, clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
export const along = (l: Line, z: number) => l.a + (l.b - l.a) * (z - TOP) / (END - TOP);
/** where two lines meet in the street, if they do */
export function cross(l: Line, m: Line) { const d0 = l.a - m.a, d1 = l.b - m.b; if (d0 * d1 >= 0) return null; const z = TOP + (END - TOP) * d0 / (d0 - d1); return z > -31 && z < 3 ? { x: along(l, z), z } : null; }

export class Planes {
  t = 0; folk: Folk[] = []; foes: Foe[] = []; lines: Line[] = []; ev: Event[] = []; over: 'won' | 'lost' | null = null; held: Line | null = null; downed = 0; stopped = 0; freed = 0; passes = 0; /** the very first line waits until it has been moved */ taught = false;
  private seed: number; private nid = 1; private next = 0; private tFolk = .5; private tFoe = 0; private tLine = 3.1; private queue: string[]; private grip = { s: 0, x: 0, a: 0, b: 0 }; private twins = 0; private tail = 0;
  constructor(public level = 0, seed = 1) { this.seed = seed % 2147483646 + 1; for (let i = 0; i < 5; i++) this.r(); const mid = NAMES.slice(1, 7); for (let i = mid.length - 1; i > 0; i--) { const j = Math.floor(this.r() * (i + 1)); [mid[i], mid[j]] = [mid[j], mid[i]]; } this.queue = [NAMES[0], ...mid, ...NAMES.slice(7)]; for (const x of [-2.4, .4, 2.6]) this.foe(x + this.r() - .5, -31 - this.r() * 2); }
  r() { return (this.seed = this.seed * 16807 % 2147483647) / 2147483647; }
  get safe() { return this.folk.filter((f) => f.state === 'safe').length; } get lost() { return this.folk.filter((f) => f.state === 'hurt' || f.state === 'taken').length; }
  get stars() { return this.lost === 0 ? 3 : this.lost === 1 ? 2 : 1; }
  /** in the street right now */ get out() { return this.folk.filter((f) => f.state !== 'safe' && f.state !== 'hurt' && f.state !== 'taken'); }
  live(l: Line) { return l.t > 0; }

  private foe(x: number, z: number) { this.foes.push({ id: this.nid++, x, z, vx: 0, vz: 1, state: 'come', t: 0, has: 0, out: Math.floor(this.r() * 3) }); }
  /** where somebody will be when the bullets reach them */
  ahead(p: { x: number; z: number; vx: number; vz: number }, l: Line) { let T = 0, z = p.z; for (let i = 0; i < 2; i++) { T = Math.max(0, l.t) + Math.max(0, (z - Math.max(TOP, l.z)) / PASS); z = p.z + p.vz * T; } return { x: p.x + p.vx * T, z }; }
  hitsOf(l: Line) { const c = this.crossing(l), on = (p: { x: number; z: number; vx: number; vz: number }) => { const q = this.ahead(p, l); return Math.abs(q.x - along(l, q.z)) < l.w + .3 && (!c || q.z < c.z); }; return { foes: this.foes.filter((e) => e.state !== 'down' && on(e)), folk: this.folk.filter((f) => f.state === 'run' && on(f)) }; }
  /** who the red ! is for: whoever is on the line now, or will be, with a little to spare */
  risk(l: Line) { const c = this.crossing(l), near = (q: { x: number; z: number }) => Math.abs(q.x - along(l, q.z)) < l.w + .5 && (!c || q.z < c.z); return this.folk.filter((f) => f.state === 'run' && (near(f) || near(this.ahead(f, l)))); }
  crossing(l: Line) { const m = l.pair ? this.lines.find((q) => q !== l && q.pair === l.pair && !!q.t && (q.t > 0) === (l.t > 0)) : undefined; return m ? cross(l, m) : null; }

  /** the finger takes a line: near the far end it moves that end, near the near end that one, in between all of it. `reach` in metres */
  take(x: number, z: number, reach = 3) { const l = this.lines.filter((q) => q.t > 0).map((q) => ({ q, d: Math.abs(x - along(q, z)) })).sort((p, q) => p.d - q.d)[0]; if (!l || (l.d > reach && this.lines.filter((q) => q.t > 0).length > 1) || l.d > reach * 2) return null; this.held = l.q; this.grip = { s: clamp((z - TOP) / (END - TOP), 0, 1), x, a: l.q.a, b: l.q.b }; return l.q; }
  move(x: number) { const l = this.held; if (!l || l.t <= 0) return; const { s, a, b } = this.grip, d = x - this.grip.x, k = clamp((s - .30) / .30, 0, 1); /* 0 = far end only, 1 = near end only, in between a share of both, and the line stays under the finger */ const p = 1 - k, n = .25 + .75 * k, q = d / (p * (1 - s) + n * s); l.a = clamp(a + q * p, -9.5, 9.5); l.b = clamp(b + q * n, -7, 7); if (Math.abs(d) > .4) { l.moved = true; } }
  /** the finger has gone this far sideways since it took the line, in metres */ shift(d: number) { this.move(this.grip.x + d); }
  drop() { this.held = null; }

  step(real: number) {
    if (this.over) return; const first = !this.taught && this.lines.find((l) => l.t > 0);
    let dt = real * (this.held && this.held.t > 0 ? .25 : 1); if (first && first.t < 1.5) { if (first.moved && (!this.held || this.hitsOf(first).foes.length > 0) && !this.risk(first).length) this.taught = true; else dt = real * .02; }
    this.t += dt; const L = this.level;
    // neighbours come out one by one, never next to a soldier
    const out = this.out.length, came = this.folk.length; this.tFolk -= dt;
    if (this.tFolk < 0 && this.queue.length && out < (came < 1 ? 1 : came < 4 ? 2 : came < 8 ? 3 : 4)) { const far = DOORS.map((d, i) => ({ i, d, m: Math.min(99, ...this.foes.filter((e) => e.state !== 'down').map((e) => hyp(e.x - d[0], e.z - d[1]))), used: this.folk.some((f) => f.from === i && (f.state === 'knock' || (f.state === 'run' && f.t < 1.5))) })).filter((o) => o.m > 7 && !o.used && (came ? true : o.i === 1)); if (far.length) { const o = far[Math.floor(this.r() * far.length)], name = this.queue.shift()!; const f: Folk = { id: this.nid++, name, x: o.d[0], z: o.d[1], vx: 0, vz: 0, state: 'knock', t: 0, by: 0, speed: name === 'Old Tove' ? 1.75 : name === 'Bram' ? 2.0 : 2.3 + this.r() * .3, from: o.i }; this.folk.push(f); this.ev.push({ k: 'knock', f }); this.tFolk = came < 1 ? 3.5 : 2.7 - Math.min(1, L * .15); } else this.tFolk = .3; }
    // soldiers
    this.tFoe -= dt; const up = this.foes.filter((e) => e.state !== 'down').length; if (this.tFoe < 0 && (this.queue.length || out > 0) && up < Math.min(11, 5 + this.t / 12 + L)) { const n = this.t > 25 ? 3 : 2, c = LANES[Math.floor(this.r() * 3)]; for (let i = 0; i < n; i++) this.foe(c[0] + (this.r() - .5) * 2.4, c[1] - i * .9 - this.r()); this.tFoe = Math.max(2.4, 4.2 - this.t * .02 - L * .25); }
    for (const f of this.folk) this.walk(f, dt); for (const e of this.foes) this.hunt(e, dt); this.foes = this.foes.filter((e) => e.state !== 'down' || e.t < 6);
    this.fly(dt);
    if (this.lost >= MOST) { this.over = 'lost'; this.ev.push({ k: 'over', won: false }); } else if (!this.queue.length && !this.out.length && !this.lines.some((l) => l.t <= 0) && (this.tail += dt) > .3) { this.over = 'won'; this.ev.push({ k: 'over', won: true }); }
  }
  private go(p: { x: number; z: number; vx: number; vz: number; id: number }, tx: number, tz: number, v: number, dt: number, me: 'folk' | 'foe') { let dx = tx - p.x, dz = tz - p.z; const l = hyp(dx, dz) || 1; dx /= l; dz /= l;
    for (const [x, z, r] of ROUND) { const ox = p.x - x, oz = p.z - z, d = hyp(ox, oz), R = r + .45; if (d < R + 1.1 && ox * dx + oz * dz < .2) { /* go round: along its edge, on the side that leads on */ const s = Math.sign(ox * dz - oz * dx) || 1, k = clamp((R + 1.1 - d) / 1.1, 0, 1); dx += (-oz / d * s + ox / d * .55) * k * 1.6; dz += (ox / d * s + oz / d * .55) * k * 1.6; } if (d < R - .1) { p.x = x + ox / d * (R - .1); p.z = z + oz / d * (R - .1); } }
    for (const o of me === 'foe' ? this.foes : this.folk) if (o !== (p as unknown) && o.state !== 'down' && o.state !== 'safe' && o.state !== 'hurt' && o.state !== 'taken') { const ox = p.x - o.x, oz = p.z - o.z, d = hyp(ox, oz); if (d < 1.1 && d > .01) { dx += ox / d * (1.1 - d) * 1.3; dz += oz / d * (1.1 - d) * 1.3; } }
    const n = hyp(dx, dz) || 1, k = 1 - Math.exp(-dt * 7); p.vx += (dx / n * v - p.vx) * k; p.vz += (dz / n * v - p.vz) * k; p.x += p.vx * dt; p.z += p.vz * dt; return l; }
  private walk(f: Folk, dt: number) { f.t += dt;
    if (f.state === 'knock') { if (f.t > 1.2) { f.state = 'run'; f.t = 0; this.ev.push({ k: 'run', f }); } }
    else if (f.state === 'duck') { f.vx = f.vz = 0; if (f.t > .7) { f.state = 'run'; f.t = 0; } }
    else if (f.state === 'run') { const near = f.z > -2.5; this.go(f, near ? 0 : clamp(f.x * .55, -2.6, 2.6), near ? HATCH + 1.5 : Math.min(-1.8, f.z + 9), f.speed, dt, 'folk'); if (f.z > HATCH - .5 && Math.abs(f.x) < 1.6) { f.state = 'safe'; f.t = 0; this.ev.push({ k: 'safe', f }); } }
    else if (f.state === 'held') { const e = this.foes.find((q) => q.id === f.by); if (!e || e.state !== 'lead') { this.free(f); return; } f.x += (e.x + e.vx * .35 + .35 - f.x) * Math.min(1, dt * 8); f.z += (e.z + e.vz * .35 - f.z) * Math.min(1, dt * 8); f.vx = e.vx; f.vz = e.vz;
      if (f.name === 'Bram' && f.t > 1.1) { this.down(e, null); this.free(f); this.ev.push({ k: 'loose', f }); } } }
  private free(f: Folk) { f.state = 'duck'; f.t = 0; f.by = 0; this.freed++; if (f.name !== 'Bram') this.ev.push({ k: 'freed', f }); }
  private hunt(e: Foe, dt: number) { e.t += dt; if (e.state === 'down') return; const v = 1.95 + Math.min(.5, this.level * .09);
    if (e.state === 'lead') { const f = this.folk.find((q) => q.id === e.has)!, c = LANES[e.out]; const d = this.go(e, c[0], c[1], 1.45, dt, 'foe'); if (d < 1.2 || e.z < -30 || Math.abs(e.x) > 8.6) { f.state = 'taken'; f.t = 0; e.state = 'down'; e.t = 9; this.ev.push({ k: 'taken', f, e }); } return; }
    let to: Folk | null = null, best = 1e9; for (const f of this.folk) if (f.state === 'run' || f.state === 'duck') { const after = this.foes.filter((q) => q !== e && q.state === 'come' && hyp(q.x - f.x, q.z - f.z) < hyp(e.x - f.x, e.z - f.z)).length, d = hyp(f.x - e.x, f.z - e.z) + after * 2.2; if (d < best) { best = d; to = f; } }
    if (!to) { if (e.z < -11) this.go(e, clamp(e.x, -3.5, 3.5), e.z + 6, v * .6, dt, 'foe'); else { e.vx *= 1 - Math.min(1, dt * 4); e.vz *= 1 - Math.min(1, dt * 4); } return; }
    /* they head him off: to where the neighbour will be */ const T = clamp(hyp(to.x - e.x, to.z - e.z) / 4.2, 0, 2.4); this.go(e, to.x + to.vx * T, Math.min(-.5, to.z + to.vz * T), v, dt, 'foe');
    if (hyp(to.x - e.x, to.z - e.z) < .85 && to.state === 'run' && to.z < HATCH - 1.6) { to.state = 'held'; to.t = 0; to.by = e.id; e.state = 'lead'; e.t = 0; e.has = to.id; e.out = LANES.map((c, i) => [hyp(c[0] - e.x, c[1] - e.z), i]).sort((p, q) => p[0] - q[0])[0][1]; this.ev.push({ k: 'grab', f: to, e }); } }
  private down(e: Foe, l: Line | null) { e.state = 'down'; e.t = 0; this.stopped++; this.ev.push({ k: 'foe', e, l }); }

  private aim(pair = 0, big = false, side = 0): Line | null { const run = this.folk.filter((f) => f.state === 'run' && f.z < -3.2); if (!run.length) return null; const of = Math.max(1.9, 2.9 - this.level * .14 - this.passes * .03), l: Line = { id: this.nid++, a: 0, b: 0, t: of, of, w: big ? 1.35 : .75, big, z: TOP, pair, moved: false, hits: 0, harm: 0, crash: null, side };
    const f = run[Math.floor(this.r() * run.length)], q = this.ahead(f, l), s = (q.z - TOP) / (END - TOP); let best = l, few = 99; for (let i = 0; i < 6; i++) { const b = side ? side * (1 + this.r() * 2.6) : (this.r() - .5) * 7, a = clamp((q.x - b * s) / Math.max(.12, 1 - s), -8.5, 8.5), c = { ...l, a, b }; const n = this.hitsOf(c).foes.length + Math.abs(a) * .05; if (n < few) { few = n; best = c; } } return best; }
  private fly(dt: number) { this.tLine -= dt; const n = this.passes;
    if (this.tLine < 0 && this.lines.every((l) => l.t <= 0 || l.t < .6)) { const two = n >= 5 && (n - 5) % 3 === 0; const big = !two && n >= 3 && n % 3 === 0; if (two) { const p = ++this.twins, a = this.aim(p, false, -1), b = this.aim(p, false, 1); if (a && b) { if (a.a > b.a) { const x = a.a; a.a = b.a; b.a = x; } if (b.a - a.a < 2) { a.a -= 1.2; b.a += 1.2; } if (b.b - a.b < 2) { a.b -= 1; b.b += 1; } a.t = b.t = a.of = b.of = a.of + .9; this.lines.push(a, b); this.passes++; this.ev.push({ k: 'line', l: a }, { k: 'line', l: b }); } } else { const l = this.aim(0, big); if (l) { if (big) l.t = l.of += .4; this.lines.push(l); this.passes++; this.ev.push({ k: 'line', l }); } } this.tLine = n === this.passes ? .4 : Math.max(2.5, 4.1 - this.passes * .12 - this.level * .15) + (two ? 1 : 0); }
    for (const l of [...this.lines]) { const was = l.t; l.t -= dt; if (l.t > 0) continue; if (was > 0) { if (this.held === l) this.held = null; const m = l.pair ? this.lines.find((q) => q !== l && q.pair === l.pair) : undefined, c = m && cross(l, m); l.crash = c ? c.z : null; this.ev.push({ k: 'fire', l }); }
      const z0 = l.z; l.z += PASS * dt; const end = l.crash !== null ? Math.min(l.z, l.crash) : l.z, on = (p: { x: number; z: number }) => p.z > z0 && p.z <= end && Math.abs(p.x - along(l, p.z)) < l.w + .3;
      for (const e of this.foes) if (e.state !== 'down' && on(e)) { l.hits++; this.down(e, l); }
      for (const f of this.folk) if (f.state === 'run' && on(f)) { if (f.name === 'Bram') { f.state = 'duck'; f.t = 0; this.ev.push({ k: 'duck', f }); } else { l.harm++; f.state = 'hurt'; f.t = 0; f.vx = f.vz = 0; this.ev.push({ k: 'hurt', f, l }); } }
      if (l.crash !== null && l.z >= l.crash) { const m = this.lines.find((q) => q !== l && q.pair === l.pair), x = along(l, l.crash), z = l.crash; let n = 0; for (const e of this.foes) if (e.state !== 'down' && hyp(e.x - x, e.z - z) < 3.2) { n++; this.down(e, l); } this.downed += 2; if (m) this.ev.push({ k: 'crash', x, z, l, m, n }); this.lines = this.lines.filter((q) => q !== l && q !== m); /* two fewer in the sky: a quiet moment */ this.tLine = Math.max(this.tLine, 4.2); continue; }
      if (l.z > END + 2) { this.ev.push({ k: 'passed', l }); this.lines = this.lines.filter((q) => q !== l); } } }
}
