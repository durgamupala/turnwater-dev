import type { Prize } from './save';
/* WHAT THE VALLEY SAYS TO A FIGHT that is a page of its own (?town=valley&w=...). main.ts of the map writes it, the wall and the street read it.
   Each place gives something while you hold it, and hurts you everywhere while they hold it. */
/** places of yours that they hold: each one hurts in every other fight until you take it back */
export interface Woe { /** their guns hit harder */ bridge?: boolean; /** more of them come */ wall?: boolean; /** their shots fly faster */ tower?: boolean; /** your cannon loads slower */ street?: boolean; /** fewer men, or weaker ones */ farms?: boolean }
export interface War { /** 1 the first time, one more each time they come back */ level: number; /** the valley's day */ day?: number; woe: Woe; /** what works for you now */ have: Prize[]; /** the place, as the map writes it */ name: string; /** what a win brings home, if it is new */ gift?: { art: string; name: string; note: string } }
export const war = (() => { try { const w = new URLSearchParams(location.search).get('w'); return w ? (JSON.parse(w) as War) : null; } catch { return null; } })();
