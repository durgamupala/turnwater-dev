// The rules of a battalion battle, with no drawing in them (battleArena.ts draws and plays it). Two hosts meet across a
// field; each is three lines (left, centre, right). Field coordinates: u runs from our side towards theirs, v to the right.
//
// The Hollow think in pulses, and every pulse has an answer:
//   they CHARGE          HOLD: a braced line breaks a charge on itself (it stays braced for six seconds). Best: Freeze the
//                        charge, then CHARGE into the ice
//   they throw SHARDS    CHARGE: the throwers have to be reached
//   their brutes SLAM    FALL BACK: get the line out from under it
// Between pulses the lines fight man to man, and the Hollow step back to gather for the next.
// A host breaks when its morale runs out. Morale falls with every body, so where you fight matters more than how many you kill.

export type Order = 'hold' | 'charge' | 'back';
export type Intent = 'charge' | 'shards' | 'slam';
export type Role = 'band' | 'echo' | 'hollow' | 'brute' | 'thrower';
export type Clip = 'Idle' | 'Walk' | 'Run' | 'Sprint' | 'Chop' | 'HitReact' | 'Stagger' | 'Throw' | 'Fall' | 'GetUp';

export interface Man {
  id: number; side: 0 | 1; line: number; role: Role; u: number; v: number; yaw: number; hp: number;
  /** line = keeping its place or walking to a foe, blow = swinging, reel = knocked, down = fallen, rout = running away, gone = off the field */
  st: 'line' | 'blow' | 'reel' | 'down' | 'rout' | 'gone'; t: number;
  clip: Clip; ct: number; frozen: number; flash: number; cut: number; heat: number; ice: boolean;
  foe: Man | null; cool: number; look: number; su: number; sv: number; hitDone: boolean; struckCharge: boolean; shattered: boolean;
  /** the player's fight has this one: it moves and strikes there, and the sim only keeps count of it */
  duel: boolean; pace: number;
}
export interface Line {
  side: 0 | 1; i: number; v: number; s: number; order: Order; ot: number; men: Man[]; n0: number;
  /** who leads it: an Echo's judgement (0..1), and whether it can Freeze */
  wits: number; cold: number; lead: Man | null; plan: { order: Order; at: number } | null;
  /** the Hollow's pulse */
  mood: 'come' | 'tell' | 'do' | 'melee' | 'gather'; mt: number; intent: Intent | null; rest: number;
}
export type Ev =
  | { k: 'tell'; line: number; intent: Intent } | { k: 'charge'; line: number; side: 0 | 1 } | { k: 'clash'; line: number; u: number; v: number } | { k: 'blow'; u: number; v: number }
  | { k: 'down'; man: Man; shatter: boolean; byPlayer: boolean } | { k: 'shard'; from: Man; tu: number; tv: number; T: number } | { k: 'slam'; line: number; u: number; v: number; w: number }
  | { k: 'broken'; side: 0 | 1 } | { k: 'froze'; line: number; n: number } | { k: 'answer'; line: number; right: boolean; intent: Intent; order: Order } | { k: 'breaking'; line: number };

/** how many come, and how many of them stand on the field at once (the rest walk up out of the dark as they fall) */
export interface Host { hollow: number; brute: number; thrower: number; field: number }
export interface Captain { wits: number; cold: number }

const HP: Record<Role, number> = { band: 3, echo: 8, hollow: 2, brute: 5, thrower: 2 };
const WALK = 1.3, RUN = 3.59, SPRINT = 4.58, TELL: Record<Intent, number> = { charge: 1.9, shards: 1.7, slam: 2.1 };
const GAP = 1.35, RANK = 1.6, REWIND_S = 3, SAMPLE = 0.1;
export const ANSWER: Record<Intent, Order> = { charge: 'hold', shards: 'charge', slam: 'back' };
const rnd = () => Math.random();
type Shot = { m: Man; u: number; v: number; yaw: number; hp: number; st: Man['st']; t: number; clip: Clip; ct: number; cut: number };

export class BattleSim {
  men: Man[] = []; lines: Line[] = []; morale: [number, number] = [100, 100]; n0: [number, number] = [0, 0]; events: Ev[] = [];
  t = 0; phase = 0; over: 0 | 1 | null = null; private nextId = 1;
  /** which of our lines answers the player's orders */
  mine = 1; player = { u: -3, v: 0 };
  /** losses of the player's line in the last three seconds, and the rewind that undoes them */
  rewinds = 1; rw = -1; private hist: { t: number; morale: number; s: number; men: Shot[] }[] = []; private histT = 0; private lossT: number[] = []; private warned = -99;
  /** Hollow still waiting in the dark */
  reserve: Role[] = [];
  ring: { u: number; v: number; r: number } | null = null;
  /** the lines are this far apart, centre to centre */
  spread = 16;

