/* THE ONE SAVE that every part of the game shares: the wall, the street, live fights and raids write to it, and the square shows it.
   A fight does three things: asks what the town gives it (forWall / forStreet), tells how it went (report), goes home (goHome).
   Its own private progress goes in its own drawer (drawer / setDrawer), so nobody writes over anybody.
   No drawing and no page here. Kept in localStorage 'tw.town'. A field is never renamed; new ones are added with a default. */
export type Part = 'wall' | 'street' | 'live' | 'raid' | 'map';
/** the places on the valley map, and the big things a win can bring home to stand in the square */
export type Place = 'street' | 'wall' | 'bridge' | 'camp' | 'tower' | 'toll' | 'farms'; export type Prize = 'cannon' | 'siege' | 'light' | 'rifles' | 'bread';
export type Site = 'forge' | 'tower' | 'kitchen' | 'big'; /** the three buildings to choose from */ export const SITES: Exclude<Site, 'big'>[] = ['forge', 'tower', 'kitchen']; export const TOP = 3;
/** what must stand in the square before a level can be built: cannons taken at the wall, neighbours brought home from the street. The first level of a building asks for nothing; the big gun is one level and the long goal */
export const NEEDS: Record<Site, { guns: number; home: number }[]> = { forge: [{ guns: 0, home: 0 }, { guns: 2, home: 0 }, { guns: 3, home: 1 }], tower: [{ guns: 0, home: 0 }, { guns: 1, home: 1 }, { guns: 2, home: 3 }], kitchen: [{ guns: 0, home: 0 }, { guns: 0, home: 2 }, { guns: 1, home: 4 }], big: [{ guns: 3, home: 3 }] };
/** how one fight went. id is made here, so a report sent twice counts once */
export interface Report { id: string; from: Part; won: boolean; at: number; /** cannons taken */ guns: number; /** of ours */ fell: number; /** of theirs */ down: number; /** one line for the square, if there is something to say */ note: string; /** how well it was won, 1..3, if the fight says so */ stars?: number }
/** what is being built. It is done after so many more fights, or at `ready` by the clock, whichever comes first */
export interface Job { site: Site; from: number; ready: number; fights: number; of: number }
/** the story so far, written by the kitchen and the street, read by all. Missing = it has not begun */
export interface Story { /** the first evening is 1 */ day: number; /** what the radio said last */ radio?: string; /** the brother who lived */ brother?: 'Corin' | 'Tam'; /** Rook let go, or locked up */ rook?: 'free' | 'locked'; /** the day at the bridge */ train?: 'down' | 'across'; /** the moments of the story already played, won or lost, each once: 'street', 'train', 'door' */ beats?: string[]; /** how many fights were counted when the last evening ended */ evening?: number; /** when it ended */ slept?: number; /** what Old Tove's key has found so far, and on which day it last turned */ tove?: { n: number; day: number; /** the small strange things noticed in her street */ small?: string[] }; /** the pieces of Bram's bakery that are back, in order */ bakery?: string[]; /** the last time Bram was helped: when, and how many fights were counted then */ bram?: { at: number; fights: number }; /** day 8: which rooms of Old Tove's house were held (0 his room, 1 the attic, 2 her bedroom, 3 the landing, 4 the kitchen, 5 the hall), and whether his birthday card came out too */ house?: { rooms: number[]; card: boolean; day: number } }
export interface Save { v: 1; story?: Story; born: number; /** last time the square was open */ seen: number; tally: Record<Part, { won: number; lost: number }>; prizes: { what: Prize; from: Part; at: number }[]; /** the valley: who holds each place, and since when. Missing = never fought over */ places: Partial<Record<Place, { state: 'open' | 'mine' | 'fallen'; at: number }>>; /** level of each site, 0 = empty ground */ built: Record<Site, number>; job: Job | null; /** newest last, at most 20 */ log: Report[]; /** each part's own progress, private to it */ drawer: Partial<Record<Part, unknown>>; /** what stands where when somebody attacks this town (raids) */ layout: string[] }
export const KEY = 'tw.town', HOURS = [4, 8, 12] as const;
export const fresh = (now = Date.now()): Save => ({ v: 1, born: now, seen: 0, tally: { wall: { won: 0, lost: 0 }, street: { won: 0, lost: 0 }, live: { won: 0, lost: 0 }, raid: { won: 0, lost: 0 }, map: { won: 0, lost: 0 } }, prizes: [], places: {}, built: { forge: 0, tower: 0, kitchen: 0, big: 0 }, job: null, log: [], drawer: {}, layout: [] });

