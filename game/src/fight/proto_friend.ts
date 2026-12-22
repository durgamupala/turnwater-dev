// PROTOTYPE (ideas thread, echo_social): a friend's recorded life inside your fight, with no live server.
// A friend's run is kept as a list of poses per wave (where they stood, which way they faced, when they swung), the
// same shape FightChapter already replays for your own Echoes, so it can travel in a link. This file records one and
// puts one into a fight as an Echo the Hollow treat like any other. proto_lifeline.ts and proto_tag.ts build on it.
import * as THREE from 'three';
import type { Arena } from './arena';
import type { FightChapter, Unit } from './fight';

export type Pose = { t: number; x: number; z: number; yaw: number; strike: boolean };
/** a friend's run: the poses of the attempt that held each wave, and the first life they lost (where and when they fell) */
export interface FriendRun { name: string; waves: Record<number, Pose[]>; fell: { wave: number; poses: Pose[] } | null }
type Echo = { poses: Pose[]; unit: Unit; i: number; lastStrike: number; friend?: boolean };

/** listen in on a fight and keep what a friend link would carry (20 poses a second; every swing kept) */
export function recordFriend(arena: Arena, name = 'Ash Fox') {
  const run: FriendRun = { name, waves: {}, fell: null }; let cur: Pose[] = [], wave = 0, loops = 0, swung = false, lastT = -1;
  const { update, onStrike } = arena;
  arena.onStrike = (f) => { swung = true; onStrike?.call(arena, f); };
  arena.update = (f, dt, dtReal) => {
    if (f.wave !== wave || f.loops !== loops) {
      if (f.loops !== loops && !run.fell && cur.length > 10) run.fell = { wave, poses: cur };   // the first life they lost
      if (f.wave !== wave && cur.length) run.waves[wave] = cur;                                   // the attempt that held it
      cur = []; wave = f.wave; loops = f.loops; lastT = -1;
    }
    if (f.wave && (swung || f.waveT - lastT >= 0.05)) { cur.push({ t: +f.waveT.toFixed(3), x: +f.pos.x.toFixed(2), z: +f.pos.z.toFixed(2), yaw: +f.ctl.yaw.toFixed(3), strike: swung }); lastT = f.waveT; swung = false; }
    update?.call(arena, f, dt, dtReal);
  };
  return { run: () => { if (cur.length && wave && !run.waves[wave]) run.waves[wave] = cur; return run; } };
}

export const FRIEND = new THREE.Color(0.55, 1.4, 1.1);   // a friend's life: cool jade, so it never reads as one of your own gold Echoes

/** put a friend's poses into the fight as an Echo (or find the one a loop already respawned). Returns it */
export function friendEcho(f: FightChapter, poses: Pose[]): Echo {
  const all = f.echoes as unknown as Echo[];
  for (const e of all.filter((e) => e.friend)) { f.group.remove(e.unit.root); all.splice(all.indexOf(e), 1); }
  const p0 = poses[0], unit = f.spawn('runner', new THREE.Vector3(p0.x, 0, p0.z), FRIEND, 0.35, f.A.player.file);
  unit.state = 'chase'; unit.u.uCut.value = 0;
  const e: Echo = { poses: poses.map((p) => ({ ...p })), unit, i: 0, lastStrike: -1, friend: true }; all.push(e); return e;
}
export function dropEcho(f: FightChapter, e: Echo) { const all = f.echoes as unknown as Echo[], i = all.indexOf(e); if (i >= 0) all.splice(i, 1); f.group.remove(e.unit.root); }
export const live = (u: Unit) => u.state !== 'dead' && u.state !== 'dying';
