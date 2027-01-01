import type { Sim } from './sim';
/** writes over the sign what the place is that he has to go to. One list for a whole mission: the goal's words (or how they begin) and the place's name */
export function named(S: Sim, list: [string, string][]) { const g = S.goal; if (!g.at || g.name || !g.s) return; const q = list.find(([s]) => g.s.startsWith(s)); if (q) g.name = q[1]; }
