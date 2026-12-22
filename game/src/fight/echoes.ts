// A recorded life: how you fought, kept small enough to put in a link. While you fight, the recorder watches every
// swing: the path you took to your target in the 1.25 s before it, how many blows you chained, how often you dodged,
// and whether you used Freeze and Rewind. A guard (fight/raidArena.ts) plays those same approaches against a raider,
// measured from wherever the raider stands, so a player who circles left before striking leaves an Echo that does too.
// Everything is a small whole number from the moment it is recorded: the Echo you keep, the one in a link and the one
// on the server are the same. No three.js here, the menus read it too.
import type { Arena } from './arena';
import type { FightChapter, Unit } from './fight';

/** one approach: [distance x 20, angle x 40] six times, measured from the target; the last pair is where the swing began */
export interface Move { combo: number; path: number[] }
/** `rest` and `dodge` in hundredths; `src` = index in SOURCES */
export interface Life { moves: Move[]; rest: number; dodge: number; freeze: number; rewind: 0 | 1; rating: number; src: number }
export interface Guard { life: Life; level: number }
export interface Camp { name: [number, number]; trophies: number; guards: Guard[] }

export const PTS = 6, SPAN = 1.25, MAX_MOVES = 8, MAX_GUARDS = 3, MAX_LEVEL = 5;
export const SOURCES = ['f1', 'daily', 'highward'];
export const R = 20, A = 40;
const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

// ---------- names: picked from two lists, never typed, so a camp never carries anyone's own words ----------
export const FIRST = ['Ash', 'Amber', 'Birch', 'Bright', 'Cinder', 'Cold', 'Copper', 'Dusk', 'Elder', 'Ember', 'Far', 'Flint', 'Frost', 'Hollow', 'Iron', 'Last', 'Long', 'Night', 'Quiet', 'Red', 'River', 'Salt', 'Storm', 'Winter'];
export const SECOND = ['Bear', 'Bough', 'Crow', 'Drum', 'Elk', 'Fang', 'Fern', 'Fox', 'Hawk', 'Heron', 'Horn', 'Lynx', 'Marten', 'Moth', 'Otter', 'Owl', 'Pike', 'Raven', 'Reed', 'Stag', 'Stone', 'Thorn', 'Wolf', 'Wren'];
export const campName = (n: [number, number]) => `${FIRST[n[0]]} ${SECOND[n[1]]}`;

/** what this Echo is like, in the words the menus use */
export function style(l: Life): { name: string; line: string } {
  const chain = l.moves.reduce((s, m) => s + m.combo, 0) / Math.max(1, l.moves.length);
  if (l.dodge >= 55) return { name: 'Slippery', line: 'Dodges more than half the blows aimed at it.' };
  if (chain >= 2.2) return { name: 'Relentless', line: 'One blow is never the last. Expect three.' };
  if (l.rest <= 80) return { name: 'Restless', line: 'Barely breathes between attacks.' };
  if (l.dodge >= 30) return { name: 'Watchful', line: 'Waits for your swing, then slips it.' };
  if (l.freeze >= 2) return { name: 'Cold-handed', line: 'Freezes your feet, then comes in.' };
  return { name: 'Steady', line: 'Comes straight at you and hits hard.' };
}
export const hpOf = (g: Guard) => 8 + Math.floor(g.life.rating / 20) + (g.level - 1) * 2;

// ---------- the recorder ----------
export class Recorder {
  private trail: { t: number; x: number; z: number }[] = [];
  private moves: (Move & { at: number })[] = [];
  private lastStrike = -9; private lastTarget: Unit | null = null; private gaps: number[] = [];
  private threats = 0; private dodges = 0; private seen = new WeakSet<Unit>(); private dodged = new WeakSet<Unit>(); private loops = 0; private f: FightChapter | null = null;