  // ---------- mustering ----------
  private man(side: 0 | 1, line: number, role: Role, u: number, v: number): Man {
    return { id: this.nextId++, side, line, role, u, v, yaw: side ? Math.PI : 0, hp: HP[role], st: 'line', t: 0, clip: 'Idle', ct: rnd() * 5, frozen: 0, flash: 0, cut: 0, heat: 0, ice: false,
      foe: null, cool: rnd() * 1.2, look: rnd() * 0.4, su: u, sv: v, hitDone: false, struckCharge: false, shattered: false, duel: false, pace: 0.92 + rnd() * 0.16 };
  }
  private line(side: 0 | 1, i: number, s: number): Line {
    return { side, i, v: (i - 1) * this.spread, s, order: 'hold', ot: 9, men: [], n0: 0, wits: 0.45, cold: 0, lead: null, plan: null, mood: 'come', mt: 0, intent: null, rest: 0 };
  }
  /** our army: recruits and Echoes over three lines, the best Echoes in front of the flanks */
  muster(recruits: number, echoes: number, captains: Captain[]) {
    const total = recruits + echoes, side = Math.floor(total * 0.3), sizes = [side, total - side * 2, side];
    this.spread = Math.max(13, Math.ceil(sizes[1] / 2) * GAP + 4);
    let e = echoes; const L = [0, 1, 2].map((i) => this.line(0, i, -2));
    const roles: Role[][] = sizes.map((n) => Array(n).fill('band'));
    for (const i of [0, 2, 1, 0, 2, 1, 0, 2, 1, 1]) if (e > 0) { const k = roles[i].indexOf('band'); if (k >= 0) { roles[i][k] = 'echo'; e--; } }
    L.forEach((l, i) => { l.men = roles[i].map((r, k) => this.man(0, i, r, -2 - rnd() * 2, l.v + (k - roles[i].length / 2) * 0.6)); l.n0 = l.men.length; l.lead = l.men.find((m) => m.role === 'echo') ?? null; });
    [0, 2].forEach((i, k) => { const c = captains[k]; if (c) { L[i].wits = c.wits; L[i].cold = c.cold; } });
    this.lines = [...L]; this.men = L.flatMap((l) => l.men); this.n0[0] = total; for (const l of L) { this.slots(l); for (const m of l.men) { m.u = m.su; m.v = m.sv; } }
  }
  /** a fresh host walks out of the dusk */
  host(h: Host, phase: number) {
    this.phase = phase; this.over = null; this.ring = null; this.men = this.men.filter((m) => m.side === 0 && m.st !== 'gone'); this.lines = this.lines.filter((l) => l.side === 0);
    const front = Math.max(...this.lines.map((l) => l.s)), roles: Role[] = [];
    // every kind is spread evenly through the host, rare ones first
    { const all = (['brute', 'thrower', 'hollow'] as const).flatMap((r) => Array.from({ length: h[r] }, (_, k) => ({ r, at: (k + (r === 'hollow' ? 0.5 : 0.1)) / h[r] }))); roles.push(...all.sort((a, b) => a.at - b.at).map((x) => x.r)); }
    const L = [0, 1, 2].map((i) => this.line(1, i, front + 21 + (i === 1 ? 0 : 3)));
    // the centre gets the first of everything, so the player always meets what is new
    this.reserve = roles.splice(Math.max(3, h.field)); this.n0[1] = roles.length + this.reserve.length;
    roles.forEach((r, k) => { const i = [1, 0, 2, 1][k % 4]; L[i].men.push(this.man(1, i, r, 0, 0)); });
    L.forEach((l) => { l.n0 = l.men.length; this.slots(l); for (const m of l.men) { m.u = m.su + rnd() * 1.5; m.v = m.sv; } l.rest = l.i === 1 ? 0 : 2 + l.i; });
    this.lines.push(...L); this.men.push(...L.flatMap((l) => l.men)); this.morale[1] = 100; this.morale[0] = Math.min(100, this.morale[0] + 45); this.hist = []; this.lossT = []; this.later = [];
    for (const l of this.lines) if (l.side === 0) { l.order = 'hold'; l.ot = 99; l.plan = null; }
  }
  /** fresh recruits walk up from the rear to fill the holes: a share of those who fell */
  reinforce(share: number) {
    const ours = this.lines.filter((l) => l.side === 0); let add = Math.round((this.n0[0] - ours.reduce((s, l) => s + this.alive(l).length, 0)) * share); const n = add;
    while (add-- > 0) { const l = ours.reduce((a, b) => this.alive(a).length / a.n0 < this.alive(b).length / b.n0 ? a : b); const m = this.man(0, l.i, 'band', l.s - 14 - rnd() * 4, l.v + (rnd() - 0.5) * 8); l.men.push(m); this.men.push(m); }
    for (const m of this.men) if (m.side === 0 && m.st !== 'down' && m.st !== 'gone') m.hp = Math.max(m.hp, HP[m.role]);
    return Math.max(0, n);
  }
  alive(l: Line) { return l.men.filter((m) => m.st !== 'down' && m.st !== 'gone' && m.st !== 'rout'); }
  count(side: 0 | 1) { return this.men.reduce((n, m) => n + (m.side === side && m.st !== 'down' && m.st !== 'gone' && m.st !== 'rout' ? 1 : 0), 0); }
  ours(i: number) { return this.lines.find((l) => l.side === 0 && l.i === i)!; }
  theirs(i: number) { return this.lines.find((l) => l.side === 1 && l.i === i); }

