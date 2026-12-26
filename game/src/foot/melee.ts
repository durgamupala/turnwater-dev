/* Fighting hand to hand: which moves there are, how long each takes and what it does. No drawing in here: arms.ts poses him, rules.ts plays it.
   The player picks every move himself, by the part of the body: the arm strikes, the foot kicks, the open hand pushes, turns a bayonet aside or takes the rifle away. */
export type Move = 'jab' | 'cross' | 'butt' | 'swing' | 'kick' | 'push' | 'parry' | 'grab';
/** push and DRAG are also in tools/game/soldier/film/moves/blows.py, so that no boot slides.
    d: seconds it takes; hit: when it lands; hurt; push: metres he goes back; reel: how long he is open after it; gap: how near you step for it */
export interface Blow { d: number; hit: number; hurt: number; push: number; reel: number; gap: number }
export const MOVES: Record<Move, Blow> = {
  jab: { d: 0.44, hit: 0.17, hurt: 24, push: 0.5, reel: 0.6, gap: 1.08 }, cross: { d: 0.6, hit: 0.24, hurt: 42, push: 0.5, reel: 0.8, gap: 1.08 },
  butt: { d: 0.56, hit: 0.22, hurt: 52, push: 0.5, reel: 0.8, gap: 1.02 }, swing: { d: 0.66, hit: 0.28, hurt: 62, push: 0.5, reel: 0.95, gap: 1.34 },
  kick: { d: 0.82, hit: 0.34, hurt: 30, push: 1.7, reel: 1.15, gap: 1.16 }, push: { d: 0.66, hit: 0.26, hurt: 0, push: 1.5, reel: 0.9, gap: 1.0 },
  parry: { d: 0.6, hit: 0.13, hurt: 0, push: 0.25, reel: 1.35, gap: 1.12 }, grab: { d: 1.05, hit: 0.56, hurt: 100, push: 0, reel: 0.6, gap: 0.95 },
};
/** he strikes from this near; thrown against a wall or bags this fast, m/s, it hurts him again */ export const NEAR = 2.3, SLAM = 2.4, DRAG = 4;
/** where a move is: 0 at rest, below 0 drawn back, 1 landed. `back` = how far he draws it back */
export function reachOf(m: Move, t: number, back = 0.35): number { const { d, hit } = MOVES[m], ease = (u: number) => { const k = Math.max(0, Math.min(1, u)); return k * k * (3 - 2 * k); }, w = hit * 0.5; return t < w ? -back * ease(t / w) : t < hit ? -back + (1 + back) * ((t - w) / (hit - w)) ** 1.6 : t < hit + 0.07 ? 1 : 1 - ease((t - hit - 0.07) / (d - hit - 0.07)); }
/** how far beside his line you stand to take his rifle or knock it aside, metres */ export const ASIDE = 0.3;
/** an open wound of time: whoever is reeling feels the next blow more */ export const OPEN = 1.25;