  /** listen in on a fight: every hook the arena already has still runs */
  watch(arena: Arena) {
    const { update, onStrike, onDodge } = arena;
    arena.update = (f, dt, dtReal) => { this.tick(f); update?.call(arena, f, dt, dtReal); };
    arena.onStrike = (f) => { this.strike(f); onStrike?.call(arena, f); };
    arena.onDodge = (f) => { for (const u of f.units) if (u.state === 'windup' && !this.dodged.has(u) && this.dist(f, u) < 3.5) { this.dodged.add(u); this.dodges++; } onDodge?.call(arena, f); };
    return this;
  }
  private dist(f: FightChapter, u: Unit) { return Math.hypot(u.root.position.x - f.pos.x, u.root.position.z - f.pos.z); }
  private tick(f: FightChapter) {
    this.f = f;
    if (f.loops !== this.loops) { this.loops = f.loops; this.trail = []; }
    this.trail.push({ t: f.t, x: f.pos.x, z: f.pos.z });
    while (this.trail.length && this.trail[0].t < f.t - SPAN - 0.1) this.trail.shift();
    for (const u of f.units) {
      if (u.state !== 'windup') { this.seen.delete(u); this.dodged.delete(u); }
      else if (!this.seen.has(u) && u.aimP && this.dist(f, u) < 3.2) { this.seen.add(u); this.threats++; }
    }
  }
  private strike(f: FightChapter) {
    let target: Unit | null = null, best = 3.6;
    for (const u of f.units) { if (u.state === 'dead' || u.state === 'dying' || u.state === 'spawn') continue; const d = this.dist(f, u); if (d < best) { best = d; target = u; } }
    if (!target) return;
    const gap = f.t - this.lastStrike, last = this.moves[this.moves.length - 1];
    if (last && gap < 0.8 && target === this.lastTarget) { last.combo = Math.min(3, last.combo + 1); this.lastStrike = f.t; return; }
    if (gap < 6) this.gaps.push(gap);
    this.lastStrike = f.t; this.lastTarget = target;
    if (this.trail.length < 2) return;
    const T = target.root.position, at0 = Math.atan2(f.pos.x - T.x, f.pos.z - T.z), path: number[] = [];
    for (let k = 0; k < PTS; k++) {
      const want = f.t - SPAN * (1 - k / (PTS - 1)), s = this.trail.find((h) => h.t >= want) ?? this.trail[this.trail.length - 1];
      path.push(clamp(Math.round(Math.hypot(s.x - T.x, s.z - T.z) * R), 12, 200), clamp(Math.round(wrap(Math.atan2(s.x - T.x, s.z - T.z) - at0) * A), -126, 126));
    }
    this.moves.push({ combo: 1, path, at: this.moves.length });
  }
  /** the life this fight leaves behind, or null if there was too little fighting in it to learn from */
  life(): Life | null {
    const f = this.f; if (!f || this.moves.length < 3) return null;
    // the most telling approaches: chains, and paths that swing round the target; kept in the order they happened
    const turn = (m: Move) => Math.max(...m.path.filter((_, i) => i % 2)) - Math.min(...m.path.filter((_, i) => i % 2));
    const moves = [...this.moves].sort((a, b) => b.combo * 30 + turn(b) - a.combo * 30 - turn(a)).slice(0, MAX_MOVES).sort((a, b) => a.at - b.at).map(({ combo, path }) => ({ combo, path }));
    const gaps = [...this.gaps].sort((a, b) => a - b), mid = gaps[gaps.length >> 1] ?? 1.4;
    const dodge = this.threats ? clamp(Math.round(this.dodges / this.threats * 100), 0, 100) : 0;
    const rating = clamp(Math.round(f.kills / Math.max(20, f.t) * 60 * 4 - f.loops * 8 + dodge * 0.25 + 10), 5, 99);
    return { moves, rest: clamp(Math.round(mid * 100), 70, 220), dodge, freeze: clamp(Math.round(f.freezes / Math.max(1, f.t / 60) / 3), 0, 3), rewind: f.rewinds > 0 ? 1 : 0, rating, src: Math.max(0, SOURCES.indexOf(f.A.id)) };
  }
}

// ---------- a camp as text: what goes in a link and to the server ----------
const VERSION = 1;
const sum = (b: number[]) => { let h = 7; for (const x of b) h = (h * 31 + x) % 65521; return h; };
export function pack(c: Camp): string {
  const b = [VERSION, c.name[0], c.name[1], c.trophies >> 8, c.trophies & 255, c.guards.length];
  for (const { life: l, level } of c.guards) {
    b.push(level, l.rest, l.dodge, l.freeze | (l.rewind << 2) | (l.src << 3), l.rating, l.moves.length);
    for (const m of l.moves) { b.push(m.combo); m.path.forEach((v, i) => b.push(i % 2 ? v + 128 : v)); }
  }
  const s = sum(b); b.push(s >> 8, s & 255);
  return btoa(String.fromCharCode(...b)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
/** null for anything that is not a whole, in-range camp: links come from strangers */
export function unpack(text: string): Camp | null {
  if (!/^[\w-]{10,900}$/.test(text)) return null;
  let b: number[]; try { b = Array.from(atob(text.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0)); } catch { return null; }
  const tail = b.splice(-2); if (tail.length < 2 || sum(b) !== tail[0] * 256 + tail[1]) return null;
  let i = 0, bad = false;
  const next = (lo: number, hi: number) => { const v = b[i++]; if (v === undefined || v < lo || v > hi) { bad = true; return lo; } return v; };
  next(VERSION, VERSION);
  const name: [number, number] = [next(0, FIRST.length - 1), next(0, SECOND.length - 1)], trophies = next(0, 255) * 256 + next(0, 255), guards: Guard[] = [];
  for (let g = next(1, MAX_GUARDS); g > 0 && !bad; g--) {
    const level = next(1, MAX_LEVEL), rest = next(70, 220), dodge = next(0, 100), flags = next(0, 7 + (SOURCES.length - 1) * 8), rating = next(5, 99), moves: Move[] = [];
    for (let m = next(3, MAX_MOVES); m > 0 && !bad; m--) { const combo = next(1, 3), path: number[] = []; for (let k = 0; k < PTS; k++) path.push(next(12, 200), next(2, 254) - 128); moves.push({ combo, path }); }
    guards.push({ level, life: { moves, rest, dodge, freeze: flags & 3, rewind: ((flags >> 2) & 1) as 0 | 1, rating, src: flags >> 3 } });
  }
  if (bad || i !== b.length) return null;
  const camp = { name, trophies, guards }; return pack(camp) === text ? camp : null;   // one camp, one spelling
}
