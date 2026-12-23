import { GunSim, sidesOf, type Act2, type Act, type Ev, type Job, type Made } from './gunsim';

/* One street, up to four phones. Every phone runs the same rules (gunsim.ts) on the same list of touches, so only touches travel, never the picture.
   One phone, the keeper, decides the order. It accepts a touch up to WINDOW late, at the moment it was made, and then closes that moment for good.
   Every phone therefore has two fights: `sure` (closed moments only) and `shown` (the same, played on to this very moment with what is known so far).
   When a friend's touch arrives late, `shown` is made again from `sure`; that takes less than a millisecond.
   A phone that goes silent gives its man back to the computer. If the keeper goes silent, the next phone takes over from its own `sure`.
   Nothing here knows about the screen or about how messages travel: see livelink.ts. Everything that arrives is checked, never trusted. */
export const HZ = 60, WINDOW = 24, SEATS = 4, /** new number whenever the rules in gunsim.ts change: phones with different rules must never share a street */ BUILD = 'street-live-2'; const SILENT = 2600, TAKEOVER = 2100, ALONE = 4500, PIECE = 1500, LOG = 1500, TICK = 1000 / HZ;
/** which fight this is; every phone can build its first moment from it */
export interface Setup { m: number; seed: number; round: number; job: Job; act: Act; made: Made[]; mercy: number; day: number; /** lost here so many times running */ lost: number }
type Entry = [t: number, p: number, ...a: Act2]; type Mine = [seq: number, t: number, ...a: Act2];
interface Keep { e: number; set: Setup; now: number; c: number; from: number; log: Entry[]; ros: (string | 0)[]; /** the visit of whoever sits there: a phone whose room never told it its name finds itself by it */ vs?: number[]; ack: Record<string, number>; ec: Record<string, [number, number]>; sum: [number, number]; over: number }
/** what one phone says, always whole: a lost message costs nothing, the next one holds it all */
export interface Msg { v: string; nm: string; /** this visit; a new one numbers its touches afresh */ s: number; /** whom I follow, and his visit */ k?: string; ks?: number; /** I am going */ bye?: 1; fight: string; pt: number; w?: 1; rd?: number; in?: Mine[]; g?: number; q?: string; h?: Keep; sn?: { id: string; i: number; n: number; d: string }; got?: { id: string; b: number } }
export interface Link { /** this phone's name in the room, the same on every phone; '' until known */ me(): string; connected(): boolean; send(m: Msg): void; /** what each of the others last said. The same object until it changes */ peers(): { id: string; msg: unknown }[] }

const num = (v: unknown, a: number, b: number): v is number => typeof v === 'number' && Number.isFinite(v) && v >= a && v <= b, obj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v);
/** a touch as it must look, or nothing */
export function touch(a: unknown): Act2 | null { if (!Array.isArray(a)) return null; const [k, x, z, id] = a; if ((k === 'press' || k === 'move') && num(x, -60, 60) && num(z, -20, 120) && num(id, -9, 1e7) && Number.isInteger(id)) return [k, x, z, id]; if (k === 'up' || k === 'stop') return [k]; if (k === 'go' && num(x, 0, 8) && Number.isInteger(x)) return ['go', x]; if (k === 'turn' && num(x, 0, 1e7)) return ['turn', x]; return null; }
const JOBS: Job[] = ['hold', 'save', 'gun', 'wagons', 'night'];
function setupOk(s: unknown): s is Setup { return obj(s) && num(s.m, 0, 1e6) && num(s.seed, 0, 1e9) && num(s.round, 1, 999) && JOBS.includes(s.job as Job) && s.act === '' && Array.isArray(s.made) && num(s.mercy, -3, 3) && num(s.lost, 0, 99) && num(s.day, 1, 9999); }
function keepOk(h: unknown): h is Keep {
  if (!obj(h) || !num(h.e, 0, 1e9) || !setupOk(h.set) || !num(h.now, 0, 1e8) || !num(h.c, 0, 1e8) || !num(h.from, 0, 1e8) || !Array.isArray(h.log) || h.log.length > 400 || !Array.isArray(h.ros) || h.ros.length !== SEATS || !obj(h.ack) || !obj(h.ec) || !Array.isArray(h.sum) || (h.vs !== undefined && !Array.isArray(h.vs))) return false;
  return h.log.every((l) => Array.isArray(l) && num(l[0], 0, 1e8) && Number.isInteger(l[0]) && Number.isInteger(l[1]) && num(l[1], 0, SEATS - 1) && (l[2] === 'join' || l[2] === 'leave' || touch(l.slice(2)))); }
