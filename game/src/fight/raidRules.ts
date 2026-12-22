// What the menus need to know about a raid without loading three.js.
export const RAID_SECS = 150;
export interface RaidResult { won: boolean; stars: number; broken: number; of: number; falls: number; secs: number }
/** 'raid-won-stars-broken-of-falls-secs', the outcome tw:complete carries */
export const readResult = (o: string): RaidResult => { const [, w, ...n] = o.split('-'), [stars, broken, of, falls, secs] = n.map(Number); return { won: w === 'won', stars, broken, of, falls, secs }; };
