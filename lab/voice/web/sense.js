/* What did he mean? The ear's letters are never read as one fixed word. Every way of saying every act is laid over what was heard: letters may be blurred, missing or left
   over, small words may stand around it, half of it may be enough. Each sound that fits counts for it, each that does not counts against. What can be done here counts more. */
import { LETTERS } from './ear.js';
export const RULE = { gain: 1.6, floor: -3.2, miss: 1.4, extra: .45, here: 1.5, sure: .5, maybe: .2, gap: 1.2 };
const N = (s) => Uint8Array.from([...s.replace(/ /g, '')].map((c) => LETTERS.indexOf(c) + 1));
/** say: {act: [[words, sounds], ...]} */
export const learn = (say) => Object.entries(say).flatMap(([act, l]) => l.map(([words, s]) => ({ act, words, c: N(s) }))).filter((p) => p.c.length);
/** what was heard, moment by moment: how far each letter stands behind the loudest one, and what it costs to leave this moment out */
export function strip(r) { const { T, A, lp } = r, o = new Float32Array(T * A), fill = new Float32Array(T); let loud = 0, was = 0;
  for (let t = 0; t < T; t++) { const q = t * A, b = Math.log(Math.exp(lp[q]) + Math.exp(lp[q + 1])); let m = b, k = 0; for (let i = 2; i < A; i++) if (lp[q + i] > m) { m = lp[q + i]; k = i; } o[q] = Math.max(RULE.floor, b - m); for (let i = 2; i < A; i++) o[q + i] = Math.max(RULE.floor, lp[q + i] - m); if (k && k !== was) { fill[t] = -RULE.extra; loud++; } was = k; }
  return { o, fill, loud, T, A }; }
let a = new Float32Array(256), b = new Float32Array(256);
function lay(c, { o, fill, T, A }) { const L = c.length, S = 2 * L + 1, G = RULE.gain, M = RULE.miss; if (S + 1 > a.length) { a = new Float32Array(S + 1); b = new Float32Array(S + 1); } a.fill(-1e9, 0, S + 1); let pre = 0, tail = -1e9;
  for (let t = 0; t < T; t++) { const q = t * A, bl = o[q]; tail += fill[t];
    for (let s = 0; s < S; s++) { let v; if (s & 1) { const i = s >> 1; v = a[s]; let n = a[s - 1]; if (i) { if (c[i] !== c[i - 1] && a[s - 2] > n) n = a[s - 2]; const k = a[s - 3] - M; if (k > n) n = k; if (s > 3 && a[s - 4] - M > n) n = a[s - 4] - M; } const e = pre - i * M; if (e > n) n = e; if (n + G > v) v = n + G; b[s] = v + o[q + c[i]]; } else { v = a[s]; if (s && a[s - 1] > v) v = a[s - 1]; b[s] = v + bl; } }
    for (let i = 1; i <= L; i++) { const e = Math.max(b[2 * i - 1], b[2 * i]) - (L - i) * M; if (e > tail) tail = e; } pre += fill[t]; const x = a; a = b; b = x; }
  return tail; }
/** r from ear.hear, book from learn, here: acts possible now (a Set, or null for all) -> acts from best to worst; s = weight, q = how whole the fit is (1 = every sound) */
export function sense(r, book, here = null) { const h = strip(r), by = new Map(); if (!h.loud) return [];
  for (const p of book) { const L = p.c.length, s = lay(p.c, h) - (here && !here.has(p.act) ? RULE.here : 0), w = by.get(p.act); if (!w || s > w.s) by.set(p.act, { act: p.act, words: p.words, s, q: s / (RULE.gain * (Math.max(L, Math.min(h.loud, L * 1.6)) + .5)) }); }
  return [...by.values()].sort((x, y) => y.s - x.s); }
/** 'do' it, 'ask' whether he meant one of the first ones, or 'lost' */
export const verdict = (l) => !l.length || l[0].q < RULE.maybe ? 'lost' : l[0].q >= RULE.sure && (!l[1] || l[0].s - l[1].s >= RULE.gap) ? 'do' : 'ask';
