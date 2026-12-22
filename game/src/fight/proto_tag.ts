// PROTOTYPE (ideas thread, echo_social): TAG. A friend played this fight before you and sent it on: their run plays in
// yours, wave by wave, as a jade Echo fighting its own fight somewhere in the firelight. TAG (one button, 5 s cooldown)
// swaps you: you are where your friend stood, and the rest of their recorded fight carries on from the spot you left,
// so the Hollow that were winding up on you swing at air while your friend's swings land in the crowd you were in.
// It is a tag-team over a link: each of you plays alone, and the run you send on carries both.
//   hook wanted in fight.ts: none for the swap (pos and the echo's poses are public enough); a TAG button in buildHud().
import * as THREE from 'three';
import { kick } from '../juice';
import { valleyArena, type Arena } from './arena';
import { fx, type FightChapter } from './fight';
import { friendEcho, type FriendRun } from './proto_friend';

export const TAG_CD = 5;
const ARRIVE = Number(new URLSearchParams(location.search).get('arrive') ?? 1.2);   // seconds the Hollow round your friend stay frozen when you tag in (0 = v1)

export function tagArena(terrain: Parameters<typeof valleyArena>[0], friend: FriendRun): Arena & { stats: Record<string, number>; tag(f: FightChapter): boolean; ready(f: FightChapter): boolean; ghost(): THREE.Vector3 | null } {
  const V = valleyArena(terrain), name = friend.name.toUpperCase();
  let ghost: ReturnType<typeof friendEcho> | null = null, cd = 0;
  const stats = { tags: 0, dodgedByTag: 0, chilled: 0 };
  const alive = (f: FightChapter) => !!ghost && ghost.i < ghost.poses.length - 1 && ghost.unit.u.uCut.value < 0.5 && f.dying < 0 && !f.isRewinding;
  const A = {
    ...V, id: 'proto_tag', stats,
    hud: (f: FightChapter) => `WAVE ${f.wave} OF ${V.waves.length}  \u00b7  ${alive(f) ? (cd <= 0 ? `TAG ${name}: READY` : `TAG ${Math.ceil(cd)}`) : `${name} IS DONE`}`,
    waveStart(f: FightChapter, n: number) { cd = 1.5; const p = friend.waves[n]; ghost = p && p.length > 10 ? friendEcho(f, p) : null; },
    update(_f: FightChapter, _dt: number, dtReal: number) { cd -= dtReal; },
    ready: (f: FightChapter) => cd <= 0 && alive(f),
    ghost: () => ghost?.unit.root.position ?? null,
    /** swap places with your friend's life: you take its spot, its remaining fight moves over to yours */
    tag(f: FightChapter) {
      if (!A.ready(f) || !ghost) return false;
      const g = ghost.unit.root.position, dx = f.pos.x - g.x, dz = f.pos.z - g.z;
      for (let k = ghost.i; k < ghost.poses.length; k++) { ghost.poses[k].x += dx; ghost.poses[k].z += dz; }
      // whoever was winding up on you swings at your friend now
      for (const u of f.units) if (u.state === 'windup' && Math.hypot(u.root.position.x - f.pos.x, u.root.position.z - f.pos.z) < 2.6) stats.dodgedByTag++;
      const gx = g.x, gz = g.z; g.x += dx; g.z += dz; f.pos.x = gx; f.pos.z = gz;
      // v2 (v1 tested no better than ignoring it): you come in with time on your side: Hollow round your friend stand frozen a moment
      if (ARRIVE) for (const u of f.units) if (u.state !== 'dead' && u.state !== 'dying' && u.state !== 'spawn' && Math.hypot(u.root.position.x - gx, u.root.position.z - gz) < 3.2) { u.frozen = Math.max(u.frozen, ARRIVE); stats.chilled++; fx('f_freeze', u.root.position); }
      cd = TAG_CD; stats.tags++; fx('f_loop'); kick(0.45, 'rgba(140,255,220,.35)'); if (stats.tags === 1) f.say(`TAGGED. ${name} TAKES YOUR FIGHT`, 1.6);
      return true;
    },
  };
  return A as Arena & typeof A;
}