  /** a whole phase can be fought again: time loops */
  save() { return { men: this.men.filter((m) => m.st !== 'gone' && m.st !== 'down').map((m) => ({ ...m, foe: null, duel: false })), reserve: [...this.reserve], lines: this.lines.map((l) => ({ ...l, men: l.men.map((m) => m.id), lead: null, plan: null })), morale: [...this.morale] as [number, number], n0: [...this.n0] as [number, number], phase: this.phase, rewinds: this.rewinds }; }
  load(s: ReturnType<BattleSim['save']>) {
    this.men = s.men.map((m) => ({ ...m, id: this.nextId++ })); const by = new Map(s.men.map((m, k) => [m.id, this.men[k]]));
    this.lines = s.lines.map((l) => { const men = l.men.map((id) => by.get(id)!).filter(Boolean); return { ...l, men, lead: men.find((m) => m.role === 'echo') ?? null, plan: null }; });
    this.morale = [...s.morale]; this.n0 = [...s.n0]; this.phase = s.phase; this.rewinds = s.rewinds; this.reserve = [...s.reserve]; this.over = null; this.ring = null; this.rw = -1; this.hist = []; this.lossT = []; this.events = []; this.later = [];
  }

  // ---------- orders ----------
  order(o: Order, i = this.mine) {
    const l = this.ours(i); if (!l || this.over !== null || this.ring) return false;
    if (l.order === o && l.ot < 0.4) return false;
    l.order = o; l.ot = 0; for (const m of l.men) m.struckCharge = false; l.plan = null;
    if (o === 'charge') this.events.push({ k: 'charge', line: i, side: 0 });
    const e = this.theirs(i); if (e && e.mood === 'tell' && e.intent) this.events.push({ k: 'answer', line: i, right: ANSWER[e.intent] === o, intent: e.intent, order: o });
    return true;
  }
  /** Freeze at army size: everyone of theirs in a lane 8 m wide in front of (u, v). Angle 0 = straight at them */
  freeze(u: number, v: number, ang: number, secs: number, reach = 20) {
    const f = [Math.cos(ang), Math.sin(ang)]; let n = 0;
    for (const m of this.men) { if (m.side !== 1 || m.st === 'down' || m.st === 'gone' || m.st === 'rout') continue;
      const du = m.u - u, dv = m.v - v, a = du * f[0] + dv * f[1], b = Math.abs(dv * f[0] - du * f[1]); if (a < -1 || a > reach || b > 4 + Math.max(0, a) * 0.12) continue; m.frozen = secs; n++; }
    return n;
  }
  /** how many a Freeze from here would take */
  wouldFreeze(u: number, v: number, ang: number, reach = 20) {
    const f = [Math.cos(ang), Math.sin(ang)]; let n = 0;
    for (const m of this.men) { if (m.side !== 1 || m.st !== 'line' && m.st !== 'blow' || m.frozen > 0) continue; const du = m.u - u, dv = m.v - v, a = du * f[0] + dv * f[1], b = Math.abs(dv * f[0] - du * f[1]); if (a >= -1 && a <= reach && b <= 4 + Math.max(0, a) * 0.12) n++; }
    return n;
  }
  losses() { return this.lossT.filter((t) => t > this.t - REWIND_S).length; }
  /** pull the player's line back three seconds: the fallen get up. Once a battle */
  rewindLine(): number {
    if (this.rewinds < 1 || this.rw >= 0 || this.hist.length < 5 || this.over !== null || this.ring) return 0;
    const n = this.losses(); if (n < 2) return 0;
    this.rewinds = 0; this.rw = 0; return n;
  }

