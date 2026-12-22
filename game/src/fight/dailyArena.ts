import { valleyArena, type Arena } from './arena';
import { dailyWaves, nightOf, runDay } from './daily';
import type { Terrain } from '../world/terrain';

/** the Daily Rift: the Hollow Night's ground and rules with the day's own waves, sides and words (fight/daily.ts) */
export function dailyArena(terrain: Terrain, d = runDay): Arena {
  const V = valleyArena(terrain), N = nightOf(d), told = new Set<string>();
  const first = (k: string, line: [string, number]): [string, number] | null => { if (told.has(k)) return null; told.add(k); return line; };
  return { ...V, id: 'daily', waves: dailyWaves(d),
    lines: { ...V.lines, open: N.name.toUpperCase(), wave: (n) => `WAVE ${n}`,
      spawned: (k) => k === 'snatcher' ? ['A SNATCHER IS GOING FOR THE FIRE', 2.4] : k === 'brute' ? first(k, ['A BRUTE. FREEZE IT, THEN HIT IT', 2.4]) : k === 'thrower' ? first(k, ['A THROWER. DODGE THE SHARDS', 2.2]) : null,
      won: ['The fire held.', 'He will be back tomorrow.'], lost: ['He took the fire.', 'The raid is still open.'] } };
}
