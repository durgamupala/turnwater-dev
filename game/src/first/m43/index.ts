import { fewer } from '../fewer';
import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { seen } from '../cull';
import { latch, signs, tidy } from '../around';
import { lite } from '../lite';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { near } from '../near';
import { plain } from '../plain';
import { stalls } from '../stall';
import { CHAT } from './chat';
import { HillLook, SKIES } from './look_hill';
import { WarLook } from './look_war';
import { PlayLook } from './look_play';
import { ShipLook } from './look_ship';
import { BACK, ground, TOP, X } from './plan';
import { rules } from './rules';
/* Mission 43, Landships at the hill. plan.ts the hill as numbers, landship.ts one landship, hill.ts what all parts share, wave.ts one wave, day1/day2/day3.ts the eleven parts, look_*.ts the pictures. */
export const mission: Mission = { n: 43, name: 'Landships at the hill', first: 'p_43_fog', sky: SKIES.fog,
  async make(k: Kit) { const { S, world, film } = k, { H, shops } = rules(S, k), hill = new HillLook(world.stuff); await hill.load(); const ships = new ShipLook(H, hill.stock), play = new PlayLook(k, H, hill.stock), war = new WarLook(k, H, hill.stock); ships.load(); play.load(); const group = new THREE.Group(); group.name = 'm43'; group.add(hill.group, ships.group, play.group, war.group); stalls(group, world.stuff, S.solids, shops, 0.84, 1.15, -0.34, 2.25); (window as never as { m43: unknown }).m43 = { H, hill, ships, play };
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first, start = S.start.bind(S); let now = 'fog'; S.start = (p) => { start(p); if (String(p).startsWith('p_43_')) first()?.set(S.you.yaw, S.you.pitch); };
    const L = await lite(hill.still, { shade: true }); near(S, 'p_43_', CHAT, ['p_43_one', 'p_43_two', 'p_43_gun', 'p_43_four', 'p_43_drive']); signs(S, 'p_43_', []); /* fewer shells and attackers, houses safe */ fewer(S, 'p_43_', { own: ['', 'rush', 'foot'] }); plain(S, 43); tidy(S, 'p_43_', (f) => f.side === 0 && f.own !== 'crew' && !f.mind, false);
    let nth = 0; const back = ['The gate’s barred. Nobody goes home before he’s finished with us.', 'Shut. The hill is that way.', 'Not now. They’re coming from the other side.']; latch(S, 'p_43_', () => [{ x: X - SIDEGATE, y: TOP, z: BACK + 0.6, r: 1.8, s: 'OPEN', go: () => { S.ev.push({ k: 'sound', s: 'wood', n: 0.5 }); S.say(back[nth++ % 3]); } }]);
    const stage: Stage = { group, ground: (x, z) => (H.inside ? 0 : ground(x, z)), light: (f) => { seen(hill.group); seen(ships.group); now = H.sky; play.light(f, H.sky); }, leave: () => play.leave(), update(dt) { const f = first(); if (!f) return; if (H.turnTo !== null) { f.set(H.turnTo, H.pitchTo); H.turnTo = null; H.pitchTo = 0; } if (!H.on) return; if (H.sky !== now) { now = H.sky; OUTDOORS.S6 = SKIES[H.sky]; film.set('S6'); setMood(film); play.light(film, H.sky); } hill.group.visible = !H.inside; const w = dt * S.slow; hill.update(w, H.works); ships.update(w, f.cam); play.update(w, f.cam); war.update(w, H.sky, { inside: H.inside, plan: S.phase === 'p_43_plan' }); L.update(f.cam.position); } }; return stage; } };
const SIDEGATE = 58 - 4.1 - 7 * 8.3;
