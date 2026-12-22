const q = new URLSearchParams(location.search), KEY = 'deadstill.world';
/* Your world's saved state, shared by the city page, the home (sleep) and the battle (cards).
   overnight() is the one step your people take while you sleep: the road you picked becomes an invention and a card. */
export type Site = 'town' | 'wall' | 'rail' | 'foundry' | 'airfield' | 'barracks' | 'mast' | 'watch' | 'armoured' | 'battery' | 'jets2';
export type Road = 'rail' | 'powder' | 'air';
export interface Save { built: Site[]; road: Road | null; day: number; cards: string[]; /** date of the last dawn attack you held, and how many days running */ dawn?: string; streak?: number; /** invented overnight, not yet seen rising */ fresh?: Site[] }
export const FROM: Record<string, Site> = { train: 'rail', ball: 'foundry', cannon: 'battery', volley: 'foundry', bombs: 'foundry', jet: 'airfield', charge: 'barracks', airship: 'mast', tower: 'watch' };
export const SAY: Record<Site, [string, string]> = {
  town: ['YOUR PEOPLE', 'YOUR TOWN'], wall: ['', ''], rail: ['THE TRAIN YOU STOPPED', 'BECAME A RAIL LINE'], foundry: ['THE SHELLS YOU STOPPED', 'BECAME A FOUNDRY'],
  airfield: ['THE JET YOU STOPPED', 'BECAME AN AIRFIELD'], barracks: ['THE CHARGE YOU STOPPED', 'BECAME YOUR BARRACKS'], mast: ['THE AIRSHIP YOU DROPPED', 'BECAME A MOORING MAST'],
  watch: ['THE TOWER YOU THREW', 'BECAME A WATCHTOWER'], armoured: ['YOUR PEOPLE INVENTED', 'THE ARMOURED TRAIN'], battery: ['YOUR PEOPLE INVENTED', 'THE RIFLE BATTERY'], jets2: ['YOUR PEOPLE INVENTED', 'THEIR OWN JETS'],
};
/** what you picked last night is finished this morning: it stands, and nobody need show it rising again */
export function dawnDone(S: Save = load()): Site | null { const o = overnight(S); if (!o) return null; if (!S.built.includes(o.site)) S.built.push(o.site); S.fresh = (S.fresh ?? []).filter((k) => k !== o.site); save(S); return o.site; }
export const ROADS: { k: Road; name: string; gives: Site; card: string; line: string }[] = [
  { k: 'rail', name: 'RAIL', gives: 'armoured', card: 'ARMOURED TRAIN', line: 'A plated train. His first grab slips off it.' },
  { k: 'powder', name: 'POWDER', gives: 'battery', card: 'RIFLE BATTERY', line: 'A new card: a volley from your own guns.' },
  { k: 'air', name: 'AIR', gives: 'jets2', card: 'JETS', line: 'Your jets fly in pairs. He has two to catch.' },
];
export const load = (): Save => { if (q.has('reset')) try { localStorage.removeItem(KEY); } catch { /* private */ } try { const s = JSON.parse(localStorage.getItem(KEY) ?? ''); if (s && Array.isArray(s.built)) return s; } catch { /* first time */ } return { built: [], road: null, day: 1, cards: [] }; };
export const save = (s: Save) => { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window */ } };
export const caught = (): string[] => { const p = q.get('caught'); if (p) return p.split(',').filter(Boolean); try { const s = JSON.parse(localStorage.getItem('deadstill.caught') ?? '[]'); localStorage.removeItem('deadstill.caught'); if (Array.isArray(s) && s.length) return s; } catch { /* none */ } return []; };


/** sleep: if a road was picked, it becomes an invention (a new site + a new card) and a day passes. Returns what was invented, or null */
export function overnight(S: Save = load()): { site: Site; card: string } | null {
  if (!S.road) return null; const r = ROADS.find((x) => x.k === S.road)!; S.road = null; S.day++; let out: { site: Site; card: string } | null = null;
  if (!S.built.includes(r.gives)) { S.cards.push(r.card); out = { site: r.gives, card: r.card }; S.fresh = [...(S.fresh ?? []), r.gives]; } save(S); return out;
}

/* The daily dawn attack: one per real day, chosen by the date, so tomorrow's is already known tonight. */
export const dayKey = (d = new Date()) => `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`;
const hash = (s: string) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
/** which Firefight round kind (1..3) a date brings */
export const dawnKind = (key: string) => 1 + (hash(key) % 3);
/** a repeatable random stream for a date, so a dawn attack plays the same however often you retry it */
export const dawnRand = (key: string) => { let a = hash(key + '#'); return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
const yesterday = () => dayKey(new Date(Date.now() - 864e5));
export function dawnToday(S: Save = load()) { const key = dayKey(), done = S.dawn === key, alive = done || S.dawn === yesterday(); return { key, kind: dawnKind(key), done, streak: alive ? S.streak ?? 0 : 0, tomorrow: dawnKind(dayKey(new Date(Date.now() + 864e5))) }; }
/** what is gathering on the north hills now, as in ROUNDS of firefight.ts: today's attack until you have held it, then tomorrow's */
export const gathering = (S: Save = load()) => { const d = dawnToday(S); return { kind: d.done ? d.tomorrow : d.kind, day: S.day + d.streak }; };
/** you held today's dawn: the streak grows if you held yesterday's too. Returns the streak */
export function dawnHeld(S: Save = load()): number { const key = dayKey(); if (S.dawn === key) return S.streak ?? 1; S.streak = S.dawn === yesterday() ? (S.streak ?? 0) + 1 : 1; S.dawn = key; save(S); return S.streak; }
