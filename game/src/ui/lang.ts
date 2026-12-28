/* The player's language. The English words are the key: whoever shows words says tr('Take the loaf') and gets them in the language chosen, or
   the English ones if nobody has translated them. The list of words, the choice itself and the voices' files are fetched by a short script in
   foot.html, which is there before this code (the loading pages need it too); a page without that script stays in English.
   Only the chosen language is ever loaded: public/lang/<code>.json (words, and how the mouths move), public/lang/voice_<code>.json (the voices).
   Both are made by lab/lang/make.py from lab/lang/text. When the language changes, the window hears 'tw:lang'. */
import { saveSettings, settings } from './settings';

/** one spoken line: its words, its length in seconds, how far the mouth is open (0 to 9, 30 times a second), its sounds in Latin letters */
export interface Said { say: string; d: number; env: string; rom?: string }
interface Tongue {
  code: string; /** their names, as they themselves write them */ names: Record<string, string>; /** English to theirs */ t: Record<string, string>;
  /** who, which line */ v: Record<string, Record<string, { d: number; env: string; rom?: string }>>;
  set(code: string): Promise<void>; /** puts all words below this into the language */ dom(root: Node): void; tr(en: string): string; /** a voice's file, by its name */ sound(name: string): Promise<ArrayBuffer>;
}
const file = async (name: string) => { const r = await fetch(`audio/voice/${name}.mp3`); if (!r.ok) throw Error(name); return r.arrayBuffer(); };
const T: Tongue = (window as unknown as { __tongue?: Tongue }).__tongue ?? { code: 'en', names: { en: 'English' }, t: {}, v: {}, set: async () => undefined, dom: () => undefined, tr: (s) => s, sound: file };

const known = new Map<string, string>();
function find(en: string): string {
  const whole = T.t[en]; if (whole) return whole;
  /* somebody speaks: his name, then his words; now and then a second one in the same line */
  const talk = /^([^:\u201c]+): \u201c([^\u201d]+)\u201d(?: (.+))?$/.exec(en); if (talk) return `${tr(talk[1])}: \u201c${tr(talk[2])}\u201d${talk[3] ? ` ${tr(talk[3])}` : ''}`;
  const to = /^Talk to (.+)$/.exec(en); if (to && T.t['Talk to {n}']) return T.t['Talk to {n}'].replace('{n}', tr(to[1]));
  const n = /\d+/.exec(en); if (n) { const k = T.t[en.replace(n[0], '{n}')]; if (k) return k.replace('{n}', n[0]); }
  return en;
}
/** these English words in the player's language */
export function tr(en: string): string { if (T.code === 'en' || !en) return en; let o = known.get(en); if (o === undefined) { if (known.size > 600) known.clear(); o = find(en); known.set(en, o); } return o; }
T.tr = tr;

export const lang = () => T.code, names = () => T.names, setLang = (code: string) => T.set(code), words = (root: Node) => T.dom(root), sound = (name: string) => T.sound(name);
const lines = new Map<string, Said>();
/** a line as it is spoken in this language; without a voice of its own it keeps the English one, and only its words are translated */
export function spoken(who: string, id: string, en: Said): Said { const k = `${who}_${id}`; let s = lines.get(k); if (!s) { s = { ...en, ...T.v[who]?.[id], say: tr(en.say) }; if (!s.rom) s.rom = en.say; lines.set(k, s); } return s; }
/** what the lips do at each of these moments: 1 round (o, u, w), -1 wide (e, i), 2 shut (m, b, p), 0 neither. The voice runs through the letters while it sounds */
export function lips(s: Said) { const w = (s.rom ?? s.say).toLowerCase().replace(/[^a-z]/g, '') || 'a'; let n = 0; const at = [...s.env].map((c) => (n += c > '0' ? 1 : 0)); return at.map((v) => { const c = w[Math.min(w.length - 1, Math.floor((v / Math.max(1, n)) * w.length))]; return /[ouw]/.test(c) ? 1 : /[eiy]/.test(c) ? -1 : /[mbp]/.test(c) ? 2 : 0; }); }
/** the teller's lines are named after their first words, the same way in lab/lang/make.py */
export const slug = (en: string) => en.toLowerCase().replace(/[^a-z ]/g, '').split(' ').slice(0, 8).join('_');

const keep = () => { known.clear(); lines.clear(); if (settings().lang !== T.code) saveSettings({ lang: T.code }); }; keep();
/** when another language has been chosen and is there */ export const onLang = (f: () => void) => addEventListener('tw:lang', f);
onLang(keep);
