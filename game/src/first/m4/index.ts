import { plain } from '../plain';
import type * as THREE from 'three';
import { lean } from '../few';
import { through } from '../through';
import { stalls } from '../stall';
import { near } from '../near';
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
  const W = new School(k.S, k), L = new SchoolLook(k.world.stuff); await L.load(); for (const t of L.trunks) k.S.solids.add({ x: t.x, z: t.z, turn: 0, hx: 0.28, hz: 0.28, round: 0.28, y0: -0.2, y1: 5, id: 'gate_tree' }); W.put(); stalls(L.group, k.world.stuff, k.S.solids, W.shops.list, 0.79, 0.95, -0.34, 2.1); near(k.S, 'p_4_', { safe: ['“Is it morning yet?” Not yet.', '“I counted them from the window. Then I stopped counting.”', '“My coat’s still in the cloakroom. It can stay there.”', '“They don’t look angry, do they? Just late.”', '“I’ve never been so glad to be in school.”'], teacher: ['“In this building nobody runs,” says the teacher. And then: “Well. Today.”', '“I’ve got the register. Everybody’s here. Everybody stays here.”', '“I marked forty tests by candle last night. This is better.”'], yard: ['“Inside, quick! The door’s heavier than it looks.”', '“Something’s moving behind the wall. Something slow.”'], sami: ['Sami: “I’m not scared. My knees are. That’s different.”', 'Sami: “If you go out again, take a board.”'], luz: ['Luz: “I bake at four. I’m used to dark.”', 'Luz: “Somebody’s got to bring flour up here tomorrow.”'], '': ['“Stay by the stove. They don’t like warm.”', '“Did you hear that? No? Good.”'] }); const late = new LateLook(k.view, W.late), play = new PlayLook(W, L, k); play.roof = new RoofLook(L, W, k); play.drip = (p, n, r, v) => late.spray(p, n, r, v); L.group.add(late.group); k.view.looks.push(late, new ManyLook(k.view, W)); Object.assign(k.S.parts, W.parts()); (window as unknown as { m4: unknown }).m4 = { W, L, play };
  through(k.S, 'p_4_', () => !!W.arms || k.S.you.full);
  plain(k.S, 4); return lean(L.group, { group: L.group, ground, light: (f) => play.light(f), update: (dt) => play.update(dt), leave: () => W.roof.open(false) }, () => (window as never as { first?: { cam: THREE.PerspectiveCamera } }).first?.cam, { film: { scene: k.scene, sun: k.film.sun } });
} };
