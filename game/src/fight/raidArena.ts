// An Echo Raid: another player's camp at night, their Echoes round the fire. Take the ember and carry it out of the
// firelight before dawn. You can break the guards first or dash past them: a blow makes you drop it. If you fall, time
// loops as always and your last life fights beside you, so it is your lives against theirs. The clock never loops.
//   stars: the fire taken, every Echo broken, no life lost
import * as THREE from 'three';
import { kick } from '../juice';
import { CAMP } from '../world/camp';
import type { Terrain } from '../world/terrain';
import { valleyArena, type Arena, type Spawn } from './arena';
import { A as ANG, MAX_GUARDS, R as RAD, hpOf, type Camp, type Guard } from './echoes';
import { RAID_SECS, type RaidResult } from './raidRules';
import { fx, type FightChapter, type Unit } from './fight';

const OUT = 20;
const LIVES = 2, WAKE = 12, SPEED = 4.5, WINDUP = 0.5, TAKE_S = 1.1, HOLD_S = 1.5, THAW = 1.3;
const SENTRY = new THREE.Color(0.35, 0.75, 1.1);
const VIOLET = new THREE.Color(1.25, 0.4, 2.1);
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

/** one guard's mind: it plays its life's recorded approaches, measured from whoever it is fighting */
class GuardMind {
  hp: number; engaged = false; private rest = 0; private mi: number; private wp = 0; private base = 0; private combo = 0;
  private dodgeT = -1; private dodgeCd = 0; private dir = new THREE.Vector2(); private past: { t: number; x: number; z: number }[] = [];
  private rewinds: number; private castT = -1; private castCd = 5; private orbit: number; private was: number; private hitAt = -9;
  constructor(private g: Guard, private i: number, private S: RaidArena) { this.hp = this.was = hpOf(g); this.mi = i % g.life.moves.length; this.rewinds = g.life.rewind; this.orbit = i * 2.1; }

