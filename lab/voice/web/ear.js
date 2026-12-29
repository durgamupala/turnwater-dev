/* The ear for the page: loads once, then hear(samples at 16 kHz, language number or 12) -> {lp, T, A, lang, ms} */
export const LANGS = ['en', 'ar', 'zh', 'es', 'fr', 'pt', 'hi', 'bn', 'mr', 'te', 'ta', 'gu'], LETTERS = ' abcdefghijklmnopqrstuvwxyz';
const D = 384;
export async function makeEar(wasm, weights, bank, layers = 4) {
  const { instance } = await WebAssembly.instantiate(wasm, {}), e = instance.exports, f32 = (p, n) => new Float32Array(e.memory.buffer, p, n);
  const put = (a) => { const p = e.room(a.byteLength); new Uint8Array(e.memory.buffer).set(new Uint8Array(a.buffer ?? a, a.byteOffset ?? 0, a.byteLength), p); return p; };
  const W = put(weights), B = put(bank), C = put(Float32Array.from({ length: 400 }, (_, i) => Math.cos(2 * Math.PI * i / 400))), H = put(Float32Array.from({ length: 400 }, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * i / 400)));
  e.begin(W, layers, LETTERS.length + 1, LANGS.length, B, C, H); const free = e.mark();
  return { bytes: () => e.memory.buffer.byteLength, hear(x, lang = 12) {
    const t0 = performance.now(); e.back(free); const n = Math.min(x.length, 16000 * 12), T = (Math.floor(n / 160) + 1) >> 1, A = LETTERS.length + 1;
    const px = put(n === x.length ? x : x.slice(0, n)), pos = e.room(4 * D * T), out = e.room(4 * A * T), lid = e.room(4 * LANGS.length), P = f32(pos, D * T), h = D / 2, k = Math.log(10000) / (h - 1);
    for (let t = 0; t < T; t++) for (let i = 0; i < h; i++) { const a = t * Math.exp(-k * i); P[t * D + i] = Math.sin(a); P[t * D + h + i] = Math.cos(a); }
    e.hear(px, n, lang, pos, out, lid); const l = [...f32(lid, LANGS.length)], m = Math.max(...l), s = l.reduce((a, v) => a + Math.exp(v - m), 0);
    return { lp: f32(out, A * T).slice(), T, A, lang: l.map((v) => Math.exp(v - m) / s), ms: performance.now() - t0 };
  } };
}
export function letters(r) { let s = '', p = 0; for (let t = 0; t < r.T; t++) { let b = 0; for (let i = 1; i < r.A; i++) if (r.lp[t * r.A + i] > r.lp[t * r.A + b]) b = i; if (b && b !== p) s += LETTERS[b - 1]; p = b; } return s.trim(); }
