// PROTOTYPE (echo_army ideas, 22 Dec): CALL + CHORUS. "One thumb commands your past lives."
// Your Echoes replay their old lives on their own. The verb: tap CALL and every Echo still standing jumps OFF its
// recorded track, streaks to the Hollow you are aiming at and swings at it for 2.5 s, then snaps back onto its timeline
// where it would have been (the replay goes on as if it never left). Cooldown 6 s.
// CHORUS: when three blows (yours and your Echoes', any mix) land on the called Hollow inside 0.5 s, it takes 4 damage
// through armour and everything within 3 m is thrown back. A brute or the champion falls to a Chorus without a Freeze.
// The army carries: the lives you lost in a wave (and the life that held it) march into the next wave with you, up to 5.
// No fight.ts edits: a called Echo's recorded poses are swapped for a live track the arena steers, then swapped back.
//   in game: ?s=p_rally ; a CALL button sits above DODGE (prototype HUD)
import * as THREE from 'three';
import { valleyArena, wave, type Arena } from './arena';
import type { Terrain } from '../world/terrain';
import { fx, type FightChapter, type Unit } from './fight';

const CALL_S = 2.5, CALL_CD = 6, DASH = 9, SWING_EVERY = 0.45, CHORUS_N = 3, CHORUS_WIN = 0.5, CHORUS_DMG = 4, ARMY = 5;
const GOLD = new THREE.Color(1.9, 1.25, 0.5);
type Pose = { t: number; x: number; z: number; yaw: number; strike: boolean };
type EchoLike = { poses: Pose[]; unit: Unit; i: number; lastStrike: number; call?: { orig: Pose[]; i: number; syn: Pose[]; until: number; slot: number; x: number; z: number } };