  // ---------- harm ----------
  /** dmg to m; true if it fell */
  hurt(m: Man, dmg: number, o: { byPlayer?: boolean; push?: number } = {}) {
    if (m.st === 'down' || m.st === 'gone' || m.st === 'rout') return false;
    const ice = m.frozen > 0; m.hp -= ice ? dmg * 3 : m.role === 'brute' ? dmg * 0.4 : dmg; m.flash = 1;
    if (m.hp > 0) { if (!ice && m.role !== 'brute' && !m.duel && (o.push ?? 0) > 0) { m.st = 'reel'; m.t = 0; m.clip = (o.push ?? 0) > 1 ? 'Stagger' : 'HitReact'; m.ct = 0; } return false; }
    this.fell(m, ice, !!o.byPlayer); return true;
  }
  fell(m: Man, shatter: boolean, byPlayer: boolean) {
    if (m.st === 'down' || m.st === 'gone') return;
    m.st = 'down'; m.t = 0; m.clip = 'Fall'; m.ct = 0; m.shattered = shatter; m.frozen = 0; m.hp = 0; m.duel = false;
    const w = (m.role === 'brute' || m.role === 'echo' ? 2 : 1) * (byPlayer ? 1.5 : 1) * (shatter ? 1.25 : 1);
    this.morale[m.side] -= w * 100 / (this.n0[m.side] * (m.side ? 0.78 : 0.62));
    if (m.side === 0 && m.line === this.mine) this.lossT.push(this.t);
    this.events.push({ k: 'down', man: m, shatter, byPlayer });
  }

  // ---------- the frame ----------
  step(dt: number) {
    if (this.rw >= 0) { this.stepRewind(dt); return; }
    this.t += dt; this.dt = dt; this.due();
    for (const l of this.lines) { l.ot += dt; l.mt += dt; if (l.side === 0) this.lead(l); else this.think(l, dt); this.slots(l); }
    for (const m of this.men) this.move(m, dt);
    this.apart();
    if (this.over === null && !this.ring) {
      if (this.morale[0] < 100 && !this.theirs(this.mine)?.men.some((m) => m.st === 'blow')) this.morale[0] = Math.min(100, this.morale[0] + dt * 0.8);
      if (this.lines.some((l) => l.side === 1) && (this.morale[1] <= 0 || this.count(1) + this.reserve.length === 0)) this.rout(1); else if (this.morale[0] <= 0) this.rout(0);
      if (this.rewinds > 0 && this.losses() >= Math.max(3, Math.ceil(this.ours(this.mine).n0 * 0.2)) && this.t - this.warned > 8) { this.warned = this.t; this.events.push({ k: 'breaking', line: this.mine }); }
    }
    if ((this.histT += dt) >= SAMPLE) { this.histT = 0; this.hist.push({ t: this.t, morale: this.morale[0], s: this.ours(this.mine).s, men: this.ours(this.mine).men.filter((m) => m.st !== 'gone').map((m) => ({ m, u: m.u, v: m.v, yaw: m.yaw, hp: m.hp, st: m.st, t: m.t, clip: m.clip, ct: m.ct, cut: m.cut })) }); while (this.hist[0].t < this.t - REWIND_S) this.hist.shift(); }
    if (this.men.some((m) => m.st === 'gone')) { this.men = this.men.filter((m) => m.st !== 'gone'); for (const l of this.lines) l.men = l.men.filter((m) => m.st !== 'gone'); }
  }
  private stepRewind(dt: number) {
    const D = 0.9; this.rw += dt; const k = Math.min(1, this.rw / D), H = this.hist, at = H[Math.max(0, Math.round((H.length - 1) * (1 - k)))];
    for (const s of at.men) { const m = s.m; m.u += (s.u - m.u) * Math.min(1, dt * 18); m.v += (s.v - m.v) * Math.min(1, dt * 18); m.yaw = s.yaw; m.clip = s.clip; m.ct = s.ct; m.cut = s.cut; m.st = s.st; m.t = s.t; m.hp = s.hp; }
    if (k >= 1) { const h = H[0]; this.morale[0] = Math.max(this.morale[0], h.morale); const l = this.ours(this.mine); l.s = h.s; l.order = 'hold'; l.ot = 0.6; for (const s of h.men) { Object.assign(s.m, { u: s.u, v: s.v, hp: Math.max(1, s.hp), foe: null, struckCharge: false }); if (s.st === 'down') s.m.t = Math.max(s.m.t, 0.1); else { s.m.st = 'line'; s.m.cut = 0; } }
      this.rw = -1; this.hist = []; this.lossT = []; }
  }
  private rout(side: 0 | 1) { this.over = side; this.morale[side] = 0; for (const m of this.men) { if (m.side === side && m.st !== 'down' && m.st !== 'gone') { m.st = 'rout'; m.t = -rnd() * 0.7; m.frozen = 0; m.duel = false; } m.foe = null; } this.events.push({ k: 'broken', side }); }

