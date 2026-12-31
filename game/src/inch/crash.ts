/* A phone that runs out of memory closes a page without a word. So the page writes down where it is; whoever leaves it properly crosses that out. What is still there at the next start was a crash: the game then says where it was, and starts lighter by itself. Nothing leaves the phone. */
const LOG = 'inch.where', THIN = 'inch.thin', MANY = 'inch.crashes', get = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } }, put = (k: string, v: string | null) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch { /* a private window: no notes */ } };
export interface Where { part: string; doing: 'loading' | 'playing'; s: number }
const read = (): Where | null => { try { return JSON.parse(get(LOG) ?? 'null') as Where | null; } catch { return null; } };
const forced = new URLSearchParams(location.search).has('thin');
/** where the page was closed by the phone the last time, or nothing */ export const crashed = read(); put(LOG, null);
if (crashed) { put(THIN, '1'); put(MANY, String(1 + Number(get(MANY) ?? 0))); }
/** smaller pictures, a less sharp screen */ export const light = forced || get(THIN) === '1';
let at: Where | null = null, last = 0; const write = () => put(LOG, at && !document.hidden ? JSON.stringify(at) : null);
/** now and then while the game goes on; at once when a part begins */ export function here(part: string, doing: Where['doing'], s: number) { const t = performance.now(), now = !at || at.part !== part || at.doing !== doing; at = { part, doing, s: Math.round(s) }; if (now || t - last > 2000) { last = t; write(); } }
/** the start is over, or the player is somewhere where nothing happens */ export function calm() { at = null; put(LOG, null); }
addEventListener('pagehide', () => put(LOG, null)); /* a page in the background may be closed at any time: that is no crash */ document.addEventListener('visibilitychange', write);
export const says = () => crashed ? `Last time the phone closed the game ${crashed.doing === 'loading' ? `while part ${crashed.part.slice(1)} was loading` : `in part ${crashed.part.slice(1)}, after ${crashed.s} seconds`}. It starts lighter now.` : null;
