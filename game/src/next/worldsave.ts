const q = new URLSearchParams(location.search), KEY = 'deadstill.world';
/* Your world's saved state, shared by the city page, the home (sleep) and the battle (cards).
   overnight() is the one step your people take while you sleep: the road you picked becomes an invention and a card. */
export type Site = 'town' | 'wall' | 'rail' | 'foundry' | 'airfield' | 'barracks' | 'mast' | 'watch' | 'armoured' | 'battery' | 'jets2';
export type Road = 'rail' | 'powder' | 'air';
export interface Save { built: Site[]; road: Road | null; day: number; cards: string[]; /** invented overnight, not yet seen rising */ fresh?: Site[] }
export const FROM: Record<string, Site> = { train: 'rail', ball: 'foundry', cannon: 'battery', volley: 'foundry', bombs: 'foundry', jet: 'airfield', charge: 'barracks', airship: 'mast', tower: 'watch' };
export const SAY: Record<Site, [string, string]> = {
  town: ['YOUR PEOPLE', 'BEHIND THE GLASS'], wall: ['', ''], rail: ['THE TRAIN YOU STOPPED', 'BECAME A RAIL LINE'], foundry: ['THE SHELLS YOU STOPPED', 'BECAME A FOUNDRY'],
  airfield: ['THE JET YOU STOPPED', 'BECAME AN AIRFIELD'], barracks: ['THE CHARGE YOU STOPPED', 'BECAME YOUR BARRACKS'], mast: ['THE AIRSHIP YOU DROPPED', 'BECAME A MOORING MAST'],
  watch: ['THE TOWER YOU THREW', 'BECAME A WATCHTOWER'], armoured: ['YOUR PEOPLE INVENTED', 'THE ARMOURED TRAIN'], battery: ['YOUR PEOPLE INVENTED', 'THE RIFLE BATTERY'], jets2: ['YOUR PEOPLE INVENTED', 'THEIR OWN JETS'],
};
export const ROADS: { k: Road; name: string; gives: Site; card: string; line: string }[] = [
  { k: 'rail', name: 'RAIL', gives: 'armoured', card: 'ARMOURED TRAIN', line: 'Heavier trains to send. Harder for him to catch.' },
  { k: 'powder', name: 'POWDER', gives: 'battery', card: 'RIFLE BATTERY', line: 'Volleys of your own, fired from your wall.' },
  { k: 'air', name: 'AIR', gives: 'jets2', card: 'JETS', line: 'Fast jets from your airfield. He has to look up.' },
];
export const load = (): Save => { if (q.has('reset')) try { localStorage.removeItem(KEY); } catch { /* private */ } try { const s = JSON.parse(localStorage.getItem(KEY) ?? ''); if (s && Array.isArray(s.built)) return s; } catch { /* first time */ } return { built: [], road: null, day: 1, cards: [] }; };
export const save = (s: Save) => { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window */ } };
export const caught = (): string[] => { const p = q.get('caught'); if (p) return p.split(',').filter(Boolean); try { const s = JSON.parse(localStorage.getItem('deadstill.caught') ?? '[]'); localStorage.removeItem('deadstill.caught'); if (Array.isArray(s) && s.length) return s; } catch { /* none */ } return []; };


/** sleep: if a road was picked, it becomes an invention (a new site + a new card) and a day passes. Returns what was invented, or null */
export function overnight(S: Save = load()): { site: Site; card: string } | null {
  if (!S.road) return null; const r = ROADS.find((x) => x.k === S.road)!; S.road = null; S.day++; let out: { site: Site; card: string } | null = null;
  if (!S.built.includes(r.gives)) { S.cards.push(r.card); out = { site: r.gives, card: r.card }; S.fresh = [...(S.fresh ?? []), r.gives]; } save(S); return out;
}
