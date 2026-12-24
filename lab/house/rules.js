/* HOLD THE HOUSE (day 8), the rules alone, so bots can play them.
   Six rooms of light: 0 1 at the top, 2 3 in the middle, 4 5 at the bottom, and 5 is the hall with the front door.
   The dark puts rooms out one after the other. You have two hands: tap a room and you hold it, a third tap lets go of the first.
   Nils walks into the room you tapped last, when it is next to his and you hold both. Holding a room sends the dark away, but the light it took does not come back, so waiting costs too. A room that goes out while nobody holds it is gone for good. He can never be lost. */
export const C = { walk: 3, /** seconds an attacked room lasts */ last: 5, /** seconds of holding that send the dark away */ clear: .7, /** seconds between two attacks: at first, and at the end */ every: [2, 1.2], ramp: 30, first: 2.5, /** it comes from the roof down */ row: [1, .6, .3], door: 2.4 };
export const NEXT = [[1, 2], [0, 3], [0, 3, 4], [1, 2, 5], [2, 5], [3, 4]], HALL = 5;
export function start(rnd = Math.random, c = C) {
  return { c, rnd, t: 0, light: [1, 1, 1, 1, 1, 1], gone: Array(6).fill(false), hit: Array(6).fill(0), hands: [], last: -1, at: 0, to: -1, k: 0, card: 'none', cardAt: -1, door: 0, next: c.first, over: '', log: [] };
}
export function tap(s, r) { if (s.over || s.gone[r]) return false; s.hands = s.hands.filter((h) => h !== r); s.hands.push(r); if (s.hands.length > 2) s.hands.shift(); s.last = r; return true; }
const held = (s, r) => s.hands.includes(r);
/** can he still get from one room to another */
export function way(s, a, b) { const seen = new Set([a]), q = [[a, []]]; while (q.length) { const [r, p] = q.shift(); if (r === b) return p; for (const n of NEXT[r]) if (!seen.has(n) && !s.gone[n]) { seen.add(n); q.push([n, [...p, n]]); } } return null; }
export function step(s, dt) {
  if (s.over) return; s.t += dt; const { c } = s;
  // the dark picks a room: rather one nobody holds, never one that is being put out already
  if (s.t >= s.next) { const f = Math.min(1, s.t / c.ramp); s.next = s.t + c.every[0] + (c.every[1] - c.every[0]) * f; const can = [0, 1, 2, 3, 4, 5].filter((r) => !s.gone[r] && !s.hit[r]); if (can.length) { const w = can.map((r) => c.row[r >> 1] * (held(s, r) ? .5 : 1)); let x = s.rnd() * w.reduce((a, b) => a + b, 0), i = 0; while ((x -= w[i]) > 0 && i < can.length - 1) i++; s.hit[can[i]] = 1; s.log.push(['hit', can[i]]); } }
  for (let r = 0; r < 6; r++) { if (s.gone[r]) continue;
    if (held(s, r)) { if (s.hit[r] && (s.hit[r] -= dt / c.clear) <= 0) { s.hit[r] = 0; s.log.push(['clear', r]); } }
    else if (s.hit[r]) { s.hit[r] = 1; s.light[r] -= dt / c.last; const his = r === s.at || r === s.to; if (s.light[r] <= (his ? .12 : 0)) { if (his) s.light[r] = .12; else { s.light[r] = 0; s.gone[r] = true; s.hit[r] = 0; s.log.push(['gone', r]); } } } }
  // he walks
  if (s.to < 0 && s.last !== s.at && NEXT[s.at].includes(s.last) && held(s, s.last) && held(s, s.at) && !s.gone[s.last]) { s.to = s.last; s.k = 0; s.log.push(['walk', s.to]); }
  if (s.to >= 0 && held(s, s.at) && held(s, s.to)) { s.k += dt / c.walk; if (s.k >= 1) { s.at = s.to; s.to = -1; s.k = 0; s.log.push(['in', s.at]); if (s.at === s.cardAt && s.card === 'left') { s.card = 'got'; s.log.push(['card', s.at]); } else if (s.card === 'none' && s.at !== 0 && s.at !== 1) { s.card = 'left'; const up = [0, 1].filter((r) => !s.gone[r]); if (up.length) { s.cardAt = up[Math.floor(s.rnd() * up.length)]; s.log.push(['forgot', s.cardAt]); } else s.card = 'lost'; } } }
  if (s.card === 'left' && s.gone[s.cardAt]) { s.card = 'lost'; s.log.push(['cardgone', s.cardAt]); }
  // both your hands are full, so Tove opens the door
  if (s.at === HALL && s.to < 0 && held(s, HALL)) { s.door += dt / c.door; if (s.door >= 1) { s.over = 'home'; } }
  else if (s.at !== HALL) s.door = 0;
  // no way left: the dark stops by itself, and nobody knows why
  if (!s.over && s.at !== HALL && s.to < 0 && !way(s, s.at, HALL)) s.over = 'stopped';
}
export const saved = (s) => s.gone.filter((g) => !g).length;
