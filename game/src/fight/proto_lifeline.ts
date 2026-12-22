// PROTOTYPE (ideas thread, echo_social): LIFELINE. Your friend fell in this wave last night. Their last life comes back
// in yours, replaying every step, and the Unturner sends two Hunters (violet) after it: they ignore you and go for
// your friend. Break both Hunters before your friend's recorded fall, and history changes: your friend's life is
// SAVED, and it is in your hands for the rest of the run: the next blow that would drop you, it takes instead.
// v2: the friend you saved also fights every later wave beside you (their own recorded run of it). Let them be, and your friend falls again where they fell (the Hunters vanish with them). A loop brings them back.
// Hunters wear the Unturner's armour: only a frozen one breaks. Verb: RESCUE (Freeze a Hunter, break it, twice, while the wave is on you). Reward: one fall cancelled, plus a word to the friend.
//   hook wanted in fight.ts (faked here in update()): Arena.onFall?(f): boolean, asked in hurt() before `dying` is set.
import * as THREE from 'three';
import { kick } from '../juice';
import { valleyArena, type Arena } from './arena';
import { fx, type FightChapter, type Unit } from './fight';
import { dropEcho, friendEcho, live, type FriendRun } from './proto_friend';

const HUNTER = new THREE.Color(1.3, 0.35, 2.0), HUNTERS = 2, CRACKS = 2, SPEED = 3.8, WINDUP = 0.65, AT = 1.5;
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

export function lifelineArena(terrain: Parameters<typeof valleyArena>[0], friend: FriendRun): Arena & { stats: Record<string, number>; hunters: Unit[] } {
  const V = valleyArena(terrain), fell = friend.fell!, name = friend.name.toUpperCase(), endT = fell.poses[fell.poses.length - 1].t;
  let told = -9, ghost: ReturnType<typeof friendEcho> | null = null, cracks = 0, saved = false, lifeline = 0, sent = false, spawnAt = 0;
  const stats = { appeared: 0, saved: 0, lost: 0, caught: 0, walked: 0, saveT: 0, firstSave: -1 };
  const A: Arena & { stats: typeof stats; hunters: Unit[] } = {
    ...V, id: 'proto_lifeline', stats, hunters: [],
    // the Unturner's armour: an axe only breaks a Hunter that is frozen (Freeze it, then hit it). Your friend's own swings never break one
    lethal(f, u) { if (!A.hunters.includes(u) || u.frozen > 0) return false; u.hp = 2; if (f.t - told > 2.5) { told = f.t; f.say('HUNTERS SHRUG OFF THE AXE. FREEZE ONE!', 1.4); } fx('f_clang', u.root.position); return true; },
    hud: (f) => `WAVE ${f.wave} OF ${V.waves.length}${ghost && !saved ? `  \u00b7  SAVE ${name}: ${Math.max(0, Math.ceil(endT - f.waveT))}s` : lifeline ? `  \u00b7  ${name}'S LIFE IS WITH YOU` : ''}`,
    waveStart(f, n) {
      A.hunters = []; ghost = null; cracks = 0; sent = false;
      // v2: the friend you saved walks on with you: their own run of every later wave fights beside you
      if (saved && n > fell.wave && friend.waves[n]?.length > 10) { friendEcho(f, friend.waves[n]); stats.walked++; return; }
      if (n !== fell.wave || saved) return;
      ghost = friendEcho(f, fell.poses); stats.appeared++; spawnAt = 1.6;
      f.say(`${name} FELL HERE LAST NIGHT.\nKILL THE HUNTERS BEFORE IT HAPPENS AGAIN`, 3);
    },
    update(f, dt, dtReal) {
      // the faked hook: a blow that would drop you lands on your friend's life instead
      if (lifeline && f.dying >= 0) { lifeline = 0; stats.caught++; f.dying = -1; f.hp = 60; (f as any).standUp?.(f.me);
        f.say(`${name}'S LIFE TOOK THE BLOW`, 2); fx('f_rewind'); kick(0.6, 'rgba(140,255,220,.35)'); }
      if (!ghost || saved) return;
      if (!sent && f.waveT >= spawnAt) { sent = true;
        for (let k = 0; k < HUNTERS; k++) { const s = f.sides[3 + ((fell.wave + k) % 3)].clone(); s.x += (k - 0.5) * 2; const u = f.spawn('runner', s, HUNTER); u.tone = HUNTER; u.hp = 2; f.units.push(u); A.hunters.push(u); mind(f, u); } }
      if (sent && A.hunters.every((u) => !live(u))) { saved = true; lifeline = 1; stats.saved++; stats.saveT = +(f.waveT - spawnAt).toFixed(1); if (stats.firstSave < 0) stats.firstSave = f.loops;
        f.say(`YOU SAVED ${name}.\nTHEIR LIFE WILL TAKE A BLOW FOR YOU`, 2.6); fx('f_held'); kick(0.5, 'rgba(140,255,220,.3)'); return; }
      if (cracks >= CRACKS || f.waveT >= endT) { stats.lost++; f.say(`${name} FELL AGAIN`, 1.8); fx('f_kill', ghost.unit.root.position);
        for (const u of A.hunters) if (live(u)) { u.state = 'dying'; u.st = 0; u.shatter = false; } dropEcho(f, ghost); ghost = null; }
      void dt; void dtReal;
    },
  };
  /** a Hunter: walks at your friend's life, winds up, and cracks it; you are not its business */
  const mind = (f: FightChapter, u: Unit) => {
    u.brain = (dt) => {
      if (u.state === 'spawn' || !ghost) return false; u.aimP = false;
      const p = u.root.position, g = ghost.unit.root.position, dx = g.x - p.x, dz = g.z - p.z, L = Math.hypot(dx, dz);
      u.root.rotation.y += wrap(Math.atan2(dx, dz) - u.root.rotation.y) * Math.min(1, dt * 8);
      if (u.state === 'windup') { if (u.st >= WINDUP) { u.state = 'recover'; u.st = 0; fx('f_blow', p); if (L < 2.2) { cracks++; f.say(cracks >= CRACKS ? '' : `THEY ARE BREAKING ${name}`, 1); } } return false; }
      if (u.state === 'recover') { if (u.st > 0.5) { u.state = 'chase'; u.st = 0; } return false; }
      if (L < AT) { u.state = 'windup'; u.st = 0; fx('f_windup', p); return false; }
      const s = Math.min(L, SPEED * dt) / L; p.x += dx * s; p.z += dz * s; return true;
    };
  };
  return A;
}