  /** ours: the player's line does as it is told; the others follow their captain */
  private lead(l: Line) {
    const e = this.theirs(l.i), A = this.alive(l);
    if (l.order === 'charge') { const to = (e && this.alive(e).length ? e.s : l.s) - 0.6; if (l.s < to) l.s = Math.min(to, l.s + SPRINT * 0.95 * this.dt); if (l.ot > 6.5) { l.order = 'hold'; l.ot = 99; } }
    else if (l.order === 'back') { if (l.ot < 2.4) l.s -= RUN * 0.95 * this.dt; else { l.order = 'hold'; l.ot = 99; } }
    // a line never leaves the field, and comes back up to its mark when nothing presses it
    l.s = Math.max(-24, Math.min(22, l.s));
    if (l.order === 'hold' && l.ot > 3 && l.s < -6 && (!e || e.mood === 'come' || e.mood === 'gather')) l.s += WALK * this.dt;
    if (l.i === this.mine || this.over !== null || !e || !A.length) return;
    if (l.plan && this.t >= l.plan.at) { const p = l.plan; l.plan = null; if (p.order !== l.order) this.order(p.order, l.i); }
  }
  private dt = 1 / 60;
  /** theirs: come up, show what is coming, do it, fight, gather */
  private think(l: Line, dt: number) {
    const o = this.ours(l.i), A = this.alive(l); if (this.over !== null || this.ring) return; if (!A.length) { if (this.reserve.length) { l.s = o.s + 14; this.refill(l); l.mood = 'come'; l.rest = 1; } return; }
    const go = (mood: Line['mood']) => { l.mood = mood; l.mt = 0; }, free = A.filter((m) => m.frozen <= 0);
    if (free.length < A.length * 0.5) { if (l.mood === 'tell' || l.mood === 'do') go('melee'); return; }   // half the line in ice: whatever was coming is off
    if (!this.alive(o).length) { this.sweep(l, dt); return; }
    if (l.mood === 'come') { const want = o.s + 10; if (l.s > want) l.s = Math.max(want, l.s - 2.6 * dt); else l.s = Math.min(want, l.s + 1.6 * dt);
      if ((l.rest -= dt) <= 0 && Math.abs(l.s - want) < 1.5) { l.intent = this.choose(l); go('tell'); this.events.push({ k: 'tell', line: l.i, intent: l.intent }); this.answer(o, l); } }
    else if (l.mood === 'tell') { for (const m of free) if (this.shows(m, l.intent!)) m.heat = Math.min(1, l.mt / TELL[l.intent!]);
      if (l.intent === 'slam') { const to = o.s + 4.2; if (l.s > to && o.order !== 'back') l.s = Math.max(to, l.s - 3.4 * dt); }
      if (l.mt >= TELL[l.intent!]) { for (const m of A) { m.heat = 0; m.struckCharge = false; }
        if (l.intent === 'charge') this.events.push({ k: 'charge', line: l.i, side: 1 });
        if (l.intent === 'shards') this.volley(l, o); if (l.intent === 'slam') this.slam(l, free);
        go(l.intent === 'charge' ? 'do' : 'melee'); if (l.intent !== 'charge') l.mt = l.intent === 'shards' ? 2.5 : 0; } }
    else if (l.mood === 'do') { l.s = Math.max(o.s + 0.8, l.s - SPRINT * dt); if (l.mt > 1.2 && l.s <= o.s + 0.9 || l.mt > 4) go('melee'); }
    else if (l.mood === 'melee') { const near = A.some((m) => m.foe); if (l.intent !== 'shards') l.s += (o.s + 1.6 - l.s) * Math.min(1, dt); if (l.mt > (near ? 7 : 3.5)) { go('gather'); for (const m of A) m.foe = null; this.refill(l); } }
    else if (l.mood === 'gather') { const want = o.s + 10; l.s = Math.min(want, l.s + 2.6 * dt); if (l.mt > 2.6 && l.s >= want - 0.3 || l.mt > 6) { l.rest = 0.6 + rnd() * 1.4; go('come'); } }
  }
  /** the dark sends more: up to the line's first strength */
  private refill(l: Line) { for (let n = l.n0 - this.alive(l).length; n > 0 && this.reserve.length; n--) { const m = this.man(1, l.i, this.reserve.shift()!, l.s + 11 + rnd() * 5, l.v + (rnd() - 0.5) * 9); m.cut = 1; l.men.push(m); this.men.push(m); } }
  /** nobody left in front of them: they turn on the next line along */
  private sweep(l: Line, dt: number) { const o = this.lines.filter((x) => x.side === 0 && this.alive(x).length).sort((a, b) => Math.abs(a.v - l.v) - Math.abs(b.v - l.v))[0]; if (!o) return; l.s += (o.s + 1 - l.s) * Math.min(1, dt * 0.6); const d = o.v - l.v; l.v += Math.sign(d) * Math.min(Math.max(0, Math.abs(d) - 6), 2.4 * dt); l.mood = 'melee'; }
  private shows(m: Man, i: Intent) { return i === 'charge' ? true : i === 'shards' ? m.role === 'thrower' : m.role === 'brute'; }
  private last: Record<number, Intent | null> = {};
  private choose(l: Line): Intent {
    const has = (r: Role) => this.alive(l).some((m) => m.role === r), c: Intent[] = ['charge']; if (has('thrower')) c.push('shards'); if (has('brute')) c.push('slam');
    const o = c.length > 1 ? c.filter((x) => x !== this.last[l.i]) : c, p = o[Math.floor(rnd() * o.length)]; this.last[l.i] = p; return p;
  }
  /** a captain reads what is coming, sometimes wrongly; a cold-handed Echo may Freeze the charge itself */
  private answer(o: Line, e: Line) {
    if (o.i === this.mine) return; const T = TELL[e.intent!], right = rnd() < o.wits, all: Order[] = ['hold', 'charge', 'back'];
    const order = right ? ANSWER[e.intent!] : all[Math.floor(rnd() * 3)]; o.plan = { order, at: this.t + T * (right ? 0.35 : 0.8) };
    if (right && e.intent === 'charge' && o.cold > 0 && rnd() < 0.3 + o.cold * 0.15 && o.lead && o.lead.st !== 'down') { o.plan = { order: 'charge', at: this.t + T + 0.9 }; const w = o; this.after(T + 0.6, () => { if (!w.lead || w.lead.st === 'down' || this.over !== null) return; const n = this.freeze(w.lead.u, w.lead.v, 0, 3, 14); if (n > 1) this.events.push({ k: 'froze', line: w.i, n }); }); }
  }
  private later: { at: number; f: () => void }[] = [];

