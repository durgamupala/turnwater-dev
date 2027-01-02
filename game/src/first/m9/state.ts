import type { Offer } from '../part';
import type { Foe, Input, P3, Sim } from '../sim';
import type { Nav } from '../m2/nav';
import type { Column } from './column';
import { Shaft } from './shaft';
import { Air } from './balloon';
import { Duel } from './duel';
import { Sky } from './wings';
import { Trip } from './trip';
import { BELLY, clamp, cutAt, ground, hyp, type Place, type Spot, STEP, V, wrap, X } from './place';
export { clamp, hyp, V, wrap };
/* What the scenes of "Every noon" share, and what the pictures have to know. No pictures here. */
export const SAMI = { dress: { coat: 0x8b7a5a, gear: 0x6d5a40, man: 1, tone: 1, beard: 0, hat: 'slouch', scale: 0.97 } }, TEMIR = { dress: { coat: 0x55606b, gear: 0x4a3f30, man: 1, beard: 1, tone: 1, hat: 'slouch' } }, TALA = { folk: true, bare: true, dress: { kin: 2, coat: 0x4c5d45, scale: 0.98 } }, ZORA = { folk: true, bare: true, dress: { kin: 2, coat: 0x6d5f74, scale: 0.93 } }, SALTANAT = { folk: true, bare: true, dress: { kin: 2, coat: 0x39414c, scale: 1.03 } }, OLD = { folk: true, bare: true, dress: { kin: 0, coat: 0x4d5258 } };
export const out = (f: Foe) => f.st === 'dead' || f.st === 'fly', live = (S: Sim) => S.foes.filter((f) => !out(f) && f.st !== 'yield');
export interface Hang { a: number; v: number; /** the way it swings */ d: number; t: number }
export interface Big { p: P3; v: P3; held: boolean; sent: boolean; t: number; n: number }
export interface House9 { x: number; z: number; gone: number }
export class Hill {
  /** the rope with the cans above the second trench */ trip = new Trip();
  /** what has been said once already */ private done = new Set<string>(); /** the page turns his eyes there once */ turnTo: [number, number] | null = null;
  // the duel
  nest = 0; /** she's at the sill, 0..1 */ up = 0; /** a glint in her glass */ glint = 0; hats: number[] = []; hatHit: Record<number, number> = {}; tins: number[] = []; long = false; zora: 'here' | 'goes' | 'up' = 'here'; mark = 0; salta: '' | 'free' | 'took' = ''; her: Foe | null = null; bucket = 0; /** she's given up the windows */ hush = false;
  // the field
  /** pieces of the wire: open or not, and how far the cutting is */ wire: { z: number; open: number; s: ReturnType<Place['S']['add']> }[] = []; cow = 0; /** a line of bullets goes over the field */ beam: { z: number; on: boolean; from: P3 } | null = null; crowdT = 0; entry = 0;
  // the telephone
  ring = 0; phone = false; know = [false, false, false]; fooled: '' | 'east' | 'no' = ''; notes = 0;
  // the balloon
  air: Air = new Air(); /** how many guns in the valley are quiet */ eyes = 0; /** the truce */ key = false; /** planes, and the far guns */ sky: Sky = new Sky(); duel: Duel = new Duel();
  // the squads
  smokes: { x: number; z: number; t: number }[] = []; guns: { z: number; x: number; yaw: number; alive: boolean; hot: number }[] = []; men = 24; reserve = 0; /** his palm is down: everybody waits */ palmDown = 0;
  // under the hill
  hang: Hang[] = []; pins = { lift: false, wheel: false }; alarm = 0; left = 300; lamp: P3 | null = null; engine = 0; door = 0;
  // the lift
  shaft: Shaft = new Shaft();
  // the column
  col: Column | null = null;
  // the top
  yaw = -Math.PI / 2; lift = 1; kick = 0; big: Big | null = null; bigR = 0; shots = 0; town: House9[] = []; wheelA = 0; /** both hands on the great wheel */ turning = false; kept: '' | 'keep' | 'blow' = ''; blown = 0; saved = 0; flag = 0; smokeAt: P3[] = [];
  under!: Nav; constructor(public place: Place, public nav: Nav) { place.hang.forEach((h, i) => this.hang.push({ a: 0, v: 0, d: i * 1.7, t: 0 })); place.wires.forEach(() => this.tins.push(0)); for (let k = 0; k < 12; k++) this.town.push({ x: X - 118 - (k % 6) * 13, z: k < 6 ? -11 : 11, gone: 0 }); }
  once(S: Sim, k: string, s = k) { if (this.done.has(k)) return false; this.done.add(k); S.say(s); return true; } forget() { this.done.clear(); }
  clear(S: Sim) { S.foes = []; S.pals = []; S.bullets = []; S.shots = []; S.busy = null; S.hint = ''; S.unseen = false; S.pool = null; this.her = null; this.beam = null; this.smokes = []; this.guns = []; this.big = null; this.lamp = null; this.palmDown = 0; }
  put(S: Sim, x: number, z: number, yaw: number, y = this.floor(S, x, z)) { Object.assign(S.you, { x, z, y, yaw, pitch: 0, gun: 'rifle', ammo: S.mag(), vy: 0, air: 0, peak: -99, climb: null, stun: 0, full: false }); S.ev.push({ k: 'fade', n: 0 }); }
  floor(S: Sim, x: number, z: number, y = 99) { return y > 90 ? ground(x, z) : S.solids.floor(x, z, y); }
  foe(S: Sim, x: number, z: number, st: Foe['st'] = 'run', more: Partial<Foe> = {}) { const f = S.foe('part', x, 0, z, st, more); f.y = more.y ?? S.solids.floor(x, z, ground(x, z) + 0.1); return f; }
  /** one who shoots from behind something and changes his place */ rifle(S: Sim, x: number, z: number, spots: Spot[], more: Partial<Foe> = {}) { const f = this.foe(S, x, z, 'run', more); f.spots = spots.map((s) => [...s] as Spot); S.spot(f); f.s = 3.6 + S.R() * 0.9; return f; }
  /** he does nothing by himself */ still(f: Foe, clip: string, t?: number) { f.mind = () => { if (f.st === 'hit') { if (f.t > 0.5) { f.st = 'aim'; } return true; } f.st = 'aim'; f.clip = clip; f.clipT = t; return true; }; f.clip = clip; f.clipT = t; return f; }
  /** he stands on the step of a trench, comes up, shoots, goes down */ stepper(S: Sim, x: number, z: number, err = 1, far = 70, face = -Math.PI / 2, more: Partial<Foe> = {}) { const f = this.foe(S, x, z, 'aim', { low: false, own: 'step', ...more }), y0 = ground(x, z), M = this; let up = 0, t = 1 + S.R() * 3, shot = 0; f.y = y0; f.yaw = face;
    f.mind = (_f, dt) => { const y = S.you, d = hyp(y.x - f.x, y.z - f.z); if (d < 5.5 && Math.abs(y.y - f.y) < 1.2 || f.act) { f.mind = undefined; f.clip = undefined; f.clipT = undefined; f.low = false; f.spots = [[f.x + 0.3, f.z + 1.5], [f.x + 0.3, f.z - 1.5]]; f.st = 'run'; S.spot(f); f.y = y0; return false; } if (f.st === 'hit') { up = 0; t = 1.5; if (f.t > 0.6) f.st = 'aim'; f.y = y0; return true; } t -= dt; if (t < 0) { if (up) { up = 0; t = 1.6 + S.R() * 2.8; } else { up = 1; t = 2.2 + S.R(); shot = 0.7 + S.R() * 0.5; } } f.y += (y0 + (up ? STEP + 0.02 : 0) - f.y) * Math.min(1, dt * 9); f.st = 'aim'; f.low = !up; if (!up) { f.clip = 'LowLoad'; f.clipT = undefined; return true; } const o = V(f.x + Math.sin(f.yaw) * 0.75, f.y + 1.44, f.z + Math.cos(f.yaw) * 0.75), q = d < far ? S.sees(V(f.x, f.y + 1.6, f.z), far) : null; f.yaw += wrap((q ? Math.atan2(y.x - f.x, y.z - f.z) : face) - f.yaw) * Math.min(1, dt * 5); shot -= dt; f.clip = shot < 0 && shot > -0.2 ? 'FireA' : 'AimA'; f.clipT = shot < 0 && shot > -0.2 ? 0.1 : 9; if (shot < 0 && shot + dt >= 0) { shot = -0.01; if (q && M.calm <= 0) { M.calm = 0.35; S.shootAt(f, o, q, (S.you.duck > 0.5 ? err * 1.8 : err) * (y.speed > 3 ? 1.5 : 1), 60, 9); } else S.ev.push({ k: 'shot', p: o, n: 1 }); } if (shot < -0.4) shot = 1.4 + S.R(); return true; }; return f; }
  /** shots at him come one after another */ calm = 0;
  /** a friend */ mate(S: Sim, x: number, z: number, who: { folk?: boolean; bare?: boolean; dress: Record<string, unknown> } | null, own = '') { return this.foe(S, x, z, 'aim', { side: 0, own, ...(who ?? {}) }); }
  /** he goes there by the ways one can go; true when he's there */ go(S: Sim, f: Foe, x: number, z: number, dt: number, v: number, folk = !!f.folk) { f.s = v; f.st = 'aim'; f.clip = folk ? (v > 2.4 ? 'Run' : 'Walk') : v > 3 ? `Run${'ABCD'[f.id % 4]}` : v > 1.9 ? 'Jog' : 'March'; f.clipT = undefined; return S.go(f, x, z, dt, true); }
  face(f: Foe, x: number, z: number, dt: number, v = 6) { f.yaw += wrap(Math.atan2(x - f.x, z - f.z) - f.yaw) * Math.min(1, dt * v); }
  /** a shell on its way */ shell(S: Sim, from: P3, to: P3, T: number, more: Record<string, unknown> = {}) { S.shots.push({ p: { ...from }, o: from, v: V(), held: false, sent: false, t: 0, T, from: 0, seat: V(), dead: false, to, ...more } as never); S.ev.push({ k: 'cannon', p: from, n: 0 }); }
  off(S: Sim, at: P3, r: number) { return hyp(S.you.x - at.x, S.you.z - at.z) < r && Math.abs(S.you.y - at.y) < 1.8; }
  /** both hands on something for a while */ private job: { t: number; T: number; x: number; z: number; yaw: number; then: () => void; s: string } | null = null; work(S: Sim, T: number, at: { x: number; z: number; yaw: number }, s: string, then: () => void) { this.job = { t: 0, T, ...at, s, then }; }
  get working() { return this.job; }
  /** after every step: what goes on by itself */ step(S: Sim, dt: number, i: Input) { this.calm -= dt; this.kick *= Math.exp(-dt * 3); this.glint = Math.max(0, this.glint - dt); this.mark = Math.max(0, this.mark - dt); this.tins.forEach((t, k) => { if (t > 0) this.tins[k] = Math.max(0, t - dt * 0.8); }); for (const q of this.smokes) q.t -= dt; this.smokes = this.smokes.filter((q) => q.t > 0); if (this.job) { const j = this.job; j.t += dt; S.busy = { x: j.x, z: j.z, yaw: j.yaw, pitch: -0.45 }; S.goal = { s: j.s, at: null, n: Math.round(j.t / j.T * 100), of: 100 }; if (Math.floor(j.t / 0.6) !== Math.floor((j.t - dt) / 0.6)) S.ev.push({ k: 'sound', s: 'metal', n: 0.3 }); if (S.you.hurtT < 0.05) { j.t = Math.max(0, j.t - 0.7); } if (j.t >= j.T) { this.job = null; S.busy = null; j.then(); } } void i; }
  stop(S: Sim) { this.job = null; S.busy = null; }
  offer(S: Sim, s: string, go: () => void) { S.offers.push({ s, go } as Offer); }
  /** nobody stands in anybody, nobody in a wall, and feet are on what's drawn */ tidy(S: Sim) { const y = S.you, l: Foe[] = []; for (const f of S.foes) if (!out(f) && f.own !== 'up' && Math.abs(f.x - y.x) < 40 && Math.abs(f.z - y.z) < 40) l.push(f); for (const f of S.pals) if (!out(f) && f.own !== 'up' && Math.abs(f.x - y.x) < 40 && Math.abs(f.z - y.z) < 40) l.push(f); l.sort((a, b) => a.x - b.x); for (let i = 0; i < l.length; i++) { const a = l[i]; for (let j = i + 1; j < l.length; j++) { const b = l[j]; if (b.x - a.x > 0.6) break; const z = b.z - a.z, x = b.x - a.x, d = hyp(x, z); if (d >= 0.6 || Math.abs(a.y - b.y) > 1.2) continue; const k = d < 0.01 ? 1 : (0.6 - d) / 2 / d, u = d < 0.01 ? 0.3 : x * k, w = d < 0.01 ? 0.2 : z * k; if (a.own !== 'fix') S.solids.move(a, 0.24, -u, -w); if (b.own !== 'fix') S.solids.move(b, 0.24, u, w); } if (a.own !== 'fix') S.solids.move(a, 0.24, 0, 0); if (a.own !== 'step' || !a.mind) { const q = S.solids.floor(a.x, a.z, Math.max(a.y, ground(a.x, a.z) - 0.05)); a.y = q; } } }
  /** hands and legs in the trench: is he in it */ inCut(p: { x: number; z: number }) { return p.x < BELLY.x - 50 && cutAt(p.x, p.z) >= 0; }
  time() { /* what the clock says: noon is when nothing is left */ const s = Math.max(0, Math.ceil(this.left / 5) * 5), m = Math.floor(s / 60), r = s % 60; if (!s) return '12:00'; const a = r ? 59 - m : 60 - m, b = r ? 60 - r : 0; return `11:${String(a).padStart(2, '0')}:${String(b).padStart(2, '0')}`; }
}
export const lookAt = (S: Sim, p: P3) => { const e = S.eye(), L = hyp(p.x - e.x, p.y - e.y, p.z - e.z) || 1, d = [Math.sin(S.you.yaw) * Math.cos(S.you.pitch), Math.sin(S.you.pitch), Math.cos(S.you.yaw) * Math.cos(S.you.pitch)]; return Math.acos(clamp(((p.x - e.x) * d[0] + (p.y - e.y) * d[1] + (p.z - e.z) * d[2]) / L, -1, 1)); };
