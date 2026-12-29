// A battle is up to three rounds of one minute: whoever wins two has won. Three minutes at the very most.
import { Duel, type Level } from './rules.ts';
export class Match {
  duel: Duel; round = 1; won = [0, 0]; places = [0, 0]; over = false; winner: 0 | 1 | -1 = -1; level: Level; seed: number;
  constructor(level: Level, seed = 1) { this.level = level; this.seed = seed; this.duel = new Duel(level, seed); }
  /** call when duel.over: counts the round; true when the whole battle is decided */
  close() { const d = this.duel; if (d.winner >= 0) this.won[d.winner]++; for (const s of [0, 1]) this.places[s] += d.free(s);
    if (this.won[0] === 2 || this.won[1] === 2 || this.round === 3) { this.over = true; const a = this.won[0] - this.won[1] || this.places[0] - this.places[1]; this.winner = a > 0 ? 0 : a < 0 ? 1 : -1; } return this.over; }
  next() { this.round++; this.duel = new Duel(this.level, this.seed * 31 + this.round); }
}
/** after a lost battle the other side gets a little slower, three steps at most */
export function easier(l: Level, lost: number): Level { const f = Math.min(3, lost); if (!f) return l;
  const ease = (b: Level['sides'][1]['bodies'][number]) => b.ai ? { ...b, ai: { ...b.ai, react: b.ai.react * (1 + 0.12 * f), miss: Math.min(0.6, b.ai.miss + 0.07 * f), think: b.ai.think * (1 + 0.35 * f) } } : b;
  return { ...l, sides: [l.sides[0], { ...l.sides[1], bodies: l.sides[1].bodies.map(ease) }] }; }