/** street after street for a team: each asks something else and stands on other ground */
const ROAD: Job[] = ['hold', 'save', 'gun', 'wagons', 'night'];
export const setup = (m: number, round: number, lost: number, seed: number): Setup => ({ lost, m, seed, round, job: ROAD[(round - 2 + ROAD.length * 9) % ROAD.length], act: '', made: ['bread'], mercy: Math.min(3, lost + (round > 6 ? 2 : round > 4 ? 1 : 0)), day: 3 });
export function open(s: Setup): GunSim { const S = new GunSim('home', s.round, s.seed, [], s.job, s.job === 'hold' ? 1 : 1 + Math.floor((s.round - 2) / 5), s.made, s.mercy, undefined, 4, s.act, '', [], sidesOf(s.round - 1, s.job), s.day); S.hands = []; for (let p = 0; p < SEATS; p++) { S.act2(p, ['join']); S.act2(p, ['leave']); } S.ev = []; return S; }
const squash = async (s: string) => { const b = new Uint8Array(await new Response(new Blob([s]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer()); let o = ''; for (let i = 0; i < b.length; i += 4096) o += String.fromCharCode(...b.subarray(i, i + 4096)); return btoa(o); };
const unsquash = async (s: string) => { const r = new Response(new Blob([Uint8Array.from(atob(s), (c) => c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('gzip'))), t = await r.text(); if (t.length > 2e6) throw new Error('too big'); return t; };

/** same happening, seen again after the fight was made again: how many moments apart it may lie and still be the one you already saw */
const name = (e: Ev): [string, number] => { const r = (v: number) => Math.round(v * 2); switch (e.k) { case 'kill': case 'caught': case 'gone': return [e.k + e.f.id, 1e9]; case 'saved': case 'lost': return [e.k + e.f.foe, 1e9]; case 'over': return ['over', 1e9]; case 'wave': return ['wave' + e.i, 1e9]; case 'turn': return ['turn' + e.b.n, 1e9]; case 'shot': return ['shot' + e.w + r(e.x), e.w === 'mg' ? 4 : 25]; case 'foeshot': return ['fs' + r(e.x) + '/' + r(e.z), 25]; case 'blast': return ['blast' + e.ours + r(e.x / 2), 25]; case 'chip': case 'plate': return [e.k + r(e.x / 2), 12]; case 'hurt': case 'near': case 'down': case 'raised': return [e.k + e.m, 25]; case 'came': case 'left': case 'ask': case 'swapped': return [e.k + e.p, 40]; case 'cannon': case 'nest': return [e.k + e.hp, 200]; case 'say': return [e.k + e.id, 60]; default: return [e.k, 30]; } };

export class LiveFight {
  sure!: GunSim; shown!: GunSim; /** moments closed, and moment shown */ g = 0; tick = 0; set!: Setup; epoch = 1; keeper = ''; ros: (string | 0)[] = [0, 0, 0, 0]; ready = false;
  /** what has happened since you last looked; empty it */ ev: Ev[] = []; /** for tests and the small print */ stat = { again: 0, late: 0, snaps: 0, apart: 0, took: 0, rtt: 0 };
  private log: Entry[] = []; private mine: Mine[] = []; private seq = 0; private ack: Record<string, number> = {}; private seen: Record<string, { msg: unknown; at: number }> = {}; private applied = new Map<number, string>(); private known = new Map<string, number[]>(); private zero = 0; private at: [number, number][] = []; private from = 0;
  private sums = new Map<number, number>(); private sum: [number, number] = [0, 0]; private born = -1; private want = ''; private parts: { id: string; got: string[]; n: number; have: number } | null = null; private busy = false; private piece: { id: string; d: string[]; at: number; need: Record<string, number>; g: number; i: number } | null = null; private packing = false; private out = 0; private hot = true; private overAt = 0; private last = 0; private turnedN = new Set<number>(); private moveAt = 0; private moveNext: Act2 | null = null; private rdy = -1; private hostSeen = 0; private going = false;
  constructor(public link: Link, public nm: string, /** name of the street, so that two never mix */ public fight: string, private first: Setup, /** how long to listen for a street that is already running before opening one, ms */ private wait = 1300) {}
  private id = ''; private visit = Math.floor(Math.random() * 1e9); private visits: Record<string, number> = {}; /** who sat there last */ private sat: (string | 0)[] = [0, 0, 0, 0]; private labels: Record<string, string> = {}; private away: Record<string, number> = {};
  /** the line came up after the street had begun */ private rename(id: string) { if (this.id && id && id !== this.id) { this.ros = this.ros.map((x) => (x === this.id ? id : x)); this.sat = this.sat.map((x) => (x === this.id ? id : x)); if (this.keeper === this.id) this.keeper = id; } if (id) this.id = id; }
  get iKeep() { return this.keeper !== '' && this.keeper === this.id; } get seat() { return this.id ? this.ros.indexOf(this.id) : -1; } get reach() { return this.link.connected(); }
  /** seconds since the keeper was last heard */ silence(now: number) { return this.iKeep ? 0 : Math.max(0, now - this.hostSeen) / 1000; }
  name(p: number): string { const id = this.ros[p]; if (!id) return ''; if (id === this.id) return this.nm; const m = this.seen[id]?.msg; return obj(m) && typeof m.nm === 'string' ? m.nm.slice(0, 12) : ''; }
  /** who has asked for the next street already */ isReady(p: number) { const id = this.ros[p]; if (!id) return true; if (id === this.id) return this.rdy >= this.set.m; const m = this.seen[id]?.msg; return obj(m) && num(m.rd, this.set.m, 1e6); }
  next() { this.rdy = this.set.m; this.hot = true; } /** seconds until the next street opens by itself */ until(now: number) { return this.overAt ? Math.max(0, 14 - (now - this.overAt) / 1000) : 14; }

  // ---------- your thumb ----------
  act(a: Act2) {
    const p = this.seat; if (!this.ready || p < 0) return; if (a[0] === 'turn') { if (this.turnedN.has(a[1])) return; this.turnedN.add(a[1]); }
    if (a[0] === 'press' || a[0] === 'move') a = [a[0], Math.round(a[1] * 20) / 20, Math.round(a[2] * 20) / 20, a[3]];
    if (a[0] === 'move') { if (this.last - this.moveAt < 90) { this.moveNext = a; return; } this.moveAt = this.last; } else if (a[0] !== 'up') this.moveNext = null; else if (this.moveNext) { const m = this.moveNext; this.moveNext = null; this.put(m, p); }
    this.put(a, p); }
  private put(a: Act2, p: number) { const t = this.tick + 1; if (this.iKeep) this.log.push([t, p, ...a] as Entry); else if (this.mine.length < 120) this.mine.push([++this.seq, t, ...a] as Mine); this.hot = true; }

  // ---------- each frame ----------
  /** now in milliseconds; false while there is nothing to show yet */
  frame(now: number): boolean {
    if (this.born < 0) this.born = this.hostSeen = now; const gap = now - (this.last || now); this.last = now; const me = this.link.me() || this.id; this.rename(me);
    /* the phone was put away: for as long as it slept nobody was silent, it was us, and the street waited. If a friend kept it going we find his in a moment */ if (gap > 1500) { for (const k in this.seen) if (now - gap - this.seen[k].at < SILENT) this.seen[k].at += gap; this.hostSeen += gap; if (this.iKeep) this.zero += gap; } for (const k in this.seen) if (now - this.seen[k].at > 60000) delete this.seen[k];
    this.hear(now, me);
    if (!this.keeper) { if (me ? now - this.born >= this.wait : now - this.born > this.wait + 2500) this.begin(now, me || 'me', this.first); else { this.say(now); return false; } }
    if (this.iKeep) this.keep(now, me); else this.guard(now, me);
    if (this.moveNext && now - this.moveAt > 90) { const m = this.moveNext, p = this.seat; this.moveNext = null; this.moveAt = now; if (p >= 0) this.put(m, p); }
    if (this.ready) this.play(now); this.say(now); return this.ready; }
  /** going: the others need not wait to find out */ bye() { this.link.send({ v: BUILD, nm: this.nm, fight: this.fight, s: this.visit, pt: 0, bye: 1 }); }
  /** something impossible came in: go back to what is sure */ mend() { this.log = []; this.mine = []; this.applied.clear(); this.shown = this.sure.copy(); this.tick = this.g; this.going = false; }
  get full() { return this.seat < 0 && this.ros.every(Boolean); }
  /** the same name for as long as he is here, also when a namesake leaves */ label(p: number): string { const id = this.ros[p] || this.sat[p]; if (!id) return 'Friend'; const n = this.name(p); if (!n) return this.labels[id] ?? 'Friend'; if (!this.labels[id] || !this.labels[id].startsWith(n)) this.labels[id] = this.ros.some((o, q) => o && q < p && this.name(q) === n) ? `${n} ${p + 1}` : n; return this.labels[id]; }
  get players() { return this.ros.filter(Boolean).length; }
  /** the moment it is, by the keeper's clock */ private due(now: number) { return Math.floor((now - this.zero) / TICK); }
  private others(now: number, within = SILENT) { const me = this.id; return Object.keys(this.seen).filter((id) => id !== me && now - this.seen[id].at < within); }
  private begin(now: number, me: string, set: Setup, ros?: (string | 0)[]) {
    this.id ||= me; this.keeper = me; this.set = set; this.lastSet = set.m + ':' + set.seed; this.sure = open(set); this.g = this.from = 0; this.tick = 0; this.zero = now; this.log = []; this.mine = []; this.applied.clear(); this.known.clear(); this.sums.clear(); this.sum = [0, 0]; this.turnedN.clear(); this.overAt = 0; this.piece = null; this.ros = ros ?? [me, 0, 0, 0]; this.ros.forEach((id, p) => { if (id) this.log.push([1, p, 'join', 1]); this.sat[p] = id; }); this.shown = this.sure.copy(); this.ready = true; this.ev = []; this.hot = true; }

  /** what came in */
  private hear(now: number, me: string) {
    type Street = { id: string; h: Keep; s: number }; let best: Street | null = null; const visit = (id: string) => { const q = this.seen[id]?.msg; return obj(q) && num(q.s, 0, 1e9) ? q.s : 0; }, better = (a: Street, b: Street) => { /* the true street is the one that others follow; then the one that was handed on */ const n = (id: string) => { let c = id === this.keeper && id !== me ? 1 : 0; for (const o in this.seen) { const q = this.seen[o].msg; if (o !== id && o !== me && now - this.seen[o].at < SILENT && obj(q) && q.k === id) c++; } return c; }, x = n(a.id), y = n(b.id); return x !== y ? x > y : a.h.e !== b.h.e ? a.h.e > b.h.e : a.s !== b.s ? a.s < b.s : a.id < b.id; }, here = new Set<string>();
    for (const { id, msg } of this.link.peers()) { if (id === me || !obj(msg)) continue; here.add(id); if (msg.bye) { if (this.seen[id]) { this.seen[id].at = -9e9; if (id === this.keeper) this.hostSeen = -9e9; } continue; } const old = this.seen[id]; if (old?.msg !== msg) { this.seen[id] = { msg, at: now }; if (msg.fight === this.fight && msg.v === BUILD) this.read(now, id, msg, me); }
      if (msg.fight === this.fight && msg.v === BUILD && now - this.seen[id].at < SILENT && keepOk(msg.h)) { const o = { id, h: msg.h, s: visit(id) }; if (!best || better(o, best)) best = o; } }
    /* the room itself says that he has closed the page */ for (const id in this.seen) { if (here.has(id) || !this.link.connected()) { delete this.away[id]; continue; } this.away[id] ??= now; if (now - this.away[id] > 1200 && this.seen[id].at > 0) { this.seen[id].at = -9e9; if (id === this.keeper) this.hostSeen = -9e9; } }
    if (!best) return; const cur = this.keeper && this.keeper !== me ? this.seen[this.keeper]?.msg : null, curH = obj(cur) && keepOk(cur.h) && now - this.seen[this.keeper].at < SILENT ? cur.h : null;
    if (!this.keeper || (this.iKeep && better(best, { id: me, h: this.mineH(), s: this.visit })) || (this.keeper !== me && this.keeper !== best.id && (!curH || better(best, { id: this.keeper, h: curH, s: visit(this.keeper) })))) { this.follow(now, best.id); this.read(now, best.id, this.seen[best.id].msg as Record<string, unknown>, me); } }
  private mineH(): Keep { return { e: this.epoch, ros: this.ros } as Keep; }
  private follow(now: number, id: string) { this.keeper = id; this.hostSeen = now; this.at = []; this.stale = true; this.want = ''; this.parts = null; this.mine = []; this.log = []; this.hot = true; }
  private read(now: number, id: string, m: Record<string, unknown>, me: string) {
    if (!this.link.me()) { /* the room has not told me who I am, but the others know */ if (this.iKeep && m.ks === this.visit && typeof m.k === 'string' && m.k) this.rename(m.k); else if (id === this.keeper && keepOk(m.h) && Array.isArray(m.h.vs)) { const x = m.h.ros[m.h.vs.indexOf(this.visit)]; if (typeof x === 'string') this.rename(x); } me = this.id || me; }
    if (this.iKeep) { // a friend's touches
      if (num(m.s, 0, 1e9) && this.visits[id] !== m.s) { /* the same phone, but he has been away */ if (this.visits[id] !== undefined) { const q = this.ros.indexOf(id); if (q >= 0) { this.ros[q] = 0; this.log.push([this.tick + 1, q, 'leave']); } } this.visits[id] = m.s; delete this.ack[id]; }
      const p = this.ros.indexOf(id); if (p >= 0 && Array.isArray(m.in)) for (const x of m.in.slice(0, 160)) { if (!Array.isArray(x) || !num(x[0], 1, 1e9) || !num(x[1], 0, 1e9)) continue; if (x[0] <= (this.ack[id] ?? 0)) continue; this.ack[id] = x[0]; const a = touch(x.slice(2)); if (!a) continue; let t = Math.min(Math.floor(x[1]), this.tick + 30); if (t <= this.g) { t = this.g + 1; this.stat.late++; } this.log.push([t, p, ...a] as Entry); this.hot = true; }
      if (this.piece && obj(m.got) && m.got.id === this.piece.id && num(m.got.b, 0, 2 ** 31)) this.piece.need[id] = m.got.b;
      if (typeof m.q === 'string' && !this.packing && (!this.piece || (now - this.piece.at > 1500 && m.q !== this.piece.id))) this.snap(now); return; }
    if (id !== this.keeper || !keepOk(m.h)) return; const h = m.h; this.hostSeen = now; const ec = h.ec[me]; let lag = 60; if (Array.isArray(ec) && num(ec[0], 0, 1e12) && num(ec[1], 0, 1e6)) { lag = Math.max(0, now - ec[0] - ec[1]); this.stat.rtt = lag; }
    /* the clock: of the last answers the quickest tells the truth */ { const key = h.e + ':' + h.set.m + ':' + h.set.seed; /* another street, or another keeper: its clock began at another moment */ if (key !== this.atKey) { this.atKey = key; this.at = []; } } this.at.push([lag, now + -(h.now * TICK) - lag / 2]); if (this.at.length > 24) this.at.shift();
    const seats = h.ros.map((x) => (typeof x === 'string' ? x : 0)), other = !this.ready || this.stale || this.epoch !== h.e || this.set.m !== h.set.m || this.set.seed !== h.set.seed;
    if (other && h.from === 0) { /* I hold the list from its very first moment: nothing more to send */ this.epoch = h.e; this.set = h.set; this.sure = open(h.set); this.fresh(0); }
    else if (other || h.from > this.g || this.want) { if (!this.want) { this.want = h.e + ':' + h.set.m; this.hot = true; } this.take(m, h); if (other || h.from > this.g) { this.ros = seats; return; } }
    this.ros = seats; seats.forEach((x, p) => { if (!x) return; this.sat[p] = x; const v = h.vs?.[p]; /* so that whoever keeps next knows who has been here all the time */ if (num(v, 0, 1e9)) this.visits[x] = v; }); const a = h.ack[me]; if (num(a, 0, 1e9)) this.mine = this.mine.filter((x) => x[0] > a);
    this.log = h.log.filter((l) => l[0] > this.g); this.close(Math.min(h.c, this.g + 1200)); if (h.over && !this.overAt) this.overAt = now - h.over; if (!h.over) this.overAt = 0;
    const [t, s] = h.sum; if (num(t, 1, 1e8) && this.sums.has(t) && this.sums.get(t) !== s) { this.stat.apart++; this.want = h.e + ':' + h.set.m; this.sums.clear(); } }
  private stale = false; private lastSet = ''; private fresh(g: number) { this.stale = false; const key = this.set.m + ':' + this.set.seed; if (key !== this.lastSet) this.known.clear(); /* the same street again: what you have seen stays seen */ this.lastSet = key; this.g = g; this.from = g; this.want = ''; this.parts = null; this.sums.clear(); this.applied.clear(); this.turnedN.clear(); this.mine = []; this.shown = this.sure.copy(); this.tick = g; this.overAt = 0; this.going = false; const o = this.at.reduce((a, b) => (b[0] < a[0] ? b : a)); this.zero = o[1]; this.ready = true; /* what happened before you came is not news */ this.quiet = true; }
  private quiet = false;
  /** the whole fight, in pieces */
  private take(m: Record<string, unknown>, h: Keep) {
    const n = m.sn; if (!obj(n) || typeof n.id !== 'string' || typeof n.d !== 'string' || !num(n.n, 1, 30) || !num(n.i, 0, n.n - 1) || this.busy) return; if (!n.id.startsWith(h.e + ':' + h.set.m + ':')) return; /* too old: the list no longer reaches back to it. Ask for a new one */ if (Number(n.id.split(':')[2]) < h.from) { this.parts = null; return; } if (this.parts?.id !== n.id) this.parts = { id: n.id, got: [], n: n.n, have: 0 }; const P = this.parts!; if (P.got[n.i] === undefined) { P.got[n.i] = n.d; P.have |= 1 << n.i; this.hot = true; } if (P.have !== 2 ** P.n - 1) return;
    this.busy = true; const g = Number(n.id.split(':')[2]), key = this.keeper; void unsquash(P.got.join('')).then((s) => { if (key !== this.keeper || !Number.isFinite(g)) return; const S = GunSim.unpack(s, open(h.set)); if (!Array.isArray(S.men) || S.men.length !== 4) throw new Error('not a fight'); this.pendingSnap = { S, g, h }; }).catch(() => { this.parts = null; }).finally(() => { this.busy = false; }); }
  private pendingSnap: { S: GunSim; g: number; h: Keep } | null = null;
  private atKey = ''; private packG = 0; private snap(now: number) { this.packing = true; const g = this.packG = this.g, id = `${this.epoch}:${this.set.m}:${g}:${Math.floor(now) % 1e6}`; void squash(this.sure.pack()).then((s) => { const d: string[] = []; for (let i = 0; i < s.length; i += PIECE) d.push(s.slice(i, i + PIECE)); this.piece = { id, d, at: this.last, need: {}, g, i: 0 }; this.stat.snaps++; }).finally(() => { this.packing = false; }); }

  /** the keeper's work: who is in, who has gone, which moments are closed */
  private keep(now: number, me: string) {
    const here = new Set(this.others(now)), t = this.tick + 1;
    this.ros.forEach((id, p) => { if (id && id !== me && !here.has(id)) { this.ros[p] = 0; this.log.push([t, p, 'leave']); this.hot = true; } });
    if (this.seat < 0) { const p = this.ros.indexOf(0); if (p >= 0) { this.ros[p] = me; } }
    for (const id of here) { const m = this.seen[id].msg; if (!obj(m) || m.fight !== this.fight || m.v !== BUILD || !m.w || this.ros.includes(id)) continue; const p = this.ros.indexOf(0); if (p < 0) break; this.ros[p] = id; delete this.ack[id]; this.hot = true; }
    /* whoever has a seat has a man, however he came by it */ this.ros.forEach((id, p) => { if (id && !this.shown.hands[p]?.on && !this.log.some((l) => l[1] === p && l[2] === 'join' && l[0] >= t - 1)) { this.log.push([t, p, 'join', this.sat[p] === id ? 0 : 1]); this.sat[p] = id; this.hot = true; } });
    if (this.shown.over && !this.overAt && this.sure.over) this.overAt = now; if (this.overAt && now - this.overAt > 1500 && (this.until(now) <= 0 || this.ros.every((id, p) => !id || this.isReady(p)))) { const won = this.sure.over === 'won', s = this.set; const ros = this.ros.slice(); this.begin(now, me, setup(s.m + 1, s.round + (won ? 1 : 0), won ? 0 : Math.min(9, s.lost + 1), (s.seed * 31 + 17) % 1000003), ros); return; }
    const c = Math.max(this.g, Math.min(this.due(now), this.tick) - WINDOW); this.close(c);
    /* how far back the others still need the list */ let keepFrom = this.g; for (const id of this.ros) if (id && id !== me) { const m = this.seen[id]?.msg; if (obj(m) && !m.q && num(m.g, 0, this.g)) keepFrom = Math.min(keepFrom, m.g); } if (this.piece && now - this.piece.at < 6000) keepFrom = Math.min(keepFrom, this.piece.g); /* the list must reach back to the copy that is being packed right now, or nobody can use it */ if (this.packing) keepFrom = Math.min(keepFrom, this.packG); if (this.g < 240) keepFrom = 0; this.old = this.old.filter((l) => l[0] > keepFrom); this.from = Math.max(this.from, keepFrom); while (this.old.length && JSON.stringify(this.old).length > LOG) { this.from = this.old[0][0]; this.old = this.old.filter((l) => l[0] > this.from); } }
  private old: Entry[] = [];
  /** someone else keeps; watch that he does */
  private guard(now: number, me: string) {
    if (this.pendingSnap) { const { S, g, h } = this.pendingSnap; this.pendingSnap = null; this.epoch = h.e; this.set = h.set; this.sure = S; this.fresh(g); const m = this.seen[this.keeper]?.msg; if (obj(m)) this.read(now, this.keeper, m, me); }
    const quiet = now - this.hostSeen; if (quiet < TAKEOVER) { return; }
    const on = this.link.connected(); if (!this.ready) { if (quiet > ALONE) { this.keeper = ''; this.born = now - 1000; } return; }
    if (!on) { /* our own line is gone: play on alone, and find the others again later */ if (quiet > ALONE) this.takeOver(now, me, true); return; }
    const here = new Set(this.others(now, TAKEOVER)), firstUp = this.ros.find((id) => id && id !== this.keeper && (id === me || here.has(id))); if (firstUp === me || quiet > ALONE) this.takeOver(now, me, false); }
  private takeOver(now: number, me: string, alone: boolean) {
    this.stat.took++; const before = this.keeper, m = this.seen[before]?.msg, h = obj(m) && keepOk(m.h) ? m.h : null, p = this.seat; this.keeper = me; /* it is my line that broke, not his phone: his street stays the true one */ if (!alone && !(this.ros.filter(Boolean).length > 2 && !this.others(now, TAKEOVER).length)) this.epoch++; this.stale = false; this.ack = h ? { ...h.ack } : {}; if (p >= 0) for (const x of this.mine) this.log.push([Math.max(this.g + 1, x[1]), p, ...(x.slice(2) as unknown as Act2)] as Entry); this.mine = []; this.from = this.g; this.old = []; this.want = ''; this.piece = null; const t = this.tick + 1; this.ros = this.ros.map((id, q) => { if (id && id !== me && (alone || id === before)) { this.log.push([t, q, 'leave']); return 0; } return id; }); this.zero = now - this.tick * TICK; this.hot = true; }

  /** the touches of one moment, in the one order every phone uses */
  private of(t: number, all: Entry[]) { const o = all.filter((l) => l[0] === t); return o.length > 1 ? o.map((l, i) => ({ l, i })).sort((a, b) => a.l[1] - b.l[1] || a.i - b.i).map((x) => x.l) : o; }
  private close(c: number) {
    while (this.g < c) { const t = this.g + 1, l = this.of(t, this.log), sig = l.length ? JSON.stringify(l) : ''; for (const e of l) this.sure.act2(e[1], e.slice(2) as unknown as Act2); this.sure.step(1 / HZ); this.sure.ev.length = 0; this.g = t; if (t <= this.tick) { if ((this.applied.get(t) ?? '') !== sig) this.going = true; this.applied.delete(t); } else this.going = true; if (t % HZ === 0) { const s = this.sure.sum(); this.sums.set(t, s); this.sum = [t, s]; this.sums.delete(t - HZ * 20); } if (this.iKeep) this.old.push(...l); }
    this.log = this.log.filter((l) => l[0] > this.g); }
  /** on to this moment */
  private play(now: number) {
    if (!this.iKeep && this.at.length) { /* slide toward the keeper's clock, never jump unless far off */ const z = this.at.reduce((a, b) => (b[0] < a[0] ? b : a))[1], d = z - this.zero; this.zero = Math.abs(d) > 400 ? z : this.zero + Math.max(-1.2, Math.min(1.2, d * 0.1)); }
    const p = this.seat, all = this.mine.length && p >= 0 ? [...this.log, ...this.mine.map((x) => [x[1], p, ...x.slice(2)] as unknown as Entry)] : this.log; let to = this.due(now); /* without news you fight on for some seconds, long enough for a friend to take over and send his copy; then the street holds its breath */ to = Math.min(to, this.g + (this.iKeep ? 600 : 420));
    if (!this.going) { const need = new Set<number>(); for (const l of all) if (l[0] <= this.tick && l[0] > this.g) need.add(l[0]); for (const t of this.applied.keys()) if (t > this.g) need.add(t); for (const t of need) { const l = this.of(t, all); if ((l.length ? JSON.stringify(l) : '') !== (this.applied.get(t) ?? '')) { this.going = true; break; } } }
    const from = this.tick; if (this.going || this.tick < this.g) { this.stat.again++; this.shown = this.sure.copy(); this.applied.clear(); this.tick = this.g; this.going = false; to = Math.max(to, Math.min(from, to + 12)); }
    const S = this.shown; while (this.tick < to) { const t = this.tick + 1, l = all.length ? this.of(t, all) : []; if (l.length) this.applied.set(t, JSON.stringify(l)); for (const e of l) S.act2(e[1], e.slice(2) as unknown as Act2); S.step(1 / HZ); this.tick = t; for (const e of S.ev) { const [n, tol] = name(e), k = this.known.get(n); if (!k) this.known.set(n, [t]); else if (k.some((o) => Math.abs(t - o) <= tol)) continue; else { k.push(t); if (k.length > 40) k.shift(); } if (!this.quiet) this.ev.push(e); } S.ev.length = 0; } this.quiet = false;
    S.cur = Math.max(0, p); if (this.known.size > 900) for (const [k, t] of this.known) if (this.tick - t[t.length - 1] > 600 && !/^(kill|over|wave|saved|lost|caught|gone|turn)/.test(k)) this.known.delete(k); }

  // ---------- telling the others ----------
  private say(now: number) {
    const every = this.hot ? 34 : this.iKeep ? (this.piece && this.wanted() ? 45 : 66) : this.want || !this.ready ? 60 : 110; if (now - this.out < every) return; this.out = now; this.hot = false; const me = this.id; const m: Msg = { v: BUILD, nm: this.nm, fight: this.fight, s: this.visit, pt: Math.round(now * 10) / 10 }; if (this.rdy >= 0) m.rd = this.rdy;
    if (this.iKeep) { const ec: Keep['ec'] = {}; for (const id of [...this.ros, ...this.others(now)]) if (id && id !== me) { const s = this.seen[id], q = s && obj(s.msg) ? s.msg.pt : 0; if (s && typeof q === 'number') ec[id] = [q, Math.round((now - s.at) * 10) / 10]; }
      const ack: Keep['ack'] = {}; for (const id of this.ros) if (id && this.ack[id]) ack[id] = this.ack[id]; let log = [...this.old, ...this.log]; let from = this.from; if (JSON.stringify(log).length > LOG * 1.4) { from = log[Math.max(0, log.length - 60)][0]; log = log.filter((l) => l[0] > from); }
      m.h = { e: this.epoch, set: this.set, now: Math.round((now - this.zero) / TICK * 100) / 100, c: this.g, from, log, ros: this.ros, vs: this.ros.map((id) => (!id ? -1 : id === me ? this.visit : this.visits[id] ?? -1)), ack, ec, sum: this.sum, over: this.overAt ? Math.round(now - this.overAt) : 0 };
      const P = this.piece; if (P && this.wanted()) { for (let k = 0; k < P.d.length; k++) { P.i = (P.i + 1) % P.d.length; if (this.others(now).some((id) => { const s = this.seen[id].msg; return obj(s) && typeof s.q === 'string' && !((P.need[id] ?? 0) & (1 << P.i)); })) break; } m.sn = { id: P.id, i: P.i, n: P.d.length, d: P.d[P.i] }; } }
    else { if (this.keeper) { m.k = this.keeper; const q = this.seen[this.keeper]?.msg; if (obj(q) && num(q.s, 0, 1e9)) m.ks = q.s; } if (this.seat < 0) m.w = 1; if (this.mine.length) { let k = this.mine; while (JSON.stringify(k).length > 2600) k = k.slice(0, -8); m.in = k; } m.g = this.g; if (this.want) { m.q = this.parts?.id ?? this.want; m.g = 0; if (this.parts) m.got = { id: this.parts.id, b: this.parts.have }; } }
    /* the room carries 4 KiB from each phone, never more */ const size = () => new TextEncoder().encode(JSON.stringify(m)).length; if (m.h && size() > 3800) { while (m.h.log.length > 8 && size() > 3800) { m.h.from = m.h.log[Math.floor(m.h.log.length / 3)][0]; const f = m.h.from; m.h.log = m.h.log.filter((l) => l[0] > f); } if (size() > 3800) delete m.sn; }
    this.link.send(m); }
  private wanted() { return this.others(this.last).some((id) => { const s = this.seen[id].msg; return obj(s) && typeof s.q === 'string' && s.fight === this.fight; }); }
}
