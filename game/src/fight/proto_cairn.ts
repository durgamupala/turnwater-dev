// PROTOTYPE (echo_army ideas, 22 Dec): CAIRN. "Lay down a life here."
// The verb: hold LAY DOWN (0.6 s kneel, open to blows) and you give up this life on purpose, where you stand. Time
// loops as for any fall, but that life does not come back as a wandering replay: it comes back as a Cairn, an Echo
// rooted to the spot you chose, swinging at every Hollow in reach every 0.9 s, for every loop of this wave. Hollow
// go for it like any Echo (it pulls the crowd), and after 3 blows it breaks for the rest of the wave.
// So your lives are spent like placing towers in Clash Royale, except the tower is you and the placement is your death.
// Lives per wave stay 3 (4th fall loses), so a Cairn is a life you are not keeping in reserve.
// No fight.ts edits: the fall goes through FightChapter's own dying/loop, and the Cairn is an Echo whose recorded
// poses are replaced by a stationary life (waveStart runs after the wave's Echoes are re-spawned).
//   in game: ?s=p_cairn ; a LAY DOWN button sits above DODGE (prototype HUD)
import * as THREE from 'three';
import { valleyArena, wave, type Arena } from './arena';
import type { Terrain } from '../world/terrain';
import { fx, type FightChapter, type Unit } from './fight';

const KNEEL_S = 0.6, CAIRN_HP = 3, SWING_EVERY = 0.9, LIVES = 3;
type Pose = { t: number; x: number; z: number; yaw: number; strike: boolean };
type EchoLike = { poses: Pose[]; unit: Unit; i: number; lastStrike: number; cairn?: Cairn };
type Cairn = { x: number; z: number; hp: number; broke: boolean; blows: WeakMap<Unit, number> };

function stillLife(x: number, z: number, yaw: number): Pose[] {
  const P: Pose[] = []; for (let t = 0, k = 0; t < 400; t += 0.1, k++) P.push({ t, x, z, yaw, strike: k % Math.round(SWING_EVERY / 0.1) === 0 }); return P;
}

