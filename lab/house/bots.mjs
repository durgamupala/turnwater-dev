import { C, start, step, tap, way, saved, HALL, NEXT } from './rules.js';
/* a player: looks again every `react` seconds and does the one thing that seems most urgent. careful = at which light he turns from the walk to a room in danger */
export function play({ react, careful, card = false, wrong = 0 }, c = C) { const s = start(Math.random, c); let next = .8;
  while (!s.over && s.t < 120) { step(s, 1 / 30); if (s.t < next) continue; next = s.t + react * (.7 + .6 * Math.random()); if (Math.random() < wrong) { tap(s, Math.floor(Math.random() * 6)); continue; }
    const risk = [0, 1, 2, 3, 4, 5].filter((r) => s.hit[r] && !s.gone[r] && !s.hands.includes(r) && r !== s.at).sort((a, b) => s.light[a] - s.light[b])[0];
    if (risk !== undefined && s.light[risk] < careful) { tap(s, risk); continue; } if (s.hands.some((r) => s.hit[r] && s.light[r] < careful + .2)) continue;
    const goal = card && s.card === 'left' ? s.cardAt : HALL, p = way(s, s.to >= 0 ? s.to : s.at, goal); if (!p) continue; const n = s.to >= 0 ? s.to : p[0] ?? s.at;
    if (!s.hands.includes(s.at)) { tap(s, s.at); if (s.last !== n && Math.random() < .5) continue; } if (n !== s.at && (s.last !== n || !s.hands.includes(n))) tap(s, n); }
  return s; }
const WHO = { quick: { react: .45, careful: .45 }, 'quick + card': { react: .45, careful: .45, card: true }, usual: { react: .9, careful: .45, wrong: .05 }, 'usual + card': { react: .9, careful: .45, wrong: .05, card: true }, slow: { react: 1.6, careful: .5, wrong: .1 }, 'slow + card': { react: 1.6, careful: .5, wrong: .1, card: true }, 'only walks': { react: .7, careful: 0 }, 'does nothing': { react: 999, careful: 0 } };
const N = 400, line = (c) => { for (const [n, w] of Object.entries(WHO)) { const a = Array.from({ length: N }, () => play(w, c)), m = (f) => a.reduce((x, s) => x + f(s), 0) / N; console.log(n.padEnd(14), 'home', (m((s) => +(s.over === 'home')) * 100).toFixed(0).padStart(3) + '%', ' rooms', m(saved).toFixed(1), ' all six', (m((s) => +(saved(s) === 6)) * 100).toFixed(0) + '%', ' card', (m((s) => +(s.card === 'got')) * 100).toFixed(0) + '%', ' seconds', m((s) => s.t).toFixed(0)); } };
if (process.argv[1].endsWith('bots.mjs')) for (const v of [{}, { every: [2.8, 1.6] }, { every: [2.4, 1.4], walk: 3.2 }]) { console.log('\n', JSON.stringify(v)); line({ ...C, ...v }); }
