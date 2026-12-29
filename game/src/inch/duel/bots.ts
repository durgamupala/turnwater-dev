// Computer players. They only use what a person could see and only the commands a person has.
import { Duel, xOf, type Cmd, type Skill, type Fly } from './rules.ts';
export type Style = 'thinker' | 'spam' | 'turtle' | 'edge' | 'random' | 'idle' | 'lefty' | 'heavy';
export class Bot {
  next = 0; seen = new Map<number, { at: number; miss: boolean }>(); hold = new Map<number, number>(); rng: () => number;
  d: Duel; si: 0 | 1; bi: number; k: Skill; style: Style; shutAt = [0, 0]; wait = 0; ripe = 0.45; care = 1.9;
  constructor(d: Duel, si: 0 | 1, bi: number, k: Skill, style: Style, rng: () => number) { if (!k) throw new Error('no skill for side ' + si + ' body ' + bi); this.d = d; this.si = si; this.bi = bi; this.k = k; this.style = style; this.rng = rng; }
  private do(c: Cmd) { this.d.cmd(this.si, this.bi, c); }
  private visible(f: Fly) { const d = this.d, left = f.T - f.t; if (d.sides[this.si].smoke > 0 && left > 0.8) return false; if (d.level.ground === 'lamp') { const y = Math.abs(xOf(f) - d.lampAt(d.t)); if (y > 1.1 && left > 0.8) return false; } return true; }
  step() {
    const d = this.d, { k, si } = this, s = d.sides[si], b = s.bodies[this.bi], o = d.sides[1 - si]; if (d.over || this.style === 'idle') return;
    if (this.style === 'random') { if (this.rng() < 0.12) { const h = this.rng() < 0.5 ? 0 : 1, r = this.rng(); this.do(r < 0.35 ? { c: 'shut', h } : r < 0.45 ? { c: 'open', h } : r < 0.75 ? { c: 'send', h, dir: Math.floor(this.rng() * 3) - 1 } : { c: 'walk', to: Math.floor(this.rng() * 5) }); } return; }
    // what is coming
    const inc: { f: Fly; left: number }[] = [];
    for (const f of d.fly) if (f.to === si && this.visible(f)) { const key = f.thing.id * 100 + f.thing.n; let m = this.seen.get(key); if (!m) { const pace = Math.pow(1.7 / f.T, 1.8); m = { at: d.t + k.react * (0.7 + this.rng() * 0.6), miss: this.rng() < Math.min(0.9, k.miss * pace) }; this.seen.set(key, m); } if (d.t >= m.at && !m.miss) { const lo = b.spec.lo ?? 0, hi = b.spec.hi ?? 4; if (f.x1 >= lo - 1 && f.x1 <= hi + 1) inc.push({ f, left: f.T - f.t }); } }
    inc.sort((a, c) => a.left - c.left);
    const empty = () => b.hands.map((h, i) => (h.thing ? -1 : i)).filter((i) => i >= 0);
    const first = inc.filter((q) => !harmless(q.f.thing.kind.effect))[0] ?? inc[0];
    if (first) { const two = inc.find((q) => q !== first && q.left - first.left < 0.5 && Math.abs(q.f.x1 - first.f.x1) <= 2); const want = two && k.plan > 0.4 ? (two.f.x1 + first.f.x1) / 2 : first.f.x1; if (Math.abs(b.goal - want) > 0.4 && Math.abs(b.x - want) > 1) this.do({ c: 'walk', to: Math.round(want) });
      for (const q of inc) if (q.left < 0.75 && Math.abs(b.x - q.f.x1) <= d.reach()) { const e = empty(); const need = q.f.thing.kind.hands;
        if (e.length < need && b.hands.length >= need) { const h = b.hands.findIndex((z) => z.thing); if (h >= 0) this.fire(h); }
        for (const h of empty().slice(0, need)) if (!b.hands[h].shut) this.do({ c: 'shut', h }); } }
    if (d.t < this.next) return; this.next = d.t + 0.1;
    // what is in the hands
    b.hands.forEach((h, hi) => { const th = h.thing; if (!th) return; const max = th.kind.melts ?? d.level.hold ?? 3, min = th.kind.settle && th.caught ? th.kind.settle + 0.1 : 0.12;
      if (th.t < min) return; if (this.style === 'spam') return this.fire(hi);
      const pressed = first && first.left < 1.5 && empty().length < first.f.thing.kind.hands, open = this.worth(th.kind.hands, th.kind.effect), ripe = this.ripe * max;
      if (pressed || th.t > max - 0.5 || th.t > ripe || (open > 0.75 && th.t > ripe * 0.5)) this.fire(hi); });
    if (first && first.left < (this.style === 'spam' ? 1.35 : this.care)) return;
    if (this.style === 'thinker' && k.plan > 0.4 && b.hands.some((h) => h.thing && h.thing.kind.hands === 2)) return;
    // take something
    if (this.style === 'turtle') return;
    if (d.t < this.wait) return;
    const free = empty().filter((h) => b.hands[h].rest <= 0); if (!free.length) return;
    const pick = free.filter((h) => b.slots[h]); if (!pick.length) { if (!first && this.rng() < 0.1) this.do({ c: 'walk', to: (b.spec.lo ?? 0) + ((b.spec.hi ?? 4) - (b.spec.lo ?? 0)) / 2 }); return; }
    let h = pick[Math.floor(this.rng() * pick.length)];
    if (this.style === 'heavy') { h = pick.find((q) => b.slots[q]!.thing.kind.hands === 2) ?? h; }
    if (this.style === 'thinker' && k.plan > 0.5) { // ladder only when something lies here
      const lies = s.blocks.some(Boolean); const good = pick.filter((q) => (b.slots[q]!.thing.kind.effect !== 'ladder' || lies || b.slots[q]!.age > 6) && !(b.slots[q]!.thing.kind.effect === 'bell' && !o.bodies.some((z) => z.hands.some((w) => w.thing)) && b.slots[q]!.age < 5)); good.sort((x, y) => b.slots[y]!.age - b.slots[x]!.age); if (!good.length) return; h = good[0]; }
    const two = b.slots[h]!.thing.kind.hands === 2;
    if (two && (free.length < 2 || b.hands.length < 2)) return;
    this.do({ c: 'shut', h }); if (two) this.do({ c: 'shut', h: 1 - h });
    this.wait = d.t + k.think * (0.5 + this.rng());
    if (this.style === 'thinker' && !first) { const best = this.bestSpot(); if (Math.abs(best - b.x) > 0.6 && this.rng() < k.plan) this.do({ c: 'walk', to: best }); }
  }
  private hard(p: number, hands: number) { // 0..1, how hard place p is to defend for them just now
    const o = this.d.sides[1 - this.si]; let v = 1; for (const b of o.bodies) { const e = b.hands.filter((h) => !h.thing).length - this.d.fly.filter((f) => f.to !== this.si && Math.abs(f.x1 - b.x) < 2).length; const far = Math.max(0, Math.abs(b.x - p) - 1) / 2.6; let q = Math.min(1, far * 1.3); if (p < (b.spec.lo ?? 0) - 1 || p > (b.spec.hi ?? 4) + 1) q = 1; if (e < hands) q = Math.max(q, 0.85); if (b.tied > 0) q = Math.max(q, far > 0 ? 1 : 0.3); if (o.smoke > 0) q += 0.25; v = Math.min(v, q); } return Math.min(1, v); }
  private worth(hands: number, eff?: string) { const o = this.d.sides[1 - this.si], x = Math.round(this.d.sides[this.si].bodies[this.bi].x); if (eff === 'bell') return o.bodies.some((b) => b.hands.some((h) => h.thing)) ? 1 : 0.4; let m = 0; for (let q = -1; q <= 1; q++) { const p = x + q; if (p < 0 || p > 4) continue; const v = this.hard(p, hands) * (o.blocks[p] ? 0.3 : 1); m = Math.max(m, v); } return m; }
  private bestSpot() { let bp = 2, bv = -1; for (let p = 0; p < 5; p++) { if (this.d.sides[this.si].blocks[p]) continue; let v = 0; for (let q = -1; q <= 1; q++) if (p + q >= 0 && p + q < 5 && !this.d.sides[1 - this.si].blocks[p + q]) v = Math.max(v, this.hard(p + q, 1)); v += this.rng() * 0.3 - Math.abs(p - 2) * 0.08; if (v > bv) { bv = v; bp = p; } } return bp; }
  private fire(h: number) { const d = this.d, b = d.sides[this.si].bodies[this.bi], th = b.hands[h].thing; if (!th) return; const x = Math.round(b.x), o = d.sides[1 - this.si]; let dir = 0;
    if (this.style === 'lefty') dir = -1; else if (this.style === 'edge') dir = x <= 2 ? -1 : 1; else if (this.style === 'spam') dir = 0;
    else { let bv = -1; for (const q of [-1, 0, 1]) { const p = x + q; if (p < 0 || p > 4) continue; let v = (o.blocks[p] ? 0.15 : 1) * (0.25 + this.hard(p, th.kind.hands)); v = v * this.k.plan + this.rng() * (1 - this.k.plan * 0.8); if (v > bv) { bv = v; dir = q; } } }
    this.do({ c: 'send', h, dir }); }
}
const harmless = (e?: string) => e === 'smoke' || e === 'net';
