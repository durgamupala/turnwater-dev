import { fewer } from '../fewer';
import type * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { latch, signs, tidy } from '../around';
import { near } from '../near';
import { plain } from '../plain';
import { lite } from '../lite';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { CHAT } from './chat';
import { GATES, ground } from './plan';
import { hour, type Hour, MORNING, PlayLook, SKIES } from './look_play';
import { TownLook } from './look_town';
import { rules } from './rules';
/* Mission 36, The best shot. plan.ts the glass town as numbers, flow.ts how people find their way, town.ts what all parts share, duel.ts and after.ts the ten parts, plumb.ts the third shooter, look_*.ts the pictures. */
export const mission: Mission = { n: 36, name: 'The best shot', first: 'p_36_table', sky: MORNING,
  async make(k: Kit) { const { S, world, film } = k, { T, B } = rules(S, k), town = new TownLook(world.stuff); await town.load(); const play = new PlayLook(k, T, B, town), group = play.group; group.add(town.group); (window as never as { m36: unknown }).m36 = { T, B, town, play };
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first, start = S.start.bind(S); let now: Hour = 'morning'; S.start = (p) => { start(p); if (String(p).startsWith('p_36_')) { play.reset(); first()?.set(S.you.yaw, S.you.pitch); } };
    const L = await lite(group, { shade: true }); near(S, 'p_36_', CHAT, ['p_36_table', 'p_36_street', 'p_36_sand', 'p_36_mirrors', 'p_36_swap', 'p_36_noon', 'p_36_raid', 'p_36_garden', 'p_36_last']); signs(S, 'p_36_', []); /* fewer shells and attackers, houses safe */ fewer(S, 'p_36_', { own: ['', 'rush'] }); plain(S, 36); tidy(S, 'p_36_', (f) => f.own === 'her' && f.side === 0, false);
    const why = ['Barred from the other side.', 'The bars don’t move. Not now.', 'Shut. There’s another way.']; let nth = 0; latch(S, 'p_36_', () => GATES.map((g) => ({ x: g.x, y: 0, z: g.z, r: 1.9, s: g.shut ? 'OPEN' : '', go: () => { S.ev.push({ k: 'sound', s: 'metal', n: 0.6 }); S.say(why[nth++ % 3]); } })));
    const stage: Stage = { group, ground, light: (f) => { now = 'morning'; play.light(f, now); }, leave: () => { T.back(); play.leave(); }, update(dt) { const f = first(); if (!f) return; if (T.turnTo !== null) { f.set(T.turnTo, T.pitchTo); T.turnTo = null; T.pitchTo = 0; } if (!S.phase.startsWith('p_36_')) return; const h = T.again ? 'evening' : hour(S.phase); if (h !== now) { now = h; OUTDOORS.S6 = SKIES[h]; film.set('S6'); setMood(film); play.light(film, h); } play.update(dt * S.slow); L.update(f.cam.position); } }; return stage; } };
