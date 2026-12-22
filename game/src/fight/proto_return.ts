// PROTOTYPE (ideas thread, 22 Dec): RETURN TO SENDER. A Hollow's blow lands on you; within RETURN_WIN seconds you tap
// REWIND and time runs that one blow backwards: your health comes back and the blow travels back into whoever threw it.
// It goes through armour (it is the Hollow's own weight), so a brute's 45 comes back as a kill. A thrower's shard flies home.
// REWIND outside the window is the old self-rewind. One return every RETURN_CD seconds.
// No fight.ts change: the arena wraps the chapter's own hurt() and rewind() on the instance (see the write-up for the hook
// the lead would add instead: Arena.hurt?(f, dmg, from) and Arena.rewind?(f): boolean).
import * as THREE from 'three';
import { kick } from '../juice';
import type { Terrain } from '../world/terrain';
import { valleyArena, wave, type Arena } from './arena';
import { fx, type FightChapter, type Unit } from './fight';

export const RETURN_WIN = 0.45, RETURN_CD = 3;
/** a brute-heavy night: both prototypes are tested on it (and on the f1 waves) */
export const BRUTE_NIGHT = [
  wave('r:3:0.3 r:4:0.9 b:0:3 r:1:5.5 r:5:8 r:2:9'),
  wave('b:3:0.5 r:1:1 t:0:2 b:4:4 s:0:5 r:2:7 t:1:9'),
  wave('b:3:0.5 b:4:1.5 r:1:2 t:2:3 s:1:5 b:5:7 r:2:9 t:0:12 a:4:17'),
];
/** the same, packed tight: three brutes on you at once (where a strong player without the verb starts to lose) */
export const HARD_NIGHT = [
  wave('r:3:0.3 r:4:0.5 b:5:1 r:0:2 r:1:3 b:3:4 r:2:5 r:5:6'),
  wave('b:3:0.5 b:4:1 r:1:1 t:0:2 t:1:2.5 s:0:4 b:5:5 r:2:6 r:0:7 s:2:9'),
  wave('b:3:0.5 b:4:1 b:5:1.5 r:1:2 t:2:3 t:0:3.5 s:1:5 r:2:6 r:0:6.5 b:3:8 a:4:12'),
];
export type Waves = 'f1' | 'brutes' | 'hard';
export const pickWaves = (w: Waves | undefined, f1: Arena['waves']) => (w === 'f1' ? f1 : w === 'hard' ? HARD_NIGHT : BRUTE_NIGHT);

export type Blow = { t: number; dmg: number; from: THREE.Vector3; by: Unit | null; lethal: boolean };
export type ReturnArena = Arena & { verb: boolean; blow: Blow | null; cd: number; returns: number; late: number; sentBack: number; returnKills: number; taken: number; hitsTaken: number };

export function returnArena(terrain: Terrain, o: { verb?: boolean; waves?: Waves } = {}): ReturnArena {
  const V = valleyArena(terrain); let wired: FightChapter | null = null;
  const A: ReturnArena = { ...V, id: 'p_return', waves: pickWaves(o.waves, V.waves), verb: o.verb ?? true, blow: null, cd: 0, returns: 0, late: 0, sentBack: 0, returnKills: 0, taken: 0, hitsTaken: 0,
    lines: { ...V.lines, open: A_OPEN(o.verb ?? true) },
    waveStart(f) { if (wired !== f) wire(f); A.blow = null; },
    update(f, _dt, dtReal) { if (wired !== f) wire(f); A.cd = Math.max(0, A.cd - dtReal);
      if (A.blow && f.t - A.blow.t > RETURN_WIN) A.blow = null;
      // the REWIND button glows through the window (the one thing the player needs to read)
      const b = f.el.rewind; if (b && A.verb) { const open = !!A.blow && A.cd <= 0; b.style.borderColor = open ? '#fff' : 'rgba(255,217,138,.9)'; if (open) { b.style.transform = `scale(${1.25 + 0.1 * Math.sin(f.t * 40)})`; b.style.background = 'rgba(255,170,60,.85)'; b.style.opacity = '1'; } } },
  };
  function A_OPEN(v: boolean) { return v ? 'THE HOLLOW ARE COMING FOR THE FIRE\nWHEN A BLOW LANDS, REWIND SENDS IT BACK' : V.lines.open; }

  function wire(f: FightChapter) {
    wired = f; const F = f as any, hurt = F.hurt.bind(f), rewind = F.rewind.bind(f);
    F.hurt = (dmg: number, from: THREE.Vector3) => { const before = f.hp; hurt(dmg, from); const took = before - f.hp; if (took <= 0) return;
      A.hitsTaken++; A.taken += took;
      // who threw it: a melee blow passes the unit's own position; a shard passes a copy of where its thrower stood
      let by = f.units.find((u) => u.root.position === from) ?? null;
      if (!by) { let bd = 3; for (const u of f.units) if (u.kind === 'thrower' && u.state !== 'dead' && u.state !== 'dying') { const d = u.root.position.distanceTo(from); if (d < bd) { bd = d; by = u; } } }
      lastAt = f.t; A.blow = { t: f.t, dmg: took, from: from.clone(), by, lethal: f.hp <= 0 }; };
    F.rewind = () => {
      if (A.verb && A.blow && A.cd <= 0 && !f.done) { send(f, A.blow); A.blow = null; return; }
      // pressed for a return, just too late (or in the cooldown): it fizzles, and does not burn the life's self-rewind
      if (A.verb && f.dying < 0 && f.t - (lastAt ?? -9) < RETURN_WIN + 0.4) { A.late++; f.say('TOO LATE', 0.6); return; }
      rewind(); };
  }
  let lastAt: number | null = null;
  function send(f: FightChapter, b: Blow) {
    const F = f as any; A.cd = RETURN_CD; A.returns++;
    A.sentBack += b.dmg; f.hp = Math.min(100, f.hp + b.dmg); if (f.dying >= 0) { f.dying = -1; if (f.me) F.standUp(f.me); }
    fx('f_rewind'); kick(0.6, 'rgba(255,200,120,.35)'); f.stop = 0.12;
    const u = b.by; if (!u || u.state === 'dead' || u.state === 'dying') { f.say('UNDONE', 0.8); return; }
    const n = Math.ceil(b.dmg / 10); u.hp -= n; u.hitT = 0; u.frozen = 0;
    if (u.hp <= 0) { f.kill(u, false, false); A.returnKills++; f.say(u.kind === 'brute' || u.kind === 'alpha' ? 'ITS OWN BLOW BROKE IT' : 'RETURNED', 1.1); }
    else { u.state = 'recover'; u.st = -0.8; const dx = u.root.position.x - f.pos.x, dz = u.root.position.z - f.pos.z, L = Math.max(0.1, Math.hypot(dx, dz)); u.vel.set(dx / L * 4, dz / L * 4); f.say('RETURNED', 0.9); }
    fx('f_shatter', u.root.position);
  }
  return A;
}
