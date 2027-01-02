import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import { near } from '../near';
import type { Foe, Sim } from '../sim';
import { spare } from '../spare';
import { white } from './bag';
import { end } from './edge';
import { front } from './front';
import { build, ground, LEAVES, X } from './plan';
import { asleep } from './sleep';
import { DECKS, station } from './station';
import { Night, V } from './state';
import { nobody } from './wake';
/** everything of mission 51 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { build(S.solids); const nav = new Nav(S.solids, { y: () => 0, steep: () => [0, 0] as [number, number] }, [X - 123, X + 113, -2, 9]); walkers(S, nav); const M = new Night(S, nav); Object.assign(S.parts, station(M), asleep(M), white(M), nobody(M), front(M), end(M, k)); spare(S, 'p_51_', { inside: /./ });
  /* theirs makes no bang */ const shoot = S.shootAt.bind(S); S.shootAt = (f: Foe, o, q, err, speed, dmg) => { if (!M.on || f.own !== 'pale') { shoot(f, o, q, err, speed, dmg); return; } M.silent(f, o, q, err * 0.7, 14); };
  near(S, 'p_51_', { guard: ['The guard: “Eighteen carriages and two brakes. One’s here. The other’s where the coal is.”', 'The guard: “Nobody talks to the man at the back. Until something’s wrong at the front.”'], goose: ['“Her name’s Klara. She only bites people she likes.”'], tea: ['The tea woman: “Hot tea! Felt soles! Sugar for man and beast!”', 'The tea woman: “They don’t drink anything, the white ones. I don’t trust that.”'], cook: ['The cook: “Four hundred mouths, and every one of them snores.”', 'The cook: “If it rattles, it isn’t mine.”'], major: ['The major: “I was promised a bridge.”'], stoker: ['Ilo: “She’s never gone this fast. She likes it, I think.”'], pohl: ['Pohl: “I’ve counted them every evening for two years. Four hundred and six.”', 'Pohl: “You go first. I’ll be the crowd.”'], inspector: ['The inspector: “Nobody’s ever where they’re supposed to be.”'], cards: ['“Shh. He’s counting matches.”'], trum: ['The trumpeter: “I only know four tunes. Three of them are for getting up.”'], grey: ['“Is it far?”', '“Who’s driving?”', '“I had such a nice dream.”', '“Is there soup?”'] }, []);
  for (const [n, q] of Object.entries(S.parts)) if (n.startsWith('p_51_')) q.slim = true;
  /* what's about to fall has its name over it, wherever it is */ for (const q of Object.values(S.parts)) if (q.palm && !(q as { named?: boolean }).named && Object.keys(S.parts).find((k) => S.parts[k] === q)?.startsWith('p_51_')) { const was = q.spots?.bind(q); (q as { named?: boolean }).named = true; q.spots = (s) => [...(was?.(s) ?? []), ...M.rattles.filter((r) => r.st === 'go').map((r) => ({ p: V(X + r.u, r.y + 0.28, r.z), s: r === M.holding ? 'Held' : r.name }))]; }
  const step = S.step.bind(S); S.step = (dt, i) => { const on = M.on, y = S.you, bare = on && (!!S.part?.bare || !!M.job); if (on) { if (M.job || M.hop) { i.fire = false; i.jump = false; } if (M.hush && !M.job) { /* he goes on his toes by himself; in the noise of a tunnel he may hurry */ const s = M.loud > 0.5 ? 0.95 : M.slow_; i.mx *= s; i.my *= s; i.jump = false; } if (M.hop) { i.mx = i.my = 0; } if (bare) { i.fire = false; y.gun = 'hammer'; } }
    const hold = i.hold; if (on) S.hint = ''; step(dt, i); if (!on || S.dead) return; if (!bare && S.part && !S.part.bare && y.gun === 'hammer') y.gun = 'rifle'; if (!M.carry && !(M.station && DECKS.goose === 'you' && S.phase === 'p_51_platform')) y.full = false; M.step(dt * S.slow, !S.busy && !M.job && !S.lead, hold && !S.busy); if (S.offers.length && S.offer?.k !== 'part' && S.offer?.k !== 'hit') S.offer = { k: 'part', s: S.offers[0].s }; void V; void LEAVES; };
  return { M, nav }; }
export const under = ground;
