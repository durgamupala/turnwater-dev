import * as THREE from 'three';
import { airOn } from '../../next/cine';
import { pile } from '../../foot/fight';
import { flat } from '../m1/kit';
import { AT, type Kit, type Mission, type Stage } from '../missions';
import type { Part } from '../part';
import type { Sim } from '../sim';
import { block, mesh, nothing, put, tone } from '../things';
/* The smallest whole mission, only to copy from: a field, crates, six men, two ways to win. Rules first, pictures after, both kept apart. */
const X = AT, COVER = [{ x: X + 6, z: -2, hx: 0.5, hz: 1.4, h: 1.05, k: 'crates' }, { x: X + 14, z: 3, hx: 0.5, hz: 1.4, h: 1.05, k: 'barrels' }, { x: X + 22, z: -3, hx: 0.5, hz: 1.4, h: 1.05, k: 'crates' }] as const, FLAG = { x: X + 30, z: 0 };
class Rules { taken = 0 }
const parts = (m: Rules, k: Kit): Record<string, Part> => ({
  p_0_field: {
    hurt: 0.6,
    /* start() puts everything back: whoever falls begins this part again */
    start(S: Sim) { m.taken = 0; S.foes = []; S.pals = []; Object.assign(S.you, { x: X, y: 0, z: 0, yaw: Math.PI / 2, pitch: 0, gun: 'rifle', ammo: 10 });
      for (let i = 0; i < 6; i++) { const f = S.foe('part', X + 34 + S.R() * 6, 0, (S.R() - 0.5) * 14, 'run'); f.spots = [[X + 15, 2.2], [X + 15, 3.8], [X + 23, -3.8], [X + 23, -2.2], [X + 28, 4], [X + 28, -5]]; S.spot(f); } S.say('Take the flag, or stop all six.'); },
    step(S, dt) { const y = S.you, left = S.foes.filter((f) => f.st !== 'dead' && f.st !== 'fly').length, near = Math.hypot(y.x - FLAG.x, y.z - FLAG.z) < 2; S.goal = { s: 'Take the flag', at: { x: FLAG.x, y: 1.4, z: FLAG.z } };
      m.taken = near ? m.taken + dt : 0; if (near) S.goal = { s: 'Hold it', at: null, n: m.taken, of: 3 }; if (m.taken > 3 || !left) k.done('The field is yours', left ? 'You took the flag under their eyes.' : 'Nobody was left to hold it.'); },
  },
});
export const mission: Mission = {
  n: 0, name: 'The example', first: 'p_0_field',
  async make(k) {
    const { S, world } = k, m = new Rules(), group = new THREE.Group(), st = world.stuff; Object.assign(S.parts, parts(m, k));
    const g = new THREE.PlaneGeometry(240, 240).rotateX(-Math.PI / 2).translate(X, 0, 0), uv = g.getAttribute('uv') as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 80, uv.getY(i) * 80); const land = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: st.grass, color: 0xa9b48e, roughness: 1 })); land.receiveShadow = true; airOn(land); group.add(land);
    /* every solid thing has an edge: what is drawn is also in solids */ COVER.forEach((c, i) => { S.solids.add({ x: c.x, z: c.z, turn: 0, hx: c.hx, hz: c.hz, y0: 0, y1: c.h }); const o = new THREE.Mesh(flat(pile({ x: c.x, z: c.z, hx: c.hx, hz: c.hz, y1: c.h, kind: c.k } as never, i + 5)), st.flat); o.castShadow = o.receiveShadow = true; group.add(o); });
    const f = nothing(); f.wood.push(tone(put(block(0.09, 3, 0.09, 1.1), FLAG.x, 1.5, FLAG.z), 0xb3a48f)); group.add(mesh(f, st, 'flag')); S.solids.add({ x: FLAG.x, z: FLAG.z, turn: 0, hx: 0.06, hz: 0.06, y0: 0, y1: 3 });
    const stage: Stage = { group, update() { /* pictures that follow the rules go here */ } }; return stage;
  },
};
