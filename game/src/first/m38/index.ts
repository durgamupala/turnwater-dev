import { fewer } from '../fewer';
import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { latch, signs, tidy } from '../around';
import { near } from '../near';
import { plain } from '../plain';
import { lite } from '../lite';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { CHAT } from './chat';
import { DAY, NIGHT, PlayLook, SKIES } from './look_play';
import { DECKS, DOORS, ground, reed, X } from './plan';
import { rules } from './rules';
import { ShipLook } from './look_ship';
/* Mission 38, The prison ship. plan.ts the ship as numbers, flow.ts how people find their way, folk.ts two hundred prisoners, ship.ts what all parts share, reeds/cells/rise/river/captains.ts more.ts the fourteen parts, look_*.ts the pictures. */
export const mission: Mission = { n: 38, name: 'The prison ship', first: 'p_38_reeds', sky: NIGHT,
  async make(k: Kit) { const { S, world, film } = k, { T } = rules(S, k), ship = new ShipLook(world.stuff); await ship.load(); const play = new PlayLook(k, T, ship); await play.load(); const group = new THREE.Group(); group.name = 'm38'; group.add(ship.group, play.group); (window as never as { m38: unknown }).m38 = { T, ship, play }; (window as never as { reed: unknown }).reed = reed;
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first, start = S.start.bind(S); let now: keyof typeof SKIES = 'night'; S.start = (p) => { start(p); if (String(p).startsWith('p_38_')) { play.reset(); first()?.set(S.you.yaw, S.you.pitch); } };
    const L = await lite(ship.group, { shade: true }); near(S, 'p_38_', CHAT, ['p_38_reeds', 'p_38_rise', 'p_38_deck', 'p_38_sally', 'p_38_fog', 'p_38_row', 'p_38_chain', 'p_38_leak', 'p_38_guns', 'p_38_nets', 'p_38_planks']); signs(S, 'p_38_', []); /* fewer shells and attackers, houses safe */ fewer(S, 'p_38_', { own: ['', 'rush'] }); plain(S, 38); tidy(S, 'p_38_', (f) => f.side === 0 && f.own !== 'boat' && f.y > 1 && Math.abs(f.z) < 7, false);
    const why = ['Barred from the other side.', 'It doesn’t move. Not now.', 'Shut. There’s another way.']; let nth = 0; const sh = (id: string) => { S.ev.push({ k: 'sound', s: 'wood', n: 0.5 }); S.say(why[nth++ % 3]); void id; };
    latch(S, 'p_38_', () => [...DOORS.map((d) => ({ x: X + d.a, y: DECKS[d.lv], z: (d.z0 + d.z1) / 2, r: 1.7, s: T.doors[d.id].open ? '' : 'OPEN', go: () => { if (T.doors[d.id].bar) sh(d.id); else T.door(d.id, true); } })), { x: X + 2, y: DECKS[1], z: 6.1, r: 1.6, s: T.doors.bread.open ? '' : 'OPEN', go: () => S.say('The bread door. It’s barred from outside, and there’s only water behind it.') }, { x: X - 1.5, y: DECKS[2], z: 4.6, r: 1.5, s: 'OPEN', go: () => S.say('The guards’ shed. Full of oilskins, and locked.') }]);
    const stage: Stage = { group, ground, light: (f) => { now = T.hour; play.light(f, now); }, leave: () => { play.leave(); }, update(dt) { const f = first(); if (!f) return; if (T.turnTo !== null) { f.set(T.turnTo, T.pitchTo); T.turnTo = null; T.pitchTo = 0; } if (!S.phase.startsWith('p_38_')) return; if (T.hour !== now) { now = T.hour; OUTDOORS.S6 = SKIES[now]; film.set('S6'); setMood(film); play.light(film, now); } play.update(dt * S.slow, f.cam); L.update(f.cam.position); } }; void DAY; return stage; } };