export function makeArena(terrain: Terrain) {
  const V = valleyArena(terrain);
  let kneelT = -1, kneelAt = new THREE.Vector2(), pending: THREE.Vector2 | null = null, wv = 0; let btn: HTMLElement | null = null;
  const stats = { cairns: 0, broken: 0 };
  const cairns = (f: FightChapter) => (f.echoes as unknown as EchoLike[]).filter((e) => e.cairn && !e.cairn.broke);
  const A: Arena & { kneel(f: FightChapter): void; stats: typeof stats; kneeling(): boolean } = {
    ...V, id: 'p_cairn', lives: LIVES,
    // heavier than the Hollow Night: three sides at once, Snatchers in pairs, brutes earlier (the fire is what a Cairn guards)
    waves: [
      wave('r:3:0.3 r:4:0.6 r:5:1.2 r:0:3 r:1:3.5 r:2:4 s:0:6 r:3:7 r:4:8 r:5:9 s:1:10'),
      wave('r:1:0.5 r:2:0.9 s:0:2 t:0:2.5 b:3:3 s:2:4 r:1:5 r:2:5.5 s:1:7 t:1:8 r:0:9 s:0:11 r:4:12'),
      wave('b:3:0.5 r:1:1 r:2:1.5 s:0:2.5 t:2:3 b:4:4 s:1:5 r:0:6 s:2:7 r:2:8 t:0:9 s:0:10 a:4:15'),
    ],
    lines: { ...V.lines, open: 'LAY DOWN A LIFE WHERE YOU WANT IT TO STAND', wave: (n) => `WAVE ${n}. EVERY LIFE YOU LAY DOWN STANDS GUARD` },
    stats, kneeling: () => kneelT >= 0,
    kneel(f) { if (f.done || kneelT >= 0 || f.dying >= 0 || f.isRewinding) return; kneelT = 0; kneelAt.set(f.pos.x, f.pos.z); f.say('LAYING DOWN THIS LIFE...', KNEEL_S); },
    hud: (f) => `WAVE ${f.wave} OF 3  \u00b7  LIVES ${Math.max(0, LIVES + 1 - f.deathsThisWave)}  \u00b7  CAIRNS ${cairns(f).length}`,
    waveStart(f, n) {
      if (n !== wv) { wv = n; pending = null; }   // a new wave: last wave's Cairns are gone (the loop is per wave)
      const E = f.echoes as unknown as EchoLike[];
      if (pending && E.length) { const e = E[E.length - 1]; const yaw = Math.atan2(-(f.emberHome.x - pending.x), -(f.emberHome.z - pending.y)) + Math.PI;
        e.poses = stillLife(pending.x, pending.y, yaw); e.cairn = { x: pending.x, z: pending.y, hp: CAIRN_HP, broke: false, blows: new WeakMap() }; stats.cairns++;
        f.say('YOUR LIFE STANDS WHERE YOU LAID IT DOWN', 2.4); }
      pending = null; kneelT = -1;
      // a broken Cairn stays broken through every loop of its wave; a standing one is back at full strength
      for (const e of E) if (e.cairn) { if (e.cairn.broke) e.poses = e.poses.slice(0, 2); else e.cairn.hp = CAIRN_HP; e.unit.root.scale.setScalar(1.08); }
      if (!btn && typeof document !== 'undefined' && location.search.includes('s=p_cairn')) { btn = document.createElement('button'); btn.textContent = 'LAY\nDOWN';
        Object.assign(btn.style, { position: 'fixed', right: 'calc(env(safe-area-inset-right,0px) + 140px)', bottom: 'calc(env(safe-area-inset-bottom,0px) + 200px)', width: '62px', height: '62px', borderRadius: '50%', border: '2px solid rgba(255,200,120,.9)', background: 'rgba(40,20,10,.5)', color: '#fff', font: '700 11px system-ui', zIndex: '6', whiteSpace: 'pre-line', touchAction: 'none' });
        btn.addEventListener('pointerdown', (ev) => { ev.preventDefault(); ev.stopPropagation(); A.kneel(f); }); document.body.append(btn); }
    },
    update(f, dt, dtReal) {
      V.update?.(f, dt, dtReal);
      if (kneelT >= 0) { kneelT += dtReal;
        // a blow, a dodge or a step breaks the kneel
        if (f.hp <= 0 || f.dodging || Math.hypot(f.pos.x - kneelAt.x, f.pos.z - kneelAt.y) > 0.5) { if (f.hp > 0) f.say('YOU ROSE', 0.6); kneelT = -1; }
        else if (kneelT >= KNEEL_S) { kneelT = -1; pending = kneelAt.clone(); f.rewindCharge = 0; f.hp = 0; f.dying = 0.9; fx('f_loop', f.pos); } }
      // Hollow blows at a Cairn: each wind-up that lands next to it chips it
      for (const e of cairns(f)) { const c = e.cairn!;
        for (const u of f.units) { if (u.state !== 'recover' || u.st > 0.05 || u.aimP || u.kind === 'snatcher') continue; if (Math.hypot(u.root.position.x - c.x, u.root.position.z - c.z) > 2.3) continue;
          if (c.blows.get(u) === u.slot! * 1000 + Math.round(f.t * 10)) continue; c.blows.set(u, u.slot! * 1000 + Math.round(f.t * 10));
          if (--c.hp <= 0) { c.broke = true; stats.broken++; e.poses = e.poses.slice(0, e.i + 2); f.say('A CAIRN BROKE', 1.2); fx('f_shatter', e.unit.root.position); } } }
    },
  };
  return A;
}

/** the sim's "uses the verb" bot: the first two lives of each wave go down on purpose, one on the fire, one between the
 *  fire and the side the most Hollow come from; then it fights. Returns a goal for the bot loop, or null to fight. */
export function botVerb(A: ReturnType<typeof makeArena>, f: FightChapter, plan: 'fire' | 'gate' | 'both' | 'walk' = 'both') {
  // 'walk' is the control: the same opening walk (fire, then the gate) without ever laying a life down
  const E = (f.echoes as unknown as EchoLike[]).filter((e) => e.cairn && !e.cairn.broke).length;
  const want = plan === 'both' || plan === 'walk' ? 2 : 1; if (!f.wave || E >= want || f.deathsThisWave >= 2 || f.waveT > 6) return null;
  const W = A.waves[f.wave - 1]; const cnt = [0, 0, 0, 0, 0, 0]; for (const s of W) cnt[s.side]++; const side = cnt.indexOf(Math.max(...cnt));
  const fire = f.emberHome, g = f.sides[side]; const gate = new THREE.Vector3(fire.x + (g.x - fire.x) * 0.35, 0, fire.z + (g.z - fire.z) * 0.35);
  const at = plan === 'gate' || (plan === 'both' && E === 1) ? gate : new THREE.Vector3(fire.x + 0.9, 0, fire.z);
  if (plan === 'walk') return { at: f.waveT < 3 ? new THREE.Vector3(fire.x + 0.9, 0, fire.z) : gate, noStrike: true };
  if (Math.hypot(f.pos.x - at.x, f.pos.z - at.z) < 0.7) { A.kneel(f); return { at, noStrike: true, hold: true }; }
  return { at, noStrike: true };
}
