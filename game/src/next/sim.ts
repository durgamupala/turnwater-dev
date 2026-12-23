import * as THREE from 'three';

// DEADSTILL rules. No drawing in here: a state, step(), three touch calls and a list of what just happened.
// Motion is a thing you can take. Touch something that moves: it stops dead. Let go: something else leaves with its energy.
export type Kind = 'train' | 'wagon' | 'gunwagon' | 'car' | 'crates' | 'boulder' | 'gun' | 'airship' | 'jet' | 'ball' | 'tower' | 'charge' | 'cart';
export type How = 'still' | 'rail' | 'air' | 'fall' | 'hang' | 'thrown' | 'dead';
export interface Body {
  id: number; kind: Kind; p: THREE.Vector3; v: THREE.Vector3; yaw: number; pitch: number; roll: number; heat: number; dead: number; mark: number;
  mass: number; how: How; group: number; r: number; age: number; hang: number; g: number; goal: THREE.Vector3 | null; energy: number; pull: Body | null; name: string; enemy: boolean; open: boolean; share?: number; cold?: boolean; /** stopped too early: what is left in it, once it shakes free */ loose?: THREE.Vector3; /** times it has shaken free: twice, and nobody can hold it again */ freed?: number; /** plated: the first hand laid on it slips off */ plated?: boolean; /** where a thrown train left the rails */ from0?: THREE.Vector3; slot?: THREE.Vector3; hidden?: boolean;
}
export type Happening =
  | { k: 'stopped'; m: Body; v0: THREE.Vector3 } | { k: 'launched'; m: Body; to: THREE.Vector3; secs: number; big: boolean } | { k: 'blast'; /** where something you threw landed */ own?: boolean; p: THREE.Vector3; size: number; dir?: THREE.Vector3 }
  | { k: 'opened'; m: Body; x: number } | { k: 'pane'; i: number; dmg: number } | { k: 'hurl'; i: number; p: THREE.Vector3; power: number } | { k: 'call'; text: string } | { k: 'gate'; hp: number; hit: number } | { k: 'muzzle'; p: THREE.Vector3 } | { k: 'uproot' } | { k: 'clang'; p: THREE.Vector3 } | { k: 'perfect'; p: THREE.Vector3 } | { k: 'fizzle' } | { k: 'shield'; p: THREE.Vector3; left: number } | { k: 'end'; won: boolean };
/** what the player has won: level 0 to 3 of each */
export interface Perks { twin?: number; heavy?: number; quake?: number; shield?: number; mend?: number; cold?: number }
export interface World { ground(x: number, z: number): number; rail(z: number): number; /** to the screen, in pixels; back = behind the eye */ project(p: THREE.Vector3): { x: number; y: number; back: boolean }; /** where a finger's ray meets the ground, or a far point of sky */ ray(x: number, y: number): THREE.Vector3; random?: () => number }
export interface Stroke { x: number; y: number; ax: number; ay: number; src: Body | null; srcs: Body[]; v0: number; mass: number; to: Body | null; aim: THREE.Vector3; at: Body | null; moved: boolean; t: number; from: THREE.Vector3; over: Body | null; dwell: number; /** how ripe it was: 0.3 early, 1 late, 1.7 at the very last moment */ power: number }

/** energy that takes four fifths of the gate at one blow */
export const GATE_E = 2e9;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), G = 9.8;
export const FOES = 600, OURS = 150, SLOW = 0.15, HOLD = 1.4, REFILL = 2.6, MAGNET = 64, /** the last moment before it lands, in seconds */ RIPE = 0.7, /** taken earlier than this it only bounces off their wall */ HOTENOUGH = 0.6, LIFT = 70, VMAX = 180, SILENCE = 0.08, PANES = 12, L_BR = 90, GATE = V(0, 13, -398);
const MASS: Partial<Record<Kind, number>> = { train: 90, car: 1.1, crates: 2.2, boulder: 9, gun: 1.6, airship: 60, jet: 9, ball: 0.3, tower: 4000, cart: 3 }, NAME: Partial<Record<Kind, string>> = { train: 'train', car: 'car', crates: 'crate stack', boulder: 'boulder', gun: 'cannon', airship: 'airship', jet: 'jet', ball: 'volley', tower: 'tower', charge: 'charge', cart: 'powder wagon' };
export const tons = (m: number) => (m >= 100 ? Math.round(m / 10) * 10 + '' : m >= 10 ? Math.round(m) + '' : m.toFixed(1)) + ' t';
export const kmh = (v: number) => Math.round(v * 3.6) + ' km/h';

