// "The Night of Torches": the era I finale and the first battalion battle. The band's lines against the Unturner's Hollow
// host, in the open meadow east of the camp with the sun going down behind them. You stand in the front rank with the
// ordinary fight (strike, dodge, Freeze, Rewind, the time loop); every Echo you have saved stands in the army, and the two
// best lead the flanks. battleSim.ts holds the rules of the lines; this file draws them, hands the nearest Hollow over to
// FightChapter as full opponents, and turns your powers into army-sized ones:
//   HOLD / CHARGE / FALL BACK    the line you are standing in
//   FREEZE on a coming charge    everyone in a lane 8 m wide, 3 s
//   REWIND after a broken clash  your line runs back 3 s and the fallen get up, once a battle
// Four phases, each fought again from its start when you fall or your line breaks: the scouts, the host, the last host,
// and the champion, alone with you inside a ring of torches.
import * as THREE from 'three';
import { kick } from '../juice';
import type { Terrain } from '../world/terrain';
import { valleyArena, wave, type Arena, type Kind, type Spawn } from './arena';
import { ANSWER, BattleSim, type Host, type Intent, type Man, type Order } from './battleSim';
import type { CrowdApi, CrowdKind } from './crowdStandin';
import type { Life } from './echoes';
import { fx, type FightChapter, type Unit } from './fight';
import { Torches } from './torches';

/** the field: flat open meadow 340 m from the camp; U points at them, into the dusk sun */
export const FIELD = { x: 585, z: -296, ang: 215 * Math.PI / 180, r: 46 };
const UX = Math.cos(FIELD.ang), UZ = Math.sin(FIELD.ang), RX = -UZ, RZ = UX;
const BAND = ['t_man2.glb', 't_woman1.glb', 't_man6.glb', 't_woman4.glb', 't_woman2.glb', 't_woman5.glb'], HOLLOW = ['hollow/t_man2.glb', 'hollow/t_man3.glb', 'hollow/t_man5.glb'];
export const crowdFiles = (player: string) => [...BAND, ...HOLLOW, player];
const NEAR = 7, FAR = 10, FULL = 9, FREEZE_S = 3, FREEZE_AGAIN = 11, PULL = 2.2;
const KINDS: Record<string, Kind> = { hollow: 'runner', brute: 'brute', thrower: 'thrower' };
const WORDS: Record<Intent, { t: string; how: string; o: Order }> = {
  charge: { t: 'THEY WILL CHARGE', how: 'HOLD the line. Or FREEZE them as they run, then CHARGE', o: 'hold' },
  shards: { t: 'SHARDS ARE COMING', how: 'CHARGE the throwers before the sky falls on you', o: 'charge' },
  slam: { t: 'THE BRUTES WILL SLAM', how: 'FALL BACK out of the red', o: 'back' } };
const ORDERS: [Order, string][] = [['hold', 'HOLD'], ['charge', 'CHARGE'], ['back', 'FALL BACK']];
const SIDE = ['LEFT', 'CENTRE', 'RIGHT'];

type Full = { u: Unit; m: Man; duel: boolean; st: Man['st'] };

/** who comes, sized to our own army: more Echoes always leave you better off */
export function hosts(ours: number, cap: number): Host[] {
  return [[1.1, 0, 0], [1.3, 0.05, 0.12], [1.5, 0.08, 0.12]].map(([k, b, t]) => { const n = Math.round(ours * k + 8), brute = b ? Math.round(2 + n * b) : 0, thrower = t ? Math.round(2 + n * t) : 0;
    return { hollow: n - brute - thrower, brute, thrower, field: Math.min(cap, Math.round(ours * 0.95 + 5)) }; });
}

export class BattleArena implements Arena {
  id = 'b1'; start; face; ground; spawns: THREE.Vector3[]; ember = null; escape = 999; player: Arena['player']; lives = 2; noFold = true; lines: Arena['lines']; waves: Spawn[][];
  sim = new BattleSim(); echoes: number; army: number; cap: number;
  private group = new THREE.Group(); private bodies = new Map<Man, number>(); private kinds = new Map<Man, string>(); private full = new Map<Man, Full>(); private pool: Partial<Record<Kind, Unit[]>> = {};
  private saves: (ReturnType<BattleSim['save']> | null)[] = []; private hosts: Host[]; private phase = 0; private loops = 0; private lastPos = new THREE.Vector3(); private broke = -1;
  private iceCd = 0; private tell: { i: Intent; line: number; T: number; t: number } | null = null; private seen: Record<Intent, number> = { charge: 0, shards: 0, slam: 0 }; private el: Record<string, HTMLElement> = {}; private built = false;
  private torches: Torches; private shards: THREE.InstancedMesh; private flying: { from: THREE.Vector3; to: THREE.Vector3; t: number; T: number }[] = []; private marks: THREE.InstancedMesh; private frost: THREE.Mesh; private frostT = 9;
  private openT = 0; private openFor = 0; private clock = 0; private sndT = 0; private killT = 0; private answered = 0; private asked = 0; private right = 0; private called = false;

