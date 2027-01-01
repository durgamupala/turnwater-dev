import { near } from '../near';
import { Blade } from '../m18/blade';
import { apart } from '../m2/apart';
import { Nav, walkers } from '../m2/nav';
import type { Kit } from '../missions';
import type { Sim } from '../sim';
import { below } from './below';
import { last } from './last';
import { BOX } from './plan';
import { hyp, Robbed, V } from './state';
import { street } from './street';
/** everything of mission 19 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  near(S, 'p_19_', { cousin: ['“He took my brother for a debt of two hens.”', '“I smell rain. Real rain. Get me up there.”'], mate: ['“The whole street stands on this, and nobody ever looked.”', '“Lances. On our street. What’s next, a dragon?”', '“I’ve got a cabbage cellar. I had no idea it had a door at the back.”', '“If I get out of here, I’ll never complain about the stairs again.”'], old: ['“I rode with him for nine years. He never once asked my name.”', '“My sword’s blunt. My patience went first.”', '“Yesterday I owned a goat. Today I’m in a cabbage cellar.”'] });
  const M = new Robbed(S), B = new Blade(M), flat = { y: (x: number, z: number) => S.solids.ground(x, z), steep: () => [0, 0] as [number, number] }, up = new Nav(S.solids, flat, [-7.5, 69, -5.9, 5.9]), low = new Nav(S.solids, flat, BOX), move = S.solids.move.bind(S.solids);
  S.solids.move = (p, r, dx, dz, tall) => ((p as unknown) === S.you && M.H.fixed ? false : move(p, r, dx, dz, tall)); walkers(S, low);
  { /* in the street round corners too, but only while this mission is on */ const go = S.go.bind(S); S.go = (f, x, z, dt, slide = false) => { if (!M.on || f.x > 1100 || Math.abs(f.z) > 5.8 || hyp(x - f.x, z - f.z) < 1.3) return go(f, x, z, dt, slide); const [a, b] = up.next(f, x, z, S.t); return go(f, a, b, dt, true) && a === x && b === z; }; }
  const like = Object.create(S, { phase: { get: () => 'p_2_like' } }) as Sim; let told = -99;
  const step = S.step.bind(S); S.step = (dt, i) => { const on = M.on; if (on && M.H.fixed) i.jump = false; if (on && M.wear === 'plate' && !M.H.fixed) { i.mx *= 0.8; i.my *= 0.8; } step(dt, i); if (!on) return; if (M.H.fixed && S.offer?.k === 'hit') S.offer = null; const y = S.you, d = dt * S.slow; M.step(d); if (M.place === 'cellar') B.step(d, i); if (M.arms !== 'rifle' && !M.H.fixed) y.gun = 'hammer';
    if (M.place === 'street' && !M.H.fixed) { /* the gap lets nobody in on foot; the far end is where the town goes on */ const a = -3.4 - y.x; if (a > 0 && y.y < 3) { S.solids.move(y, 0.3, Math.min(9, 1.5 + a * 5) * dt, 0); if (S.t - told > 9 || S.t < told) { told = S.t; S.say('The gap leans against you like a cow. Not on foot, and not today.'); } } if (y.x > 67) y.x = 67; }
    /* nobody lies about for long: he gets up without his helmet and has had enough */ for (const f of S.foes) { if (f.st !== 'dead' || f.side !== 1 || f.own === 'lord' || f.t < 4 + (f.id % 7) * 0.7 || f.y < -10) continue; f.st = 'run'; f.t = 0; f.own = 'gone'; f.side = 0; f.hp = 1e9; f.takes = undefined; f.clip = 'Kneel'; f.y = S.solids.ground(f.x, f.z); let t = 1 + (f.id % 3) * 0.3; const down = M.place === 'cellar'; f.mind = (_f, d) => { t -= d; f.st = 'yield'; if (t > 0) { f.clip = 'Kneel'; return true; } f.s = 3.4 + (f.id % 4) * 0.3; f.clip = 'RunC'; const to = down ? S.phase === 'p_19_hall' || S.phase === 'p_19_lord' ? [2055.5, 0] : [2027, 0] : [-6, 2]; S.go(f, to[0], to[1], d, true); f.y = S.solids.ground(f.x, f.z); if (hyp(f.x - to[0], f.z - to[1]) < 1.6 || t < -14) f.y = -90; return true; }; }
    if (S.foes.some((f) => f.own === 'gone' && f.y < -80)) S.foes = S.foes.filter((f) => f.own !== 'gone' || f.y > -80); apart(like, M.H); for (const f of S.foes) if (f.own === 'cousin' && f.y < -80) f.x = 2500; void V; };
  const parts = { ...street(M, B, up), ...below(M, B), ...last(M, B, k, up) }, FREE = ['far', 'x', 'mark', 'top', 'hp', 'stick', 'duck', 'stop', 'use', 'pz'], GUN = [...FREE, 'fire'], DEEP = FREE.filter((q) => !['far', 'stop'].includes(q)); for (const p of Object.values(parts)) if (!('ui' in p)) Object.defineProperty(p, 'ui', { get: () => (M.arms === 'rifle' ? GUN : M.place === 'cellar' ? DEEP : FREE) }); Object.assign(S.parts, parts); return { M, B, up, low };
}
