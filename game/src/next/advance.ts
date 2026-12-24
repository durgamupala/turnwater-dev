import { FAR, GunSim, TUNE, type Aim, type Foe, type FoeKind } from './gunsim';

/* The first street, fought forward. You clear a barricade, run up the street under fire and take the next one, three times, until you stand under the church where the bell maker hides.
   All rules stay as gunsim.ts has them, measured from where YOU stand: when you run, everything else comes toward you. `ground` says how far up the street you are. */

/** how far up the street each barricade stands */ export const STANDS = [0, 20, 40];
/** which of the four attacks waits at which barricade */ const AT = [0, 0, 1, 2];
/** what they hide behind, seen from each barricade */ export const SPOTS: [number, number][][] = [
  [[-3.4, 16.5], [2.9, 15.5], [-1.5, 13.5], [4.4, 18.2], [-4.6, 18.6]],
  [[3.6, 16.5], [-2.8, 15.2], [1.6, 13.4], [-4.5, 18.4], [4.7, 12.6]],
  [[-3.6, 17], [2.8, 15.4], [-1.2, 13.2], [4.6, 18.8], [-4.6, 13.4]]];
/** nobody comes from beyond the church: from here on they pour out on both sides of it */ const CHURCH = 71;
/** the doors that stand open along the street (side, metres), painted there by lab/gunfights/place/st.py. Between 27 and 36 a side street crosses */ export const OPEN: [number, number][] = [18.5, 38.5, 48, 58.5].flatMap((z) => [[-1, z], [1, z]] as [number, number][]);
/** who comes out on the way: seconds into the run, side, where along the street, and whether he shoots or charges */ type Door = [t: number, side: number, z: number, shoots: boolean];
const DOORS: Door[][] = [[[0.9, -1, 18.5, false], [1.4, 1, 18.5, false], [1.9, -1, 29, true], [2.6, 1, 29.5, false]], [[0.7, 1, 38.5, false], [1.0, -1, 38.5, true], [1.5, 1, 48, false], [2.0, -1, 48, false], [2.5, 1, 48.5, false]]];
export const RUN = { /** seconds from one barricade to the next */ dur: 4.2, /** seconds of quiet before the way is open */ calm: 0.7, /** wait longer than this and more of them come */ idle: 6, /** 1: he runs by himself */ auto: 0, /** how much faster they come at each barricade */ haste: [1.05, 1.25, 1.5] };
/** the doors of the houses at each barricade: far enough up the street that you see them burst open */ export const DOOR_Z = 18.5;

/** the balconies for their sharpshooter, at the last barricade */ export const BALCONY: [number, number][] = [[-5.2, 66], [5.2, 63]];
/** what the fight camera looks at from each barricade: at the church a little higher, so that you see its clock */ const LOOK = { tall: [2.4, 2.4, 4.1], wide: [2.4, 2.4, 2.9] };
const weave = (stand: number, u: number) => Math.sin(u * Math.PI * 2) * 0.55 * (stand % 2 ? 1 : -1);
/** 0 to 1 along the run: quick over the sandbags, then an even run */ const gain = (u: number) => (u < 0.12 ? u * u / 0.24 : u > 0.88 ? 0.88 - (1 - u) * (1 - u) / 0.24 : u - 0.06) / 0.88;
const soft = (t: number) => t * t * (3 - 2 * t), /** how close the eye is behind you: it leaps after you, then lets you go, slowly enough never to go back itself */ near = (u: number) => (u < 0.32 ? soft(u / 0.32) : 1 - gain((u - 0.32) / 0.68));
/** the eye on the run to barricade `stand`, seen from the ground you have gained: it drops in behind you and rises again. The street is drawn along this very path (lab/gunfights/way.ts), so changing it means drawing it again */
export function chase(stand: number, u: number, wide: boolean) { const k = near(u), x = -weave(stand, u), a = LOOK[wide ? 'wide' : 'tall'], ly = a[stand - 1] + (a[stand] - a[stand - 1]) * u * u * (3 - 2 * u), e: [number, number, number] = [x * 0.6 * k, 7 - 3.3 * k, -23 + 7 * k], l: [number, number, number] = [x * 0.5 * k, ly - 0.7 * k, 12 * k]; return { e, l, ground: STANDS[stand - 1] + (STANDS[stand] - STANDS[stand - 1]) * gain(u) }; }

/** a place that is fought forward: what waits where, and how far it goes */
export interface Road { /** which attack waits at which barricade */ at: number[]; spots: [number, number][][]; doors: Door[][]; /** how far from the middle they come out */ side: number; /** nobody comes from beyond here: they pour out on both sides of it */ end: number }
const STREET: Road = { at: AT, spots: SPOTS, doors: DOORS, side: 5.9, end: CHURCH };