export class Sim {
  t = 0; real = 0; bodies: Body[] = []; events: Happening[] = []; panes = new Float32Array(PANES); gate = 1; charge = 1; stroke: Stroke | null = null; over: '' | 'won' | 'lost' = ''; slow = 1; /** the picture may ask for a slower world while it flies with something */ pace = 1; strokes = 0; steals = 0; perfects = 0; taught = false;
  /** enemy foot soldiers: x, z, forward speed; dead > 0 = seconds since they were thrown */
  fx = new Float32Array(FOES); fz = new Float32Array(FOES); fv = new Float32Array(FOES); fdead = new Float32Array(FOES);
  /** how far our own line has run forward, and how fast */
  run = 0; runV = 0; runTo = 0;
  guns: Body[] = []; private id = 1; private group = 1; private beats: [number, () => void][]; private shot: { at: number; f: () => void } | null = null; private rand: () => number; private wave = 0;
  /** rival rounds: panes a battalion breaks per 100 soldiers when its charge reaches the glass */ arrive = 0;
  /** the column got across before the gate broke: a win, but the small one */ held = false;
  /** seconds until the last of the column is over the bridge */ get left() { return Math.max(0, ACROSS - this.t); }
  /** seconds the battle lasted */ get secs() { return this.over ? this.endT : this.t; }
  private endT = 0; private seen = 0;
  /** in a first battle: 0 catch the train, 1 catch what falls, 2 once more; then the player has it */ lesson = 0;
  /** the thing is caught and the finger is off the glass: the next touch says where it goes */ latched = false;
  /** after a loss the same attack hits softer, a little each time */ mercy = 1; /** what their gate began with */ get gate0() { return Math.max(1, this.top0 = Math.max(this.top0, this.gate)); } private top0 = 1;
  /** powers the player has won */ perks: Perks = {}; private shut = 0; private throws = 0; private gateHits = 0;
  /** true once every (4 - level) times */ private nth(level: number, n: number) { return level > 0 && n % (4 - level) === 0; }
  /** how fast time runs while something is held (tap control) */ hold = 0.02;
  /** the world waits for the player's move */ waiting = false;
  /** the tower is out of the ground: only then can the first gate fall */ private thrown = false;
  /** the most of their gate a thrown tower can take, as a share of the whole */ towerCap = 1;
  /** help from your own town: a flight rakes their ranks at p and marks the gate */
  /** something heavy comes down on them */
  crush(p: THREE.Vector3) { this.toss(p, 8.5, 15); }
  rake(p: THREE.Vector3) { this.toss(p, 13, 30); if (this.over) return; const hit = Math.min(this.gate0 * 0.04, Math.max(0, this.gate - this.gate0 * 0.05)); this.gate -= hit; this.say({ k: 'gate', hp: this.gate, hit }); }
  /** their gate holds on by a thread until this many seconds in: a revenge is not over before everything has come */ holdOut = 0;
  private get taughtNow() { return this.simple && this.teach && this.lesson < 3; }
  /** easy: a newcomer's battle, until they have won one */
  constructor(public w: World, public teach = true, public easy = false, /** from the third battle: blows that land together */ public stacks = false, /** the first battles: catch it, throw it back. One tap stops a thing, one tap says where it goes */ public simple = false) {
    this.rand = w.random ?? Math.random; const put = (k: Kind, x: number, z: number, yaw: number, up = 0.05) => { const b = this.add(k, V(x, w.ground(x, z) + up, z)); b.yaw = yaw; b.how = 'still'; return b; };
    this.train(); put('car', -8.5, -15, 0.75); put('boulder', 14, -17, 0, 0.9); put('crates', 8.5, -14, 0.4); put('gun', -13, -33, Math.PI + 0.3); put('car', 17, -31, -0.7); put('boulder', -16.5, -16, 2, 0.9); put('crates', -17, -40, 1); put('boulder', 11, -41, 1, 0.9); put('gun', 13, -52, Math.PI - 0.2); put('boulder', -11, -50, 1, 0.9);
    const s = this.add('airship', V(-14, 58, -176)); s.yaw = -0.42; s.enemy = true; s.how = 'air'; s.r = 17;
    for (let i = 0; i < 12; i++) { const x = -44 + i * 8 + (i > 5 ? 6 : 0), z = -190 - Math.abs(i - 6), g = this.add('gun', V(x, w.ground(x, z), z)); g.enemy = true; g.r = 5; this.guns.push(g); }
    for (let i = 0; i < FOES; i++) { const f = Math.floor(i / 100), c = i % 100, col = c % 20, row = Math.floor(c / 20); this.fz[i] = -112 - Math.floor(f / 3) * 34 - row * 2.1 + Math.sin(i * 1.7) * 0.8 + Math.sin(col * 0.5 + f) * 1.6; this.fx[i] = (f % 3 - 1) * 27 + (col - 9.5) * 1.2 + Math.sin(i * 5.3) * 0.55 + (f % 3 === 1 ? (col < 10 ? -3.4 : 3.4) + w.rail(this.fz[i]) : 0); this.fv[i] = 1.6 + Math.sin(i * 4.1) * 0.1; }
    const twin = (side: number) => () => { this.volley(); this.jet(side); };
    this.beats = [[7.5, () => this.bombs()], [12, () => this.volley()], [13.8, () => this.jet(1)], [17, () => this.jet(-1)], [20, () => this.bombs()], [22, () => this.charging()], [23.5, () => this.jet(1)], [25, () => this.volley()], [27.5, () => this.jet(-1)], [30, () => this.jet(1)], [32.5, () => this.train()], [34.5, () => this.volley()], [37, () => this.jet(-1)], [39, () => this.volley()], [40.5, () => this.bombs()], [43, () => this.jet(1)], [44.5, () => this.train()], [46.5, () => this.jet(-1)], [49, () => this.jet(1)], [51.5, () => this.volley()], [54, () => this.jet(-1)], [58, () => this.uproot()]];
    // the first battle: every blow is big, each a little more than the last, and the tower ends it
    if (simple && easy) this.beats = [[9, () => this.jet(1)], [13, () => this.train()], [19.5, () => this.jet(-1)], [20.3, () => this.jet(1)], [25, () => this.train()], [27, () => this.jet(-1)], [33, () => { this.uproot(); this.thrown = true; }]];
    // the next two: squadrons, so there is always one more coming than you have hands for
    const wing = (at: number, n: number, gap: number): [number, () => void][] => Array.from({ length: n }, (_, i) => [at + i * gap, () => this.jet(i % 2 ? -1 : 1)]);
    if (simple && !easy) this.beats = [...wing(5, 3, 0.7), [10, () => this.train()], ...wing(12, 4, 0.55), [17, () => this.volley()], ...wing(18.5, 5, 0.5), [23, () => this.train()], ...wing(24, 6, 0.45), [30, () => this.uproot()], ...wing(31, 7, 0.45)];
    else if (stacks) this.beats = [...this.beats, [28.5, twin(1)], [43, twin(-1)], [56, twin(1)], [72, () => { twin(-1)(); this.jet(1); }]].sort((a, b) => (a[0] as number) - (b[0] as number)) as typeof this.beats;
  }
  private add(kind: Kind, p: THREE.Vector3): Body { const b: Body = { id: this.id++, kind, p, v: V(), yaw: 0, pitch: 0, roll: 0, heat: 0, dead: 0, mark: 0, mass: MASS[kind] ?? 1, how: 'still', group: this.group++, r: kind === 'train' ? 5 : 3, age: 0, hang: 0, g: 0, goal: null, energy: 0, pull: null, name: NAME[kind] ?? kind, enemy: false, open: false }; this.bodies.push(b); return b; }
  private say(e: Happening) { this.events.push(e); }
  // ---------- what the enemy sends ----------
  private train() { const z = this.t < 1 ? -99 : -200, e = this.add('train', V(this.w.rail(z), 0.55, z)); e.how = 'rail'; e.enemy = true; e.v.set(0, 0, this.t < 1 ? 28 : 34); let last = e; for (let i = 0; i < 4; i++) { const w = this.add(i === 1 ? 'gunwagon' : 'wagon', V()); w.pull = last === e ? e : e; w.age = i; w.group = e.group; last = w; } this.string(e); }
  private balls(from: THREE.Vector3[], secs: number, g: number) { const grp = this.group++; for (const a of from) { const b = this.add('ball', a.clone()); b.group = grp; b.how = 'air'; b.g = g; b.enemy = true; b.mass = 0.32; const to = V(-26 + this.rand() * 52, 0, (this.rand() - 0.5) * 6); b.v.copy(to).sub(a).divideScalar(secs); b.v.y += g * secs * 0.5; this.say({ k: 'muzzle', p: a.clone() }); } }
  private volley() { const a = this.guns.filter((g) => g.how === 'still').map((g) => g.p.clone().add(V(0, 2.5, 4))); if (a.length) this.balls(a, 3.8, 6); }
  private bombs() { const s = this.ship(); if (s && !s.open) this.balls([-14, -5, 4, 13].map((x) => s.p.clone().add(V(x, -14, 4))), 3.4, 3); }
  private charging() { this.wave++; const c = this.add('charge', V(0, 1.5, 0)); c.enemy = true; c.how = 'air'; c.hidden = true; c.mass = 24; let n = 0, z = 0; for (let i = 0; i < 300; i++) if (!this.fdead[i]) { this.fv[i] = 8.2 + Math.sin(i * 4.1) * 0.7; n++; z += this.fz[i]; } if (!n) { this.kill(c); return; } c.mass = 0.08 * n; c.p.set(0, 1.5, z / n); c.v.set(0, 0, 8.2); c.g = 0; }
  private jet(side: number) { const j = this.add('jet', V(side * 70, 92, -330)); j.enemy = true; j.how = 'air'; j.r = 5; j.goal = V(side * 13, 0, 0); j.v.copy(j.goal).sub(j.p).setLength(66); }
  private uproot() { const T = this.add('tower', V(46, 82, -412)); T.enemy = true; T.how = 'air'; T.r = 22; T.g = 5; const s = 8.2; T.v.set(-46 / s, (-80 + 2.5 * s * s) / s, 412 / s); this.say({ k: 'uproot' }); this.say({ k: 'call', text: 'THEY THREW THE TOWER|' }); }
  /** let go, not yet left: the short silence */
  get pending() { return !!this.shot; }
  ship() { return this.bodies.find((b) => b.kind === 'airship' && b.how !== 'dead'); }
  // ---------- the stroke ----------
  private sources() { return this.bodies.filter((b) => b.v.lengthSq() > 9 && (b.freed ?? 0) < 2 && b.kind !== 'cart' && b.kind !== 'wagon' && b.kind !== 'gunwagon' && b.how !== 'dead' && b.how !== 'still' && !(b.how === 'thrown' && b.age < 0.35)); }
  receivers(src: Body | null) { return this.bodies.filter((b) => b !== src && !b.enemy && b.how === 'still' && b.kind !== 'wagon' && b.kind !== 'gunwagon'); }
  /** where a thing is marked and taken: for a broken airship its nose half, which is solid, not the burning gap */
  mark(b: Body) { return b.kind === 'airship' && b.open ? b.p.clone().add(V(15 * Math.cos(b.yaw), -9, -15 * Math.sin(b.yaw))) : b.p; }
  private near(list: Body[], x: number, y: number, px: number, up = 1) { let best: Body | null = null, d0 = px; for (const b of list) { const s = this.w.project(up ? b.p.clone().setY(b.p.y + (b.kind === 'train' ? 3 : 0.8)) : b.p); if (s.back) continue; let d = Math.hypot(s.x - x, s.y - y); if (b.kind === 'airship' && b.open) { const m = this.w.project(this.mark(b)); if (!m.back) d = Math.min(d, Math.hypot(m.x - x, m.y - y)); } if (d < d0) { d0 = d; best = b; } } return best; }
  down(x: number, y: number) {
    if (this.latched && this.stroke) { this.latched = false; this.stroke.moved = true; this.point(x, y); return true; }
    if (this.over || this.stroke || this.charge < 0.3 || this.shot) return false; this.stroke = { x, y, ax: x, ay: y - (this.simple ? 0 : LIFT), src: null, srcs: [], v0: 0, mass: 0, to: null, aim: V(), at: null, moved: false, t: 0, from: V(), over: null, dwell: 0, power: 1 }; this.take(x, y); return true; }
  private take(x: number, y: number) {
    const S = this.stroke!, m = this.simple ? this.nearest(x, y) : this.near(this.sources(), x, y, this.strokes === 0 && this.t < 5 ? 220 : this.steals < 3 ? MAGNET : 46); if (!m) return; if (m.plated) { m.plated = false; this.say({ k: 'clang', p: m.p.clone() }); return; } const all = m.kind === 'ball' && m.how !== 'thrown' ? this.bodies.filter((b) => b.group === m.group && b.how === 'air') : [m]; S.src = m; S.srcs = all; S.mass = all.reduce((a, b) => a + b.mass, 0); S.v0 = m.v.length(); S.power = !this.simple && this.steals && m.enemy ? this.ripe(m) : 1; if (S.power > 1.2) { this.perfects++; this.charge = 1; this.say({ k: 'perfect', p: m.p.clone() }); } S.from.copy(m.p); this.strokes++; this.steals++;
    for (const b of all) { if (b === m || all.length < 4) this.say({ k: 'stopped', m: b, v0: b.v.clone() }); if (S.power < HOTENOUGH && (b.kind === 'jet' || b.kind === 'ball') && b.how === 'air') { b.loose = b.v.clone().multiplyScalar(0.6); b.hang = 1.6; } else { b.loose = undefined; b.hang = 4; } b.v.set(0, 0, 0); b.heat = 0; b.dead = 1; if (b.how === 'rail') { b.how = 'still'; b.enemy = false; } else b.how = 'hang'; b.goal = null; }
    if (m.kind === 'charge') { for (let i = 0; i < 300; i++) if (!this.fdead[i]) this.fv[i] = 0; }
    // the thing best placed to be thrown lights up by itself. A volley is its own best answer, a charge belongs to our line
    if (this.simple) { for (const b of all) if (b.how === 'hang') b.hang = 30; S.to = m; this.mob = this.thick(); S.at = this.guess(); S.aim.copy(S.at ? this.centre(S.at) : GATE); return; }
    S.to = m.kind === 'ball' && all.length > 2 ? m : m.kind === 'charge' ? null : this.best(m); const g = this.guess(); S.at = g; if (g) S.aim.copy(this.centre(g)); else S.aim.set(0, 12, -300);
  }
  /** any touch will do: what is under the finger, or else what will hit us first */
  private nearest(x: number, y: number) { return (this.taughtNow ? null : (this.near(this.sources().filter((b) => b.enemy), x, y, 80) ?? this.near(this.sources().filter((b) => b.kind === 'charge'), x, y, 150))) ?? (this.easy || this.taughtNow ? this.threats()[0]?.b : null) ?? null; }
  /** where a caught thing goes: whatever is near the finger. The first ones cannot miss */
  /** what a caught thing can be thrown at: their gate, whatever else is coming, the thick of their army */
  choices(): { at: Body | null; p: THREE.Vector3; name: string; gain: string }[] {
    const seen = (p: THREE.Vector3) => { const s = this.w.project(p); return !s.back && s.x > 8 && s.x < innerW() - 8 && s.y > 60; }, g = this.stroke?.src ? this.bite(this.stroke.src) : 0, o: { at: Body | null; p: THREE.Vector3; name: string; gain: string }[] = [{ at: null, p: GATE, name: 'GATE', gain: `-${Math.max(1, Math.round(Math.min(this.gate, g) / this.gate0 * 100))}%` }]; if (this.stroke?.src?.kind === 'tower' || this.stroke?.src?.kind === 'charge') return o;   // a tower has one place to go
    for (const b of this.targets()) if (b.kind !== 'cart' && b.kind !== 'gun' && b.how !== 'hang' && b.how !== 'still' && seen(this.centre(b))) o.push({ at: b, p: this.centre(b), name: b.kind.toUpperCase(), gain: b.kind === 'airship' && !b.open ? 'bring it down' : 'stops both' });
    if (this.mob) o.push({ at: null, p: this.mob, name: 'ARMY', gain: 'clear them' });
    const kept: typeof o = [], pts: { x: number; y: number }[] = []; for (const c of o) { const s = this.w.project(c.p); if (pts.some((q) => Math.abs(q.x - s.x) < 76 && Math.abs(q.y - s.y) < 74)) continue; pts.push(s); kept.push(c); } return kept;   // never one mark on top of another
  }
  /** a rival who does not use a thing does not bring it */
  without(k: Kind) { this.bodies = this.bodies.filter((b) => b.kind !== k && !(k === 'train' && b.pull)); }
  /** has thrown one danger into another */ doubled = false;
  /** the thickest of the men now nearest the bridge */ private mob: THREE.Vector3 | null = null;
  private thick() { let best = 14, at: THREE.Vector3 | null = null; for (const x of [-22, -11, 11, 22]) for (let z = -130; z <= -50; z += 10) { let n = 0; for (let i = 0; i < FOES; i++) if (!this.fdead[i] && Math.hypot(this.fx[i] - x, this.fz[i] - z) < 16) n++; n *= 1 + (z + 130) / 160; if (n > best) { best = n; at = V(x, this.w.ground(x, z) + 1, z); } } return at; }
  private point(x: number, y: number) {
    const S = this.stroke; if (!S?.src) return; S.ax = x; S.ay = y; const g = this.taughtNow ? this.guess() : null; if (this.taughtNow) { S.at = g; S.aim.copy(g ? this.centre(g) : GATE); return; }
    if (this.simple) { let d0 = 1e9; for (const c of this.choices()) { const s = this.w.project(c.p), d = Math.hypot(s.x - x, s.y - y); if (d < d0) { d0 = d; S.at = c.at; S.aim.copy(c.p); } } if (!this.easy && !this.taughtNow && d0 > 80) { S.at = null; S.aim.copy(this.w.ray(x, y)); } return; }   /* after the first battle you can miss */
    const gate = this.w.project(GATE), gd = Math.hypot(gate.x - x, gate.y - y), at = this.near(this.targets().filter((b) => b.kind !== 'cart'), x, y, 62, 0); if (gd < 78 && !(at && at.kind !== 'gun')) { S.at = null; S.aim.copy(GATE); } else if (at) { S.at = at; S.aim.copy(this.centre(at)); } else { S.at = null; S.aim.copy(this.w.ray(x, y)); }
  }
  /** seconds until it lands on the bridge */
  eta(b: Body) { if (b.kind === 'tower') return Math.max(0, (-66 - b.p.z) / Math.max(1, b.v.z)); return b.kind === 'charge' ? Math.max(0, (-30 - b.p.z) / b.v.z) : b.how === 'rail' ? Math.max(0, (-7 - b.p.z) / b.v.z) : Math.max(0, -b.p.z / Math.max(1, b.v.z)); }
  /** is it worth throwing at their gate yet? */
  hot(b: Body) { return !this.steals || this.ripe(b) >= HOTENOUGH; }
  /** the longer you dare to wait, the more there is to take */
  ripe(b: Body) { const e = this.eta(b); return e <= RIPE ? 1.7 : 0.25 + 0.75 * Math.pow(Math.max(0, 1 - (e - RIPE) / 3.6), 1.6); }
  private best(src: Body) { const s = this.w.project(src.p); let b: Body | null = null, d0 = 1e9; for (const r of this.receivers(src)) { const q = this.w.project(r.p); if (q.back || q.x < 14 || q.x > innerW() - 14) continue; const d = Math.hypot(q.x - Math.min(330, Math.max(60, s.x)), (q.y - 560) * 0.6) * (r.kind === 'car' ? (this.steals < 2 ? 0.1 : 0.55) : r.kind === 'train' ? 5 : 1); if (d < d0) { d0 = d; b = r; } } return b; }
  /** what can be hit */
  targets() { const T = this.bodies.filter((b) => b.enemy && b.how !== 'dead' && b.how !== 'thrown' && b.kind !== 'wagon' && b.kind !== 'gunwagon' && b.kind !== 'ball' && b.kind !== 'charge' && !(this.stroke?.srcs.includes(b))); return T; }
  private guess() { if (this.simple && (this.stroke?.src?.kind === 'charge' || this.stroke?.src?.kind === 'tower')) return null; if (this.simple && !this.taughtNow) return this.threats().find((q) => q.eta < 3.4 && (q.b.kind === 'jet' || q.b.kind === 'train') && !this.stroke?.srcs.includes(q.b))?.b ?? null; if (this.simple && this.lesson) return null; const s = this.ship(); if (s && !s.open && !this.stroke?.srcs.includes(s)) return s; const j = this.bodies.find((b) => (b.kind === 'jet' || b.kind === 'train') && b.enemy && (b.how === 'air' || b.how === 'rail') && !this.stroke?.srcs.includes(b)); return j ?? this.guns.find((g) => g.how === 'still') ?? null; }
  centre(b: Body) { return b.p.clone().setY(b.p.y + (b.kind === 'train' ? 2.5 : b.kind === 'gun' ? 1 : 0)); }
  aim(x: number, y: number) {
    const S = this.stroke; if (!S) return; if (Math.hypot(x - S.x, y - S.y) > (this.simple ? 24 : 9)) S.moved = true; if (this.simple) { if (!S.src) this.take(x, y); else if (S.moved) this.point(x, y); return; } if (!S.src) { S.x = x; S.y = y; this.take(x, y); if (!S.src) return; } S.ax = x; S.ay = y - LIFT; if (!S.moved) return;
    S.over = this.near(this.receivers(S.src), x, y, 30); const at = this.near(this.targets(), S.ax, S.ay, this.steals < 2 ? 110 : 42, 0), gate = this.w.project(GATE), gd = Math.hypot(gate.x - S.ax, gate.y - S.ay), ad = at ? Math.hypot(this.w.project(at.p).x - S.ax, this.w.project(at.p).y - S.ay) : 1e9;
    if (gd < 32 && gd < ad) { S.at = null; S.aim.copy(GATE); } else if (at) { S.at = at; S.aim.copy(this.centre(at)); } else { S.at = null; S.aim.copy(this.w.ray(S.ax, S.ay)); }
  }
  speed(S = this.stroke) { if (!S || !S.src) return 0; if (S.to === S.src) return this.simple ? 150 : Math.max(70, S.v0); if (!S.to && S.src.kind !== 'charge') return 0; const m = S.to ? S.to.mass : OURS * 0.08; return Math.max(S.to ? 45 : 16, Math.min(S.to ? VMAX : 46, S.v0 * Math.sqrt(S.mass * S.power / m))); }
  up() { if (this.simple && this.stroke?.src && !this.stroke.moved) { this.latched = true; return; } this.go(); }
  private go() {
    const S = this.stroke; if (!S) return; this.stroke = null; this.latched = false; if (this.simple && S.src) { this.lesson++; this.charge = 0.55; } if (!S.src) return; const v = this.speed(S), E = 0.5 * S.mass * 1000 * S.v0 * S.v0 * S.power, cold = !this.simple && S.power < HOTENOUGH, to = S.to, aim = S.aim.clone(), at = S.at, isCharge = S.src.kind === 'charge';
    if (to && to !== S.src && to.how !== 'still') { this.say({ k: 'fizzle' }); return; }
    this.shot = { at: this.real + SILENCE, f: () => {
      if (!to) { if (!isCharge) { this.say({ k: 'fizzle' }); return; } this.runV = v; this.runTo = 95; this.say({ k: 'call', text: `CHARGE!|Their run, ${kmh(v)}, given to our line` }); return; }
      const L = to === S.src ? S.srcs.filter((b) => b.how === 'hang' || (this.simple && b.how === 'still')) : [to]; L.forEach((b, i) => { const goal = aim.clone().add(L.length > 1 ? V((i - (L.length - 1) / 2) * 5, 0, (this.rand() - 0.5) * 8) : V()); if (L.length > 1) goal.y = Math.max(this.w.ground(goal.x, goal.z), aim.y - 1); b.goal = goal; b.how = 'thrown'; b.enemy = false; b.open = false; b.dead = 0; b.hang = 0; b.age = 0; b.g = 0; b.energy = E / L.length; b.share = L.length; b.cold = cold; b.heat = 0.35 + v / 320; (b as Body & { at?: Body | null }).at = at; b.v.copy(goal).sub(b.p).setLength(v); });
      if (this.simple && isCharge) { let n = 0; for (let i = 0; i < 300; i++) if (!this.fdead[i]) { this.fdead[i] = 0.001; n++; this.say({ k: 'hurl', i, p: V(this.fx[i] * 1.03, 1, this.fz[i] + 7), power: 38 }); } this.say({ k: 'blast', p: V(0, 1, to.p.z + 6), size: 3 }); if (n) this.say({ k: 'call', text: `${n} SOLDIERS THROWN BACK|` }); }
      if (this.simple && !isCharge) this.drag(L, at ? GATE.clone() : aim, v);
      this.say({ k: 'launched', m: to, to: aim, secs: aim.distanceTo(to.p) / v, big: E > 8e6 && L.length === 1 });
    } };
  }
  // ---------- time ----------
  step(dtReal: number) { dtReal = Math.max(0, dtReal);
    this.seen = this.real; this.real += dtReal; const S = this.stroke; if (S) { S.t += dtReal; S.dwell = S.over && S.over !== S.to ? S.dwell + dtReal : 0; if (S.dwell > 0.09) S.to = S.over;   // resting on another thing picks it; brushing past does not
      this.charge = this.taughtNow ? 1 : Math.max(0, this.charge - dtReal / (this.simple ? 5 : HOLD)); if (this.charge <= 0) this.go(); } else if (!this.over) this.charge = Math.min(1, this.charge + dtReal / (this.simple ? 1 : REFILL)); if (this.shot && this.real >= this.shot.at) { const f = this.shot.f; this.shot = null; f(); }
    let k = this.stroke || this.shot ? (this.simple && this.stroke ? this.hold : SLOW) : 1; this.waiting = false;
    if (this.simple) { const q = this.threats()[0]; if (!S && !this.shot && !this.over && q) { if (this.taughtNow ? (this.lesson ? q.eta < (this.lesson < 2 ? 1.9 : 1.15) && this.charge > 0.5 : q.b.p.z > -62) : false) { /* slow, never frozen: what is coming goes on coming, up to a point */ k = this.lesson ? (q.b.kind === 'airship' && q.eta > 1.0 ? 0.05 : 0) : q.b.p.z < -56 ? 0.05 : 0; this.waiting = true; } else if (!this.taughtNow && q.eta < 1.3) k = this.easy ? 0.3 : [0.5, 0.36, 0.25, 0.15][this.perks.cold ?? 0]; } }
    if (!this.simple && this.teach && !this.steals && !this.taught && !S) { const T = this.bodies[0]; if (T.kind === 'train' && T.p.z > -34) { k = 0.1; if (T.p.z > -12) this.taught = true; } }   // the first train waits for a first touch, once
    /* the world leans into slow motion as a blow is about to land: less once you have won */ if (!this.simple && !this.stroke && !this.shot && this.steals && this.charge > 0.5 && this.threats().some((q) => q.eta < RIPE + 0.4 && (q.b.freed ?? 0) < 2)) k = Math.min(k, this.easy ? 0.4 : 0.75);
    const want = this.over ? (this.real - this.endAt < 1.4 ? 0.32 : 1) : k * (this.stroke ? 1 : this.pace); this.slow = want < this.slow ? want : Math.min(want, this.slow + dtReal * 6); const dt = dtReal * this.slow; this.t += dt; if (!this.over && this.t >= ACROSS) { this.held = true; for (const b of [...this.bodies]) if (b.enemy && b.how === 'air' && b.kind !== 'airship' && b.kind !== 'cart') this.kill(b); this.end(true, ''); }
    if (!this.over) while (this.beats.length && this.t >= this.beats[0][0]) this.beats.shift()![1](); if (!this.beats.length && !this.over) { const T = this.t; if (this.simple) this.beats.push([T + 1.5, () => this.jet(1)], [T + 4, () => this.train()], [T + 6.5, () => this.jet(-1)], [T + 7.2, () => this.jet(1)]); else this.beats.push([T + 11, () => this.volley()], [T + 14, () => this.train()], [T + 20, () => this.jet(this.rand() < 0.5 ? -1 : 1)]); }
    for (const b of [...this.bodies]) this.move(b, dt); this.foot(dt); this.stock(dt); return dt;
  }
  private string(e: Body) { for (const w of this.bodies) if (w.pull === e) { const back = 11.4 + w.age * 9.1; if (e.how === 'thrown' || e.how === 'fall') { /* the engine goes up and whips its wagons off the rails after it, one by one */ const d = e.v.clone().normalize(), z0 = (e.from0 ??= e.p.clone()), go = e.p.distanceTo(z0), t = Math.min(1, Math.max(0, (go - back * 0.25) / (back * 0.9 + 6))), k = t * t * (3 - 2 * t), rz = z0.z - back, sag = Math.sin(e.age * 3.2 - w.age * 0.9) * 1.6 * k; w.p.set(this.w.rail(rz), 0.62, rz).lerp(e.p.clone().addScaledVector(d, -back).add(V(sag, Math.cos(e.age * 2.7 - w.age) * 1.2 * k, 0)), k); if (w.p.y < 0.6 && w.p.z < -10) w.p.y = 0.6; w.yaw = Math.atan2(this.w.rail(rz + 1) - this.w.rail(rz - 1), 2) * (1 - k) + (e.yaw > 0 ? e.yaw - 0 : e.yaw) * k; w.pitch = e.pitch * k; w.roll = Math.sin(e.age * 2.4 - w.age * 0.8) * 0.5 * k; } else { const z = e.p.z - back; w.p.set(this.w.rail(z), 0.62, z); w.yaw = Math.atan2(this.w.rail(z + 1) - this.w.rail(z - 1), 2); } w.v.copy(e.v); w.heat = e.heat * 0.45; w.dead = e.dead; w.how = e.how; } }
  private kill(b: Body) { b.how = 'dead'; this.bodies = this.bodies.filter((x) => x !== b && x.pull !== b); }
  private move(b: Body, dt: number) {
    if (b.pull) return; b.age += dt; const sp = b.v.length(); if (b.how !== 'thrown' && b.kind !== 'airship') b.heat = b.how === 'rail' ? 0.9 : b.kind === 'ball' ? (b.how === 'air' ? 1 : 0.15) : b.how === 'air' && sp > 5 ? 0.9 : 0;
    if (b.how === 'hang') { if (this.simple && b.kind === 'airship') { const k = Math.min(1, (this.real - this.seen) * 3.5); b.p.lerp(AWAY, k); }   /* held aside, so you can see what you throw it at */ b.hang -= dt; if (b.hang <= 0) { if (b.kind === 'charge') { this.kill(b); for (let i = 0; i < 300; i++) if (!this.fdead[i] && !this.fv[i]) this.fv[i] = 1.6; return; } if (b.loose) { b.how = 'air'; b.enemy = true; b.dead = 0; b.freed = (b.freed ?? 0) + 1; if (b.kind === 'ball') { const s = 2.6, x = Math.max(-40, Math.min(40, b.p.x)); b.v.set((x - b.p.x) / s, -b.p.y / s + b.g * s * 0.5, -b.p.z / s); } else b.v.copy(b.loose); b.loose = undefined; return; } b.how = 'fall'; b.dead = 0; } return; }
    if (b.kind === 'cart') { const w = b.age * 0.42; b.p.set(Math.sin(w) * 58, 23, -395); b.yaw = Math.cos(w) > 0 ? Math.PI / 2 : -Math.PI / 2; return; }
    if (b.how === 'rail') { if (this.steals) b.v.z *= Math.exp(0.22 * dt); b.p.z += b.v.z * dt; b.p.x = this.w.rail(b.p.z); b.yaw = Math.atan2(this.w.rail(b.p.z + 1) - this.w.rail(b.p.z - 1), 2); const wall = this.bodies.find((o) => o !== b && o.kind === 'train' && o.how === 'still' && o.p.z > b.p.z && o.p.z - b.p.z < 58); if (wall) { this.say({ k: 'blast', p: b.p.clone().add(V(0, 3, 6)), size: 3 }); this.say({ k: 'call', text: 'BLOCKED|The dead train was a wall' }); this.toss(b.p, 13, 13); this.kill(b); this.kill(wall); return; } this.string(b); if (b.p.z > -7) { this.strike(b.p.x, 3); this.say({ k: 'blast', p: b.p.clone().add(V(0, 2, 5)), size: 3 }); b.how = 'fall'; b.v.set(0, 3, 13); } return; }
    if (b.how === 'still') { if (b.kind === 'train') { /* a caught engine is lifted off its rails, nose up, so you see that you have it */ const up = this.stroke?.src === b ? 1 : 0, k = Math.min(1, (this.real - this.seen) * 5); b.p.y += (0.55 + up * (10 + Math.sin(this.real * 1.7) * 0.5) - b.p.y) * k; b.pitch += ((-0.24 + Math.sin(this.real * 1.1) * 0.03) * up - b.pitch) * k; /* and turned side on, so boiler, wheels and chimney all read */ b.yaw += (Math.atan2(this.w.rail(b.p.z + 1) - this.w.rail(b.p.z - 1), 2) + (0.95 + Math.sin(this.real * 0.8) * 0.05) * up - b.yaw) * k * 0.6; this.string(b); } return; }
    if (b.kind === 'charge' && b.how !== 'thrown') { b.p.addScaledVector(b.v, dt); if (b.p.z > -34) { this.kill(b); if (this.arrive) { let n = 0; for (let i = 0; i < 300; i++) if (!this.fdead[i]) n++; const panes = this.arrive * n / 100; for (let k = 0; k < Math.ceil(panes); k++) this.strike((this.rand() - 0.5) * 60, 0, Math.min(1, panes - k)); } if (this.arrive && !this.over) { for (const x of [-24, 0, 22]) this.say({ k: 'blast', p: V(x, 1, -8), size: 2.6 }); this.say({ k: 'call', text: 'THE CHARGE BROKE THROUGH|Stop the soldiers before they reach the glass' }); } for (let i = 0; i < 300; i++) this.fv[i] = Math.min(this.fv[i], 3); } return; }
    if (b.kind === 'airship' && b.how === 'air' && !b.open) { b.p.x = -14 + Math.sin(this.t * 0.25) * 5; b.p.y = 58 + Math.sin(this.t * 0.4); return; }
    if (b.how === 'fall') { b.v.y -= G * dt; b.p.addScaledVector(b.v, dt); b.pitch += dt * 0.25; if (b.kind === 'train') this.string(b); const g = Math.max(-60, this.w.ground(b.p.x, b.p.z)); if (b.p.y < g + b.r * 0.4) { const big = b.kind === 'airship' ? 5 : b.kind === 'tower' ? 6 : b.kind === 'ball' ? 0.7 : 2.4; this.say({ k: 'blast', p: b.p.clone(), size: big }); this.toss(b.p, big * 5, 8 + big * 2); this.kill(b); } return; }
    // in the air: theirs falls on the bridge, ours goes where it was sent
    if (b.how === 'thrown') { const A = (b as Body & { at?: Body | null }).at; if (A && A.how !== 'dead' && b.goal) { b.goal.copy(this.centre(A)); b.v.copy(b.goal).sub(b.p).setLength(sp); } }
    b.v.y -= b.g * dt; const q = b.p.clone(); b.p.addScaledVector(b.v, dt); const d = b.v.clone().normalize();
    if (b.kind === 'tower') { b.pitch = Math.min(1.45, b.pitch + dt * 0.24); } else if (b.kind === 'airship') b.pitch = 0; else if (b.kind !== 'ball') { b.yaw = Math.atan2(d.x, d.z); b.pitch = -Math.asin(THREE.MathUtils.clamp(d.y, -1, 1)); if (b.how === 'thrown') b.roll = Math.sin(b.age * 4) * 0.7; } if (b.kind === 'train') this.string(b);
    if (b.how === 'thrown' && b.goal) {
      if (b.p.y < 7) for (let s = 0; s <= 1; s += 0.5) this.toss(q.clone().lerp(b.p, s), b.mass > 5 ? 6.5 : 3.6, b.mass > 5 ? 13 : 9);
      const go = b.goal.clone().sub(q), hit = go.dot(d) <= sp * dt + 0.5; if (hit) { this.land(b, b.goal.clone()); return; } if (b.age > 7) this.kill(b); return;
    }
    if (b.kind === 'jet' && b.enemy) b.v.multiplyScalar(Math.exp(0.2 * dt));
    if (b.kind === 'airship') b.roll = Math.sin(this.t) * 0.03;
    if (b.kind === 'tower' ? b.p.z > -66 : b.p.y < (b.kind === 'airship' ? 9 : 0.6) && b.p.z > -9) { const n = b.kind === 'ball' ? 0 : b.kind === 'jet' ? 1 : b.kind === 'airship' ? 2.4 : 5; this.strike(b.p.x, n, b.kind === 'ball' ? 0.5 : 1); if (b.kind === 'tower') for (const x of [-16, 2, 19]) this.say({ k: 'blast', p: V(x, 3, -10), size: 4 }); else this.say({ k: 'blast', p: b.p.clone(), size: b.kind === 'ball' ? 0.8 : b.kind === 'jet' ? 2.6 : 5 }); this.kill(b); return; }
    if (b.p.y < this.w.ground(b.p.x, b.p.z)) { this.say({ k: 'blast', p: b.p.clone(), size: b.kind === 'ball' ? 0.8 : 2.5 }); this.toss(b.p, 6, 10); this.kill(b); }
  }
  private get wall() { return GATE_E * (this.easy ? 0.4 : 1); }
  /** what they lose in the field they cannot put behind the gate; but only a hit on it opens it */
  private chip(d: number) { if (!this.simple && this.gate > 0.3) { this.gate = Math.max(0.3, this.gate - d); this.say({ k: 'gate', hp: this.gate, hit: d }); } }
  /** 1 for winning, 1 for the glass, 1 for nerve */
  get stars() { return this.held ? 1 : this.over === 'won' ? 1 + (this.whole >= 8 ? 1 : 0) + ((this.simple ? this.whole === PANES : this.perfects >= 3) ? 1 : 0) : 0; }
  get whole() { let n = 0; for (const p of this.panes) if (p <= 0) n++; return n; }
  /** what each thing takes off their gate, in the tap battles */
  private bite(b: Body) { return (({ train: 0.3, airship: 0.34, jet: 0.17, charge: 0.26, ball: 0.14, tower: 1 } as Partial<Record<Kind, number>>)[b.kind] ?? 0.15) * (b.kind === 'tower' ? (this.hold === 1 ? 0.35 : 1) : this.easy ? 0.65 : (this.hold === 1 ? 0.24 : 0.36) * (1 + 0.25 * (this.perks.heavy ?? 0))); }
  /** a thrown thing arrives */
  private land(b: Body, p: THREE.Vector3) {
    const A = (b as Body & { at?: Body | null }).at, E = b.energy, size = Math.min(5, Math.max(0.9, Math.pow(E / 1e6, 0.33))), dir = b.v.clone().normalize(), label = `${b.kind === 'ball' ? 'Their own volley' : tons(b.mass) + ' ' + b.name} at ${kmh(b.v.length())}`;
    if (b.cold && (A?.kind === 'cart' || p.distanceTo(GATE) < 14)) { this.say({ k: 'clang', p: p.clone() }); if (b.kind === 'ball') { if (this.t - this.rang > 1) { this.rang = this.t; this.say({ k: 'call', text: 'THEY BOUNCED|Wait longer: closer is hotter' }); } this.kill(b); return; } this.say({ k: 'call', text: 'IT BOUNCED|Wait longer: closer is hotter' }); b.how = 'fall'; b.heat = 0; b.goal = null; b.p.copy(p).addScaledVector(dir, -7); b.v.set((this.rand() - 0.5) * 12, 15, 26); return; }
    if (A?.kind === 'cart' && A.how !== 'dead') { const hit = Math.min(1, Math.sqrt(E / this.wall) * 1.9); this.kill(A); this.cartAt = this.t + 5; this.gate = Math.max(0, this.gate - hit); if (this.gate < 0.04) this.gate = 0; this.say({ k: 'gate', hp: this.gate, hit }); this.say({ k: 'blast', own: true, p: p.clone().add(V(0, 0, 6)), size: 4.6 }); if (this.gate <= 0) this.end(true, label); else this.say({ k: 'call', text: `POWDER WAGON!|${label}` }); this.kill(b); return; }
    if (p.distanceTo(GATE) < 14) { const n = b.share ?? 1, hit = this.simple ? (b.kind === 'tower' ? Math.min(this.bite(b), this.gate0 * this.towerCap) : this.bite(b)) / n : Math.min(1, Math.sqrt(E * n / this.wall) * 0.8 / n); this.gate = Math.max(this.simple && this.easy && !this.thrown ? 0.12 : this.t < this.holdOut ? this.gate0 * 0.05 : 0, this.gate - hit); if (this.gate < 0.04) this.gate = 0; this.say({ k: 'gate', hp: this.gate, hit }); this.say({ k: 'blast', own: true, p: p.clone().add(V(0, 0, 8)), size: this.simple && b.kind !== 'ball' ? 5 : Math.max(2.5, size) }); if (b.kind === 'tower') for (const x of [-26, -12, 13, 27]) this.say({ k: 'blast', own: true, p: p.clone().add(V(x, Math.abs(x) * 0.5 - 6, 10)), size: 5 }); if (this.simple && !(b as Body & { twin?: boolean }).twin && b.kind !== 'ball') this.reward(); if (this.gate <= 0) this.end(true, label); else if (b.kind !== 'ball' && b.kind !== 'charge') this.say({ k: 'call', text: `GATE HIT|${label}` }); this.kill(b); return; }
    this.say({ k: 'blast', own: true, p: p.clone().addScaledVector(dir, -1), size, dir: V(dir.x * 0.3, 0.6, dir.z * 0.3) });
    if (A && A.how !== 'dead') {
      if (A.kind === 'airship') { if (!A.open) { A.open = true; this.say({ k: 'opened', m: A, x: 3 }); this.chip(0.12); this.say({ k: 'call', text: `DIRECT HIT|${label}` }); const s = 5.6; A.how = 'air'; A.g = 2.2; A.goal = null; A.v.copy(V(6, 6, 0)).sub(A.p).divideScalar(s); A.v.y += 1.1 * s; A.heat = 0; } else { this.kill(A); this.say({ k: 'blast', own: true, p: A.p.clone(), size: 5 }); } }
      else if (A.kind === 'gun') { let n = 0; for (const g of this.guns) if (g.how === 'still' && g.p.distanceTo(p) < 9 + size * 5) { n++; this.say({ k: 'blast', own: true, p: g.p.clone(), size: 1.6 }); this.kill(g); } if (n > 2) this.say({ k: 'call', text: `${n} GUNS GONE|${label}` }); }
      else { this.say({ k: 'blast', own: true, p: A.p.clone(), size: 3.2 }); this.chip(0.04); this.say({ k: 'call', text: this.simple ? ((this.doubled = true), 'BOTH STOPPED') + `|${label}` : `${A.name.toUpperCase()} DOWN|${label}` }); this.kill(A); } }
    else for (const g of this.guns) if (g.how === 'still' && g.p.distanceTo(p) < 6 + size * 4) { this.kill(g); this.say({ k: 'blast', own: true, p: g.p.clone(), size: 1.6 }); }
    if (this.simple && !A && p.y < 16) { const n = this.toss(p, b.mass > 5 ? 19 : 11, 16); this.say({ k: 'blast', own: true, p: p.clone().setY(2), size: 5 }); if (n > 5) this.say({ k: 'call', text: `${n} SOLDIERS DOWN|${label}` }); } else this.toss(p, 4 + size * 3.2, 9 + size * 2); if (b.mass < 5 && b.kind !== 'ball' && A && A.kind !== 'gun') { b.goal = p.clone().addScaledVector(dir, 260); (b as Body & { at?: Body | null }).at = null; b.energy *= 0.3; if (b.goal.y < 5) this.kill(b); } else this.kill(b);
  }
  /** a good hit on the gate pays out in what you have won */
  private reward() {
    this.gateHits++; const P = this.perks;
    if (P.quake) { const L = Array.from({ length: FOES }, (_, i) => i).filter((i) => !this.fdead[i]).sort((a, b) => this.fz[b] - this.fz[a]).slice(0, [0, 40, 90, 160][P.quake]); for (const i of L) { this.fdead[i] = 0.001; this.say({ k: 'hurl', i, p: V(this.fx[i] * 0.94, 1, this.fz[i] + 6), power: 24 }); } if (L.length) for (const x of [-18, 0, 18]) this.say({ k: 'blast', p: V(x, 1, this.fz[L[0]] - 4), size: 1.6 }); }
    if (this.nth(P.mend ?? 0, this.gateHits)) { let w = -1; for (let i = 0; i < PANES; i++) if (this.panes[i] > 0 && (w < 0 || this.panes[i] > this.panes[w])) w = i; if (w >= 0) { this.panes[w] = 0; this.say({ k: 'pane', i: w, dmg: 0 }); } }
  }
  /** the next danger is dragged along behind a throw */
  private drag(L: Body[], aim: THREE.Vector3, v: number) {
    if (!this.nth(this.perks.twin ?? 0, ++this.throws)) return; const b = this.threats().find((q) => (q.b.kind === 'jet' || q.b.kind === 'train') && q.eta < 6 && !L.includes(q.b))?.b; if (!b) return;
    this.say({ k: 'stopped', m: b, v0: b.v.clone() }); b.goal = aim.clone(); b.how = 'thrown'; b.enemy = false; b.age = 0; b.g = 0; b.dead = 0; b.hang = 0; b.heat = 0.8; (b as Body & { twin?: boolean }).twin = true; b.v.copy(aim).sub(b.p).setLength(v); this.say({ k: 'call', text: 'TWIN THROW|' });
  }
  private toss(p: THREE.Vector3, r: number, power: number) { let n = 0; if (p.y > 16) return 0; for (let i = 0; i < FOES; i++) if (!this.fdead[i] && Math.hypot(this.fx[i] - p.x, this.fz[i] - p.z) < r) { this.fdead[i] = 0.001; this.say({ k: 'hurl', i, p: p.clone(), power }); n++; } return n; }
  /** the bridge is hit at x: n panes each side of it lose `d` */
  private strike(x: number, n: number, d = 1) {
    if (this.over) return; if (n && this.shut < (this.perks.shield ?? 0)) { this.shut++; this.say({ k: 'shield', p: V(x, 5, 0), left: (this.perks.shield ?? 0) - this.shut }); return; } if (n) n = Math.min(Math.max(n, 3.5), n * this.mercy); /* one hit never takes more than about a third of the bridge, so there is always a next catch */ else d *= this.mercy; if (this.easy) { if (n) n *= 0.45; else d *= 0.45; }
    const w = L_BR / PANES, c = Math.min(PANES - 1, Math.max(0, Math.floor((x + L_BR / 2) / w))), was = this.panes.slice(); let left = n === 0 ? d : n;
    // the nearest glass still standing takes it, so no hit is ever wasted on a hole
    for (let a = 0; a < PANES && left > 0.01; a++) for (const i of a ? [c - a, c + a] : [c]) if (i >= 0 && i < PANES && this.panes[i] < 1 && left > 0.01) { const q = Math.min(left, 1 - this.panes[i]); this.panes[i] += q; left -= q; if (this.panes[i] > 0.94) this.panes[i] = 1; if (n === 0) left = 0; }
    let gone = 0; for (let i = 0; i < PANES; i++) { if (this.panes[i] !== was[i]) this.say({ k: 'pane', i, dmg: this.panes[i] }); if (this.panes[i] >= 1) gone++; } if (gone >= 9) this.end(false, '');
  }
  private endAt = 0;
  private end(won: boolean, label: string) { if (this.over) return; this.endAt = this.real; this.endT = this.t; this.over = won ? 'won' : 'lost'; this.stroke = null; this.say({ k: 'call', text: this.held ? 'THEY ARE ACROSS|' : won ? `THE GATE IS OPEN|${label}` : 'THE BRIDGE IS GONE|' }); this.say({ k: 'end', won }); }
  private foot(dt: number) {
    if (this.runV > 0) { this.run += this.runV * dt; this.runV *= Math.exp(-dt * 0.25); for (let s = -20; s <= 20; s += 8) this.toss(V(s, 1, -24 - this.run), 5, 9); if (this.run > this.runTo) this.runV = 0; } else if (this.run > 0) this.run = Math.max(0, this.run - 9 * dt);
    let at = 0; for (let i = 0; i < FOES; i++) { if (this.fdead[i]) { this.fdead[i] += dt; if (this.fdead[i] > 9 && !this.over) { this.fdead[i] = 0; this.fz[i] = -330 - (i % 40); this.fx[i] = ((i * 7.3) % 90) - 45; if (Math.abs(this.fx[i]) < 5) this.fx[i] += 10; this.fv[i] = 6; } continue; } this.fz[i] += this.fv[i] * dt; const half = 24 - this.fz[i] * 0.12; if (Math.abs(this.fx[i]) > half) this.fx[i] += (Math.sign(this.fx[i]) * half - this.fx[i]) * Math.min(1, dt * 2); if (this.fz[i] > -29 - (i % 5) * 1.6 - this.run) { this.fz[i] = -29 - (i % 5) * 1.6 - this.run; at++; if (this.rand() < dt * 0.16) this.toss(V(this.fx[i], 1, this.fz[i]), 0.6, 5); } }
    if (at > 30 && this.rand() < dt * at * 0.006) { const i = Math.floor(this.rand() * PANES); this.strike((i + 0.5) * L_BR / PANES - L_BR / 2, 0, 0.12); }
  }
  /** the battlefield keeps shaking loose things to throw: when few are left, one rolls down from the cliffs */
  private stock(dt: number) {
    if (this.cartAt && this.t > this.cartAt && !this.over) { this.cartAt = 0; const c = this.add('cart', V(0, 23, -395)); c.enemy = true; c.how = 'air'; c.age = this.rand() * 15; c.r = 5; }
    for (const b of this.bodies) if (b.slot) { const k = Math.min(1, dt * 2.6); b.p.x += (b.slot.x - b.p.x) * k; b.p.z += (b.slot.z - b.p.z) * k; b.roll += (b.slot.x - b.p.x) * k * -0.5; b.p.y = this.w.ground(b.p.x, b.p.z) + b.slot.y; if (Math.abs(b.p.x - b.slot.x) < 0.1) b.slot = undefined; }
    if ((this.next -= dt) > 0) return; this.next = 3; const near = this.bodies.filter((b) => !b.enemy && b.how === 'still' && !b.pull && b.p.z > -45); if (near.length >= 6) return;
    const free = SLOTS.filter(([x, z]) => !near.some((b) => Math.hypot(b.p.x - x, b.p.z - z) < 5)); if (!free.length) return; const [x, z] = free[Math.floor(this.rand() * free.length)], k: Kind = (['boulder', 'crates', 'car', 'boulder', 'gun'] as Kind[])[Math.floor(this.rand() * 5)], up = k === 'boulder' ? 0.9 : 0.05, x0 = Math.sign(x) * 27; const b = this.add(k, V(x0, this.w.ground(x0, z) + up, z)); b.how = 'still'; b.yaw = this.rand() * 6; b.slot = V(x, up, z);
  }
  private rang = -9; private next = 6; private cartAt = 9;
  /** what is coming at the bridge, soonest first */
  threats() { const o: { b: Body; eta: number }[] = []; const seen = new Set<number>(); for (const b of this.bodies) { if (!b.enemy || b.pull || b.how === 'dead' || b.how === 'hang' || b.v.lengthSq() < 9 || seen.has(b.group)) continue; seen.add(b.group); const eta = this.eta(b); if (eta < 9) o.push({ b, eta }); } return o.sort((a, b) => a.eta - b.eta); }
}
/** where a wreck too big to see past is held */
const AWAY = V(-31, 34, -92);
/** how long our column needs to cross */
const ACROSS = 90;
const SLOTS = [[-8.5, -15], [8.5, -14], [14, -17], [-16.5, -16], [-13, -33], [17, -31], [-17, -40], [11, -41]];
const innerW = () => (typeof innerWidth === 'number' ? innerWidth : 390);