  /** the raider swings: a watchful Echo slips aside, as often as its player did */
  sees(f: FightChapter, u: Unit) {
    if (this.dodgeT >= 0 || this.dodgeCd > 0 || u.frozen > 0 || u.state === 'windup' || !this.S.awake) return;
    const L = Math.hypot(u.root.position.x - f.pos.x, u.root.position.z - f.pos.z);
    if (L > 3) return;
    if (Math.random() < this.g.life.dodge / 100 * 0.6) { this.slip(f, u); return; }
    // while it is only circling it can turn your axe: hit it frozen, winding up, or just after its own blow
    if (!this.engaged && u.state === 'chase' && Math.random() < 0.5 + this.g.level * 0.06) { u.safe = 0.3; fx('f_clang', u.root.position); this.rest = Math.min(this.rest, 0.15); if (this.S.parries++ % 4 === 0) f.say('PARRIED. HIT IT RIGHT AFTER IT SWINGS', 1.4); }
  }
  private slip(f: FightChapter, u: Unit) {
    const dx = u.root.position.x - f.pos.x, dz = u.root.position.z - f.pos.z, L = Math.max(0.1, Math.hypot(dx, dz)), s = Math.random() < 0.5 ? 1 : -1; this.dir.set((dz * s + dx * 0.5) / L, (-dx * s + dz * 0.5) / L).normalize();
    this.dodgeT = 0; this.dodgeCd = 1.8; u.safe = 0.3; u.state = 'chase'; this.engaged = false;
  }
  /** a killing blow: an Echo whose player rewound gets to do it once too */
  survives(f: FightChapter, u: Unit) {
    if (this.rewinds < 1) return false; this.rewinds--;
    const b = this.past[0]; if (b) { u.root.position.x = b.x; u.root.position.z = b.z; }
    u.hp = this.was = 3; u.frozen = 0; u.u.uIce.value = 0; u.state = 'chase'; u.st = 0; u.vel.set(0, 0); u.safe = 0.5; this.engaged = false; this.rest = 0.8; this.past = [];
    f.say('IT REWOUND', 1.2); fx('f_rewind'); kick(0.3, 'rgba(190,130,255,.28)'); return true;
  }
  tick(f: FightChapter, u: Unit, dt: number, tgt: THREE.Vector3) {
    const p = u.root.position, l = this.g.life, dx = tgt.x - p.x, dz = tgt.z - p.z, L = Math.hypot(dx, dz);
    this.past.push({ t: f.t, x: p.x, z: p.z }); while (this.past[0].t < f.t - 3) this.past.shift();
    this.dodgeCd -= dt; this.castCd -= dt;
    // nobody stands still to be chopped: the second blow in a row sends it out of reach
    if (u.hp < this.was) { this.was = u.hp; const quick = f.t - this.hitAt < 1.3; this.hitAt = f.t; if (quick && u.state !== 'windup' && this.dodgeT < 0) this.slip(f, u); }
    const face = (k: number, a = Math.atan2(dx, dz)) => { u.root.rotation.y += wrap(a - u.root.rotation.y) * Math.min(1, dt * k); };
    const go = (x: number, z: number, sp: number) => { const mx = x - p.x, mz = z - p.z, m = Math.hypot(mx, mz); if (m < 0.08) return false; const s = Math.min(m, sp * dt) / m; p.x += mx * s; p.z += mz * s; return true; };
    if (this.dodgeT >= 0) { this.dodgeT += dt; const k = 12 * dt * Math.max(0, 1 - this.dodgeT / 0.3); p.x += this.dir.x * k; p.z += this.dir.y * k; face(8); if (this.dodgeT > 0.3) { this.dodgeT = -1; this.rest = Math.min(this.rest, 0.25); } return true; }
    if (!this.S.awake) { face(2); return go(this.S.home[this.i].x, this.S.home[this.i].z, 1.2); }
    if (u.state === 'windup') { face(4);
      if (u.st >= WINDUP) { u.state = 'recover'; u.st = 0; fx('f_blow', p); const a = u.root.rotation.y;
        if (u.aimP && L < 2.15 && (dx * Math.sin(a) + dz * Math.cos(a)) / Math.max(L, 1e-3) > 0.45) f.hurt(18 + this.g.level * 3, p); }
      return false; }
    if (u.state === 'recover') { if (u.st < 0.4) return false;
      if (--this.combo > 0 && L < 2.6) { u.state = 'windup'; u.st = 0.18; fx('f_windup', p); return go(tgt.x - dx / L * 1.3, tgt.z - dz / L * 1.3, 3); }
      u.state = 'chase'; u.st = 0; this.engaged = false; this.rest = l.rest / 100 * (1.25 - this.g.level * 0.05); }
    // a cold hand: a slow, clear wind-up from a few metres off, and your feet stop. A dodge as it lands slips it
    if (this.castT >= 0) { this.castT += dt; face(6); u.u.uIce.value = Math.min(0.6, this.castT); 
      if (this.castT > 0.9) { this.castT = -1; u.u.uIce.value = 0; if (u.aimP && L < 11) this.S.root(f, p); this.rest = 0.1; } return false; }
    if (l.freeze > 0 && this.castCd <= 0 && u.aimP && L > 3 && L < 9 && !this.engaged) { this.castCd = 17 - l.freeze * 3; this.castT = 0; f.say('IT REACHES FOR YOUR FEET. DODGE!', 1.1); fx('f_windup', p); return false; }
    this.rest -= dt;
    if (!this.engaged && this.rest <= 0 && this.S.mayAttack(f, this)) { this.engaged = true; this.wp = 0; const m = l.moves[this.mi];
      // start the recorded path from the side it is already on, at the point nearest its distance
      while (this.wp < 4 && m.path[this.wp * 2] / RAD > L + 0.5) this.wp++; this.base = Math.atan2(-dx, -dz) - m.path[this.wp * 2 + 1] / ANG; }
    if (!this.engaged) { this.orbit += dt * (this.i % 2 ? -0.5 : 0.5); face(7); const r = 3.9 + this.i * 0.4; return go(tgt.x + Math.sin(this.orbit) * r, tgt.z + Math.cos(this.orbit) * r, L > 6 ? SPEED : 2.6); }
    const m = l.moves[this.mi], last = this.wp >= m.path.length / 2 - 1, r = last ? Math.min(1.5, m.path[this.wp * 2] / RAD) : Math.max(1.3, m.path[this.wp * 2] / RAD), a = this.base + m.path[this.wp * 2 + 1] / ANG;
    face(9);
    if (L < 1.7 && last || L < 1.35) { this.mi = (this.mi + 1) % l.moves.length; this.combo = m.combo; u.state = 'windup'; u.st = 0; fx('f_windup', p); return false; }
    const x = tgt.x + Math.sin(a) * r, z = tgt.z + Math.cos(a) * r; if (!last && Math.hypot(x - p.x, z - p.z) < 0.45) this.wp++;
    return go(x, z, SPEED * (this.S.carrying ? 1.2 : 1));
  }
}

export class RaidArena implements Arena {
  id = 'raid'; start: THREE.Vector3; face: THREE.Vector3; ground; spawns: THREE.Vector3[]; waves: Spawn[][]; ember: THREE.Vector3; escape = 999; lives = LIVES; player; lines: Arena['lines'];
  awake = false; carrying = false; parries = 0; home: THREE.Vector3[] = []; clock = RAID_SECS; result: RaidResult | null = null;
  private guards: Guard[]; private minds = new Map<Unit, GuardMind>(); private taking = 0; private rootT = 0; private rootAt = new THREE.Vector2(); private hp = 0; private hinted = false; private last = new THREE.Vector2(); private dropped: THREE.Vector3 | null = null; private warned = 0; private told = false; private met = false;

