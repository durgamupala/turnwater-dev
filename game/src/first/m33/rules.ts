import { Nav } from '../m2/nav';
import type { Kit } from '../missions';
import { near } from '../near';
import type { Sim } from '../sim';
import { coat } from './coat';
import { fight } from './fight';
import { first } from './first';
import { home } from './home';
import { old } from './old';
import { CITY, FIELD, ground, X } from './plan';
import { Again, hyp } from './state';
import { twice } from './twice';
/** everything of mission 33 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  near(S, 'p_33_', { zora: ['Zora: “It smells of rain and trouble. I only ordered rain.”', 'Zora: “You’ve got more grey hair than this morning. What have you been doing?”'], osk: ['Osk: “Third night. You get used to it. That’s the worst of it.”', 'Osk: “Nobody goes out by that door. Nobody would want to.”'], kamal: ['Kamal: “I’m not up. I’m only looking.”', 'Kamal: “That man looked at me as if I’d lost something.”'], nilo: ['Nilo: “You walk like somebody who knows where everything is.”'], luz: ['Luz: “There are two of your footprints in the mud. Yours, and yours.”'], temir: ['Temir: “Sit. The table doesn’t bite.”'] }, ['p_33_old', 'p_33_last', 'p_33_step', 'p_33_door']);
  const M = new Again(S), nav = new Nav(S.solids, { y: (x, z) => S.solids.ground(x, z), steep: () => [0, 0] }, [-112, 72, -17, 17]);
  /* the burning street is a place of its own */ const walls = [[CITY.u0, CITY.u1, -CITY.w - 1, 1], [CITY.u0, CITY.u1, CITY.w + 1, 1]].map(([a, b, z, h]) => S.solids.add({ x: X + (a + b) / 2, z, hx: (b - a) / 2, hz: h, y0: -1, y1: 12, turn: 0, id: 'house33' })); for (const u of [CITY.u0 - 1, CITY.u1]) walls.push(S.solids.add({ x: X + u, z: 0, hx: 1, hz: CITY.w + 1, y0: -1, y1: 9, turn: 0, id: 'house33' }));
  { /* round things, not into them */ const go = S.go.bind(S); S.go = (f, x, z, dt, slide = false) => { if (!M.on || f.x > 1100 || hyp(x - f.x, z - f.z) < 1.3 || Math.abs(f.z) > 16 || f.x > 71) return go(f, x, z, dt, slide); const [a, b] = nav.next(f, x, z, S.t), k = { t: f.tx, u: f.tz, p: f.path }; const r = go(f, a, b, dt, true); f.tx = k.t; f.tz = k.u; f.path = k.p; return r && a === x && b === z; }; }
  Object.assign(S.parts, first(M), fight(M, nav), twice(M), coat(M), old(M), home(M, k));
  let told = -99; const step = S.step.bind(S); S.step = (dt, i) => { const on = M.on; step(dt, i); if (!M.on || !on || S.dead) return; const y = S.you, d = dt * S.slow; M.step(d); M.tidy();
    /* in the evenings nobody climbs about: the wall is hers */ if (y.x > -10 && y.x < 1100 && y.y > 3 && S.phase !== ('p_33_step' as string)) { const a = y.x + 8, b = y.z; if (hyp(a, b) < 9 && S.t - told > 8) { told = S.t; S.say('Not up there. Up there is you.'); } if (y.x < -3) S.solids.move(y, 0.3, dt * 3, 0); }
    if (y.x < -10 && y.x < FIELD.x) y.x = FIELD.x; if (y.x < -10 && y.x > -200 && Math.abs(y.z) > FIELD.z) y.z = Math.sign(y.z) * FIELD.z; if (y.x > 69.5 && y.x < 1100) y.x = 69.5; if (S.offers.length && S.offer?.k !== 'part' && S.phase !== ('p_33_old' as string)) S.offer = { k: 'part', s: S.offers[0].s }; void ground; };
  const FREE = ['far', 'x', 'mark', 'top', 'hp', 'stick', 'duck', 'use', 'pz'], GUN = [...FREE, 'fire', 'stop'], HAND = [...FREE, 'stop']; for (const [n, p] of Object.entries(S.parts)) if (n.startsWith('p_33_') && !p.ui) p.ui = n === 'p_33_rifle' ? GUN : n === 'p_33_last' || n === 'p_33_door' ? HAND : FREE;
  return { M, nav, walls };
}
