// What the menus need to know about a raid without loading three.js.
export const RAID_SECS = 150;
export interface RaidResult { won: boolean; stars: number; broken: number; of: number; falls: number; secs: number }
/** trophies a raid on a player can win and cost; the service works out the real ones the same way (raids-server/schema.sql) */
export function stakes(mine: number, theirs: number) { const k = Math.min(1.6, Math.max(0.4, 1 + (theirs - mine) / 300)); return { win: Math.round(24 * k), lose: Math.min(mine, 8) }; }
/** 'raid-won-stars-broken-of-falls-secs', the outcome tw:complete carries */
export const readResult = (o: string): RaidResult => { const [, w, ...n] = o.split('-'), [stars, broken, of, falls, secs] = n.map(Number); return { won: w === 'won', stars, broken, of, falls, secs }; };
