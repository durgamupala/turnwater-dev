/* CLEAR THE SQUARE (day 7 for who does not want to shoot), the rules alone, so bots can play them.
   The land-ship comes up behind you, and its shadow creeps over the cobbles towards the church. Six people are outside.
   ONE RULE: tap a person and somebody goes to help them. At first that is only you. Whoever has been helped walks to the church cellar by themselves;
   tap them on the way and they turn round and help somebody too. More hands are faster, but everybody who helps is still outside.
   Old Tove goes last, and only you can take her key. Nobody is ever hurt: whoever the shadow reaches is pulled in by the garrison, who then can't guard the tower. */
export type Who = 'bram' | 'fenn' | 'wick' | 'mother' | 'boy' | 'tove';
export const WHO: Who[] = ['bram', 'fenn', 'wick', 'mother', 'boy', 'tove'];
export interface Man { /** seconds of help he needs from one ordinary pair of hands */ need: number; /** where he stands: metres on the square's picture (scene.py): x to the right, y towards the church */ at: [number, number]; /** metres a second */ pace: number; /** how well he helps; 0 = he can't */ helps: number }
export interface Rules { /** when the shadow reaches the church door */ time: number; /** where it starts and ends, and how it speeds up */ dark: [number, number, number]; door: [number, number]; you: number; run: number; men: Record<Who, Man> }
export const C: Rules = { time: 50, dark: [-15, 31, 1.35], door: [-3.2, 32], you: 1, run: 9, men: {
  bram: { need: 0, at: [-1.8, 15], pace: 2.6, helps: 1.5 }, fenn: { need: 7, at: [-3.4, 1.5], pace: 1.7, helps: .4 }, wick: { need: 6, at: [4.4, -1.5], pace: 2.9, helps: 1 },
  mother: { need: 13, at: [1.2, 7.5], pace: 2.9, helps: 1 }, boy: { need: 5, at: [-4.6, -5], pace: 4, helps: 0 }, tove: { need: 3.5, at: [1.4, 24], pace: 1.9, helps: 0 } } };
/** wait: has a reason to stay. go: on the way in. help: on the way to somebody, or with them. in: safe. pulled: the shadow came first, the garrison has them */
export interface One { state: 'wait' | 'go' | 'help' | 'in' | 'pulled'; x: number; y: number; left: number; to: Who | null }
export interface Square { c: Rules; t: number; p: Record<Who, One>; you: { x: number; y: number; to: Who | null }; over: boolean; log: [string, Who][] }
export function start(c: Rules = C): Square { const p = {} as Square['p']; for (const k of WHO) { const m = c.men[k]; p[k] = { state: 'wait', x: m.at[0], y: m.at[1], left: m.need, to: null }; } return { c, t: 0, p, you: { x: 0, y: 5, to: null }, over: false, log: [] }; }
export const dark = (s: Square) => s.c.dark[0] + (s.c.dark[1] - s.c.dark[0]) * Math.min(1, s.t / s.c.time) ** s.c.dark[2];
export const waiting = (s: Square) => WHO.filter((k) => s.p[k].state === 'wait'), inside = (s: Square) => WHO.filter((k) => s.p[k].state === 'in').length;
/** Tove is the last who stays: she goes when nobody else has a reason left */
export const toveReady = (s: Square) => waiting(s).length === 1 && s.p.tove.state === 'wait';
/** who is with this person, or on the way */
export const with_ = (s: Square, k: Who) => WHO.filter((h) => s.p[h].state === 'help' && s.p[h].to === k);
function free(s: Square, k: Who) { const o = s.p[k]; o.state = 'go'; o.left = 0; s.log.push(['go', k]); if (s.you.to === k) s.you.to = null; for (const h of with_(s, k)) s.p[h].to = null;
  /* the mother only looks for her boy */ if (k === 'boy' && s.p.mother.state === 'wait') free(s, 'mother'); }
/** tap somebody. A person who waits gets you; one who walks in turns round to help; one who helps goes in after all */
export function tap(s: Square, k: Who): 'you' | 'turn' | 'in' | 'last' | '' {
  const o = s.p[k]; if (s.over || o.state === 'in' || o.state === 'pulled') return '';
  if (o.state === 'wait') { if (k === 'tove' && !toveReady(s)) { s.log.push(['last', k]); return 'last'; } if (!s.c.men[k].need) { free(s, k); return 'you'; } s.you.to = k; return 'you'; }
  if (o.state === 'go') { if (!s.c.men[k].helps) return ''; o.state = 'help'; o.to = null; s.log.push(['turn', k]); return 'turn'; }
  o.state = 'go'; o.to = null; return 'in';
}
const move = (o: { x: number; y: number }, x: number, y: number, d: number) => { const l = Math.hypot(x - o.x, y - o.y); if (l <= d) { o.x = x; o.y = y; return true; } o.x += (x - o.x) / l * d; o.y += (y - o.y) / l * d; return false; };
export function step(s: Square, dt: number) {
  if (s.over) return; s.t += dt; const { c } = s;
  const work = (o: { x: number; y: number; to: Who | null }, pace: number, hands: number) => { if (!o.to) return; const q = s.p[o.to]; if (q.state !== 'wait') { o.to = null; return; } if (Math.hypot(q.x - o.x, q.y - o.y) > 1.2) { move(o, q.x, q.y, pace * dt); return; } if ((q.left -= hands * dt) <= 0) free(s, o.to); };
  work(s.you, c.run, c.you);
  for (const k of WHO) { const o = s.p[k], m = c.men[k]; if (o.state === 'go') { if (move(o, ...c.door, m.pace * dt)) { o.state = 'in'; s.log.push(['in', k]); } }
    else if (o.state === 'help') { /* helpers pick the nearest who has nobody yet, and go in by themselves when nobody is left for them */ if (!o.to) { const can = waiting(s).filter((w) => w !== 'tove'), lone = can.filter((w) => s.you.to !== w && !with_(s, w).length), pick = (lone.length ? lone : can).sort((a, b) => Math.hypot(s.p[a].x - o.x, s.p[a].y - o.y) - Math.hypot(s.p[b].x - o.x, s.p[b].y - o.y))[0]; if (!pick) { o.state = 'go'; s.log.push(['done', k]); continue; } o.to = pick; } work(o, m.pace * 1.6, m.helps); } }
  const d = dark(s); for (const k of WHO) { const o = s.p[k]; if (o.state === 'in' || o.state === 'pulled' || o.y > d) continue; o.state = 'pulled'; o.to = null; s.log.push(['pulled', k]); if (s.you.to === k) s.you.to = null; for (const h of with_(s, k)) s.p[h].to = null; if (k === 'boy' && s.p.mother.state === 'wait') free(s, 'mother'); }
  if (s.t >= c.time || WHO.every((k) => s.p[k].state === 'in' || s.p[k].state === 'pulled')) s.over = true;
}
/** what the clock tower loses: 0 none, 1 a little, 2 much */
export const harm = (s: Square) => { const n = 6 - inside(s); return n === 0 ? 0 : n < 3 ? 1 : 2; };
