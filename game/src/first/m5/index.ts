import { orders } from '../orders';
import type { Kit, Mission, Stage } from '../missions';
import { Look } from './look';
import { Plan } from './plan';
import { M5, parts } from './rules';
import { things } from './things';
/* Mission 5, "Under the wells". Rules: ground.ts (earth, dams, water), folk.ts (your people and the Late), rules.ts (the four parts). Picture: look*.ts. The map: plan.ts. */
export const mission: Mission = { n: 5, name: 'Under the wells', first: 'p_5_down', async make(k: Kit): Promise<Stage> { orders(k.S, 5); const W = new M5(), S = k.S, look = new Look(W, S, k.view, k.world, k.scene), plan = new Plan(W, S); Object.assign(S.parts, parts(W, S, k.done, () => look.place())); things(S, W); W.roof = (x, z) => look.earth.roof(x, z); Object.assign(window, { m5: { W, look, plan } }); return { group: look.group, update: (dt) => { look.update(dt); plan.update(dt); }, ground: (x, z) => (W.g ? W.g.floor(x, z) : 0), light: (f) => look.light(f) }; } };