  /** sentries = guards of ours in the places its player has not filled (raids.ts): they fight and hold the fire down, but only Echoes count for the star
   *  props = the camp's tents and racks (centre, half width): you come in where none stands between you and the fire */
  constructor(terrain: Terrain, private camp: Camp, props: { x: number; z: number; r: number }[] = [], sentries: Guard[] = []) {
    this.guards = [...camp.guards, ...sentries]; const V = valleyArena(terrain), c = V.ember!; this.ground = V.ground; this.player = V.player; this.ember = c; this.face = c;
    const s = V.spawns[3], side = Math.atan2(s.x - c.x, s.z - c.z), at = (a: number, r: number) => { const x = c.x + Math.sin(a) * r, z = c.z + Math.cos(a) * r; return new THREE.Vector3(x, terrain.heightAt(x, z), z); };
    const room = (a: number) => { let m = 3; const ux = Math.sin(a), uz = Math.cos(a);
      for (const o of props) { const dx = o.x - c.x, dz = o.z - c.z, along = Math.max(2.5, Math.min(19, dx * ux + dz * uz)); if (Math.hypot(dx, dz) > 1.5) m = Math.min(m, Math.hypot(dx - ux * along, dz - uz * along) - o.r); }
      for (let r = 4; r <= OUT; r += 2) { const p = at(a, r); if (terrain.waterAt(p.x, p.z) > p.y - 0.05) m = -9; } return m; };
    let a0 = side, best = props.length ? room(side) : 99; for (let k = 1; k < 36; k++) { const a = side + k / 36 * Math.PI * 2, m = room(a); if (m > best + 0.05) { best = m; a0 = a; } }
    this.start = at(a0, 15.5);
    // the first Echo stands between you and the fire; the others flank it. A camp short of Echoes has Hollow lurking behind it
    this.home = [at(a0, 3.2), at(a0 + 1.9, 3.6), at(a0 - 1.9, 3.6)];
    this.spawns = [...this.home, V.spawns[4], V.spawns[5]];
    const n = this.guards.length, w: Spawn[] = this.guards.map((_, i) => ({ k: 'rival', side: i, at: 0 }));
    for (let i = n; i < MAX_GUARDS; i++) w.push({ k: 'runner', side: 3, at: 5 + i * 3 }, { k: 'runner', side: 4, at: 6 + i * 3 });
    this.waves = [w];
    this.lines = { open: '', wave: () => 'TAKE THE FIRE. CARRY IT INTO THE DARK', held: () => '', won: ['You took the fire.', 'They will want it back.'], lost: ['Dawn came first.', 'Their fire is still burning.'] };
  }
  clamp(p: THREE.Vector3) { const dx = p.x - CAMP.x, dz = p.z - CAMP.z, L = Math.hypot(dx, dz), m = OUT + 4; if (L > m) { p.x = CAMP.x + dx / L * m; p.z = CAMP.z + dz / L * m; } }
  /** two come at you while all three stand or you touch the fire, else one; each of your own past lives draws off one more */
  mayAttack(f: FightChapter, m: GuardMind) { let n = 0; for (const [u, o] of this.minds) if (o !== m && o.engaged && u.state !== 'dead' && u.state !== 'dying') n++; return n < (this.left(f) > 2 || this.carrying || this.taking > 0 ? 2 : 1) + f.echoes.length; }
  root(f: FightChapter, from: THREE.Vector3) { if (f.dodging) { f.say('DODGED', 0.7); return; } this.rootT = 1.1; this.rootAt.set(f.pos.x, f.pos.z); f.say('YOUR FEET ARE FROZEN. STRIKE!', 1.1); fx('f_freeze', from); kick(0.35, 'rgba(150,200,255,.35)'); }
  hud(f: FightChapter) { const n = this.left(f), t = Math.max(0, Math.ceil(this.clock)); return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}  \u00b7  ${n ? `${n} ${this.guards.length > this.camp.guards.length ? (n === 1 ? 'GUARD' : 'GUARDS') : n === 1 ? 'ECHO' : 'ECHOES'} LEFT` : 'NO GUARDS LEFT'}`; }
  private left(f: FightChapter) { return f.units.filter((u) => u.kind === 'rival' && u.state !== 'dead' && u.state !== 'dying').length; }
  waveStart() { this.minds.clear(); this.awake = false; this.carrying = false; this.dropped = null; this.taking = 0; this.rootT = 0; }
  waveOver() { return false; }
  onStrike(f: FightChapter) { for (const [u, m] of this.minds) if (u.state !== 'dead' && u.state !== 'dying') m.sees(f, u); }
  lethal(f: FightChapter, u: Unit) { return this.minds.get(u)?.survives(f, u) ?? false; }

  update(f: FightChapter, _dt: number, dtReal: number) {
    if (f.done || !f.wave) return;
    for (const u of f.units) if (u.kind === 'rival' && !this.minds.has(u)) { const i = this.minds.size, m = new GuardMind(this.guards[i], i, this); this.minds.set(u, m); u.hp = m.hp; u.tone = i < this.camp.guards.length ? VIOLET : SENTRY;
      u.root.position.set(this.home[i].x, this.home[i].y, this.home[i].z);
      u.brain = (dt, tgt) => m.tick(f, u, dt, tgt);
      // the same axe you carry
      const axe = f.me.root.getObjectByName('hand_r')?.children.find((o) => (o as THREE.Group).isGroup); if (axe) u.root.getObjectByName('hand_r')?.add(axe.clone()); }
    /* an Echo knows the trick: Freeze holds it less than half as long as a Hollow */
    for (const u of this.minds.keys()) u.frozen = Math.min(u.frozen, THAW);
    this.clock -= dtReal; if (this.clock <= 0) { f.finish(false); return; }
    if (this.clock < 30 && !this.warned) { this.warned = 1; f.say('DAWN IN 30 SECONDS', 1.6); }
    const P = f.pos, E = this.ember, d = Math.hypot(P.x - E.x, P.z - E.z);
    if (!this.awake && (d < WAKE || f.units.some((u) => u.kind === 'rival' && u.hitT < 1))) { this.awake = true; if (!this.met) { this.met = true; f.say(`${this.guards.length > 1 ? 'THE GUARDS SEE' : 'THEIR ECHO SEES'} YOU`, 1.4); fx('f_loop'); } }
    if (this.rootT > 0) { this.rootT -= dtReal; P.x = this.rootAt.x; P.z = this.rootAt.y; }
    const hurt = f.hp < this.hp; this.hp = f.hp;
    if (this.carrying) {
      // the ember is heavy: you run slower with it, and a blow knocks it out of your hands
      if (!f.dodging && !f.isRewinding) { P.x += (this.last.x - P.x) * 0.25; P.z += (this.last.y - P.z) * 0.25; }
      if (hurt || f.dying >= 0) { this.carrying = false; this.dropped = new THREE.Vector3(P.x, this.ground(P.x, P.z) + 0.15, P.z); this.taking = -0.8; f.say('YOU DROPPED THE FIRE', 1.3); }
      else { f.ember.position.set(P.x - Math.sin(f.ctl.yaw) * 0.35, this.ground(P.x, P.z) + 1.15, P.z - Math.cos(f.ctl.yaw) * 0.35); if (d > OUT) { f.finish(true); return; } }
    } else {
      const at = this.dropped ?? E, near = Math.hypot(P.x - at.x, P.z - at.z) < 1.5 && f.dying < 0, guards = this.left(f), need = this.dropped ? 0.25 : TAKE_S + HOLD_S * guards; f.ember.position.copy(at);
      if (hurt && this.taking > 0) { this.taking = 0; f.say('IT BROKE YOUR GRIP ON THE FIRE', 1); }
      if (near || this.taking < 0) this.taking += dtReal; else this.taking = Math.max(0, this.taking - dtReal * 2);
      if (near && guards && !this.dropped && !this.told) { this.told = true; f.say('EVERY GUARD LEFT HOLDS THE FIRE DOWN', 2); }
      if (near && this.taking > 0 && !this.dropped) f.ember.position.y += 0.9 * Math.min(1, this.taking / need);
      if (near && this.taking >= need) { this.carrying = true; this.dropped = null; this.taking = 0; this.awake = true; fx('f_snatch', E); kick(0.5, 'rgba(255,170,80,.3)'); f.say('RUN FOR THE DARK. DON\u2019T GET HIT', 2.4); this.hinted = true; }
    }
    this.last.set(P.x, P.z);
  }
  ending(f: FightChapter, won: boolean) {
    const of = this.camp.guards.length, broken = [...this.minds.keys()].slice(0, of).filter((u) => u.state === 'dead' || u.state === 'dying').length, stars = !won ? 0 : 1 + (broken === of ? 1 : 0) + (f.loops === 0 ? 1 : 0), secs = Math.round(RAID_SECS - Math.max(0, this.clock));
    this.result = { won, stars, broken, of, falls: f.loops, secs }; f.outcome = `raid-${won ? 'won' : 'lost'}-${stars}-${broken}-${of}-${f.loops}-${secs}`;
    dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: won ? this.lines.won : this.clock > 0 ? ['Their Echoes held.', 'The fire is still theirs.'] : this.lines.lost, ms: 1800 } }));
    setTimeout(() => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'raid', outcome: f.outcome } })), 1900);
    return true;
  }
}