  constructor(private terrain: Terrain, private crowd: CrowdApi, lives: Life[], opts: { cap: number; opening?: boolean }) {
    const V = valleyArena(terrain); this.ground = V.ground; this.player = { ...V.player }; this.cap = opts.cap; this.openFor = opts.opening ? 6 : 0;
    this.echoes = lives.length; const n = Math.min(opts.cap, 20 + 6 * lives.length); this.army = n;
    // the two best Echoes lead the flanks: judgement from their rating, and a cold hand if they fought with Freeze
    const best = [...lives].sort((a, b) => b.rating - a.rating).slice(0, 2).map((l) => ({ wits: 0.6 + l.rating / 330, cold: l.freeze }));
    this.sim.muster(n - lives.length, lives.length, best); this.hosts = hosts(n, opts.cap);
    this.start = this.at(-3.4, 0); this.face = this.at(10, 0);
    this.spawns = [this.at(9, 0), this.at(6, -8), this.at(6, 8), this.at(-8, 5), this.at(-8, -5)];
    this.waves = [[], [], [], wave('a:0:1.6 r:1:9 r:2:10 r:3:22 r:4:23')];
    this.sim.host(this.hosts[0], 1);
    this.lines = { open: '', wave: (k) => k === 1 ? 'THE FIRST OF THEM\n\u201cYOU BROUGHT AN ARMY. I UNMADE IT ONCE ALREADY.\u201d' : k === 2 ? 'THE HOST\n\u201cTHEY DIED FOR YOU. WATCH THEM DO IT AGAIN.\u201d' : k === 3 ? 'THE LAST OF THEM\n\u201cPUT OUT THE TORCHES.\u201d' : 'THE LINES FALL SILENT.\nIT IS YOU AND HIS CHAMPION',
      held: (k) => k === 3 ? 'THEY ARE RUNNING' : 'THEY BREAK! THE LINE HOLDS', spawned: (k) => k === 'alpha' ? ['HE TURNS EVERY BLOW.\nFREEZE HIM, THEN HIT HIM', 2.8] : null,
      won: ['The torches burned until morning.', 'Nobody on Veyra has ever stood in a line before. They will remember how.'], lost: ['The torches went out one by one.', 'The host walked on to the camp.'] };
    this.group.add(crowd.group);
    this.torches = new Torches(20); this.group.add(this.torches.group); this.plant();
    this.shards = new THREE.InstancedMesh(new THREE.OctahedronGeometry(0.1, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.6, 0.8, 2) }), 60); this.shards.frustumCulled = false; this.shards.count = 0; this.group.add(this.shards);
    // where a slam will land: a red disc that fills as the brutes raise their arms
    const disc = new THREE.CircleGeometry(1, 40).rotateX(-Math.PI / 2);
    const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, uniforms: { e: { value: 1 } },
      vertexShader: 'attribute float k; varying vec2 vP; varying float vK; void main(){ vP = position.xz; vK = k; gl_Position = projectionMatrix * viewMatrix * modelMatrix * instanceMatrix * vec4(position, 1.0); }',
      fragmentShader: 'varying vec2 vP; varying float vK; uniform float e; void main(){ float r = length(vP); if (r > 1.0) discard; float rim = smoothstep(0.90, 0.97, r); float fill = smoothstep(vK + 0.02, vK - 0.02, r) * 0.32; gl_FragColor = vec4(vec3(2.6, 0.45, 0.12) * e, max(rim * 0.85, fill)); }' });
    this.marks = new THREE.InstancedMesh(disc, mat, 12); this.marks.geometry.setAttribute('k', new THREE.InstancedBufferAttribute(new Float32Array(12), 1)); this.marks.frustumCulled = false; this.marks.count = 0; this.marks.renderOrder = 2; this.group.add(this.marks);
    // the lane an army Freeze leaves white on the grass, laid on the ground's own slope
    const lane = new THREE.PlaneGeometry(1, 1, 10, 24).rotateX(-Math.PI / 2);
    this.frost = new THREE.Mesh(lane, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, uniforms: { e: { value: 1 }, k: { value: 0 }, g: { value: 0 } },
      vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
      fragmentShader: `varying vec2 vU; uniform float e, k, g; float h(vec2 p){ p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
        float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1,0)), f.x), mix(h(i + vec2(0,1)), h(i + vec2(1,1)), f.x), f.y); }
        void main(){ float a = n(vU * vec2(14.0, 34.0)) * 0.6 + n(vU * vec2(40.0, 100.0)) * 0.4; float edge = smoothstep(0.0, 0.22, vU.x) * smoothstep(1.0, 0.78, vU.x) * smoothstep(0.0, 0.05, vU.y) * smoothstep(g, g - 0.12, vU.y);
          gl_FragColor = vec4(vec3(0.62, 0.8, 1.0) * e * (0.5 + a), edge * smoothstep(0.35, 0.8, a) * k * 0.6); }` })); this.frost.frustumCulled = false; this.frost.visible = false; this.frost.renderOrder = 2; this.group.add(this.frost);
  }

  // ---------- where things are ----------
  private at(u: number, v: number) { const x = FIELD.x + u * UX + v * RX, z = FIELD.z + u * UZ + v * RZ; return new THREE.Vector3(x, this.ground(x, z), z); }
  private uv(p: { x: number; z: number }) { const x = p.x - FIELD.x, z = p.z - FIELD.z; return { u: x * UX + z * UZ, v: x * RX + z * RZ }; }
  private yaw(a: number) { const c = Math.cos(a), s = Math.sin(a); return Math.atan2(c * UX + s * RX, c * UZ + s * RZ); }
  private simYaw(rot: number) { const x = Math.sin(rot), z = Math.cos(rot); return Math.atan2(x * RX + z * RZ, x * UX + z * UZ); }
  private aimAng(f: FightChapter) { return this.simYaw(f.ctl.yaw + Math.PI); }
  /** torches stand along our line's first mark; they go out as the army's courage does */
  private plant() { const w = this.sim.spread * 1.5, P: THREE.Vector3[] = []; for (let i = 0; i < 12; i++) P.push(this.at(-7.5 - (i % 2) * 1.2, (i - 5.5) / 5.5 * w)); this.torches.place(P); }
  clamp(p: THREE.Vector3) { const q = this.uv(p), w = this.sim.spread * 1.5 + 9; let lo = -30, hi = 32; if (this.phase === 4 && this.sim.ring) { const R = this.sim.ring, du = q.u - R.u, dv = q.v - R.v, d = Math.hypot(du, dv), m = R.r - 1.4; if (d > m) { q.u = R.u + du / d * m; q.v = R.v + dv / d * m; } lo = -40; hi = 40; }
    const u = Math.max(lo, Math.min(hi, q.u)), v = Math.max(-w, Math.min(w, q.v)); const x = FIELD.x + u * UX + v * RX, z = FIELD.z + u * UZ + v * RZ; if (Math.abs(x - p.x) + Math.abs(z - p.z) > 1e-4) { p.x = x; p.z = z; } }
  view() { return this.phase === 4 ? { back: 4.4, right: 0.6 } : { back: 5.4, right: 0.9 }; }
  lens(p: THREE.Vector3) { p.y += this.phase === 4 ? 0.35 : 0.85; }

  // ---------- phases ----------
  waveStart(f: FightChapter, n: number) {
    const again = f.loops !== this.loops; this.release(f, true);
    if (again) { this.loops = f.loops; if (this.saves[n]) { this.unload(); this.sim.load(this.saves[n]!); } const p = this.home(); f.pos.x = p.x; f.pos.z = p.z; f.ctl.yaw = Math.atan2(-UX, -UZ); f.ctl.pitch = -0.05; }
    else {
      this.lives = 2 - f.loops;
      if (n > 1) { if (this.phase === 0) { /* tried again from a later phase */ } else { f.pos.x = this.lastPos.x; f.pos.z = this.lastPos.z; }
        const got = this.sim.reinforce(0.4); if (n < 4) this.sim.host(this.hosts[n - 1], n); void got; }
      if (n === 4) this.sim.host({ hollow: 0, brute: 0, thrower: 0, field: 0 }, 4);
      this.saves[n] = this.sim.save(); }
    this.phase = n; this.broke = -1; this.tell = null; this.iceCd = 0; this.called = false; this.flying = [];
    if (n === 4) { const c = this.uv(f.pos), R = { u: Math.max(-14, Math.min(14, c.u + 4)), v: Math.max(-10, Math.min(10, c.v)), r: 10.5 }; this.sim.ring = R;
      [[4.5, 0], [6, -5.5], [6, 5.5], [-6, 6], [-6, -6]].forEach(([u, v], i) => f.sides[i].copy(this.at(R.u + u, R.v + v))); f.ctl.yaw = Math.atan2(-UX, -UZ);
      const P: THREE.Vector3[] = []; for (let i = 0; i < 12; i++) { const a = (i + 0.5) / 12 * Math.PI * 2; P.push(this.at(R.u + Math.cos(a) * (R.r - 0.5), R.v + Math.sin(a) * (R.r - 0.5))); } this.torches.place(P, true); }
  }
  private home() { const l = this.sim.ours(1); return this.at(l.s - 1.4, l.v); }
  waveOver(f: FightChapter) { if (this.phase === 4) return true; if (this.sim.over !== 1) return false; this.release(f, true); return true; }
  hud() { return this.phase === 4 ? 'HIS CHAMPION' : this.phase ? `${['THE FIRST', 'THE HOST', 'THE LAST HOST'][this.phase - 1]}  \u00b7  ${this.sim.count(1) + this.sim.reserve.length} HOLLOW` : ''; }

  // ---------- your powers at army size ----------
  /** FREEZE takes the whole rank when a rank is coming; otherwise it stays the single Freeze of every fight */
  freeze(f: FightChapter) {
    if (this.phase === 4 || this.iceCd > 0 || !this.coming()) return false; const p = this.sim.player, a = this.aimAng(f); if (this.sim.wouldFreeze(p.u, p.v, a) < 3) return false;
    const n = this.sim.freeze(p.u, p.v, a, FREEZE_S); this.iceCd = FREEZE_AGAIN; this.layFrost(p.u, p.v, a); kick(0.75, 'rgba(150,200,255,.4)');
    const at = [...this.full.values()].filter((x) => x.m.frozen > 0).slice(0, 3); for (const x of at) { x.u.frozen = x.m.frozen; fx('f_freeze', x.u.root.position); } if (!at.length) fx('f_freeze', this.at(p.u + 5, p.v));
    f.say(`${n} FROZEN. CHARGE!`, 2); this.want = 'charge'; this.wantT = FREEZE_S; return true;
  }
  /** is a rank gathering or running at the line you stand in? */
  private coming() { const l = this.sim.theirs(this.sim.mine); return !!l && (l.mood === 'do' || l.mood === 'tell'); }
  pulse() { return this.phase < 4 && this.iceCd <= 0 && this.sim.theirs(this.sim.mine)?.mood === 'do'; }
  /** REWIND also takes your line back, if it has just been broken into */
  onRewind(f: FightChapter) { const n = this.sim.rewindLine(); if (!n) return false; for (const x of [...this.full.values()]) if (!x.duel) this.drop(f, x); f.say(n === 1 ? 'ONE OF YOURS GETS UP' : `${n} OF YOURS GET UP`, 2); kick(0.7, 'rgba(255,220,150,.45)'); return true; }
  private want: Order | null = null; private wantT = 0;
  give(o: Order) { if (this.sim.order(o)) { fx('f_swing'); try { navigator.vibrate?.(12); } catch { /* not on iPhone */ } if (o === 'charge') { fx('b_charge', this.at(this.sim.player.u, this.sim.player.v)); kick(0.25); } if (this.want === o) this.want = null; } }

  // ---------- the frame ----------
  update(f: FightChapter, dt: number, dtReal: number) {
    if (!this.built) this.build(f);
    if (f.done) { this.draw(f, dt); return; }
    this.clock += dtReal; this.iceCd = Math.max(0, this.iceCd - dtReal); this.wantT -= dtReal; if (this.wantT < 0) this.want = null; this.sndT -= dtReal; this.killT -= dtReal; this.frostT += dt;
    this.lastPos.copy(f.pos); const p = this.uv(f.pos); this.sim.player.u = p.u; this.sim.player.v = p.v;
    // you command the line you stand in; a step over the gap is not enough to change it
    const near = this.sim.lines.filter((l) => l.side === 0 && this.sim.alive(l).length).sort((a, b) => Math.abs(a.v - p.v) - Math.abs(b.v - p.v))[0];
    if (near && near.i !== this.sim.mine && this.sim.rw < 0 && Math.abs(near.v - p.v) + 2 < Math.abs(this.sim.ours(this.sim.mine).v - p.v)) this.sim.mine = near.i;
    this.sim.step(Math.min(dt, 0.05)); this.hear(f); this.hand(f); this.throwAll(f, dt);
    if (this.tell) { this.tell.t += dt; if (this.tell.t > this.tell.T) this.tell = null; }
    if (this.sim.over === 0 && f.dying < 0) { if (this.broke < 0) { this.broke = 0; f.say('YOUR LINE IS BREAKING', 1.6); kick(0.6); } else if ((this.broke += dtReal) > 1.8) { this.broke = -1; f.loop('YOUR LINE BROKE'); return; } }
    this.draw(f, dt);
  }
  private hear(f: FightChapter) {
    const S = this.sim, near = (u: number, v: number) => Math.hypot(u - S.player.u, v - S.player.v);
    for (const e of S.events) {
      if (e.k === 'tell') { if (e.line === S.mine) { this.asked++; this.tell = { i: e.intent, line: e.line, T: 1.9, t: 0 }; this.seen[e.intent]++; this.want = ANSWER[e.intent]; this.wantT = 2.6; fx('f_windup', this.at(S.theirs(e.line)!.s, S.theirs(e.line)!.v)); } }
      else if (e.k === 'answer') { if (e.line === S.mine) { this.answered++; if (e.right) this.right++; } }
      else if (e.k === 'charge') { if (e.side === 1) fx('b_roar', this.at(S.theirs(e.line)?.s ?? 5, S.ours(e.line).v)); }
      else if (e.k === 'clash') { if (this.sndT <= 0 && near(e.u, e.v) < 16) { this.sndT = 0.09; fx('f_clang', this.at(e.u, e.v)); if (near(e.u, e.v) < 7) kick(0.18); } }
      else if (e.k === 'blow') { if (this.sndT <= 0 && near(e.u, e.v) < 13) { this.sndT = 0.16; fx('f_hit', this.at(e.u, e.v), { n: 1, echo: true }); } }
      else if (e.k === 'down') { const x = this.full.get(e.man); if (x && x.u.state !== 'dying' && x.u.state !== 'dead') { x.u.state = 'dying'; x.u.st = 0; x.u.shatter = e.shatter; if (!e.shatter) f.fallOn(x.u, 1.5); }
        if (!e.byPlayer && this.killT <= 0 && near(e.man.u, e.man.v) < 14 && e.man.side === 1) { this.killT = 0.14; fx(e.shatter ? 'f_shatter' : 'f_kill', this.at(e.man.u, e.man.v)); } }
      else if (e.k === 'shard') { const a = this.at(e.from.u, e.from.v); a.y += 1.7; const b = this.at(e.tu, e.tv); b.y += 0.6; this.flying.push({ from: a, to: b, t: 0, T: e.T }); if (this.sndT <= 0) { this.sndT = 0.2; fx('f_blow', a); } }
      else if (e.k === 'slam') { const at = this.at(e.u, e.v), d = near(e.u, e.v); fx('b_slam', at); if (d < 16) kick(0.7 * (1 - d / 18)); if (d < e.w) f.hurt(34, this.at(e.u + 2.6, e.v)); for (let i = 0; i < 40; i++) { const a = Math.random() * 6.283, r = Math.random() * e.w; f.dust.emit(this.at(e.u + Math.cos(a) * r, e.v + Math.sin(a) * r), new THREE.Color(0.5, 0.36, 0.22), 3); } }
      else if (e.k === 'froze') f.say(`YOUR ECHO FROZE THEM ON THE ${SIDE[e.line]}`, 1.8);
      else if (e.k === 'breaking') { this.breakT = 3; f.say('THEY ARE CUTTING THROUGH.\nREWIND YOUR LINE!', 2.2); }
      else if (e.k === 'broken' && e.side === 1) { this.tell = null; f.finale = 0.8; kick(0.8, 'rgba(255,210,140,.3)'); fx('f_wave'); fx('b_cheer', this.at(S.player.u, S.player.v)); }
    }
    S.events.length = 0;
  }
  private breakT = 0;

  /** the Hollow round you become full opponents: up to three fight you by the ordinary rules, the rest keep fighting the line */
  private hand(f: FightChapter) {
    const S = this.sim, P = S.player, alone = S.men.filter((m) => m.side === 0 && m.st !== 'down' && Math.hypot(m.u - P.u, m.v - P.v) < 4.5).length < 2, max = alone ? 5 : 3;
    for (const x of [...this.full.values()]) { const { u, m } = x, d = Math.hypot(m.u - P.u, m.v - P.v);
      if (u.state === 'dying') { if (m.st !== 'down' && m.st !== 'gone') { S.fell(m, u.shatter, true); } continue; }
      if (u.state === 'dead') { this.drop(f, x); continue; }
      if (m.st === 'gone' || m.st === 'rout' || (d > FAR && u.state !== 'windup')) { this.drop(f, x); continue; }
      m.frozen = u.frozen = Math.max(m.frozen, u.frozen); if (u.hp < m.hp) m.hp = u.hp; else u.hp = m.hp;
      if (m.frozen > 0) { m.ice = true; }
      if (x.duel) { const q = this.uv(u.root.position); m.u = q.u; m.v = q.v; m.yaw = this.simYaw(u.root.rotation.y); m.clip = 'Walk'; m.ct += 0.02; const l = S.theirs(m.line);
        if (d > 5 || (l?.mood === 'gather' && d > 2.4 && u.state === 'chase')) { x.duel = m.duel = false; } } }
    let duels = 0; for (const x of this.full.values()) if (x.duel && x.u.state !== 'dying') duels++;
    // nearest first
    const C = S.men.filter((m) => m.side === 1 && m.st !== 'down' && m.st !== 'gone' && m.st !== 'rout' && m.cut < 0.05 && !this.full.has(m)).map((m) => ({ m, d: Math.hypot(m.u - P.u, m.v - P.v) })).filter((c) => c.d < NEAR).sort((a, b) => a.d - b.d);
    let made = 0; for (const c of C) { if (made >= 3) break;
      if (this.full.size >= FULL) { let worst: Full | null = null, wd = c.d + 1; for (const x of this.full.values()) { if (x.duel || x.u.state === 'dying') continue; const d = Math.hypot(x.m.u - P.u, x.m.v - P.v); if (d > wd) { wd = d; worst = x; } } if (!worst) break; this.drop(f, worst); }
      this.take(f, c.m); made++; }
    if (S.over === null && f.dying < 0) for (const x of [...this.full.values()].sort((a, b) => Math.hypot(a.m.u - P.u, a.m.v - P.v) - Math.hypot(b.m.u - P.u, b.m.v - P.v))) {
      if (duels >= max) break; if (x.duel || x.u.state === 'dying' || x.m.role === 'thrower' || x.m.frozen > 0 || Math.hypot(x.m.u - P.u, x.m.v - P.v) > PULL + 1) continue; const l = S.theirs(x.m.line); if (!l || l.mood === 'come' || l.mood === 'gather' || l.mood === 'tell') continue;
      if (x.m.role === 'brute' && [...this.full.values()].some((y) => y.duel && y.m.role === 'brute')) continue;
      x.duel = x.m.duel = true; x.m.st = 'line'; x.m.foe = null; x.u.state = 'chase'; x.u.st = 0; f.standUp(x.u); duels++; }
  }
  private take(f: FightChapter, m: Man) {
    const k = KINDS[m.role], at = this.at(m.u, m.v), free = this.pool[k]?.pop(); const u = free ?? f.spawn(k, at);
    if (free) { f.group.add(u.root); u.root.visible = true; u.mixer.stopAllAction(); u.cur = u.fall = undefined; u.walk.reset().play(); u.vel.set(0, 0); u.hitT = 9; u.shatter = false; u.safe = 0; }
    u.root.position.copy(at); u.root.rotation.y = this.yaw(m.yaw); u.state = 'chase'; u.st = 0; u.hp = m.hp; u.frozen = m.frozen; u.u.uCut.value = 0; u.u.uIce.value = m.frozen > 0 ? 1 : 0;
    const x: Full = { u, m, duel: false, st: m.st }; this.full.set(m, x); f.units.push(u); const id = this.bodies.get(m); if (id !== undefined) this.crowd.show(id, false);
    // while it fights the line, the line's rules move it and this only follows
    u.brain = undefined; Object.defineProperty(u, 'brain', { configurable: true, get: () => x.duel ? undefined : (dt: number) => this.follow(f, x, dt) });
  }
  private follow(f: FightChapter, x: Full, dt: number) {
    const { u, m } = x; u.aimP = false; const px = u.root.position.x, pz = u.root.position.z, w = this.at(m.u, m.v); u.root.position.x += (w.x - px) * Math.min(1, dt * 14); u.root.position.z += (w.z - pz) * Math.min(1, dt * 14); const y = this.yaw(m.yaw); u.root.rotation.y += Math.atan2(Math.sin(y - u.root.rotation.y), Math.cos(y - u.root.rotation.y)) * Math.min(1, dt * 12);
    if (m.st !== x.st) { x.st = m.st; if (m.st === 'blow') f.oneShot(u, m.clip === 'Throw' ? 'Throw' : 'Chop'); else if (m.st === 'reel') f.oneShot(u, m.clip === 'Stagger' ? 'Stagger' : 'HitReact'); }
    f.back(u); (u.tone ??= new THREE.Color()).set(0.35, 0.55, 1).lerp(HOT, m.heat); return m.clip === 'Walk' || m.clip === 'Run' || m.clip === 'Sprint';
  }
  private drop(f: FightChapter, x: Full) {
    this.full.delete(x.m); x.m.duel = false; f.units = f.units.filter((o) => o !== x.u); f.group.remove(x.u.root); Object.defineProperty(x.u, 'brain', { configurable: true, writable: true, value: undefined }); x.u.tone = undefined;
    (this.pool[x.u.kind] ??= []).push(x.u); const id = this.bodies.get(x.m); if (id !== undefined && x.u.state !== 'dead' && x.u.state !== 'dying') this.crowd.show(id, true);
  }
  private release(f: FightChapter, _all: boolean) { for (const x of [...this.full.values()]) this.drop(f, x); }
  private unload() { for (const id of this.bodies.values()) this.crowd.remove(id); this.bodies.clear(); }

  private throwAll(f: FightChapter, dt: number) {
    const P = new THREE.Vector3(f.pos.x, this.ground(f.pos.x, f.pos.z) + 1, f.pos.z), M = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1.7, 1), o = new THREE.Vector3(); let n = 0;
    this.flying = this.flying.filter((x) => { x.t += dt; const k = x.t / x.T; o.lerpVectors(x.from, x.to, Math.min(1, k)); o.y += Math.sin(Math.min(1, k) * Math.PI) * (1.2 + x.T * 1.6);
      if (k > 0.8 && o.distanceTo(P) < 0.95) { f.hurt(13, x.from); return false; }
      if (k >= 1) { for (let i = 0; i < 5; i++) f.dust.emit(o, new THREE.Color(0.5, 0.7, 1.2), 1.6); return false; }
      if (n < 60) { q.setFromEuler(new THREE.Euler(x.t * 9, x.t * 7, 0)); this.shards.setMatrixAt(n++, M.compose(o, q, s)); } return true; });
    this.shards.count = n; this.shards.instanceMatrix.needsUpdate = true;
  }

  // ---------- drawing ----------
  private draw(f: FightChapter, dt: number) {
    const S = this.sim, e = Math.pow(2, -f.ev()), live = new Set<Man>();
    for (const m of S.men) { live.add(m); let id = this.bodies.get(m);
      if (id === undefined) { const [file, kind] = this.body(m); id = this.crowd.add(file, kind); this.bodies.set(m, id); if (this.full.has(m)) this.crowd.show(id, false); }
      if (this.full.has(m)) continue;
      const p = FIELD.x + m.u * UX + m.v * RX, z = FIELD.z + m.u * UZ + m.v * RZ; this.crowd.set(id, p, z, this.yaw(m.yaw), m.clip, m.ct);
      this.crowd.fx(id, { ice: m.ice ? 1 : 0, cut: m.cut, heat: m.heat, flash: m.flash > 0.5 ? 1 : 0 }); }
    for (const [m, id] of this.bodies) if (!live.has(m)) { this.crowd.remove(id); this.bodies.delete(m); }
    if (f.camera) this.crowd.update(f.camera, dt, f.ev());
    // slam marks
    const k = this.marks.geometry.attributes.k as THREE.InstancedBufferAttribute, M = new THREE.Matrix4(); let n = 0;
    for (const l of S.lines) { if (l.side !== 1 || l.mood !== 'tell' || l.intent !== 'slam') continue; for (const m of l.men) { if (m.role !== 'brute' || m.heat <= 0 || m.duel || n >= 12) continue; const c = this.at(m.u - 2.6, m.v); M.makeScale(3.4, 1, 3.4).setPosition(c.x, c.y + 0.12, c.z); this.marks.setMatrixAt(n, M); k.setX(n++, m.heat); } }
    this.marks.count = n; this.marks.instanceMatrix.needsUpdate = k.needsUpdate = true; (this.marks.material as THREE.ShaderMaterial).uniforms.e.value = e;
    const fm = this.frost.material as THREE.ShaderMaterial; this.frost.visible = this.frostT < 3.6; fm.uniforms.e.value = e; fm.uniforms.g.value = Math.min(1.13, this.frostT * 3.4); fm.uniforms.k.value = Math.max(0, Math.min(1, (3.6 - this.frostT) / 0.9)); (this.shards.material as THREE.MeshBasicMaterial).color.setRGB(0.6 * e, 0.8 * e, 2 * e);
    this.torches.update(dt, e, this.phase === 4 ? 1 : S.morale[0] / 100, f.camera); this.drawHud(f, dt);
  }
  private body(m: Man): [string, CrowdKind] { return m.role === 'echo' ? [this.player.file, 'echo'] : m.side === 0 ? [BAND[m.id % BAND.length], 'band'] : [m.role === 'brute' ? HOLLOW[1] : m.id % 2 ? HOLLOW[0] : HOLLOW[2], 'hollow']; }
  private layFrost(u: number, v: number, a: number) {
    const P = this.frost.geometry.attributes.position as THREE.BufferAttribute, U = this.frost.geometry.attributes.uv as THREE.BufferAttribute; const c = Math.cos(a), s = Math.sin(a);
    for (let i = 0; i < P.count; i++) { const d = U.getY(i) * 21, w = (U.getX(i) - 0.5) * (9 + d * 0.24), p = this.at(u + c * d - s * w, v + s * d + c * w); P.setXYZ(i, p.x, p.y + 0.09, p.z); } P.needsUpdate = true; this.frostT = 0;
  }

  // ---------- the opening ----------
  /** you see both armies before you stand in one: a slow fall from above the torches to your own shoulder */
  shot(f: FightChapter, cam: THREE.PerspectiveCamera) {
    if (this.openT >= this.openFor) return false; const T = this.openFor; if (this.openT === 0) f.showHud(false); this.openT += Math.min(0.1, this.stepT); if (this.openT >= T) { f.showHud(true); return false; }
    const end = cam.position.clone(), eq = cam.quaternion.clone(), k = this.openT / T, s = k * k * (3 - 2 * k), a = this.at(-20, 13); a.y += 9;
    const look = this.at(9 - 3 * s, 0); look.y += 1; const p = a.lerp(this.at(-13, 5).add(new THREE.Vector3(0, 5, 0)), s), into = Math.max(0, (k - 0.62) / 0.38), z = into * into * (3 - 2 * into);
    cam.position.copy(p); cam.lookAt(look); cam.position.lerp(end, z); cam.quaternion.slerp(eq, z); return true;
  }
  private stepT = 1 / 60;
  skip(f: FightChapter) { if (this.openT > 0.4 && this.openT < this.openFor) { this.openT = this.openFor; f.showHud(true); } }

  // ---------- HUD ----------
  private build(f: FightChapter) {
    this.built = true; f.group.add(this.group); const top = (n: number) => `calc(env(safe-area-inset-top, 0px) + ${n}px)`;
    const add = (id: string, css: Partial<CSSStyleDeclaration>, html = '') => { const d = document.createElement('div'); Object.assign(d.style, { position: 'fixed', zIndex: '5', pointerEvents: 'none', color: '#fff', ...css }); d.innerHTML = html; document.body.append(d); this.el[id] = f.el['b_' + id] = d; return d; };
    f.el.combo.style.top = top(146); f.el.scrim.style.height = top(170); f.el.msg.style.top = '33%';
    // courage, ours against theirs: whoever reaches the end of the bar has broken the other
    add('tug', { left: '18px', right: '18px', top: top(84), maxWidth: '520px', font: '700 12px system-ui', letterSpacing: '.03em', textShadow: '0 1px 4px #000' }, `<div style="display:flex;justify-content:space-between;margin-bottom:5px"><span data-a style="color:#ffd98a"></span><span data-b style="color:#a9c4ff"></span></div>
      <div style="position:relative;display:flex;gap:4px;height:9px"><div style="flex:1;border-radius:5px;background:rgba(255,255,255,.16);overflow:hidden"><i data-x style="display:block;height:100%;width:100%;border-radius:5px;background:linear-gradient(90deg,#c8761d,#ffcf7a);transition:width .25s"></i></div><div style="flex:1;border-radius:5px;background:rgba(255,255,255,.16);overflow:hidden"><i data-y style="display:block;height:100%;width:100%;margin-left:auto;border-radius:5px;background:linear-gradient(90deg,#8fb2ff,#4a63c8);transition:width .25s"></i></div></div>`);
    add('tell', { left: '0', right: '0', top: top(128), display: 'grid', placeItems: 'center', opacity: '0', transition: 'opacity .15s', textAlign: 'center' }, '<div style="padding:9px 16px 10px;border-radius:14px;background:rgba(58,16,6,.78);border:1px solid rgba(255,140,70,.6);max-width:min(86vw,360px)"><b data-t style="font:800 19px system-ui;letter-spacing:.02em;color:#ffd2ae"></b><div data-h style="font:600 14px/1.35 system-ui;margin-top:3px;color:#fff"></div><div style="height:4px;margin-top:8px;border-radius:2px;background:rgba(255,255,255,.18);overflow:hidden"><i data-k style="display:block;height:100%;background:#ff8a4a"></i></div></div>');
    const pill = add('orders', { right: 'calc(env(safe-area-inset-right, 0px) + 18px)', bottom: 'calc(env(safe-area-inset-bottom, 0px) + 220px)', display: 'flex', gap: '6px', zIndex: '6' });
    for (const [o, name] of ORDERS) { const b = document.createElement('button'); b.textContent = name; b.dataset.o = o; Object.assign(b.style, { pointerEvents: 'auto', touchAction: 'none', width: '74px', height: '50px', borderRadius: '13px', border: '2px solid rgba(255,255,255,.45)', background: 'rgba(10,20,28,.55)', color: '#fff', font: '750 13px/1.1 system-ui', padding: '0 4px', userSelect: 'none', webkitUserSelect: 'none' } as Partial<CSSStyleDeclaration>);
      b.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); this.give(o); }); pill.append(b); }
    addEventListener('keydown', (e) => { if (e.repeat) return; const i = ['Digit1', 'Digit2', 'Digit3'].indexOf(e.code); if (i >= 0) this.give(ORDERS[i][0]); });
    addEventListener('pointerdown', () => this.skip(f)); if (this.openFor) f.showHud(false);
  }
  private drawHud(f: FightChapter, dt: number) {
    this.stepT = f.dt; const S = this.sim, E = this.el; if (!E.tug) return; const q = (d: HTMLElement, s: string) => d.querySelector<HTMLElement>(s)!, war = this.phase < 4 && !f.done;
    for (const k of ['tug', 'orders']) E[k].style.display = war ? (k === 'orders' ? 'flex' : 'block') : 'none'; if (!war) { E.tell.style.opacity = '0'; return; }
    q(E.tug, '[data-a]').textContent = `YOUR ARMY  ${S.count(0)}`; q(E.tug, '[data-b]').textContent = `${S.count(1) + S.reserve.length}  THE HOLLOW`; q(E.tug, '[data-x]').style.width = `${Math.max(0, S.morale[0])}%`; q(E.tug, '[data-y]').style.width = `${Math.max(0, S.morale[1])}%`;
    const T = this.tell, l = S.ours(S.mine); E.tell.style.opacity = T ? '1' : '0'; if (T) { const w = WORDS[T.i]; q(E.tell, '[data-t]').textContent = w.t; q(E.tell, '[data-h]').textContent = this.seen[T.i] <= 2 ? w.how : ''; q(E.tell, '[data-k]').style.width = `${(1 - T.t / T.T) * 100}%`; }
    for (const b of E.orders.children as unknown as HTMLElement[]) { const o = b.dataset.o as Order, on = o === 'hold' ? S.braced(l) || (l.order === 'hold' && l.ot < 0.6) : l.order === o, ask = this.want === o && (o !== 'charge' || this.wantT > 0);
      b.style.background = on ? 'rgba(214,150,50,.9)' : 'rgba(10,20,28,.55)'; b.style.color = on ? '#1b1307' : '#fff'; b.style.borderColor = ask ? '#ffb35c' : 'rgba(255,255,255,.45)'; b.style.transform = ask && !on ? `scale(${1.05 + 0.06 * Math.sin(f.t * 14)})` : ''; }
    // your line can be taken back: REWIND says so
    this.breakT = Math.max(0, this.breakT - dt); if (this.breakT > 0 && S.rewinds > 0 && f.dying < 0) { f.el.rewind.style.opacity = '1'; f.el.rewind.style.transform = `scale(${1.12 + 0.1 * Math.sin(f.t * 16)})`; f.el.rewind.style.background = 'rgba(200,150,40,.75)'; }
  }

  // ---------- the end ----------
  ending(f: FightChapter, won: boolean) {
    const secs = Math.round(f.t), standing = this.sim.count(0), stars = won ? 1 + (f.loops === 0 ? 1 : 0) + (secs < 240 ? 1 : 0) : 0;
    f.outcome = `${won ? 'kept' : 'lost'}-${f.loops}-${secs}-${stars}-${won ? standing : f.wave}-${this.army}-${this.echoes}-${this.right}-${this.asked}`;
    dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: won ? this.lines.won : this.lines.lost, ms: 2600 } }));
    setTimeout(() => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: this.id, outcome: f.outcome } })), 2700); return true;
  }
  /** the test bot's commander (tools/game/sim_fight.mjs): answers what is coming as often as its skill, freezes charges */
  private botAt = -1; private botDid: unknown = null;
  bot(f: FightChapter, skill: number, rnd: () => number) {
    if (this.phase === 4) return; const l = this.sim.theirs(this.sim.mine);
    if (this.tell && this.tell !== this.botDid) { this.botDid = this.tell; this.botAt = rnd() < skill ? f.t + 0.5 + (1 - skill) : -1; if (this.botAt > 0) this.botO = ANSWER[this.tell.i]; }
    if (this.botAt > 0 && f.t >= this.botAt) { this.botAt = -1; this.give(this.botO); }
    if (l?.mood === 'do' && l.mt > 0.35 && this.iceCd <= 0 && rnd() < skill * 0.08) { const had = this.iceCd; f.freeze(); if (this.iceCd > had) this.give('charge'); }
    if (this.breakT > 0 && this.sim.rewinds > 0 && rnd() < skill * 0.05) f.rewind();
  }
  private botO: Order = 'hold';
}
const HOT = new THREE.Color(2.4, 0.75, 0.18);
