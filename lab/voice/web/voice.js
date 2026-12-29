/* Voice for the game, in one piece. const v = makeVoice('./voice/'); await v.ready(lang); const a = await v.ask({ can: ['OPEN', 'TAKE'], loud }); 
   a = { is: 'do' | 'ask' | 'lost' | 'silent' | 'refused' | 'stopped', deed, act, words, sure, second }. deed is a name of deeds.ts, or null when the words mean something without a button (act says what: go, left, home, pause, adam ...).
   ask(): call it from a touch, the phone wants that before it opens the microphone. Nothing said is kept or sent. */
import { LANGS } from './ear.js'; import { learn, sense, verdict, chance } from './sense.js'; import { listen } from './listen.js';
/** what he can mean -> the buttons it stands for, the first one that can be pressed now is taken */
export const DEED = { hold: ['HOLD'], send: ['SEND'], fire: ['FIRE'], open: ['OPEN'], close: ['CLOSE'], talk: ['TALK', 'ASK'], hello: ['TALK', 'ASK'], who: ['ASK', 'TALK'], where: ['ASK', 'TALK'], what: ['ASK', 'TALK'], take: ['TAKE'], drop: ['PUT'], give: ['GIVE'], eat: ['EAT'], throw: ['THROW', 'SEND'], again: ['AGAIN'], lift: ['LIFT', 'TAKE'], burn: ['BURN'], read: ['OPEN', 'TAKE'], whistle: ['WHISTLE'],
  run: ['RUN'], turn: ['TURN'], duck: ['DUCK', 'HIDE'], climb: ['CLIMB', 'JUMP'], jump: ['JUMP', 'CLIMB'], build: ['BUILD'], buy: ['BUY'], river: ['RIVER'], dig: ['DIG'], sit: ['SIT'], help: ['HELP'], slow: ['QUIET'], stop: ['WAIT'], maia: ['TALK', 'ASK'], adam: ['TALK', 'ASK'], theo: ['TALK', 'ASK'], jonas: ['TALK', 'ASK'], leo: ['TALK', 'ASK'], lina: ['TALK', 'ASK'] };
/** always understood, button or not */
export const ALWAYS = ['go', 'back', 'left', 'right', 'run', 'slow', 'stop', 'look', 'yes', 'no', 'help', 'whistle', 'pause', 'skip', 'louder', 'quieter'];
export function makeVoice(base = './', hearer = listen) {
  let w = null, open = null, book = [], lang = '', id = 0, busy = null; const wait = new Map(), at = (f) => new URL(f, new URL(base, document.baseURI)).href, get = async (f) => { const r = await fetch(at(f)); if (!r.ok) throw Error(f); return r; };
  const start = () => open ??= (async () => { const [wasm, bank, weights] = await Promise.all(['ear.wasm', 'bank.bin', 'ear.bin'].map(async (f) => new Uint8Array(await (await get(f)).arrayBuffer()))); w = new Worker(at('worker.js'), { type: 'module' });
    await new Promise((ok, no) => { w.onmessage = ({ data: d }) => { if (d.ready) ok(); else if (wait.has(d.id)) { wait.get(d.id)(d); wait.delete(d.id); } else if (d.fail) no(Error(d.fail)); }; w.onerror = () => { for (const f of wait.values()) f({ fail: 'worker' }); wait.clear(); no(Error('worker')); }; w.postMessage({ wasm, bank, weights }); }); })().catch((e) => { open = null; w?.terminate(); w = null; throw e; });
  const v = {
    /** loads the ear (7.8 MB, once) and the sayings of a language */
    async ready(l) { if (!LANGS.includes(l)) l = 'en'; const s = l === lang ? null : await (await get(`say_${l}.json`)).json(); await start(); if (s) { book = learn(s); lang = l; } },
    /** can: the buttons he could press now (names of deeds.ts), or null for all */
    async ask({ can = null, loud } = {}) { if (busy) { busy.abort(); return { is: 'stopped' }; } const me = busy = new AbortController(); try { let x; try { x = await hearer({ signal: me.signal, loud }); } catch (e) { return { is: 'refused', why: e.name }; } if (me.signal.aborted) return { is: 'stopped' }; if (!x) return { is: 'silent' };
      const d = await new Promise((r) => { wait.set(++id, r); w.postMessage({ id, x, lang: LANGS.indexOf(lang) }); }); if (d.fail) return { is: 'lost' }; return v.means(d.r, can); } finally { busy = null; } },
    stop() { busy?.abort(); },
    means(r, can = null) { const may = can && new Set(can), here = may && new Set([...ALWAYS, ...Object.keys(DEED).filter((a) => DEED[a].some((d) => may.has(d)))]), top = sense(r, book, here), one = (t) => t && { act: t.act, words: t.words, deed: DEED[t.act]?.find((d) => !may || may.has(d)) ?? null };
      return { is: verdict(top), sure: chance(top), ...one(top[0]), second: one(top.slice(1).find((t) => { const a = one(top[0]), b = one(t); return !(a.deed && a.deed === b.deed); })) ?? null }; },
    free() { w?.terminate(); w = null; open = null; lang = ''; } };
  return v; }
