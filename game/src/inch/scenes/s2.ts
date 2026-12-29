import * as THREE from 'three';
import type { Use } from '../contract';
import type { MakeScene } from '../game';
import { alive, under, type Held } from '../moves/things';
import { SPOTS, WAYS, type Who } from '../map';
/* Oven Street hears that it is at war. Theo's voice is the way-finder */
export const make: MakeScene = (g) => {
  const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), maia = g.people.get('maia')!, calls = ['S2.theo.1', 'S2.theo.2', 'S2.theo.3', 'S2.theo.4', 'S2.theo.5']; let next = 1.5, leg = 1, loaf = false, band = false, n = 0, arm: Held | null = null, worn: THREE.Mesh | null = null; g.goal = 'Go to the workshop'; /* up the street, to where Theo calls: behind you there is only the house */ g.eye.yaw = 1.85; g.eye.snap(); g.people.get('leo')!.move('give');
  const near = (w: Who, r: number) => { const s = SPOTS.S2[w]!, p = g.you.pos; return Math.hypot(s.x - p.x, s.z - p.z) < r; }, talk = (id: Who, line: string, reach = 2.2): Use => { const s = SPOTS.S2[id]!; return { id, deed: 'TALK', at: V(s.x, 1.4, s.z), reach, on: () => !g.said.has(line) && g.quiet, act: () => g.talk(line) }; };
  const S = { over: false,
    step: (dt: number) => { const p = g.you.pos; next -= dt; g.sound.keep('bell', 0.4); g.sound.keep('town', 0.7); g.sound.keep('morning', 0.6); if (next <= 0 && g.quiet && n < calls.length) { g.talk(calls[n++]); next = 7; } if (near('ladder1', 6) && g.quiet) g.talk('S2.ladder1.1', 'S2.ladder2.1'); for (const w of ['guard1', 'guard2'] as const) if (near(w, 2.6)) g.talk(`S2.${w}.1`); for (const [w, q] of g.people) if (w !== 'you' && w !== 'maia') q.look(near(w, 5) ? V(p.x, 1.5, p.z) : null);
      if (Math.hypot(p.x - maia.pos.x, p.z - maia.pos.z) > 1.0) g.go('maia', p.x, p.z, 3.1, dt, 0.8); if (loaf && !arm) { const o = g.find('loaf')!; o.position.copy(g.you.hand('left')); o.position.y += 0.06; } if (p.z < -16.5) S.over = true; },
    uses: (): Use[] => ([talk('lina', 'S2.lina.1'), { id: 'loaf', deed: 'TAKE', at: V(13.3, 1, -6.2), reach: 2, on: () => !loaf && !g.said.has('S2.leo.1'), act: () => { loaf = true; const me = alive(g.you); if (me) arm = under(me, g.find('loaf')!, 'l'); g.talk('S2.leo.1'); g.people.get('leo')!.move('stand'); } }, talk('leo', 'S2.leo.2', 2), { id: 'armband_basket', deed: 'TAKE', at: V(32.4, 0.5, -2.5), reach: 2, on: () => !band, act: () => { band = true; /* it is round your arm now, over the coat */ const up = g.you.root.getObjectByName('upperarm_l'), low = g.you.root.getObjectByName('lowerarm_l'); if (up && low) { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.083, 0.08, 0.075, 28, 1, true), new THREE.MeshStandardMaterial({ color: 0x3f6a94, roughness: 0.85, side: THREE.DoubleSide })); m.position.copy(low.position).multiplyScalar(0.55); m.quaternion.setFromUnitVectors(V(0, 1, 0), low.position.clone().normalize()); up.add(m); worn = m; } g.talk('S2.armbands.1'); } }] as Use[]).filter((u) => u.id !== 'leo' || loaf),
    robot: (_dt: number, r: Parameters<ReturnType<MakeScene>['robot']>[1]) => { const w = WAYS.S2; if (leg < w.length && r.to(...w[leg], 0.6)) leg++; }, free: () => { arm?.end(); worn?.removeFromParent(); } };
  return S;
};
