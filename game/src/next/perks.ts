import type { Perks } from './sim';

/* What you take from a broken bridge. Each one changes what a throw or a hit does, has three levels, and is kept for good. No drawing here. */
export type Perk = keyof Perks;
export const TOP = 3;
export const PERKS: Record<Perk, { name: string; does: [string, string, string] }> = {
  twin: { name: 'TWIN THROW', does: ['Every third throw takes the next danger with it', 'Every second throw takes the next danger with it', 'Every throw takes the next danger with it'] },
  heavy: { name: 'HEAVY HANDS', does: ['Hits on the gate do 25% more', 'Hits on the gate do 50% more', 'Hits on the gate do 75% more'] },
  quake: { name: 'SHOCKWAVE', does: ['A gate hit throws down 40 soldiers', 'A gate hit throws down 90 soldiers', 'A gate hit throws down 160 soldiers'] },
  shield: { name: 'SHIELD', does: ['The first hit on your bridge does nothing', 'The first 2 hits on your bridge do nothing', 'The first 3 hits on your bridge do nothing'] },
  mend: { name: 'REBUILD', does: ['Every third gate hit repairs your bridge', 'Every second gate hit repairs your bridge', 'Every gate hit repairs your bridge'] },
  cold: { name: 'COLD BLOOD', does: ['Dangers slow down just before they land', 'Dangers slow down more before they land', 'Dangers almost stop before they land'] },
};
const KEY = 'deadstill.perks';
export const owned = (): Perks => { try { const o = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Record<string, unknown>, r: Perks = {}; for (const k of Object.keys(PERKS) as Perk[]) if (typeof o[k] === 'number') r[k] = Math.max(0, Math.min(TOP, Math.floor(o[k] as number))); return r; } catch { return {}; } };
export const take = (k: Perk) => { const o = owned(); o[k] = Math.min(TOP, (o[k] ?? 0) + 1); try { localStorage.setItem(KEY, JSON.stringify(o)); } catch { /* private window: it is lost with the page */ } };
/** two to choose from. The very first choice is always between the two you can see working at once */
export const offer = (have: Perks, R: () => number = Math.random): Perk[] => {
  if (!Object.values(have).some(Boolean)) return ['twin', 'quake'];
  const pool = (Object.keys(PERKS) as Perk[]).filter((k) => (have[k] ?? 0) < TOP), o: Perk[] = [];
  while (o.length < 2 && pool.length) o.push(pool.splice(Math.floor(R() * pool.length), 1)[0]);
  return o;
};