  private volley(l: Line, o: Line) {
    const T = this.alive(o); for (const m of this.alive(l)) { if (m.role !== 'thrower' || m.frozen > 0 || m.duel) continue; m.st = 'blow'; m.t = 0; m.clip = 'Throw'; m.ct = 0; m.hitDone = true;
      for (let k = 0; k < 2; k++) { const t = T[Math.floor(rnd() * T.length)]; if (!t) break; const d = Math.hypot(t.u - m.u, t.v - m.v), fly = 0.75 + d * 0.035 + k * 0.45, tu = t.u, tv = t.v, atPlayer = l.i === this.mine && k === 1 && rnd() < 0.55;
        this.events.push({ k: 'shard', from: m, tu: atPlayer ? this.player.u : tu, tv: atPlayer ? this.player.v : tv, T: fly });
        if (!atPlayer) this.after(fly, () => { if (this.over !== null) return; const h = this.men.filter((x) => x.side === 0 && x.st !== 'down' && x.st !== 'gone' && Math.hypot(x.u - tu, x.v - tv) < (o.order === 'charge' ? 0.7 : 1.7)).slice(0, 2); for (const x of h) this.hurt(x, 2, { push: 1 }); }); } }
  }
  private slam(l: Line, free: Man[]) {
    for (const m of free) { if (m.role !== 'brute' || m.duel) continue; m.st = 'blow'; m.t = 0; m.clip = 'Chop'; m.ct = 0; m.hitDone = true; this.events.push({ k: 'slam', line: l.i, u: m.u - 2.6, v: m.v, w: 3.4 });
      for (const x of this.men) if (x.side === 0 && Math.hypot(x.u - (m.u - 2.6), (x.v - m.v) * 0.85) < 3.4) { this.hurt(x, 1.6 + rnd() * 1.8, { push: 2 }); } }
  }

  /** a line's places: front rank first, kept side by side, holes closed up */
  private slots(l: Line) {
    const A = this.alive(l); if (!A.length) return; const front = Math.ceil(A.length / 2), dir = l.side ? 1 : -1;
    // brutes and Echoes stand in front, throwers behind; within a rank everyone keeps his order along the line
    const w = (m: Man) => m.role === 'brute' || m.role === 'echo' ? 0 : m.role === 'thrower' ? 2 : 1; const S = [...A].sort((a, b) => w(a) - w(b) || a.id - b.id);
    for (const [k, R] of [S.slice(0, front), S.slice(front)].entries()) { R.sort((a, b) => a.sv - b.sv || a.id - b.id); R.forEach((m, i) => { m.su = l.s + dir * (k * RANK + ((m.id * 0.37) % 1) * 0.5); m.sv = l.v + (i - (R.length - 1) / 2) * GAP + k * GAP * 0.4 + ((m.id * 0.61) % 1 - 0.5) * 0.35; }); }
  }

