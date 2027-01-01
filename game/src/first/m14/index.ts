import { fewer } from '../fewer';
import { plain } from '../plain';
import { near } from '../near';
import { lite } from '../lite';
import { knock, latch, signs, tidy } from '../around';
import { CHAT } from './chat';
import type { Kit, Mission } from '../missions';
import { LateLook } from '../late/look_late';
import { Inn } from './inn';
import { HouseLook } from './look_house';
import { NIGHT, PlayLook } from './look_play';
import { early } from './one';
import { floorY, ground } from './plan';
import { end } from './three';
import { late } from './two';
/* Mission 14, The inn on the salt road. plan.ts is the house as numbers, flow.ts the way through its four floors, inn.ts what all parts share, one/two/three.ts the night in order, look_*.ts the pictures, ../late/ the people from the fog. */
export const mission: Mission = { n: 14, name: 'The inn on the salt road', thanks: 'Movements of the Late: 100STYLE by Ian Mason, Sebastian Starke and Taku Komura, CC BY 4.0', first: 'p_14_road', sky: NIGHT, async make(k: Kit) {
  const T = new Inn(k.S, k), L = new HouseLook(k.world.stuff); await L.load(); T.put(); const look = new LateLook(k.view, T.late), play = new PlayLook(T, L, k); L.group.add(look.group); k.view.looks.push(look); Object.assign(k.S.parts, early(T), late(T), end(T)); (window as unknown as { m14: unknown }).m14 = T;
  /* a new part begins: he looks where it wants him to */ const S = k.S, start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_14_')) (window as unknown as { first?: { set(yaw: number, pitch: number): void } }).first?.set(S.you.yaw, S.you.pitch); };
  return { group: L.group, ground, light: (f) => play.light(f), update: (dt) => play.update(dt), leave: () => play.leave() };
} };
/* people by the way, names over the signs, doors that answer */ { const make = mission.make.bind(mission); mission.make = async (k: Kit) => { const o = await make(k), S = k.S; const light = await lite(o.group, { shade: true }), up = o.update; o.update = (dt: number) => { up?.call(o, dt); const c = (window as never as { first?: { cam: { position: never } } }).first?.cam; if (c) light.update(c.position); }; near(S, 'p_14_', CHAT, ['p_14_wet', 'p_14_down']); tidy(S, 'p_14_', () => /bells|salt|hold|down|dawn/.test(S.phase), false); /* fewer shells and attackers, houses safe */ fewer(S, 'p_14_', { own: ['', 'yard'] }); plain(S, 14); signs(S, 'p_14_', [[/doors|Inside/, 'Front door'], [/bell rang/, 'It shakes'], [/bells/, 'The bells'], [/stairs|floor more/, 'Stairs'], [/Fetch/, 'Guests'], [/innkeeper|him|lantern|Go to/, 'Innkeeper'], [/winch/, 'The winch'], [/sack/, 'Salt']]); const T = (window as unknown as { m14: Inn }).m14, guest = knock(S, ['“Who’s there?” somebody asks. “No. Don’t tell me.”', '“We’re full!” somebody calls.', '“Knock twice if you’re alive.” Good enough.']), out = knock(S, ['Something knocks back.', 'Not with them out there.']);
    latch(S, 'p_14_', () => [...Object.values(T.doors).map((d) => ({ x: d.d.x, y: floorY(d.d.k), z: d.d.z, r: 1.5, s: d.shut ? (S.phase === 'p_14_lift' ? 'KNOCK' : 'OPEN DOOR') : 'SHUT DOOR', go: () => { if (d.shut && S.phase === 'p_14_lift') return guest(); if (T.slide(d, !d.shut)) S.ev.push({ k: 'sound', s: 'door', n: 0.8 }); else S.say('Somebody stands in the door.'); } })), ...['0s1', '0n2'].map((id) => { const l = T.leaves[id]; return { x: l.g.x, y: floorY(0), z: l.g.z, s: l.up ? 'KNOCK' : '', go: out }; })]); return o; }; }
