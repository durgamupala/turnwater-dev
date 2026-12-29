import * as THREE from 'three';
import type { Use } from '../contract';
import type { MakeScene, MakeSceneSlow } from '../game';
import { alive, under, type Held } from '../moves/things';
import { WAYS } from '../map';
import { Town } from '../town';
import { worn } from '../town/things';
import { DOORS, FACE } from '../things/doors';
/* Oven Street hears that it is at war. Twenty neighbours are at it (town/), the bell does not stop, and Theo's voice from the workshop is the way-finder */
export const make: MakeSceneSlow = async (g) => {
  let pace = 0;
  const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), maia = g.people.get('maia')!, town = await Town.load(g), leo = town.groups.get('leo')!, bands = town.groups.get('armbands')!, who = (w: string) => town.people.get(w)!;
  const calls = ['S2.theo.1', 'S2.theo.2', 'S2.theo.6', 'S2.theo.3', 'S2.theo.7', 'S2.theo.4', 'S2.theo.5'], bell = V(80, 24, 3.6); let next = 1.5, leg = 1, n = 0, rung = false, loaf = false, band = false, offered = false, away = 0, arm: Held | null = null, armband: THREE.Object3D | null = null, dog = 4, from: { p: THREE.Vector3; q: THREE.Quaternion; k: number } | null = null; g.goal = 'Go to the workshop'; /* up the street, to where Theo calls: behind you there is only the house */ g.eye.yaw = 1.85; g.eye.snap();
  const dist = (w: string) => { const s = who(w).pos, p = g.you.pos; return Math.hypot(s.x - p.x, s.z - p.z); }, near = (w: string, r: number) => dist(w) < r, talk = (id: string, line: string, on: () => boolean = () => true, reach = 2.2): Use => ({ id, deed: 'TALK', at: V(who(id).pos.x, 1.4, who(id).pos.z), reach, on: () => !g.said.has(line) && g.quiet && on(), act: () => g.talk(line) });
  const /** these two stand open for the bedding */ ajar = new Set(['door_n4', 'door_s3b']);
  { const up = g.you.root.getObjectByName('upperarm_l'), low = g.you.root.getObjectByName('lowerarm_l'); if (up && low) { armband = worn('armband', g.you.root, up as THREE.Bone, low); armband.visible = false; } }
  const bread = leo.things.get('loaf')!, gift = bands.things.get('band_2')!;
  const S = { over: false, things: () => [...town.groups.values()].flatMap((G) => G.loose()),
    step: (dt: number) => {
      const p = g.you.pos; town.step(dt, [g.you, maia]); g.sound.keep('bell', 1, bell); g.sound.keep('town', 0.7); /* from the brothers' yard */ g.sound.keep('hammer', 0.6, V(61, 1.2, -29)); g.sound.keep('morning', 0.6); g.sound.keep('crowd', 0.35, V(42, 1.5, 3));
      /* Theo calls until you are there: every seven seconds, and never over somebody who talks to you */ next -= dt; if (next <= 0 && g.quiet) { g.say(calls[n++ % calls.length]); next = 7 + (n % 3); }
      dog -= dt; if (dog <= 0) { g.sound.play('dog', V(27.6, 0.6, -5), 0.8); dog = 6 + ((n * 7) % 5); }
      if (near('ladder1', 6) && g.quiet) { if (!rung) { rung = true; g.sound.play('ladder', V(42.2, 1.2, 4.9)); } g.talk('S2.ladder1.1', 'S2.ladder2.1'); } for (const w of ['guard1', 'guard2']) if (near(w, 2.8)) g.talk(`S2.${w}.1`);
      /* the man with the basket gives one to the woman when you can see it, then he holds one out to you */ if (bands.act === 'base' && dist('armbands') < 11) bands.play('hand', 'after', 0.8); /* he does so again as long as you stand there */ if (bands.act === 'after' && !band && bands.t > (offered ? 5 : 0) && dist('armbands') < 3.4 && who('armbands').pos.x - p.x > -1) { offered = true; bands.play('you', 'after', 0.8); } if (offered && !band && dist('armbands') > 3.6 && bands.act === 'after') { away += dt; if (away > 0.2 && dist('armbands') < 7) g.talk('S2.armbands.2'); }
      { const mx = maia.pos.x - p.x, mz = maia.pos.z - p.z, d = Math.hypot(mx, mz) || 1; /* she gets going and slows down as a child does, and keeps up with you in even steps: at one speed or none she stuttered behind you */ const wish = d > (pace > 0.3 ? 1.0 : 1.15) ? Math.min(3.3, Math.max(0.6, (d - 0.8) * 3.6)) : 0; pace += Math.max(-dt * 7, Math.min(dt * 4.5, wish - pace)); if (pace > 0.05 && d > 0.95) g.go('maia', p.x, p.z, pace, dt, 0.95); else if (d < 0.85) { /* you come her way: she steps back before you touch */ const s = Math.min(0.85 - d, dt * 2.6); g.room('maia', -9); g.solids.move(maia.pos, 0.27, mx / d * s, mz / d * s); } g.room('maia', 0.32); } if (from) from.k = Math.min(1, from.k + dt / 0.6); if (loaf && !arm) { bread.position.copy(g.you.hand('left')); bread.position.y += 0.06; } if (p.z < -16.5) S.over = true;
    },
    uses: (): Use[] => [talk('lina', 'S2.lina.1'),
      { id: 'loaf', deed: 'TAKE', at: V(15.2, 1.05, -5.75), reach: 2, root: bread, on: () => !loaf && leo.act === 'base', act: () => { loaf = true; bread.userData.gone = true; from = { p: bread.position.clone(), q: bread.quaternion.clone(), k: 0 }; const me = alive(g.you); leo.play('given', 'after', 0.35); if (me) { arm = under(me, bread, 'l'); const put = me.over; me.over = () => { put?.(); if (from && from.k < 1) { const e = from.k * from.k * (3 - 2 * from.k); bread.position.lerpVectors(from.p, bread.position, e); bread.quaternion.copy(from.q.clone().slerp(bread.quaternion, e)); bread.updateMatrixWorld(true); } }; } g.talk('S2.leo.1'); } },
      { ...talk('leo', 'S2.leo.2', () => loaf && leo.act === 'after'), act: () => { leo.play('one', 'after', 0.3); g.talk('S2.leo.2'); } },
      { id: 'armband_basket', deed: 'TAKE', at: V(32.4, 0.9, -2.3), reach: 2.2, root: armband ?? undefined, /* out of his hand, or out of the basket yourself */ on: () => !band && (bands.act === 'base' || bands.act === 'after' || bands.act === 'you' && bands.t > 3 && bands.t < 6.2), act: () => { band = true; gift.userData.gone = true; gift.visible = false; /* it is round your arm now, over the coat */ if (armband) armband.visible = true; g.talk('S2.armbands.1'); } }, ...DOORS.filter((d) => !ajar.has(d.id)).map((d): Use => ({ id: d.id, deed: 'OPEN', at: V(d.x, 1.1, d.side * (FACE + d.back)), reach: 1.5, on: () => !ajar.has(d.id), act: () => { ajar.add(d.id); g.open(d.id, true); g.sound.play('door_shut', V(d.x, 1, d.side * FACE), 0.35); } }))] as Use[],
    robot: (_dt: number, r: Parameters<ReturnType<MakeScene>['robot']>[1]) => { const w = WAYS.S2; if (leg < w.length && r.to(...w[leg], 0.6)) leg++; }, free: () => { arm?.end(); armband?.removeFromParent(); (armband as THREE.Mesh | null)?.geometry.dispose(); town.free(); } };
  return S;
};