  private seek(m: Man, l: Line) {
    m.look = 0.3 + rnd() * 0.2; const charging = l.side ? l.mood === 'do' : l.order === 'charge', off = l.side ? l.mood === 'come' || l.mood === 'gather' || l.mood === 'tell' : l.order === 'back';
    const r = m.role === 'thrower' ? 2.2 : off ? 1.7 : charging ? 7 : l.side && l.mood === 'melee' ? 5 : 3.4; let best: Man | null = null, bs = 1e9;
    for (const x of this.men) { if (x.side === m.side || x.st === 'down' || x.st === 'gone' || x.st === 'rout') continue; const d = Math.hypot(x.u - m.u, x.v - m.v); if (d > r) continue;
      let on = 0; if (x.foe !== m) for (const y of this.lines.find((q) => q.side === m.side && q.i === m.line)!.men) if (y !== m && y.foe === x) on++; const s = d + on * 1.4 - (x.frozen > 0 && m.side === 0 ? 2 : 0); if (s < bs) { bs = s; best = x; } }
    m.foe = best;
  }
  private go(m: Man, u: number, v: number, speed: number, dt: number, stop = 0.12) {
    const du = u - m.u, dv = v - m.v, d = Math.hypot(du, dv); if (d < stop) return 0; const k = Math.min(d, speed * dt) / d; m.u += du * k; m.v += dv * k; return speed; }
  private turn(m: Man, yaw: number, dt: number, k = 8) { m.yaw += Math.atan2(Math.sin(yaw - m.yaw), Math.cos(yaw - m.yaw)) * Math.min(1, dt * k); }
  private gait(m: Man, sp: number, dt: number) {
    const c: Clip = sp < 0.15 ? 'Idle' : sp < 2 ? 'Walk' : sp < 4.1 ? 'Run' : 'Sprint'; if (c !== m.clip) { const loop = m.clip === 'Walk' || m.clip === 'Run' || m.clip === 'Sprint'; m.clip = c; if (!loop) m.ct = rnd() * 2; }
    m.ct += dt * (c === 'Idle' ? 1 : sp / (c === 'Walk' ? WALK : c === 'Run' ? RUN : SPRINT)); }

