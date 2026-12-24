/* THE FIREFIGHT: rules only, no drawing (firefight.ts draws it). Two rifle lines across open ground behind your town.
   Their volleys fly at your line. Tap a volley: it stops dead in the air, a hanging curtain of bullets. Tap their line: the
   curtain goes back down it. The later you stop it, the harder it goes back. A volley you don't stop lands on your men. */
export interface Man { x: number; z: number; up: boolean; fell: number }
export interface Bullet { x: number; y: number; z: number; vx: number; vy: number; vz: number; to: Man; live: boolean }
export interface Volley { bullets: Bullet[]; t: number; dur: number; frozen: boolean; power: number; thrown: boolean; done: boolean; at?: { x: number; z: number }; flyT: number; id: number; shook?: number }
export type Ev = { k: 'fire'; v: Volley; x: number; z: number } | { k: 'stop'; v: Volley; perfect: boolean } | { k: 'throw'; v: Volley } | { k: 'hit'; x: number; z: number; n: number; power: number } | { k: 'landed'; v: Volley; n: number } | { k: 'drop'; v: Volley } | { k: 'end'; won: boolean; held: boolean };
/** your side, when someone else owns it (army.ts): where to aim, and what a landing bullet does */
export interface Line { total: number; alive(): number; aim(R: () => number, nearX: number): { x: number; z: number } | null; hit(x: number, z: number, n: number): number }
export const OUR_Z = 300, FOE_Z0 = 420, FOE_STOP = 352, SPEED = 62, SECS = 60;
export class Fire {
  /** veteran levels won from earlier battles: each makes a sent curtain 10% deadlier */
  vet = 0;
  /** share of a sent curtain's shots that find a man */ kill = 0.55;
  /** volleys come this much more often (lower = more often) */ rate = 1; /** at the bell you win only if their line is below this share (0 = old rule: whoever has more left) */ breakAt = 0; /** their line breaks at once when it falls to this share */ winAt = 0.22; /** share of an unstopped volley's shots that drop a man */ landP = 0.5; /** shots fly at this share of full speed */ spd = 1; /** first seconds that stay calm: one volley at a time, far apart */ calm = 0; /** in an easy battle: shots in a volley, and the share of them that drop a man */ easyN = 14; easyLand = .3; /** seconds until the bell, and how near their line comes */ secs = SECS; near = FOE_STOP; /** while this says so, no new volley starts */ hold: () => boolean = () => false;
  t = 0; ours: Man[] = []; foes: Man[] = []; volleys: Volley[] = []; events: Ev[] = []; over: '' | 'won' | 'lost' = ''; held = false; nextV = 2.6; nextOurs = 3; foeZ = FOE_Z0; private id = 0; stops = 0; perfects = 0;
  /** while a curtain hangs the rest of the battle runs at this speed */ crawl = 0.12; get pace() { return this.volleys.some((v) => v.frozen && !v.thrown) ? this.crawl : 1; }
  constructor(public R: () => number = Math.random, public easy = false, nOurs = 120, nFoes = 160, public line: Line | null = null) {
    for (let i = 0; i < nOurs; i++) this.ours.push({ x: -42 + (i % 40) * 2.15 + (R() - 0.5) * 0.6, z: OUR_Z + Math.floor(i / 40) * 2.4, up: true, fell: 0 });
    for (let i = 0; i < nFoes; i++) this.foes.push({ x: -50 + (i % 50) * 2.05 + (R() - 0.5) * 0.6, z: 0, up: true, fell: 0 });
  }
  alive(a: Man[]) { if (a === this.ours && this.line) return this.line.alive(); let n = 0; for (const m of a) if (m.up) n++; return n; }
  foeAt(m: Man, i: number) { return this.foeZ - Math.floor(i / 50) * 2.4; }
  /** the volley a tap at world point (x, y, z) or on screen means: the one in flight nearest the point */
  pick(dist: (b: Bullet) => number, r: number) { let best: Volley | null = null, d = r; for (const v of this.volleys) if (!v.frozen && !v.done) for (const b of v.bullets) if (b.live) { const e = dist(b); if (e < d) { d = e; best = v; } } return best; }
  stop(v: Volley) { if (v.frozen || v.done || this.over || (v.shook ?? 0) >= 2) return false; v.frozen = true; v.flyT = 0; const left = v.dur - v.t; v.power = left < 0.28 ? 1.6 : Math.max(0.3, Math.min(1, v.t / v.dur * 1.15)); this.stops++; if (left < 0.28) this.perfects++; this.events.push({ k: 'stop', v, perfect: left < 0.28 }); return true; }
  /** the hanging curtain goes back at (x, z) */
  send(x: number, z: number) { const v = this.volleys.find((w) => w.frozen && !w.thrown && !w.done); if (!v) return false; if (v.power < 0.6) { this.events.push({ k: 'drop', v }); return false; } v.thrown = true; v.at = { x, z }; v.flyT = 0; this.events.push({ k: 'throw', v }); return true; }
  get hanging() { return this.volleys.find((w) => w.frozen && !w.thrown && !w.done) ?? null; }
  step(dt: number) {
    if (this.over) return; const real = dt; dt *= this.pace; this.t += dt; if (this.foeZ > this.near) this.foeZ = Math.max(this.near, this.foeZ - dt * 1.3);
    this.foes.forEach((m, i) => { m.z = this.foeAt(m, i); });
    // their volleys: a third of their line fires together, at a stretch of yours
    if (this.t >= this.nextV && this.calm && (this.hold() || (this.t < this.calm * 2 && this.volleys.some((v) => !v.done && !v.thrown)))) this.nextV = this.t + 0.5;
    if (this.t >= this.nextV) { const up = this.foes.map((m, i) => [m, i] as const).filter(([m]) => m.up); if (up.length) { const sec = Math.floor(this.R() * 3), from = up.filter(([m]) => Math.floor((m.x + 50) / 34) === sec); const src = from.length ? from : up; const tgt = this.line ? Array.from({ length: 40 }, () => this.line!.aim(this.R, 0)).filter(Boolean).map((p) => ({ x: p!.x, z: p!.z, up: true, fell: 0 })) : this.ours.filter((m) => m.up); const n = Math.min(src.length, this.easy ? this.easyN : 22 + Math.floor(this.R() * 8)); const bs: Bullet[] = [];
      const cx = src[Math.floor(src.length / 2)][0].x; for (let k = 0; k < n && tgt.length; k++) { const [m] = src[Math.floor(this.R() * src.length)]; const to = tgt.sort((a, b) => Math.abs(a.x - cx) - Math.abs(b.x - cx))[Math.floor(this.R() * Math.min(tgt.length, 40))]; const dx = to.x - m.x, dz = to.z - m.z, L = Math.hypot(dx, dz); bs.push({ x: m.x, y: 1.5, z: m.z, vx: dx / L * SPEED * this.spd, vy: 0, vz: dz / L * SPEED * this.spd, to, live: true }); }
      const dur = Math.abs(this.foeZ - OUR_Z) / (SPEED * this.spd); const v: Volley = { bullets: bs, t: 0, dur, frozen: false, power: 0, thrown: false, done: false, flyT: 0, id: this.id++ }; this.volleys.push(v); this.events.push({ k: 'fire', v, x: cx, z: this.foeZ }); }
      this.nextV = this.t + (this.easy ? 4.6 : 3.4 + this.R() * 1.2) * (this.t > 30 ? 0.85 : 1) * this.rate * (this.calm ? (this.t < this.calm ? 1.6 : this.t < this.calm * 2.3 ? 1.2 : 1) : 1); }
    // your line fires back on its own, a little
    if (this.t >= this.nextOurs) { this.nextOurs = this.t + 2.6; const k = Math.max(1, Math.round(this.alive(this.ours) / 60)); for (let i = 0; i < k; i++) { const up = this.foes.filter((m) => m.up); if (up.length && this.R() < 0.7) { const m = up[Math.floor(this.R() * up.length)]; m.up = false; m.fell = this.t; } } }
    for (const v of this.volleys) { if (v.done) continue;
      if (!v.frozen) { v.t += dt; for (const b of v.bullets) { b.x += b.vx * dt; b.z += b.vz * dt; } if (v.t >= v.dur) { v.done = true; let n = 0; if (this.line) { const L = this.line; for (const b of v.bullets) n += L.hit(b.x, b.z, this.R() < (this.easy ? this.easyLand : this.landP) ? 1 : 0); } else for (const b of v.bullets) { const m = b.to.up ? b.to : this.ours.find((o) => o.up && Math.hypot(o.x - b.x, o.z - b.z) < 3); if (m && this.R() < (this.easy ? this.easyLand : this.landP)) { m.up = false; m.fell = this.t; n++; } } this.events.push({ k: 'landed', v, n }); } }
      else if (!v.thrown) { v.flyT += real; if (v.flyT > (v.power < 0.6 ? 1.2 : 3.2)) { v.frozen = false; v.shook = (v.shook ?? 0) + 1; for (const b of v.bullets) { b.vx *= 0.6; b.vz *= 0.6; } v.dur = v.t + (v.dur - v.t) / 0.6; this.events.push({ k: 'drop', v }); } }
      else { v.flyT += dt; const T = 0.65; const k = Math.min(1, v.flyT / T); for (const b of v.bullets) { b.x += (v.at!.x - b.x) * Math.min(1, k * 0.35 + 0.12); b.z += (v.at!.z - b.z) * Math.min(1, k * 0.35 + 0.12); }
        if (v.flyT >= T) { v.done = true; const r = 7 + v.power * 3; let n = 0; const want = v.power < 0.6 ? 0 : Math.round(v.bullets.length * v.power * this.kill * (1 + 0.1 * this.vet)); for (const m of this.foes) if (m.up && n < want && Math.hypot(m.x - v.at!.x, m.z - v.at!.z) < r) { m.up = false; m.fell = this.t; n++; } this.events.push({ k: 'hit', x: v.at!.x, z: v.at!.z, n, power: v.power }); } } }
    this.volleys = this.volleys.filter((v) => !v.done || this.t - 0 < 0 );
    const fa = this.alive(this.foes) / this.foes.length, oa = this.alive(this.ours) / (this.line ? this.line.total : this.ours.length);
    if (fa <= this.winAt) this.end(true, false); else if (oa < 0.25) this.end(false, false); else if (this.t >= this.secs) this.end(fa < oa && (!this.breakAt || fa < this.breakAt), true);
  }
  end(won: boolean, held: boolean) { this.over = won ? 'won' : 'lost'; this.held = held; this.events.push({ k: 'end', won, held }); }
}

