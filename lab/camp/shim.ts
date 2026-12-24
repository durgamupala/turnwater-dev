/** the game's own rules (game/src/war/camp_rules.ts) with the face the bots know */
import { Night as N, CAMPS, W, H, HALF, blocked, clear, far } from '../../game/src/war/camp_rules';
export class Night extends N { rule = 'both'; stops = true; again = true; take = this.c.take; span = 34; held = []; low = false; constructor(_rule: string, camp = 0, _seed = 1, ease = false) { super(camp, Number(ease)); } step(dt: number, i: any = {}) { super.step(dt, i.dx ?? 0, i.dy ?? 0); } }
export const REACH = 118, GOAL = 42; export const sees = (c: any, a: number, b: number, x: number, y: number) => { const l = Math.hypot(x - a, y - b); return l < 1e-6 || clear(c, a, b, (x - a) / l, (y - b) / l, l) >= l; }; export { CAMPS, W, H, HALF, blocked, far };