  private move(m: Man, dt: number) {
    m.flash = Math.max(0, m.flash - dt * 7);
    if (m.st === 'gone') return;
    if (m.st === 'down') { m.t += dt; m.ct += dt * 1.4; if (m.side) m.cut = m.shattered ? Math.min(1, m.t / 0.35) : Math.max(0, Math.min(1, (m.t - 0.5) / 0.7)); if (m.t > (m.side ? 1.5 : 7)) m.st = 'gone'; return; }
    if (m.frozen > 0) { m.frozen -= dt; m.ice = true; m.heat = 0; if (m.frozen <= 0) m.ice = false; return; } m.ice = false;
    m.t += dt; if (m.side && m.st !== 'rout' && m.cut > 0) m.cut = Math.max(0, m.cut - dt * 1.2);
    if (m.st === 'rout') { if (m.t < 0) return; const d = m.side ? 1 : -1; m.u += d * 4.4 * m.pace * dt; this.turn(m, m.side ? 0 : Math.PI, dt, 6); this.gait(m, 4.4, dt); if (m.side) m.cut = Math.max(0, Math.min(1, (m.t - 1.6) / 1.2)); if (m.t > (m.side ? 2.9 : 5)) m.st = 'gone'; return; }
    if (m.duel) return;
    m.cool -= dt; const l = this.lines.find((x) => x.side === m.side && x.i === m.line)!;
    if (m.st === 'reel') { m.ct += dt; m.u += (m.side ? 1 : -1) * dt * (m.clip === 'Stagger' ? 1.6 : 0.5) * Math.max(0, 1 - m.t * 2); if (m.t > (m.clip === 'Stagger' ? 0.95 : 0.4)) { m.st = 'line'; m.t = 0; } return; }
    if (m.st === 'blow') { m.ct += dt; if (!m.hitDone && m.t > 0.3) { m.hitDone = true; this.land(m); } if (m.t > (m.clip === 'Throw' ? 1.25 : 0.6)) { m.st = 'line'; m.t = 0; } return; }
    if (this.ring) { const g = (m.id * 2.399963) % (Math.PI * 2) - Math.PI; const r = this.ring.r + (m.id % 3) * 1.3, sp = this.go(m, this.ring.u + Math.cos(g) * r, this.ring.v + Math.sin(g) * r, Math.hypot(m.u - this.ring.u, m.v - this.ring.v) < 3 ? 3.2 : 2.6, dt, 0.4); this.gait(m, sp, dt); this.turn(m, sp ? Math.atan2(this.ring.v + Math.sin(g) * r - m.v, this.ring.u + Math.cos(g) * r - m.u) : Math.atan2(this.ring.v - m.v, this.ring.u - m.u), dt, 5); return; }
    if ((m.look -= dt) <= 0 && this.over === null) this.seek(m, l);
    if (m.foe && (m.foe.st === 'down' || m.foe.st === 'gone' || m.foe.st === 'rout')) m.foe = null;
    const charging = l.side ? l.mood === 'do' : l.order === 'charge', back = !l.side && l.order === 'back', x = m.foe;
    if (x && !back) { const du = x.u - m.u, dv = x.v - m.v, d = Math.hypot(du, dv); this.turn(m, Math.atan2(dv, du), dt, 9);
      if (d < 1.5 * (m.role === 'brute' ? 1.15 : 1)) {
        if (charging && !m.struckCharge) { this.impact(m, x, l); this.gait(m, 0, dt); return; }
        if (m.cool <= 0) { m.st = 'blow'; m.t = 0; m.clip = 'Chop'; m.ct = 0; m.hitDone = false; m.cool = (m.role === 'brute' ? 1.9 : m.role === 'echo' ? 0.85 : 1.25) + rnd() * 0.9; return; }
        this.gait(m, 0, dt); return; }
      // a held line steps out for a foe, but not far from its place
      if (l.side || charging || Math.hypot(x.u - m.su, x.v - m.sv) < 3.2) { this.gait(m, this.go(m, x.u, x.v, (charging ? SPRINT : 2.7) * m.pace, dt), dt); return; } m.foe = null; }
    const far = Math.hypot(m.su - m.u, m.sv - m.v), sp = this.go(m, m.su, m.sv, (charging ? SPRINT * 1.05 : back ? RUN * 1.08 : far > 3 ? RUN : far > 0.9 ? 2.4 : WALK) * m.pace, dt, 0.22);
    this.gait(m, sp, dt); const a = sp > 2 && !back ? Math.atan2(m.sv - m.v, m.su - m.u) : m.side ? Math.PI : 0; this.turn(m, a, dt, 6);
  }
  /** shields and feet set: half a second after the order, for six seconds */
  braced(l: Line) { return l.order === 'hold' && l.ot > 0.5 && l.ot < 6; }
  /** the moment a charge arrives */
  private impact(m: Man, x: Man, l: Line) {
    m.struckCharge = true; const o = this.lines.find((q) => q.side === x.side && q.i === x.line)!; this.events.push({ k: 'clash', line: l.i, u: x.u, v: x.v });
    const braced = x.side === 0 ? this.braced(o) : false, both = x.side === 0 ? o.order === 'charge' : o.mood === 'do';
    if (x.frozen > 0) { this.hurt(x, 1); return; }
    if (braced) { if (rnd() < 0.62) this.hurt(m, 2, { push: 2 }); else if (rnd() < 0.3) this.hurt(x, 1, { push: 1 }); return; }
    if (both) { if (rnd() < 0.45) this.hurt(m, 1, { push: 2 }); if (rnd() < 0.45) this.hurt(x, 1, { push: 2 }); return; }
    if (x.side === 1) { if (rnd() < (o.mood === 'tell' && o.intent === 'shards' || x.role === 'thrower' ? 0.9 : 0.5)) this.hurt(x, 2, { push: 2 }); return; }
    if (rnd() < 0.6) this.hurt(x, 3, { push: 2 }); else this.hurt(x, 1, { push: 2 });   // caught flat-footed, or running
  }
  private land(m: Man) {
    const x = m.foe; if (!x || Math.hypot(x.u - m.u, x.v - m.v) > 2.3) return; this.events.push({ k: 'blow', u: x.u, v: x.v });
    const p = m.role === 'echo' ? 0.4 : m.role === 'brute' ? 0.45 : m.side ? 0.2 : 0.2;
    if (x.frozen > 0 || rnd() < p) this.hurt(x, m.role === 'brute' ? 2 : 1, { push: rnd() < 0.4 ? 1 : 0 });
  }
  /** nobody stands inside anybody, and everybody gives the player room */
  private apart() {
    const cell = 1.2, G = new Map<number, Man[]>(), key = (a: number, b: number) => (Math.floor(a / cell) + 500) * 1000 + Math.floor(b / cell) + 500;
    for (const m of this.men) { if (m.st === 'down' || m.st === 'gone') continue; const k = key(m.u, m.v), c = G.get(k); if (c) c.push(m); else G.set(k, [m]); }
    for (const m of this.men) { if (m.st === 'down' || m.st === 'gone' || m.duel) continue; const R = m.role === 'brute' ? 1.05 : 0.78;
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) { const c = G.get(key(m.u + a * cell, m.v + b * cell)); if (!c) continue;
        for (const x of c) { if (x === m) continue; const du = m.u - x.u, dv = m.v - x.v, d = Math.hypot(du, dv); if (d < R && d > 1e-4 && m.frozen <= 0) { const k = (R - d) * 0.35 / d; m.u += du * k; m.v += dv * k; } } }
      if (m.side === 0) { const du = m.u - this.player.u, dv = m.v - this.player.v, d = Math.hypot(du, dv); if (d < 1.15 && d > 1e-4) { const k = (1.15 - d) * 0.3 / d; m.u += du * k; m.v += dv * k; } } }
  }
  /** something set to happen later, on the battle's own clock, so slow motion holds it too */
  private after(secs: number, f: () => void) { this.later.push({ at: this.t + secs, f }); }
  private due() { if (!this.later.length) return; const L = this.later.filter((x) => x.at <= this.t); this.later = this.later.filter((x) => x.at > this.t); for (const x of L) x.f(); }
}
