import type { Kit, Mission } from '../missions';
import { LateLook } from '../late/look_late';
import { ground, X } from './plan';
import { NIGHT, PlayLook } from './look_play';
import { RoofLook } from './look_roof';
import { SchoolLook } from './look_school';
import { ManyLook } from './look_many';
import { School } from './rules';
export { ground, X };
/* Mission 4, The Late: plan.ts is the school as numbers, rules.ts what happens in it, look_*.ts how it is seen, ../late/ the people themselves. */
export const mission: Mission = { n: 4, name: 'The Late', thanks: 'Movements of the Late: 100STYLE by Ian Mason, Sebastian Starke and Taku Komura, CC BY 4.0', first: 'p_4_yard', sky: NIGHT, async make(k: Kit) {
  const W = new School(k.S, k), L = new SchoolLook(k.world.stuff); await L.load(); W.put(); const late = new LateLook(k.view, W.late), play = new PlayLook(W, L, k); play.roof = new RoofLook(L, W, k); play.drip = (p, n, r, v) => late.spray(p, n, r, v); L.group.add(late.group); k.view.looks.push(late, new ManyLook(k.view, W)); Object.assign(k.S.parts, W.parts()); (window as unknown as { m4: unknown }).m4 = { W, L, play };
  return { group: L.group, ground, light: (f) => play.light(f), update: (dt) => play.update(dt), leave: () => W.roof.open(false) };
} };