/** where it is kept. A browser that keeps nothing still gets one sitting: the pages share the outer page's memory */
const memory = (): { town?: string } => { const w = globalThis as unknown as { __town?: { town?: string }; parent?: { __town?: { town?: string } } }; try { if (w.parent?.__town) return w.parent.__town; } catch { /* another site's frame */ } return (w.__town ??= { town: /^\{"v":1/.test((w as { name?: string }).name ?? '') ? (w as { name?: string }).name : undefined }); }; // a page in a frame that may not look at its parent gets the save in its own name
const raw = () => { try { const s = localStorage.getItem(KEY); if (s) return s; } catch { /* private */ } return memory().town ?? null; };
export function load(): Save {
  const f = fresh(); try { const s = JSON.parse(raw() ?? 'null') as Partial<Save> | null; if (!s || s.v !== 1) return f;
    return { ...f, ...s, tally: { ...f.tally, ...s.tally }, built: { ...f.built, ...s.built }, drawer: { ...s.drawer }, prizes: s.prizes ?? [], places: { ...s.places }, log: s.log ?? [], layout: s.layout ?? [], job: s.job ?? null }; } catch { return f; }
}
export const put = (s: Save) => { const t = JSON.stringify(s); memory().town = t; try { localStorage.setItem(KEY, t); } catch { /* private or full: this sitting only */ } };
/** read, change, write in one go, so two pages never work from an old copy */
export const change = (f: (s: Save) => void) => { const s = load(); f(s); put(s); return s; };
export const story = (): Story => load().story ?? { day: 1 }, tellStory = (v: Partial<Story>) => void change((s) => { s.story = { day: 1, ...s.story, ...v }; });
/** a story moment has been played, won or lost: written once */
export const beat = (name: string) => void change((s) => { const t = (s.story ??= { day: 1 }); if (!t.beats?.includes(name)) t.beats = [...(t.beats ?? []), name]; });
/** the moments of each day that can be played already; a day with none ends by the clock or by fights */
const TODAY: Record<number, string[]> = { 1: ['street', 'wall'], 2: ['train'], 3: ['door'], 4: ['osk'], 5: ['names', 'planes'], 6: ['nest', 'camp'], 7: ['tower', 'landship'] }, EVENING_FIGHTS = 3, EVENING_WAIT = 8 * 3.6e6;
/** is the kitchen window lit: the day's moments are played, or three fights, or eight hours since the last evening */
export const dusk = (s = load(), now = Date.now()) => { const t = s.story ?? { day: 1 }, due = TODAY[t.day]; return (!!due && due.every((m) => t.beats?.includes(m))) || total(s) - (t.evening ?? 0) >= EVENING_FIGHTS || now - (t.slept ?? s.born) >= EVENING_WAIT; };
/** may you go home and sleep: at dusk, or when Old Tove's place of the day is found, or Bram was helped today, or her house came back, so a player who never fights gets on with the story too */
export const evening = (s = load(), now = Date.now()) => (!!s.story?.tove && s.story.tove.day === s.story.day) || (s.story?.house && s.story.house.day === s.story.day) || (!!s.story?.bram && s.story.day >= 5 && s.story.bram.at > (s.story.slept ?? 0)) || dusk(s, now);
/** SLEEP in the kitchen: the only thing that moves the day on */
export const sleep = (radio?: string, now = Date.now()) => void change((s) => { const t = s.story ?? { day: 1 }; s.story = { ...t, day: t.day + 1, evening: total(s), slept: now, ...(radio ? { radio } : {}) }; if (s.job) s.job.fights = 0; /* the builders work all night */ });
/** once the kitchen has begun the story, Bram is still the baker until his bakery goes on day 5; a game that found pieces earlier keeps them */
export const bramLost = (s = load()) => { const t = s.story; return !(t?.beats?.includes('kitchen') || t?.slept) || t.day >= 5 || !!t.bakery?.length; };
/** Bram's bakery: nothing in it needs a win. One piece a visit (the second comes straight after the first), the next one after any fight, a night's sleep or four hours, whichever comes first. When it stands, the same clock gives a warm loaf */
export const PIECES = ['oven', 'door', 'table', 'sign', 'house'] as const, BREAD_WAIT = 4 * 3.6e6;
export const bram = (s = load(), now = Date.now()) => { const n = s.story?.bakery?.length ?? 0, b = s.story?.bram; return { n, whole: n >= PIECES.length, open: !b || n === 1 || total(s) > b.fights || (s.story?.slept ?? 0) > b.at || now >= b.at + BREAD_WAIT, next: (b?.at ?? now) + BREAD_WAIT }; };
/** a piece comes back, or a loaf is taken: the builders eat, and their job is one fight shorter. Says if there was a job to help */
export const helpBram = (now = Date.now()) => { let fed = false; change((s) => { const b = bram(s, now); if (!b.open) return; const t = (s.story ??= { day: 1 }), had = t.bakery ?? []; if (!b.whole) t.bakery = [...had, PIECES[had.length]]; t.bram = { at: now, fights: total(s) }; if (s.job && !ready(s, now)) { s.job.fights = Math.max(0, s.job.fights - 1); fed = true; } }); return fed; };
/** Old Tove's key: one place a day on days 2 to 4 (or later, one a day), nothing in it needs a win. The house itself opens on day 8 */
export const KEY_PLACES = 3; export const toveCalls = (s = load()) => { const t = s.story; return !!t && t.day >= 2 && !!(t.slept || t.beats?.includes('kitchen')) && (t.tove?.n ?? 0) < Math.min(KEY_PLACES, t.day - 1) && t.tove?.day !== t.day; };
/** a place is found: the builders' job is one fight shorter. Says if there was a job to help */
/** day 8: the key turns, once Bram's hands have shown what hands can do. It opens once */
export const houseCalls = (s = load()) => { const t = s.story; return !!t && t.day >= 8 && !t.house && (t.tove?.n ?? 0) >= KEY_PLACES && !!t.beats?.includes('hands'); };
export const openHouse = (rooms: number[], card: boolean) => void change((s) => { const t = (s.story ??= { day: 8 }), had = t.house; if (had && had.rooms.length > rooms.length) return; t.house = { rooms, card: card || !!had?.card, day: had?.day ?? t.day }; });
export const helpTove = (now = Date.now()) => { let fed = false; change((s) => { if (!toveCalls(s)) return; const t = s.story!; t.tove = { ...t.tove, n: (t.tove?.n ?? 0) + 1, day: t.day }; if (s.job && !ready(s, now)) { s.job.fights = Math.max(0, s.job.fights - 1); fed = true; } }); return fed; };
export const drawer = <T>(p: Part) => load().drawer[p] as T | undefined, setDrawer = (p: Part, v: unknown) => void change((s) => { s.drawer[p] = v; });

/** a fight is over. Returns the town as it is now */
export function report(r: { from: Part; won: boolean; id?: string; guns?: number; fell?: number; down?: number; note?: string; stars?: number }, now = Date.now()): Save {
  return change((s) => { const id = r.id ?? `${r.from}-${now}-${Math.random().toString(36).slice(2, 7)}`; if (s.log.some((l) => l.id === id)) return;
    s.log.push({ id, from: r.from, won: r.won, at: now, guns: r.guns ?? 0, fell: r.fell ?? 0, down: r.down ?? 0, note: r.note ?? '', ...(r.stars ? { stars: r.stars } : {}) }); s.log = s.log.slice(-20); s.tally[r.from][r.won ? 'won' : 'lost']++;
    for (let i = 0; i < (r.guns ?? 0); i++) s.prizes.push({ what: 'cannon', from: r.from, at: now }); if (s.job) s.job.fights = Math.max(0, s.job.fights - 1); });
}
/** the map: a place changes hands, and what it gives comes home once */
export const hold = (k: Place, state: 'open' | 'mine' | 'fallen', gives?: Prize, now = Date.now()) => change((s) => { s.places[k] = { state, at: now }; if (gives && state === 'mine' && !s.prizes.some((p) => p.from === 'map' && p.what === gives)) s.prizes.push({ what: gives, from: 'map', at: now }); });
export const has = (s: Save, what: Prize) => s.prizes.filter((p) => p.what === what).length;
export const total = (s: Save) => Object.values(s.tally).reduce((a, t) => a + t.won + t.lost, 0);

/* ---------- building: one thing at a time */
export const ready = (s: Save, now = Date.now()) => !!s.job && (s.job.fights <= 0 || now >= s.job.ready);
/** neighbours who came home: one for each street won */ export const home = (s: Save) => s.tally.street.won;
export const top = (k: Site) => NEEDS[k].length;
/** what is still missing for the next level; null when it is finished */
export const lacks = (s: Save, k: Site) => { const n = NEEDS[k][s.built[k]]; return n ? { guns: Math.max(0, n.guns - has(s, 'cannon')), home: Math.max(0, n.home - home(s)) } : null; };
export const canBuild = (s: Save, k: Site) => { const l = lacks(s, k); return !s.job && !!l && !l.guns && !l.home; };
export function begin(k: Site, now = Date.now()) { return change((s) => { if (!canBuild(s, k)) return; const n = s.built[k]; s.job = { site: k, from: now, ready: now + HOURS[n] * 3.6e6, fights: n + 1, of: n + 1 }; }); }
/** the player opens what is finished; false if it isn't */
export function finish(now = Date.now()): Site | false { let k: Site | false = false; change((s) => { if (!ready(s, now)) return; k = s.job!.site; s.built[k] = Math.min(top(k), s.built[k] + 1); s.job = null; }); return k; }

/* ---------- what the town gives each fight */
/** the wall: cap 0..3 = your cannon loads faster, guns 0..3 = the town's guns fire for you, more often each level (at least 1 after a lost battle), men = extra men on your line, big = the big gun stands */
export const forWall = (s = load()) => { const last = [...s.log].reverse().find((l) => l.from === 'wall'), guns = Math.max(s.built.tower, last && !last.won ? 1 : 0); return { round: s.tally.wall.won + 1, cap: s.built.forge, guns, help: guns > 0, men: s.built.kitchen * 10 + (has(s, 'bread') ? 10 : 0), big: s.built.big > 0 }; };
/** the street: levels to add to what the street itself has built, and the cannons that stand in the square */
export const forStreet = (s = load()) => ({ add: { post: s.built.forge, look: s.built.tower, soup: s.built.kitchen }, guns: has(s, 'cannon') });

/* ---------- moving between pages. With ?town in its address a page was opened from the square */
export const fromTown = () => new URLSearchParams(location.search).has('town');
/** `clock`: where the church clock stands on this screen, so the way home can go through it (lab/preview/town_shell.html) */ export interface Clock { x: number; y: number; /** the dial, across */ d: number }
export function goHome(at?: unknown) { const c = at as Clock | undefined, clock = c && typeof c.d === 'number' ? { x: c.x, y: c.y, d: c.d } : undefined; /* a button hands over its event */ if (window.parent !== window) window.parent.postMessage({ town: 'home', save: raw(), clock }, '*'); else location.href = 'square.html'; }
/** what the way home is called: ?town=valley was opened from the valley map */
export const homeWord = () => (new URLSearchParams(location.search).get('town') === 'valley' ? 'BACK TO THE VALLEY' : 'BACK TO YOUR SQUARE');
