import { fewer } from '../fewer';
import type * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import { knock, latch, signs, tidy } from '../around';
import { near } from '../near';
import { plain } from '../plain';
import { lite } from '../lite';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { CHAT } from './chat';
import { B, DOC, ground, X } from './plan';
import { EIGHT } from './house';
import { FieldLook } from './look_field';
import { HouseLook } from './look_house';
import { DUSK, hour, type Hour, PlayLook, SKIES } from './look_play';
import { rules } from './rules';
/* Mission 29, White flags. plan.ts the bath house and the field as numbers, flow.ts how people find their way in it, house.ts what all parts share, field/calm/night/dawn.ts the ten parts, look_*.ts the pictures. */
export const mission: Mission = { n: 29, name: 'White flags', first: 'p_29_stretch', sky: DUSK,
  async make(k: Kit) { const { S, view, world, film } = k, { H, litter } = rules(S, k), house = new HouseLook(world.stuff), land = new FieldLook(world.stuff); await Promise.all([house.load(), land.load()]); const play = new PlayLook(k, H, house, land, litter), group = play.group; group.add(house.group, land.group); (window as never as { m29: unknown }).m29 = { H, litter, EIGHT, house, land, play };
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first, start = S.start.bind(S); let now: Hour = 'dusk'; S.start = (p) => { start(p); if (String(p).startsWith('p_29_')) { play.reset(); first()?.set(S.you.yaw, S.you.pitch); } };
    const L = await lite(group, { shade: true }); near(S, 'p_29_', CHAT, ['p_29_boiler', 'p_29_pairs']); signs(S, 'p_29_', []); /* fewer shells and attackers, houses safe */ fewer(S, 'p_29_', { own: ['', 'rush', 'bags'] }); plain(S, 29); tidy(S, 'p_29_', (f) => f.own === 'pair', false);
    const doc = knock(S, ['“Not now,” says Doctor Sund behind the door. “I have somebody’s hand in my hand.”', '“If you can knock, you can wait,” says Doctor Sund.', '“Is the water hot?” asks Doctor Sund. “No? Then why are you standing there?”']); /* the three big doors: in the quiet parts he opens and shuts them himself, in the others they say why not */ const QUIET = /wards|pairs|beam|end/, why = ['Barred. That’s how it stays tonight.', 'The bar holds. Somebody outside tries it too.', 'Not this door. Not now.']; let nth = 0; const big = Object.values(H.leaves).filter((l) => l.d.id !== 'doctor').map((l) => ({ l, go: () => { if (QUIET.test(S.phase)) { if (H.beds.some((b) => b.at === l.d.id)) { S.say('The bed stands in the way.'); return; } const y = S.you; if (!l.shut && (S.pals.some((f) => Math.hypot(f.x - l.d.x, f.z - l.d.z) < 1.3) || Math.hypot(y.x - l.d.x, y.z - l.d.z) < 0.6)) return; l.bar = false; H.shut(l, !l.shut); S.ev.push({ k: 'sound', s: 'creak', n: 0.7 }); } else S.say(why[nth++ % 3]); } })); latch(S, 'p_29_', () => [...big.map(({ l, go }) => ({ x: l.d.x, y: B, z: l.d.z, s: QUIET.test(S.phase) ? (l.shut ? 'OPEN' : 'SHUT') : l.shut ? 'OPEN' : '', go })), { x: X + DOC, y: B, z: 0, r: 1.5, s: H.leaves.doctor.shut ? 'KNOCK' : '', go: doc }]);
    const stage: Stage = { group, ground, light: (f) => { now = 'dusk'; play.light(f, now); }, leave: () => play.leave(), update(dt) { const f = first(); if (!f) return; if (H.turnTo !== null) { f.set(H.turnTo, H.pitchTo); H.turnTo = null; H.pitchTo = 0; } if (!S.phase.startsWith('p_29_')) return; const h = hour(S.phase); if (h !== now) { now = h; OUTDOORS.S6 = SKIES[h]; film.set('S6'); setMood(film); play.light(film, h); } play.update(dt * S.slow); L.update(f.cam.position); } }; void view; return stage; } };