export class Advance extends GunSim {
  protected get road(): Road { return STREET; } /** what else must be done before the way is open */ protected get passed() { return true; }
  /** metres you have gained */ ground = 0; /** the barricade you hold, or run to */ stand = 0; /** the street in front of you is empty: the next barricade is yours for a touch */ ready = false; /** the way there is not ready to be shown yet (guns.ts) */ hold = false; /** seconds into the run; 0 while you stand */ runT = 0; /** how fast the street goes by, metres a second */ pace = 0;
  protected doors: Door[] = []; protected idleT = 0; protected from = 0; /** times you started the run yourself, and how long you waited */ went = 0; waited = 0;
  get running() { return this.runT > 0; } get runU() { return Math.min(1, this.runT / RUN.dur); }
  protected get spots() { return this.road.spots[this.stand]; }
  /** first your rifle, then their machine gun, then the cannon: one new thing at each barricade */
  locked(i: number) { const k = this.stations[i]?.kind; return this.running || k === 'mg' && this.stand < 1 || k === 'gun' && this.stand < 2; }
  go(i: number) { if (!this.locked(i)) super.go(i); }
  stopTime() { return this.running ? false : super.stopTime(); }
  /** over the sandbags and up the street */
  advance() { if (!this.ready || this.running || this.over || this.you.down) return; const m = this.you; this.ready = false; this.from = this.ground; this.stand++; this.runT = 1e-3; this.went++; this.want = this.held = this.due = false; this.aim = null; for (const o of this.men) { if (o === m) continue; /* whoever stands at the rifle takes the place you leave */ if (o.at === 0) o.at = m.at; o.to = o.helping = -1; if (o.down && !o.dead) { o.down = false; o.hp = Math.max(1, o.hp); o.raise = 0; } } m.to = m.helping = -1; m.at = 0; m.up = 0; this.stations[0].ammo = this.clip(this.stations[0]); this.stations[0].load = 0; this.doors = [...this.road.doors[this.stand - 1]]; this.bullets = []; this.use('run'); this.ev.push({ k: 'charge' }); /* those who still held the next one do not wait for you: their backs are yours too */ for (let i = 0; i < 2; i++) { const f = this.add('rush', (i ? 2.4 : -2.4) + (this.R() - 0.5), 21.5 + this.R() * 2); f.sided = f.flee = true; } this.lure(); }
  /** what draws you on: */ protected lure() { /* one of them drags a neighbour along: she is why you run */ const s = this.stand % 2 ? 1 : -1, t = this.add('taker', s * 1.2, 12); t.tx = s * 1.6; this.folk.push({ x: t.x, z: t.z, state: 'held', foe: t.id, seed: this.R() }); }
  dawn() { super.dawn(); /* whoever they get away with is a loss, not the end */ this.spare = 9; } protected settled() { return false; }
  /** whoever runs away no longer holds up the fight */ get left() { return this.foes.filter((f) => f.state !== 'dead' && !f.flee && f.kind !== 'cart' && f.kind !== 'taker' && f.kind !== 'gunner' && f.kind !== 'balloon').length; }
  /** on the run there is no time to aim: one touch, one shot, from the hip */
  press(a: Aim) { if (!this.running) { super.press(a); return; } const m = this.you, f = this.foe(a.id); if (m.down || this.over || m.cool > 0 || !f) return; m.cool = 0.22; m.firedT = this.t; this.shoot(m, this.stations[0], { x: f.x, z: f.z, id: f.id }, 1); this.use('hip'); }
  release() { if (!this.running) super.release(); }
  step(dt: number) {
    if (this.running && !this.over) { this.runT += dt; const u = this.runU, was = this.ground; this.ground = this.from + (STANDS[this.stand] - this.from) * gain(u); this.shift(this.ground - was); this.pace = (this.ground - was) / Math.max(dt, 1e-4); const m = this.you; m.x += (weave(this.stand, u) - m.x) * Math.min(1, dt * 7); m.z = -0.9 + 2.6 * Math.sin(u * Math.PI); this.men.forEach((o, i) => { if (o === m || o.dead) return; /* the others run beside you */ const s = i % 2 ? -1 : 1, k = Math.min(1, dt * 5); o.x += (m.x + s * (i > 2 ? 3 : 1.7) - o.x) * k; o.z += (m.z - 0.5 * i - o.z) * k; });
      while (this.doors.length && this.runT >= this.doors[0][0]) { const [, s, z, shoots] = this.doors.shift()!, far = z - this.ground, f = this.add(shoots ? 'rifle' : 'rush', s * this.road.side, far); f.amb = f.sided = true; f.tx = s * (shoots ? 3.6 : 0.6); f.tz = far; if (shoots) { f.x = s * 4.6; f.state = 'aim'; f.aimFor = f.t = 1.7; } this.ev.push({ k: 'out', s, z: far }); }
      if (u >= 1) this.arrive(); }
    super.step(dt); /* you see whom he drags: beside him, not behind */ for (const p of this.folk) if (p.state === 'held') { const f = this.foe(p.foe); if (f) p.x = f.x + (f.tx > 0 ? -1.05 : 1.05); } /* whoever you freed runs on, home down the street behind you */ if (this.stopped <= 0) for (const p of this.folk) if (p.state === 'safe' && p.z > -30) { p.z -= 5 * dt; p.x += (Math.sign(p.x || 1) * 2.2 - p.x) * 2 * dt; } }
  protected arrive() { this.runT = 0; this.pace = 0; this.ground = STANDS[this.stand]; const m = this.you; m.x = this.stations[0].x; m.z = this.stations[0].z - 0.9; for (const o of this.men) if (o !== m) { o.x = this.stations[o.at].x; o.z = this.stations[o.at].z - 0.9; if (!o.down) o.hp = Math.min(o.max, o.hp + 1); } m.hp = Math.min(m.max, m.hp + 1); this.waveT = 1.3; this.idleT = 0; for (const f of this.foes) if (f.state !== 'dead' && f.z < 6) { f.state = 'dead'; f.dead = 99; } this.ev.push({ k: 'taken', i: this.stand }); }
  /** you go forward: everything else comes toward you by as much */
  protected shift(d: number) { for (const f of this.foes) { f.z -= d; f.tz -= d; if (f.z < -7 && f.state !== 'dead') { f.state = 'dead'; f.dead = 99; } } for (const p of this.folk) if (p.state !== 'held') p.z -= d; for (const b of this.bullets) b.z0 -= d; for (const s of this.shots) { s.from.z -= d; s.aim.z -= d; } for (const b of this.bombs) { b.z -= d; b.z0 -= d; } }
  protected spawn(dt: number) {
    if (this.running) return; const next = this.wave + 1, more = next < this.waves.length && this.road.at[next] > this.stand;
    if (!more) { this.ready = false; super.spawn(dt); return; }
    this.ambush(dt); this.waveT += dt; const quiet = !this.left && !this.ambT.length; if (!this.ready) { if (quiet && !this.passed) { /* the way is not free yet: more of them come meanwhile */ if ((this.idleT += dt) > RUN.idle * 0.6) { this.idleT = 0; this.again(); } return; } if (quiet && !this.hold && this.waveT > 1.2 && (this.idleT += dt) > RUN.calm) { this.ready = true; this.idleT = 0; this.ev.push({ k: 'way' }); if (RUN.auto) this.advance(); } return; }
    this.waited += dt; this.idleT += dt; if (this.idleT > RUN.idle && !this.left) { /* stand still and they come back */ this.idleT = 0; this.again(); }
  }
  protected again() { for (let i = 0; i < 3; i++) this.add('rush', (this.R() - 0.5) * 6, 32 + i * 1.6).tx = (this.R() - 0.5) * 4; }
  protected add(kind: FoeKind, x: number, z = FAR + this.R() * 4) { const over = this.ground + z - this.road.end, f = super.add(kind, x, z); if (over <= 0) return f; if (kind === 'rush') { const s = f.id % 2 ? 1 : -1; f.x = s * 14; f.z = f.tz = 30 + (f.seed * 97) % 2.4; f.wait = Math.max(0, over - 6) / 3.6; } else if (kind === 'cart' || kind === 'pusher') { f.z -= FAR - 30; f.tz = f.z; } else f.z = f.tz = Math.min(z, this.road.end - this.ground); return f; }
  protected think(f: Foe, dt: number) { if (f.wait !== undefined && f.state !== 'dead' && !f.flee) { /* round the corner of the church */ if ((f.wait -= dt) > 0) return; const s = Math.sign(f.x); f.x -= s * 5.2 * dt; if (Math.abs(f.x) < 4.6) { f.wait = undefined; f.tx = s * f.seed * 3; } return; } if (f.kind === 'taker' && this.running && f.state !== 'dead' && !f.flee) f.z += 3 * dt; super.think(f, dt); }
  get quick() { return super.quick * this.haste[this.stand]; } protected get haste() { return RUN.haste; }
  protected ambush(dt: number) { for (const a of this.ambT) { const was = a[0]; a[0] -= dt; if (was > TUNE.bang && a[0] <= TUNE.bang) this.ev.push({ k: 'door', s: a[1] }); if (a[0] <= 0) for (let i = 0; i < a[2]; i++) { const f = this.add('rush', a[1] * (5.9 + i * 0.5), DOOR_Z + i * 0.9); f.amb = f.sided = true; f.tx = a[1] * (2.4 - i * 1.1); } } this.ambT = this.ambT.filter((a) => a[0] > 0); }
  protected climb(f: Foe, dt: number) { if (this.running) this.breach(f); else super.climb(f, dt); }
}
