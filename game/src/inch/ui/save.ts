import { ORDER, type SceneId } from '../scenes';
/* What this phone remembers of An Inch: how far he has come, and the settings that only this game has. Volumes, camera and text size stay in src/ui/settings.ts. */
export interface Prefs { /** a tap closes the hand, another opens it */ oneTap: boolean; /** the line on the ground: null = by itself (until a part has been played once), or as he chose */ way: boolean | null; captions: boolean; /** the picture may tremble with what he holds */ shake: boolean }
export interface Save { /** the part he goes on with */ at: SceneId; /** parts played to their end */ done: SceneId[]; /** how often he has played it all */ whole: number; /** he has walked, and turned the view, with his own thumbs */ walked?: boolean; looked?: boolean; /** three-ball: most in a row */ best?: number; /** the radio: which message he heard last, on which day of his, and has he knocked */ radio?: { n: number; day: string; knock?: boolean } }
const DEF: Prefs = { oneTap: false, way: null, captions: true, shake: true }, NEW: Save = { at: 'S1', done: [], whole: 0 };
function read<T extends object>(k: string, d: T): T { try { const v = JSON.parse(localStorage.getItem(k) ?? 'null'); return v && typeof v === 'object' ? { ...d, ...v } : { ...d }; } catch { return { ...d }; } }
const write = (k: string, v: object) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private window: it lasts as long as the page */ } };
let p = read('inch.settings', DEF), s = read('inch.save', NEW); if (!ORDER.includes(s.at)) s.at = 'S1'; if (!Array.isArray(s.done)) s.done = []; s.done = s.done.filter((x) => ORDER.includes(x)); if (!(s.whole >= 0)) s.whole = 0;
export const prefs = () => p, save = () => s;
/** tells the window 'inch:prefs' */ export const setPrefs = (q: Partial<Prefs>) => { p = { ...p, ...q }; write('inch.settings', p); dispatchEvent(new Event('inch:prefs')); };
const put = (q: Partial<Save>) => { s = { ...s, ...q }; write('inch.save', s); };
/** a part begins: the game goes on here if he stops */ export const begins = (at: SceneId) => put({ at });
/** played to its end. After the last one the whole piece counts as played */
export function ended(at: SceneId) { const n = ORDER[ORDER.indexOf(at) + 1], done = s.done.includes(at) ? s.done : [...s.done, at]; put({ done, at: n ?? 'S1', whole: n ? s.whole : s.whole + 1 }); }
/** he moved, he looked round: nobody has to show him any more */ export const learnt = (k: 'walked' | 'looked') => { if (!s[k]) put({ [k]: true }); };
export const fresh = () => !s.done.length && s.at === 'S1' && !s.whole;
/** does the line show by itself in this part? Raju, 29 Dec: small, and after one play it goes */
export const wayShows = (at: SceneId) => p.way ?? (!s.done.includes(at) && !s.whole);
/** what the switch in the settings says */ export const wayOn = () => p.way ?? !s.whole;
export const keepBest = (n: number) => { if (n > (s.best ?? 0)) put({ best: n }); };
/** his own calendar day */ export const today = () => { const d = new Date(); return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`; };
export const heardRadio = (n: number, knock = s.radio?.knock) => put({ radio: { n, day: today(), knock } });
/** the message for today: a new day brings the next one, a day missed is not lost. 7 is the answer to a knock, not a day's message */
export const radioNow = (): number => { const r = s.radio; if (!r) return 1; if (r.day === today()) return r.n; return r.n >= 6 ? 8 : r.n + 1; };
