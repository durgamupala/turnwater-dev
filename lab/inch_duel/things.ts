// Is any of the eight things a burden, or far too strong? One side plays without it (a bucket in its place).
import { LEVELS } from '../../game/src/inch/duel/levels.ts'; import { EIGHT } from '../../game/src/inch/duel/rules.ts'; import { play } from './run.ts';
const only = process.argv.slice(2);
for (const x of only.length ? only : EIGHT) { let w = 0; const n = 160; const full = { bodies: [{ name: 'a' }], deck: EIGHT }, less = { bodies: [{ name: 'b' }], deck: EIGHT.map((k) => (k === x ? (x === 'bucket' ? 'ball' : 'bucket') : k)) };
  for (let i = 0; i < n; i++) { const f = i % 2 === 0, r = play({ ...LEVELS.B1, sides: f ? [full, less] : [less, full] }, ['fair', 'thinker'], ['fair', 'thinker'], i * 11 + 3); w += r.w < 0 ? 0.5 : (r.w === 0) === f ? 1 : 0; } console.log('having the', x.padEnd(8), 'instead of a plain bucket: wins', Math.round(w / n * 100) + '%'); }
