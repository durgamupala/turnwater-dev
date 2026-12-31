import type * as THREE from 'three';
import { hookAir } from '../../next/cine';
import type { Kit, Mission } from '../missions';
import { LateLook } from '../late/look_late';
import { Inn } from './inn';
import { HouseLook } from './look_house';
import { NIGHT, PlayLook } from './look_play';
import { early } from './one';
import { ground } from './plan';
import { end } from './three';
import { late } from './two';
/* Mission 14, The inn on the salt road. plan.ts is the house as numbers, flow.ts the way through its four floors, inn.ts what all parts share, one/two/three.ts the night in order, look_*.ts the pictures, ../late/ the people from the fog. */
export const mission: Mission = { n: 14, name: 'The inn on the salt road', thanks: 'Movements of the Late: 100STYLE by Ian Mason, Sebastian Starke and Taku Komura, CC BY 4.0', first: 'p_14_road', sky: NIGHT, async make(k: Kit) {
  const T = new Inn(k.S, k), L = new HouseLook(k.world.stuff); await L.load(); T.put(); const look = new LateLook(k.view, T.late), play = new PlayLook(T, L, k); L.group.add(look.group); k.view.looks.push(look); Object.assign(k.S.parts, early(T), late(T), end(T)); (window as unknown as { m14: unknown }).m14 = T;
  /* a new part begins: he looks where it wants him to */ const S = k.S, start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_14_')) (window as unknown as { first?: { set(yaw: number, pitch: number): void } }).first?.set(S.you.yaw, S.you.pitch); };
  /* the people keep the air they were first drawn in: these stand in the same air as the house */ k.view.crowd.group.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.Material | undefined; if (m && !m.userData.air) { hookAir(m); m.needsUpdate = true; } });
  return { group: L.group, ground, light: (f) => play.light(f), update: (dt) => play.update(dt), leave: () => play.leave() };
} };
