/* A SAVE THAT IS NOT LOST. The game writes to localStorage as before (src/town/save.ts, any other key in KEYS); this module looks after it from the outside:
   1. a second copy in IndexedDB, with one older copy for each of the last days played, so a broken or emptied save comes back by itself;
   2. it asks the browser not to throw the game's memory away;
   3. the whole town as text: a link you can send yourself, or put on the home screen, that brings it to any phone.
   Safari deletes everything a site keeps after seven days of browsing without a visit; a game on the home screen is spared, and only 3 survives it in Safari.
   No server yet. When there is one, it is one more place in `stow` and `best`. */
export const KEYS = ['tw.town', 'tw.settings', 'tw.sound']; const MAIN = 'tw.town';
/** another part of the game with a save of its own (the 3D world): keepAlso('tw.world') before open() */ export const keepAlso = (k: string) => { if (!KEYS.includes(k)) KEYS.push(k); };
export interface Town { at: number; data: Record<string, string> } export interface Copy extends Town { day: number }
const get = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
interface Rough { v?: number; born?: number; tally?: Record<string, { won: number; lost: number }>; story?: { day?: number; beats?: string[]; tove?: { n?: number }; bakery?: string[] } }
const read = (t?: string | null): Rough | null => { try { const s = JSON.parse(t ?? 'null') as Rough | null; return s && s.v === 1 ? s : null; } catch { return null; } };
/** how far a town has come: days first, then moments and fights. 0 = nothing worth keeping */
export const far = (d: Record<string, string> | null) => { const s = read(d?.[MAIN]); if (!s) return 0; const t = s.story; return (t?.day ?? 1) * 1000 + Math.min(999, (t?.beats?.length ?? 0) * 10 + (t?.bakery?.length ?? 0) + (t?.tove?.n ?? 0) + Object.values(s.tally ?? {}).reduce((a, x) => a + x.won + x.lost, 0)) - 1000; };
export const dayOf = (d: Record<string, string> | null) => read(d?.[MAIN])?.story?.day ?? 1; const bornOf = (d: Record<string, string>) => read(d[MAIN])?.born;
/** what this phone has now; null = no town, or one that cannot be read */
export const here = (): Record<string, string> | null => { const d: Record<string, string> = {}; for (const k of KEYS) { const v = get(k); if (v !== null) d[k] = v; } return read(d[MAIN]) ? d : null; };
export const put = (d: Record<string, string>) => { try { for (const k of KEYS) if (typeof d[k] === 'string') localStorage.setItem(k, d[k]); return true; } catch { return false; } };

/* ---------- the second place */
const db = () => new Promise<IDBDatabase>((ok, no) => { const r = indexedDB.open('turnwater.keep', 1); r.onupgradeneeded = () => r.result.createObjectStore('town', { keyPath: 'id' }); r.onsuccess = () => ok(r.result); r.onerror = r.onblocked = () => no(r.error); });
type Row = Copy & { id: string };
const tx = async <T>(mode: IDBTransactionMode, f: (s: IDBObjectStore) => IDBRequest<T> | void) => { const d = await db(); try { return await new Promise<T | undefined>((ok, no) => { const t = d.transaction('town', mode), r = f(t.objectStore('town')); t.oncomplete = () => ok(r ? r.result : undefined); t.onerror = t.onabort = () => no(t.error); }); } finally { d.close(); } };
export const copies = async (): Promise<Row[]> => { try { return ((await tx('readonly', (s) => s.getAll())) as Row[] ?? []).sort((a, b) => b.at - a.at); } catch { return []; } };
let last = '', lastAt = 0; export const keptAt = () => lastAt;
/** writes the copies, when something changed. One is always the newest; one stands for each story day of each town, the last five */
export async function stow(): Promise<boolean> {
  const data = here(); if (!data) return false; const t = JSON.stringify(data); if (t === last) return true;
  if (!far(data)) return true; const row = { at: Date.now(), day: dayOf(data), data }, id = `day-${bornOf(data)}-${row.day}`;
  try { await tx('readwrite', (s) => { s.put({ ...row, id: 'now' }); s.put({ ...row, id }); }); last = t; lastAt = row.at; const old = (await copies()).filter((c) => c.id !== 'now').slice(5); if (old.length) await tx('readwrite', (s) => { for (const c of old) s.delete(c.id); }); return true; } catch { return false; }
}
/** before the game opens: brings the town back if this phone's first copy is gone or cannot be read. Says what it did */
export async function open(): Promise<'kept' | 'back' | 'new'> {
  let how: 'kept' | 'back' | 'new' = here() ? 'kept' : 'new'; if (how === 'new') { const slow = new Promise<Row[]>((ok) => setTimeout(() => ok([]), 2500)), c = (await Promise.race([copies(), slow])).find((x) => far(x.data)); if (c && put(c.data)) how = 'back'; }
  try { void navigator.storage?.persist?.().catch(() => undefined); } catch { /* old phone */ } void stow(); setInterval(() => void stow(), 5000); addEventListener('pagehide', () => void stow()); document.addEventListener('visibilitychange', () => { if (document.hidden) void stow(); }); return how;
}

/* ---------- the town as text */
const b64 = (b: Uint8Array) => { let s = ''; for (const x of b) s += String.fromCharCode(x); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }, un64 = (s: string) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));
const through = async (b: Uint8Array, s: CompressionStream | DecompressionStream) => new Uint8Array(await new Response(new Blob([b as BlobPart]).stream().pipeThrough(s as unknown as ReadableWritablePair<Uint8Array, Uint8Array>)).arrayBuffer());
/** t1 = squeezed, t0 = plain (a browser without the squeezer) */
export async function pack(data = here()): Promise<string> { if (!data) return ''; const raw = new TextEncoder().encode(JSON.stringify({ at: Date.now(), data })); try { return 't1' + b64(await through(raw, new CompressionStream('deflate-raw'))); } catch { return 't0' + b64(raw); } }
/** reads a link or the bare text; null if it is not a town, or a damaged one. Only the game's own keys are taken */
export async function unpack(text: string): Promise<Town | null> {
  const m = /(?:^|#town=)(t[01])([\w-]{20,60000})\s*$/.exec(text.trim()); if (!m) return null;
  try { let b = un64(m[2]); if (m[1] === 't1') b = await through(b, new DecompressionStream('deflate-raw')); if (b.length > 4e5) return null; const j = JSON.parse(new TextDecoder().decode(b)) as Town, data: Record<string, string> = {}; for (const k of KEYS) if (typeof j.data?.[k] === 'string') data[k] = j.data[k]; return read(data[MAIN]) ? { at: Number(j.at) || 0, data } : null; } catch { return null; }
}
export const link = (code: string) => `${location.origin}${location.pathname}#town=${code}`;
/** a town that came in by link, against the one on this phone: take it, leave it, or ask the player */
export const weigh = (t: Town, mine = here()): 'take' | 'leave' | 'ask' => { if (!mine || !far(mine)) return 'take'; if (bornOf(mine) === bornOf(t.data) && far(mine) >= far(t.data)) return 'leave'; /* the same town, and here it has come as far or farther: an old icon on the home screen */ return 'ask'; };