/* robots that play it like people: they see a volley late, sometimes miss it, and aim the curtain at the thickest part of the line */
export function bot(F: Fire, skill: number, R = Math.random, mash = false) {
  let wait = 0, seen = -1, aimAt = 0; const skip = new Set<number>(); return (dt: number) => {
    if (F.over) return; wait -= dt;
    if (mash) { if (wait <= 0) { wait = 0.3; const v = F.volleys.find((x) => !x.frozen && !x.done); if (v && R() < 0.5) F.stop(v); else if (F.hanging) F.send((R() - 0.5) * 100, F.foeZ); } return; }
    const h = F.hanging; if (h) { if (aimAt <= 0) aimAt = 0.35 + (1 - skill) * 1.1 + R() * 0.3; aimAt -= dt; if (aimAt <= 0) { const up = F.foes.filter((m) => m.up); let bx = 0, bn = -1; for (let x = -45; x <= 45; x += 5) { const n = up.filter((m) => Math.abs(m.x - x) < 8).length; if (n > bn) { bn = n; bx = x; } } const err = (1 - skill) * 14 * (R() - 0.5); F.send(bx + err, F.foeZ - 1); } return; }
    for (const v of F.volleys) { if (v.frozen || v.done) continue; if (seen !== v.id) { seen = v.id; if (R() < (1 - skill) * 0.35) { skip.add(v.id); continue; } wait = 0.35 + (1 - skill) * 0.9 + R() * 0.25; const late = 0.25 + skill * 0.55; wait = Math.max(wait, v.dur * late + (R() - 0.5) * 0.25); } if (!skip.has(v.id) && wait <= 0) F.stop(v); }
  };
}