export function makeArena(terrain: Terrain) {
  const V = valleyArena(terrain);
  let cd = 0, target: Unit | null = null, wv = 0, carry: Pose[][] = [], lastRec: Pose[] = [], lastEchoes: EchoLike[] = []; let btn: HTMLElement | null = null;
  const blows: number[] = []; const stats = { calls: 0, chorus: 0, chorusKills: 0, army: 0 };
  const live = (u: Unit) => u.state !== 'dead' && u.state !== 'dying' && u.state !== 'spawn';
  const standing = (f: FightChapter) => (f.echoes as unknown as EchoLike[]).filter((e) => e.unit && e.unit.u.uCut.value < 0.5 && e.i < e.poses.length - 1);
  const release = (e: EchoLike) => { const c = e.call!; e.poses = c.orig; e.i = c.i; e.lastStrike = -1; e.call = undefined; fx('f_rewind', e.unit.root.position); };
  const A: Arena & { call(f: FightChapter): boolean; stats: typeof stats; cd(): number; target(): Unit | null; noChorus?: boolean; needMine?: boolean; fake?: { u: Unit | null; until: number; cd: number } } = {
    ...V, id: 'p_rally',
    waves: [
      wave('r:3:0.3 r:4:0.9 r:0:3 r:1:4 b:5:5 r:2:7 r:3:8 r:4:9'),
      wave('b:3:0.5 r:1:0.9 r:2:1.5 t:0:2 b:4:3 s:0:4 r:1:6 b:5:6.5 t:1:9 r:0:11'),
      wave('b:3:0.5 b:4:1 r:1:1.5 r:2:2 t:2:3 b:5:4 s:1:5 r:0:7 b:3:8 r:2:9 t:0:12 a:4:16'),
    ],
    lines: { ...V.lines, open: 'YOUR PAST LIVES FOLLOW YOUR AXE. CALL THEM', wave: (n) => `WAVE ${n}. YOUR ARMY MARCHES WITH YOU` },
    stats, cd: () => cd, target: () => target,
    call(f) {
      if (f.done || cd > 0 || f.dying >= 0) return false; const E = standing(f); if (!E.length) { f.say('NO PAST LIFE STANDS TO CALL', 0.8); return false; }
      // the Hollow you are aiming at (a wide cone), or the nearest one to you
      const fw = new THREE.Vector2(-Math.sin(f.ctl.yaw), -Math.cos(f.ctl.yaw)); let best: Unit | null = null, bs = 1e9;
      for (const u of f.units) { if (!live(u)) continue; const dx = u.root.position.x - f.pos.x, dz = u.root.position.z - f.pos.z, L = Math.hypot(dx, dz); if (L > 16) continue;
        const a = Math.acos(Math.max(-1, Math.min(1, (dx * fw.x + dz * fw.y) / Math.max(L, 1e-3)))); const s = a * 5 + L * 0.5 + (u.kind === 'brute' || u.kind === 'alpha' ? -0.5 : 0); if (s < bs) { bs = s; best = u; } }
      if (!best) { f.say('NOTHING TO CALL THEM TO', 0.8); return false; }
      target = best; cd = CALL_CD; stats.calls++; blows.length = 0;
      E.forEach((e, k) => { if (e.call) release(e); const p = e.unit.root.position; const syn: Pose[] = [];
        for (let j = 0; j <= Math.ceil((CALL_S + 1) * 60); j++) syn.push({ t: f.waveT + j / 60, x: p.x, z: p.z, yaw: 0, strike: false });
        e.call = { orig: e.poses, i: e.i, syn, until: f.waveT + CALL_S, slot: k, x: p.x, z: p.z }; e.poses = syn; e.i = 0; e.lastStrike = -1; fx('f_freeze', p); });
      f.say(E.length > 1 ? `${E.length} PAST LIVES ANSWER` : 'YOUR PAST LIFE ANSWERS', 1); return true;
    },
    hud: (f) => `WAVE ${f.wave} OF 3  \u00b7  ARMY ${standing(f).length}  \u00b7  CALL ${cd > 0 ? cd.toFixed(0) + 's' : 'READY'}`,
    waveStart(f, n) {
      const E = f.echoes as unknown as EchoLike[];
      for (const e of E) if (e.call) { e.poses = e.call.orig; e.call = undefined; }   // a loop: every called Echo is back on its own track
      for (let k = E.length - 1; k >= 0; k--) if (E.findIndex((o) => o.poses === E[k].poses) < k) { f.group.remove(E[k].unit.root); E.splice(k, 1); }   // one life, one Echo
      if (n !== wv) {
        // a new wave: the lives lost last wave and the life that held it march in with you (the newest five)
        if (wv) { carry = [...lastEchoes.map((e) => e.call?.orig ?? e.poses), lastRec].filter((p) => p.length > 30).slice(-ARMY); }
        wv = n; target = null; cd = Math.min(cd, 1);
        const have = new Set(E.map((e) => e.poses));
        for (const poses of carry) if (!have.has(poses) && E.length < ARMY) { const u = f.spawn('runner', new THREE.Vector3(poses[0].x, 0, poses[0].z), GOLD, 0.35, f.A.player.file); u.state = 'chase'; u.u.uCut.value = 0; E.push({ poses, unit: u, i: 0, lastStrike: -1 }); }
        stats.army = Math.max(stats.army, E.length);
      }
      if (!btn && typeof document !== 'undefined' && location.search.includes('s=p_rally')) { btn = document.createElement('button'); btn.textContent = 'CALL';
        Object.assign(btn.style, { position: 'fixed', right: 'calc(env(safe-area-inset-right,0px) + 140px)', bottom: 'calc(env(safe-area-inset-bottom,0px) + 200px)', width: '62px', height: '62px', borderRadius: '50%', border: '2px solid rgba(255,200,120,.9)', background: 'rgba(40,20,10,.5)', color: '#fff', font: '700 12px system-ui', zIndex: '6', touchAction: 'none' });
        btn.addEventListener('pointerdown', (ev) => { ev.preventDefault(); ev.stopPropagation(); A.call(f); }); document.body.append(btn); }
    },
    update(f, dt, dtReal) {
      V.update?.(f, dt, dtReal); cd = Math.max(0, cd - dtReal);
      lastRec = (f as unknown as { rec: Pose[] }).rec; lastEchoes = (f.echoes as unknown as EchoLike[]).slice();
      if (btn) btn.style.opacity = cd > 0 ? '0.4' : '1';
      if (target && !live(target)) target = null;
      for (const e of f.echoes as unknown as EchoLike[]) { const c = e.call; if (!c) continue;
        if (f.waveT >= c.until || !target) { release(e); continue; }
        // streak to a place round the called Hollow, then swing at it on a beat
        const tp = target.root.position, a = c.slot * 2.1 + 0.4, gx = tp.x + Math.sin(a) * 1.3, gz = tp.z + Math.cos(a) * 1.3, mx = gx - c.x, mz = gz - c.z, L = Math.hypot(mx, mz);
        if (L > 0.05) { const s = Math.min(L, DASH * dt) / L; c.x += mx * s; c.z += mz * s; }
        const yaw = Math.atan2(-(tp.x - c.x), -(tp.z - c.z)); const near = Math.hypot(tp.x - c.x, tp.z - c.z) < 2.3;
        for (let j = Math.max(0, e.i); j < c.syn.length; j++) { const q = c.syn[j]; q.x = c.x; q.z = c.z; q.yaw = yaw; if (j > e.i + 1) q.strike = near && j % Math.round(SWING_EVERY * 60) === (c.slot * 4) % Math.round(SWING_EVERY * 60); } }
    },
    struck(f, x, z, _yaw, byEcho) {
      // every swing that reaches the called Hollow counts toward a Chorus (yours or an Echo's)
      if (A.noChorus || !target || !live(target)) return 0; const tp = target.root.position; if (Math.hypot(tp.x - x, tp.z - z) > 2.6 * target.root.scale.x) return 0;
      blows.push(byEcho ? f.t : -f.t); while (blows.length && Math.abs(blows[0]) < f.t - CHORUS_WIN) blows.shift();
      if (blows.length >= CHORUS_N && (!A.needMine || blows.some((b) => b < 0))) { blows.length = 0; stats.chorus++; target.hp -= CHORUS_DMG; target.hitT = 0; f.stop = 0.12; f.say('CHORUS', 0.9); fx('f_shatter', tp);
        for (const u of f.units) { if (!live(u) || u === target) continue; const dx = u.root.position.x - tp.x, dz = u.root.position.z - tp.z, L = Math.hypot(dx, dz); if (L < 3 && L > 1e-3) u.vel.set(dx / L * 6, dz / L * 6); }
        if (target.hp <= 0) { stats.chorusKills++; const t = target; target = null; f.kill(t, true, false); }
        return 1; }
      return 0;
    },
  };
  return A;
}

