import { spare } from '../spare';
import type { Kit } from '../missions';
import type { Input, Sim } from '../sim';
import { named } from '../named';
import { bar } from './bar';
import { chat } from './chat';
import { deep } from './deep';
import { drift } from './drift';
import { iron } from './iron';
import { lying, quiet } from './market';
import { roof } from './roof';
import { row } from './row';
import { Market, X } from './state';
const NAMES_: [string, string][] = [['Put it into the warden', 'His basket'], ['Pull the lever', 'The lever'], ['Go and look at the pilot', 'The pilot'], ['Hang the lamp', 'The punt'], ['Climb onto the tea', 'Tea house'], ['Fish to the tea', 'Tea house'], ['Back to the bird', 'Bird boat'], ['Climb aboard', 'Her ladder'], ['Look for the charts', 'Sunken boat'], ['Open the hooks', 'A hook'], ['Swim up', 'Air']];
/** everything of mission 22 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { spare(S, 'p_22_', { inside: /./ }); const M = new Market(S), q = quiet(M), d = drift(M, q.Q, q.lay, q.people), b = bar(M, q.sleeper), i = iron(M, (n) => { const p = b.lay(n); return p; }, k.done); const r = roof(M, b.lay); const w = row(M, b.lay), u = deep(M, b.lay); Object.assign(S.parts, u.parts, r.parts, w.parts, q.parts, d.parts, b.parts, i.parts);
  const talk = chat(M, () => S.phase === 'p_22_row' || S.phase === 'p_22_iron' && i.I.st === 'aground');
  const step = S.step.bind(S); S.step = (dt: number, inp: Input) => { if (!S.phase.startsWith('p_22_')) { step(dt, inp); return; } step(dt, inp); if (!S.phase.startsWith('p_22_')) return; M.after(dt, inp); named(S, NAMES_); talk(dt); q.Q.shops.step(S, dt * S.slow, S.phase === 'p_22_market' && !M.hands); if (S.offers.length > 3) S.offers.length = 3; if (S.offers.length && !S.offer) S.offer = { k: 'part', s: S.offers[0].s }; };
  const ground = (x: number, z: number) => (Math.abs(x - X) < 600 ? S.phase === 'p_22_deep' ? -30 : M.F.floor(x, z) : -1.5); return { M, lying, Q: q.Q, D: d.D, B: b.B, I: i.I, P: r.P, W: w.W, U: u.D, breathing: u.breathing, where: d.where, ground }; }
