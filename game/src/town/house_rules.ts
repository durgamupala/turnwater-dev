/* HOLD THE HOUSE (day 8), the rules alone, so bots can play them.
   Six rooms of light: 0 his room, 1 the attic, 2 3 in the middle, 4 the kitchen, 5 the hall with the front door. The key is in that door, so the hall is never lost.
   ONE RULE: tap a room and you hold it. A room you hold is safe. You have two hands, a third tap lets go of the first.
   Nils wants to go down. He walks by himself into a room you hold, when it is next to his and on his way, and he always finishes a step.
   His card is still in his room: hold that room and he goes back for it instead. A room that goes out is gone for good. He can never be lost. */
export const C: Rules = { walk: 3.4, /** seconds an attacked room lasts */ last: 3.6, /** light that comes back per second under your hand */ mend: .15, /** seconds of holding that send the dark away */ clear: 2.4, /** seconds between two attacks: at first, and at the end */ every: [1.3, .8], ramp: 30, first: 2, /** how often it goes for the room he needs next */ aim: .35, row: [1, .8, .7], door: 2 };
export interface Rules { walk: number; last: number; mend: number; clear: number; every: number[]; ramp: number; first: number; aim: number; row: number[]; door: number }
export interface House { c: Rules; rnd: () => number; t: number; light: number[]; gone: boolean[]; hit: number[]; hands: number[]; last: number; at: number; to: number; k: number; card: 'none' | 'left' | 'got' | 'lost'; door: number; next: number; over: '' | 'home' | 'cut'; log: [string, number][] }
export const NEXT = [[1, 2], [0, 3], [0, 3, 4], [1, 2, 5], [2, 5], [3, 4]], HALL = 5, HIS = 0;
export function start(rnd: () => number = Math.random, c: Rules = C): House { return { c, rnd, t: 0, light: [1, 1, 1, 1, 1, 1], gone: Array(6).fill(false) as boolean[], hit: Array(6).fill(0) as number[], hands: [], last: -1, at: 0, to: -1, k: 0, card: 'none', door: 0, next: c.first, over: '', log: [] }; }
export function tap(s: House, r: number) { if (s.over || s.gone[r]) return false; s.hands = s.hands.filter((h) => h !== r); s.hands.push(r); if (s.hands.length > 2) s.hands.shift(); s.last = r; return true; }
export const held = (s: House, r: number) => s.hands.includes(r);
/** the rooms on the way from one room to another, or null if there is no way left */
export function way(s: House, a: number, b: number): number[] | null { const seen = new Set([a]), q: [number, number[]][] = [[a, []]]; while (q.length) { const [r, p] = q.shift()!; if (r === b) return p; for (const n of NEXT[r]) if (!seen.has(n) && !s.gone[n]) { seen.add(n); q.push([n, [...p, n]]); } } return null; }
/** where he wants to go, and the rooms next to him that bring him nearer */
export const goal = (s: House) => (s.card === 'left' && held(s, HIS) ? HIS : HALL);
export function steps(s: House, g = goal(s)): number[] { const me = way(s, s.at, g); if (!me) return []; const on = NEXT[s.at].filter((n) => !s.gone[n]).filter((n) => { const p = way(s, n, g); return !!p && p.length < me.length; }), down = on.filter((n) => n > s.at + 1); /* from the top floor he takes the stairs, never the room beside it */ return s.at < 2 && down.length ? down : on; }
export function step(s: House, dt: number) {
  if (s.over) return; s.t += dt; const { c } = s;
  if (s.t >= s.next) { const f = Math.min(1, s.t / c.ramp); s.next = s.t + c.every[0] + (c.every[1] - c.every[0]) * f; const can = [0, 1, 2, 3, 4].filter((r) => !s.gone[r] && !s.hit[r] && !held(s, r) && r !== s.at && r !== s.to), want = steps(s).filter((r) => can.includes(r)); let r = -1; if (want.length && s.rnd() < c.aim) r = want[Math.floor(s.rnd() * want.length)]; else if (can.length) { const w = can.map((q) => c.row[q >> 1]); let x = s.rnd() * w.reduce((a, b) => a + b, 0), i = 0; while ((x -= w[i]) > 0 && i < can.length - 1) i++; r = can[i]; } if (r >= 0) { s.hit[r] = 1; s.log.push(['hit', r]); } }
  for (let r = 0; r < 5; r++) { if (s.gone[r]) continue; if (held(s, r) || r === s.to) { s.light[r] = Math.min(1, s.light[r] + dt * c.mend); if (s.hit[r] && (s.hit[r] -= dt / c.clear) <= 0) { s.hit[r] = 0; s.log.push(['clear', r]); } }
    else if (s.hit[r]) { /* let go too early and it creeps back, not all at once */ s.hit[r] = Math.min(1, s.hit[r] + dt / 1.5); s.light[r] = Math.max(r === s.at ? .15 : 0, s.light[r] - dt / c.last); if (s.light[r] <= 0) { s.gone[r] = true; s.hit[r] = 0; s.log.push(['gone', r]); } } }
  if (s.card === 'left' && s.gone[HIS]) { s.card = 'lost'; s.log.push(['cardgone', HIS]); }
  if (s.to < 0) { const n = steps(s).filter((r) => held(s, r)).sort((a, b) => s.hands.indexOf(b) - s.hands.indexOf(a))[0]; if (n !== undefined) { s.to = n; s.k = 0; s.log.push(['walk', n]); } }
  if (s.to >= 0 && s.card === 'left' && held(s, HIS) && !s.gone[s.at]) { /* you called him back for the card: he turns round on the spot */ const a = way(s, s.at, HIS), b = way(s, s.to, HIS); if (a && b && a.length < b.length) { [s.at, s.to] = [s.to, s.at]; s.k = 1 - s.k; } }
  if (s.to >= 0 && (s.k += dt / c.walk) >= 1) { s.at = s.to; s.to = -1; s.k = 0; s.log.push(['in', s.at]); if (s.at === HIS && s.card === 'left') { s.card = 'got'; s.log.push(['card', HIS]); } if (s.card === 'none' && s.at > 1) { s.card = s.gone[HIS] ? 'lost' : 'left'; if (s.card === 'left') s.log.push(['forgot', HIS]); } }
  if (s.at === HALL && s.to < 0) { if ((s.door += dt / c.door) >= 1) s.over = 'home'; } else s.door = 0;
  if (!s.over && s.to < 0 && !way(s, s.at, HALL)) s.over = 'cut';
}
export const saved = (s: House) => s.gone.filter((g) => !g).length;