/** the sim's "uses the verb" bot: call when the army stands and an armoured Hollow, or two or more, are close; then go
 *  in on the called Hollow so its own blow makes the third. Returns a goal for the bot loop, or null to fight as usual. */
export function botVerb(A: ReturnType<typeof makeArena>, f: FightChapter, plan?: 'aim' | 'nochorus' | 'mine') {
  // controls: 'aim' picks and chases the same Hollow on the same beat but never calls; 'nochorus' calls, with Chorus off
  if (plan === 'nochorus') A.noChorus = true; if (plan === 'mine') A.needMine = true;   // 'mine': a Chorus needs your own blow in it
  const fk = plan === 'aim' ? (A.fake ??= { u: null, until: 0, cd: 0 }) : null;
  if (fk) { fk.cd -= 1 / 60; if (fk.u && (f.t > fk.until || fk.u.state === 'dead' || fk.u.state === 'dying')) fk.u = null; if (fk.u) return { at: fk.u.root.position }; }
  const t = A.target(); if (t) return { at: t.root.position };
  if (fk ? fk.cd > 0 : A.cd() > 0) return null;
  const near = f.units.filter((u) => u.state !== 'dead' && u.state !== 'dying' && u.state !== 'spawn' && Math.hypot(u.root.position.x - f.pos.x, u.root.position.z - f.pos.z) < 9);
  if (near.some((u) => u.kind === 'brute' || u.kind === 'alpha') || near.length >= 2) {
    const b = near.find((u) => u.kind === 'brute' || u.kind === 'alpha') ?? near[0]; f.ctl.yaw = Math.atan2(-(b.root.position.x - f.pos.x), -(b.root.position.z - f.pos.z));
    if (fk) { if (f.echoes.some((e) => e.unit && e.unit.u.uCut.value < 0.5)) { fk.u = b; fk.until = f.t + 2.5; fk.cd = 6; } } else A.call(f); }
  return null;
}
