/* A gun fight you walk through: the rules, without a picture. fight.ts puts it into the town, lab/footfight/bots.ts plays it by the thousand.
   One way of aiming, joined from three that players tried: you turn the view yourself and the man nearest its middle wears a ring; while you
   shoot, the view is drawn to him if he is within a few degrees, and lets go as soon as your thumb pulls away; touch a man and the view turns to him.
   Cover takes itself: stand still behind something low and you are down; shoot and you come up, or lean out at the side. At arm's length SHOOT is a blow. */
import { Ground, dist, turnTo, type P, type Solid } from './ground';
import type { Area, Kind, Party, Post } from './battlefield';

export type Gun = 'rifle' | 'pistol';
export const T = {
  walk: 1.6, jog: 3.6, run: 5.5, crouch: 1.9, r: 0.32, roll: 0.55, rollGo: 3.4, rollSafe: 0.4, rollCool: 0.9, up: 0.16, stand: 1.55, down: 0.72, hp: 100, healWait: 3.2, heal: 30,
  guns: { rifle: { clip: 6, hurt: 100, gap: 0.95, load: 1.7, far: 70 }, pistol: { clip: 9, hurt: 46, gap: 0.24, load: 1.15, far: 24 } } as Record<Gun, { clip: number; hurt: number; gap: number; load: number; far: number }>,
  near: 0.05, /** the ring finds a man this far from the middle, and the view is drawn to him from this far (rad) */ cone: 0.5, pull: 0.22, turn: 8, letGo: 0.35, blow: 2.0, blowT: 0.5, around: 9, bombs: 2, bombFuse: 1.5, bombR: 3.6, watch: 2.8, watchFill: 24,
  foe: { hp: 100, jog: 2.9, run: 5.0, aim: 1.05, shot: 38, hurt: 24, stab: 28, stabAt: 1.5, stabWarn: 0.5, throwAt: 5, fuse: 2.1 },
  nest: { sweep: 2.6, rest: 1.7, gap: 0.12, hurt: 10, reach: 48 }, atOnce: 2,
};
export interface Input { /** the stick, in the view's frame: x to the right, y ahead, up to 1 long */ x: number; y: number; /** how far the thumb turned the view since the last step */ yaw: number; pitch: number; fire: boolean; /** held at the edge */ run?: boolean; /** the man under the finger */ at?: number; dodge?: boolean; reload?: boolean; swap?: boolean; bomb?: boolean; watch?: boolean }
export type FoeState = 'idle' | 'go' | 'hide' | 'aim' | 'rush' | 'stab' | 'throw' | 'reel' | 'gone' | 'dead';
export interface Foe extends P { id: number; kind: Kind; party: number; a: number; hp: number; state: FoeState; t: number; path: P[]; nook: number; shots: number; dead: number; fired: number; hit: number; seed: number; v: number; think: number; wait: number; seen: number; /** which way he fell */ from: number; crouch: boolean }
export interface Bullet { x: number; y: number; z: number; vx: number; vy: number; vz: number; by: number; mine: boolean; t: number; hurt: number; near: boolean }
export interface Bomb { x: number; z: number; y: number; x0: number; z0: number; tx: number; tz: number; t: number; fly: number; fuse: number; mine: boolean }
export interface Ev { k: 'shot' | 'foeshot' | 'hit' | 'kill' | 'hurt' | 'down' | 'dry' | 'reload' | 'swap' | 'roll' | 'climb' | 'throw' | 'boom' | 'stab' | 'wake' | 'goal' | 'watch' | 'turn' | 'nest' | 'whiz' | 'won' | 'wall' | 'blow' | 'low'; x?: number; y?: number; z?: number; x0?: number; y0?: number; z0?: number; id?: number; n?: number; how?: string }

const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v)), rng = (s: number) => () => { s |= 0; s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

export class FootFight {
  ground: Ground; R: () => number; t = 0; ev: Ev[] = []; over: '' | 'won' | 'lost' = '';
  you = { x: 0, z: 0, face: 0, v: 0, /** the way he goes, the view apart */ go: 0, blow: 0, hp: T.hp, gun: 'rifle' as Gun, clip: { rifle: 6, pistol: 9 } as Record<Gun, number>, cool: 0, load: 0, roll: 0, rollA: 0, rollCool: 0, climb: 0, climbTo: { x: 0, z: 0 }, climbFrom: { x: 0, z: 0 }, hurtT: -9, hurtFrom: 0, firedT: -9, /** down behind something low */ cover: null as null | { s: Solid; a: number }, /** 0 down, 1 up */ up: 1, lean: 0, bombs: T.bombs, watch: 1, push: 0, still: 0 };
  yaw = 0; pitch = 0; /** how far the camera stands to your right: the aim starts there */ side = 0; /** the man the aim is on */ target = 0; /** the view is held on him: shooting, or just shot */ aimT = 0; foes: Foe[] = []; bullets: Bullet[] = []; bombs: Bomb[] = []; stopped = 0; awake: boolean[]; more: boolean[]; goal = 0; freed = false; nest = { hp: 3, state: 'rest' as 'rest' | 'warn' | 'sweep', t: 1, a: 0, gap: 0, broke: false };
  kills = 0; chain = 0; best = 0; lastKill = -9; tries = 0; stat = { shots: 0, hits: 0, stabs: 0, bombed: 0, shotAt: 0, dodged: 0, rolls: 0, climbs: 0, turned: 0, metres: 0, coverT: 0, fightT: 0, lost: {} as Record<string, number> };
  private ids = 1; private want = false; private save: P & { a: number }; private snap = 0; private let = 0; private held = false; private pulling = 0; private blowAt = 0; private lastBomb = -20; private still: P & { t: number } = { x: 0, z: 0, t: 0 };
  constructor(public area: Area, seed = 1, /** 1 = as meant; lower is kinder */ public hard = 1) { this.R = rng(seed); this.ground = new Ground(area.solids, area.box); const y = this.you, s = area.start; y.x = this.still.x = s.x; y.z = this.still.z = s.z; y.face = this.yaw = s.a; this.save = { ...s }; this.nest.a = area.nest.a; this.awake = area.parties.map(() => false); this.more = area.parties.map(() => false); area.parties.forEach((p, i) => p.men.forEach((m) => this.add(m, i))); }

  private add(m: Post, party: number, state: FoeState = 'idle') { const f: Foe = { id: this.ids++, kind: m.kind, x: m.x, z: m.z, a: m.a, party, hp: T.foe.hp, state, t: 0, path: [], nook: -1, shots: 0, dead: 0, fired: -9, hit: -9, seed: this.R(), v: 0, think: this.R() * 0.5, wait: 0, seen: -9, from: 0, crouch: false }; this.foes.push(f); return f; }
  foe(id: number) { return this.foes.find((f) => f.id === id && f.state !== 'dead'); }
  get fighting() { return this.foes.some((f) => f.state !== 'dead' && f.state !== 'idle') || (this.awake[2] && !this.nest.broke); }
  /** how high your eye, and the part of you that can be hit, stands */ get height() { const y = this.you; return y.roll > 0 ? 0.7 : y.cover ? T.down + (T.stand - T.down) * y.up : T.stand; }
  /** the head of a man who is down behind his cover does not show */ tall(f: Foe) { return f.crouch ? 0.75 : 1.5; }

  // ---------- you ----------
  step(dt: number, i: Input) {
    this.t += dt; const y = this.you; if (this.over) { this.move(dt * 0.4, { ...i, x: 0, y: 0, fire: false }); this.enemies(dt); this.fly(dt); return; }
    if (i.watch && y.watch >= 1 && this.stopped <= 0) { this.stopped = T.watch; y.watch = 0; this.ev.push({ k: 'watch' }); } if (this.stopped > 0) { this.stopped -= dt; if (this.stopped < 0) this.stopped = 0; } else y.watch = Math.min(1, y.watch + dt / T.watchFill);
    this.look(dt, i); this.move(dt, i); this.shooting(dt, i); const w = this.stopped > 0 ? 0 : dt; this.enemies(w); this.iron(w); this.fly(w); this.story();
    if (this.fighting) { this.stat.fightT += dt; if (y.cover) this.stat.coverT += dt; }
    if (this.t - y.hurtT > T.healWait && y.hp < T.hp) y.hp = Math.min(T.hp, y.hp + T.heal * dt);
  }
  /** where you look from: over the shoulder in the picture, here the head */ private eye(lean = 0): P { const y = this.you; return { x: y.x - Math.cos(this.yaw) * lean, z: y.z + Math.sin(this.yaw) * lean }; }
  /** can you hit him from here, and how: straight, or leaning to one side (0.7 m). null = no */
  line(f: P & { crouch?: boolean }, h = 1.15): number | null { const top = f.crouch ? 0.7 : h; for (const l of this.you.cover || this.wall() ? [0, 0.75, -0.75] : [0, 0.35, -0.35]) { const e = this.eye(l); if (l && !this.ground.free(e.x, e.z, 0.1)) continue; if (this.ground.sees(e, T.stand, f, top) || (!f.crouch && this.ground.sees(e, T.stand, f, 1.5))) return l; } return null; }
  private wall() { return !this.ground.free(this.you.x, this.you.z, 0.9); }
  /** the angles from the camera's shoulder to a man */ to(f: P, h = 1.2): [number, number] { const e = this.eye(this.side), d = Math.max(0.5, dist(f, e)); return [Math.atan2(f.x - e.x, f.z - e.z), Math.atan2(h - T.stand, d)]; }
  private shown(f: Foe) { return f.state !== 'dead' && f.state !== 'gone' && !(f.state === 'idle' && dist(f, this.you) > 40); }
  /** the man you most likely mean: close to the middle of the view, near, in sight */
  private pick(cone: number): Foe | null { let b: Foe | null = null, bs = 1e9; for (const f of this.foes) { if (!this.shown(f)) continue; const d = dist(f, this.you); if (d > 48) continue; const off = Math.abs(turnTo(this.yaw, this.to(f)[0])); if (off > cone) continue; let s = off * 22 + d * 0.35 + (f.state === 'rush' || f.state === 'stab' ? -7 : 0) + (f.state === 'aim' ? -3 : 0) + (f.crouch ? 5 : 0) + (f.id === this.target ? -3.5 : 0); if (s >= bs) continue; if (this.line(f) === null) s += 14; if (s < bs) { bs = s; b = f; } } return b; }
  /** the ring's man can be shot from here */ get sure() { const f = this.foe(this.target); return !!f && this.line(f) !== null; }
  private look(dt: number, i: Input) {
    const y = this.you, press = i.fire && !this.held; this.held = i.fire; this.aimT = i.fire ? 0.9 : Math.max(0, this.aimT - dt); this.let = Math.max(0, this.let - dt); this.snap = Math.max(0, this.snap - dt); this.pulling = Math.max(0, this.pulling - dt);
    if (i.at && this.foe(i.at)) { this.target = i.at; this.snap = 0.6; }
    /* SHOOT with nobody in front of you: the nearest one who can be reached, wherever he stands */ else if (press && !this.pick(T.cone)) { let b: Foe | null = null; for (const f of this.foes) if (f.state !== 'dead' && f.state !== 'idle' && dist(f, y) < (b ? dist(b, y) : T.around) && this.line(f) !== null) b = f; if (b) { this.target = b.id; this.snap = 0.6; } }
    const was = this.foe(this.target); if (!was) this.snap = 0; if (this.snap <= 0) this.target = this.pick(T.cone)?.id ?? 0;
    const f = this.foe(this.target); let slow = 1;
    if (f) { const [a, p] = this.to(f, f.crouch ? 0.8 : 1.2), off = turnTo(this.yaw, a), line = this.line(f) !== null;
      if (this.snap > 0) { if (Math.abs(i.yaw) > 0.03) this.snap = 0; else { this.yaw += clamp(off, -T.turn * 1.3 * dt, T.turn * 1.3 * dt); this.pitch += (p - this.pitch) * Math.min(1, dt * 12); if (Math.abs(off) < 0.02) this.snap = 0; } }
      else { /* a thumb that pulls away from him is let go */ if (i.yaw * off < 0 && Math.abs(i.yaw) > 0.012 && Math.abs(off) > 0.03) this.let = T.letGo; const w = 0.4 / Math.max(2, dist(f, y)) + T.near;
        if (line && this.let <= 0 && i.fire && Math.abs(off) < T.pull) { this.yaw += clamp(off, -1, 1) * Math.min(1, dt * 14); this.pitch += (p - this.pitch) * Math.min(1, dt * 12); if (Math.abs(off) > w * 0.8) this.pulling = 0.05; } else if (line && Math.abs(off) < w * 1.6) { slow = 0.55; if (i.yaw || i.x || i.y) this.yaw += off * Math.min(1, dt * 3); this.pitch += (p - this.pitch) * Math.min(1, dt * 3); } } }
    this.yaw += i.yaw * slow; this.pitch = clamp(this.pitch + i.pitch * slow, -0.7, 0.6);
  }
  private move(dt: number, i: Input) {
    const y = this.you, g = this.ground, len = Math.min(1, Math.hypot(i.x, i.y)), hot = this.fighting; y.cool = Math.max(0, y.cool - dt); y.rollCool = Math.max(0, y.rollCool - dt); const a = len > 0.05 ? this.yaw + Math.atan2(-i.x, i.y) : y.face, x0 = y.x, z0 = y.z;
    if (y.climb > 0) { y.climb -= dt / 0.55; const u = 1 - Math.max(0, y.climb); y.x = y.climbFrom.x + (y.climbTo.x - y.climbFrom.x) * u; y.z = y.climbFrom.z + (y.climbTo.z - y.climbFrom.z) * u; this.stat.metres += Math.hypot(y.x - x0, y.z - z0); return; }
    if (i.dodge && y.roll <= 0 && y.rollCool <= 0) { y.roll = T.roll; y.rollCool = T.rollCool; y.rollA = len > 0.15 ? a : this.yaw + Math.PI; y.cover = null; y.load = 0; this.stat.rolls++; this.ev.push({ k: 'roll' }); }
    if (y.roll > 0) { y.roll -= dt; const v = (T.rollGo / T.roll) * (0.6 + 0.8 * Math.max(0, y.roll / T.roll)); y.x += Math.sin(y.rollA) * v * dt; y.z += Math.cos(y.rollA) * v * dt; y.face = y.rollA; g.push(y, T.r); y.v = v; y.go = y.rollA; this.stat.metres += Math.hypot(y.x - x0, y.z - z0); return; }
    /* cover: still, or slow, beside something low while there is a fight */
    const near = hot ? g.beside(y, y.cover ? 0.95 : 0.8) : null, away = near && len > 0.3 && Math.cos(turnTo(near.a, a)) < -0.35, run = !!i.run && len > 0.6 && !i.fire; y.still = len < 0.15 ? y.still + dt : 0;
    if (near && !away && !run && (y.cover || y.still > 0.06)) { y.cover = { s: near.s, a: near.a }; const k = Math.min(1, dt * 9); y.x += (near.at.x - y.x) * k; y.z += (near.at.z - y.z) * k; } else if (!near || away || run) y.cover = null;
    const firing = i.fire || this.aimT > 0.45, v = len < 0.05 ? 0 : y.cover ? T.crouch : firing ? 2.4 * Math.max(0.5, len) : run ? T.run : T.walk + (T.jog - T.walk) * Math.min(1, len / 0.8); y.up += clamp((firing ? 1 : y.cover ? 0 : 1) - y.up, -dt / 0.22, dt / T.up);
    y.go = a; y.v += (v - y.v) * Math.min(1, dt * 12); if (len > 0.05) { y.x += Math.sin(a) * y.v * dt; y.z += Math.cos(a) * y.v * dt; }
    const wall = g.push(y, T.r); this.stat.metres += Math.hypot(y.x - x0, y.z - z0);
    /* run at something low and you go over it */ if (wall && len > 0.7 && !firing && g.low(wall)) { y.push += dt; if (y.push > (run ? 0.1 : 0.45)) { const to = g.over(y, a, wall); if (to) { y.climb = 1; y.cover = null; y.face = a; y.climbFrom = { x: y.x, z: y.z }; y.climbTo = to; y.push = 0; this.stat.climbs++; this.ev.push({ k: 'climb' }); } } } else y.push = 0;
    const face = firing ? this.yaw : y.cover && len < 0.1 ? y.cover.a : len > 0.05 ? a : y.face; y.face += clamp(turnTo(y.face, face), -12 * dt, 12 * dt);
  }
  private shooting(dt: number, i: Input) {
    const y = this.you, G = T.guns[y.gun]; if (i.swap && y.climb <= 0) { y.gun = y.gun === 'rifle' ? 'pistol' : 'rifle'; y.load = 0; y.cool = 0.25; this.ev.push({ k: 'swap', how: y.gun }); return; }
    if (y.load > 0) { y.load -= dt; if (y.load <= 0) y.clip[y.gun] = G.clip; } if (i.reload && y.load <= 0 && y.clip[y.gun] < G.clip) { y.load = G.load; this.ev.push({ k: 'reload' }); }
    if (i.bomb && y.bombs > 0 && y.roll <= 0 && y.climb <= 0) { y.bombs--; const f = this.foe(this.target) ?? this.pick(0.5), far = this.awake[2] && !this.nest.broke && Math.abs(turnTo(this.yaw, this.to(this.area.nest)[0])) < 0.3 && dist(y, this.area.nest) < 24 ? this.area.nest : f && dist(f, y) < 24 ? f : null, d = far ? 0 : 11, to = far ?? { x: y.x + Math.sin(this.yaw) * d, z: y.z + Math.cos(this.yaw) * d }; this.toss(y, to, true); }
    if (y.blow > 0) { const was = y.blow; y.blow -= dt; const f = this.foe(this.blowAt); if (f) y.face += clamp(turnTo(y.face, Math.atan2(f.x - y.x, f.z - y.z)), -14 * dt, 14 * dt); if (was > T.blowT - 0.14 && y.blow <= T.blowT - 0.14 && f && dist(f, y) < T.blow + 0.6) this.hit(f, 100, y, 'blow'); y.cool = Math.max(y.cool, y.blow); return; }
    if (i.fire && y.roll <= 0 && y.climb <= 0) { /* close enough to touch: the butt of the gun, loaded or not */ let n: Foe | null = null; for (const f of this.foes) if (f.state !== 'dead' && dist(f, y) < (n ? dist(n, y) : T.blow) && Math.abs(turnTo(this.yaw, Math.atan2(f.x - y.x, f.z - y.z))) < (f.state === 'idle' ? 0.9 : 2.2) && this.ground.sees(y, 1.2, f, 1.2)) n = f; if (n) { y.blow = T.blowT; this.blowAt = n.id; y.load = 0; this.want = false; this.ev.push({ k: 'blow', id: n.id }); return; } }
    this.want = i.fire || (this.want && y.cool > 0); if (!this.want || y.roll > 0 || y.climb > 0 || y.load > 0 || y.cool > 0) return; if (y.up < 0.75) return;
    if (y.clip[y.gun] <= 0) { y.load = G.load; this.ev.push({ k: 'reload' }); return; }
    const f = this.foe(this.target), e = this.eye(), ang = f ? turnTo(this.yaw, this.to(f)[0]) : 9; if (f && this.line(f) !== null && (this.snap > 0 || this.pulling > 0) && Math.abs(ang) > T.near + 0.3 / Math.max(1, dist(f, y))) return;
    y.clip[y.gun]--; y.cool = G.gap; y.firedT = this.t; this.stat.shots++; this.noise(y, 30); if (!i.fire) this.want = false; if (y.clip[y.gun] === 0) this.ev.push({ k: 'low' });
    /* the shot flies where you look; a man close enough to the line is meant */
    const w = f ? T.near + 0.36 / Math.max(1, dist(f, y)) : 0, l = f && Math.abs(ang) < w ? this.line(f) : null; y.lean = l ?? 0; const from = l === null ? e : this.eye(l);
    if (f && l !== null) { const d = dist(f, y), open = !f.crouch, hurt = G.hurt * (d > G.far ? 0.5 : 1); this.ev.push({ k: 'shot', x0: from.x, y0: this.height - 0.15, z0: from.z, x: f.x, y: open ? 1.2 : 0.8, z: f.z, how: y.gun }); this.hit(f, hurt, y, 'shot'); return; }
    const reach = 60, bx = e.x + Math.sin(this.yaw) * reach, bz = e.z + Math.cos(this.yaw) * reach, by = T.stand + Math.tan(this.pitch) * reach, u = this.ground.ray(e.x, T.stand, e.z, bx, by, bz); this.ev.push({ k: 'shot', x0: e.x, y0: this.height - 0.15, z0: e.z, x: e.x + (bx - e.x) * u, y: T.stand + (by - T.stand) * u, z: e.z + (bz - e.z) * u, how: y.gun }); if (u < 1) this.ev.push({ k: 'wall', x: e.x + (bx - e.x) * u, y: T.stand + (by - T.stand) * u, z: e.z + (bz - e.z) * u });
  }
  private hit(f: Foe, hurt: number, from: P, how: string) { const quiet = f.state === 'idle'; f.hp -= hurt; f.hit = this.t; f.from = Math.atan2(f.x - from.x, f.z - from.z); this.stat.hits++; if (f.hp <= 0) { f.state = 'dead'; f.dead = 0; this.kills++; this.chain = this.t - this.lastKill < 4 ? this.chain + 1 : 1; this.lastKill = this.t; this.best = Math.max(this.best, this.chain); this.you.watch = Math.min(1, this.you.watch + 0.09); this.ev.push({ k: 'kill', id: f.id, x: f.x, z: f.z, n: this.chain, how }); } else { this.ev.push({ k: 'hit', id: f.id, x: f.x, z: f.z }); if (f.state !== 'idle') { f.state = 'reel'; f.t = 0.45; } } /* a blow from behind is quiet */ if (how !== 'blow' || quiet === false) this.wake(f.party); }
  private hurt(n: number, from: P, how: string) { const y = this.you; if (this.over || y.roll > T.roll - T.rollSafe) return; y.hp -= n * this.hard; y.hurtT = this.t; y.hurtFrom = Math.atan2(from.x - y.x, from.z - y.z); this.ev.push({ k: 'hurt', n, how }); if (y.hp <= 0) { y.hp = 0; this.over = 'lost'; this.stat.lost[how] = (this.stat.lost[how] ?? 0) + 1; this.ev.push({ k: 'down', how }); } }
  /** up again where this fight began; whoever fell stays down */
  again() { const y = this.you; Object.assign(y, { x: this.save.x, z: this.save.z, face: this.save.a, hp: T.hp, roll: 0, climb: 0, load: 0, blow: 0, cover: null, up: 1, bombs: Math.max(1, y.bombs), watch: 1, clip: { rifle: 6, pistol: 9 } }); this.yaw = this.save.a; this.pitch = 0; this.over = ''; this.tries++; this.bullets = []; this.bombs = []; this.nest.state = 'rest'; this.nest.t = 3; for (const f of this.foes) if (f.state !== 'dead' && f.state !== 'idle') { f.state = 'hide'; f.t = 1.5 + this.R() * 2; f.path = []; f.nook = -1; const p = this.area.parties[f.party].at; if (dist(f, y) < 14) { f.x = p.x + (this.R() - 0.5) * 3; f.z = p.z + (this.R() - 0.5) * 3; this.ground.push(f, 0.34); } } }

  // ---------- them ----------
  private noise(p: P, d: number) { this.area.parties.forEach((q, i) => { if (!this.awake[i] && dist(q.at, p) < d * 0.8) this.wake(i); }); }
  private wake(i: number) { if (this.awake[i]) return; this.awake[i] = true; const y = this.you; this.save = { x: y.x, z: y.z, a: this.yaw }; this.ev.push({ k: 'wake', n: i }); for (const f of this.foes) if (f.party === i && f.state === 'idle') { f.state = f.kind === 'rush' ? 'rush' : 'hide'; f.t = 0.3 + f.seed * 0.9; } }
  private alive(i: number) { return this.foes.filter((f) => f.party === i && f.state !== 'dead').length; }
  private danger = (x: number, z: number) => { /* nobody walks through your line of fire if he can go round */ const y = this.you, a = Math.abs(turnTo(this.yaw, Math.atan2(x - y.x, z - y.z))), d = Math.hypot(x - y.x, z - y.z); return a < 0.35 && d < 26 ? 1.6 : 0; };
  /** a place to shoot from: something between him and you, not taken, not too far, and now and then round your side */
  private seek(f: Foe): boolean {
    const y = this.you, taken = new Set(this.foes.filter((o) => o !== f && o.state !== 'dead' && o.nook >= 0).map((o) => o.nook)), flank = f.seed > 0.55; let b = -1, bs = 1e9; const want = f.kind === 'bomb' ? 15 : 12;
    this.ground.nooks.forEach((n, i) => { if (taken.has(i)) return; const d = dist(n, y); if (d < 6 || d > 30) return; const own = dist(n, f); if (own > 26) return; const face = Math.atan2(y.x - n.x, y.z - n.z), good = Math.cos(turnTo(n.a, face)); if (good < 0.55) return; let s = own * 0.5 + Math.abs(d - want) * 0.7 + (i === f.nook ? 4 : 0) + this.R() * 3; if (flank) s -= Math.min(6, Math.abs(turnTo(this.yaw, Math.atan2(n.x - y.x, n.z - y.z))) * 5); if (!this.ground.sees(n, 1.5, y, 1.4)) s += 5; if (s < bs) { bs = s; b = i; } });
    if (b < 0) return false; const p = this.ground.path(f, this.ground.nooks[b], this.danger); if (!p.length) return false; f.nook = b; f.path = p; f.state = 'go'; f.shots = 0; return true;
  }
  private walk(f: Foe, v: number, dt: number): boolean { const n = f.path[0]; if (!n) return true; const d = dist(f, n), s = Math.min(d, v * dt); f.v = v; if (d > 1e-4) { f.x += ((n.x - f.x) / d) * s; f.z += ((n.z - f.z) / d) * s; f.a += clamp(turnTo(f.a, Math.atan2(n.x - f.x, n.z - f.z)), -9 * dt, 9 * dt); } if (d < 0.25) f.path.shift(); return !f.path.length; }
  private enemies(dt: number) {
    if (!dt) return; const y = this.you, g = this.ground, aiming = () => this.foes.filter((f) => f.state === 'aim').length, F = T.foe;
    /* whoever stays in one spot gets a bomb: the place is meant to be left */ if (dist(this.still, y) > 2.2) this.still = { x: y.x, z: y.z, t: this.t };
    for (const f of this.foes) { f.v = 0; if (f.state === 'dead') { f.dead += dt; continue; } f.t -= dt; const d = dist(f, y), look = Math.atan2(y.x - f.x, y.z - f.z), P0 = this.area.parties[f.party], sight = d < 34 && g.sees(f, 1.5, y, this.height + 0.05); if (sight) f.seen = this.t; const face = () => { f.a += clamp(turnTo(f.a, look), -7 * dt, 7 * dt); };
      if (f.state === 'idle') { const ahead = Math.abs(turnTo(f.a, look)) < 1.1; if (!this.over && ((ahead && d < P0.near && sight) || d < 3)) this.wake(f.party); continue; }
      if (this.over) { f.crouch = false; continue; }
      if (f.state === 'reel') { if (f.t <= 0) { f.state = f.kind === 'rush' ? 'rush' : 'hide'; f.t = 0.5; } continue; }
      if (f.kind !== 'rush' && f.state !== 'stab' && d < 2.3 && f.think <= 0 && y.climb <= 0 && g.sees(f, 1.2, y, 1.2)) { f.state = 'stab'; f.t = F.stabWarn + 0.25; f.crouch = false; } else if (f.kind !== 'rush') f.think = Math.max(0, f.think - dt);
      if (f.kind === 'rush' || f.state === 'stab') {
        if (f.state === 'stab') { face(); if (f.t <= 0) { if (d < F.stabAt + 0.45 && g.sees(f, 1.2, y, 1.2)) { this.stat.stabs++; this.hurt(F.stab, f, 'stab'); } this.ev.push({ k: 'stab', x: f.x, z: f.z }); f.state = f.kind === 'rush' ? 'rush' : 'hide'; f.t = 0; f.think = 0.8; f.nook = f.kind === 'rush' ? f.nook : -1; } continue; }
        f.state = 'rush'; f.think -= dt; if (d < F.stabAt && f.think <= 0 && y.climb <= 0) { f.state = 'stab'; f.t = F.stabWarn; continue; } if (f.think <= 0 || !f.path.length) { f.path = g.path(f, y); f.think = 0.35 + f.seed * 0.2; if (d < 3 && sight) f.path = [{ x: y.x, z: y.z }]; } if (d > F.stabAt * 0.8 && f.t <= 0) this.walk(f, F.run * (0.9 + f.seed * 0.2), dt); else face(); continue; }
      if (f.state === 'go') { f.crouch = false; if (this.walk(f, sight ? F.run * 0.85 : F.jog, dt)) { f.state = 'hide'; f.t = 0.5 + this.R() * 1.1; } continue; }
      if (f.state === 'throw') { face(); f.crouch = false; if (f.t <= 0) { this.toss(f, { x: y.x + Math.sin(y.face) * y.v * 0.4, z: y.z + Math.cos(y.face) * y.v * 0.4 }, false); f.state = 'hide'; f.t = 2.5; } continue; }
      if (f.state === 'hide') { face(); const nook = g.nooks[f.nook]; f.crouch = !!nook; if (f.t > 0) continue;
        /* you see him where he hides, he has shot enough from here, or you have gone: he goes somewhere else */ const bare = nook && g.sees(y, 1.5, f, 0.7), far = d > 28; if (!nook || bare || far || f.shots >= 2 + Math.floor(f.seed * 2)) { if (this.seek(f)) continue; f.shots = 0; }
        const sit = this.t - this.still.t; if (f.kind === 'bomb' && d > 7 && d < 22 && this.t - this.lastBomb > (sit > F.throwAt ? 5.5 : 11)) { this.lastBomb = this.t; f.state = 'throw'; f.t = 0.7; continue; }
        if (g.sees(f, 1.5, y, 1.45) && d < 32) { if (aiming() < T.atOnce) { f.state = 'aim'; f.t = F.aim * (0.9 + f.seed * 0.35); } else f.t = 0.3 + this.R() * 0.5; } else if (this.t - f.seen > 2.5) { if (!this.seek(f)) f.t = 0.8; } else f.t = 0.4; continue; }
      if (f.state === 'aim') { f.crouch = false; face(); if (!g.sees(f, 1.5, y, this.height + 0.05) && f.t < 0.35) { /* you are down: he waits a moment, then gives it up or shoots at your bags */ f.t = 0.35; f.wait += dt; if (f.wait > 1.3) { f.wait = 0; f.state = 'hide'; f.t = 0.6 + this.R(); f.shots++; } continue; }
        if (f.t <= 0) { f.wait = 0; f.shots++; f.fired = this.t; f.state = 'hide'; f.t = 1.1 + this.R() * 1.2; this.shotAt(f, F.hurt, 0.5, 0.045); } }
    }
    /* they do not stand inside each other */ for (const a of this.foes) for (const b of this.foes) if (a.id < b.id && a.state !== 'dead' && b.state !== 'dead') { const d = dist(a, b); if (d < 0.6 && d > 1e-4) { const k = (0.6 - d) / 2 / d; a.x -= (b.x - a.x) * k; a.z -= (b.z - a.z) * k; b.x += (b.x - a.x) * k; b.z += (b.z - a.z) * k; } }
    for (const f of this.foes) if (f.state !== 'dead' && f.state !== 'idle') g.push(f, 0.3);
  }
  /** a bullet you can see coming: it is meant for where you will be, half way */
  private shotAt(f: P & { id?: number }, hurt: number, lead: number, wide: number, h = 1.45) { const y = this.you, d = dist(f, y), fly = d / T.foe.shot, vx = Math.sin(y.face) * y.v, vz = Math.cos(y.face) * y.v, off = (this.R() - 0.5) * 2 * wide * d * 0.35, tx = y.x + vx * fly * lead + off, tz = y.z + vz * fly * lead - off, ty = this.height * 0.8, n = Math.hypot(tx - f.x, tz - f.z) || 1, v = T.foe.shot; this.bullets.push({ x: f.x, y: h, z: f.z, vx: ((tx - f.x) / n) * v, vy: ((ty - h) / n) * v, vz: ((tz - f.z) / n) * v, by: f.id ?? 0, mine: false, t: 0, hurt, near: false }); this.stat.shotAt++; this.ev.push({ k: 'foeshot', x: f.x, z: f.z, id: f.id }); }
  private toss(from: P, to: P, mine: boolean) { const d = dist(from, to); this.bombs.push({ x: from.x, z: from.z, y: 1.5, x0: from.x, z0: from.z, tx: to.x, tz: to.z, t: 0, fly: 0.5 + d * 0.035, fuse: mine ? T.bombFuse : T.foe.fuse, mine }); this.ev.push({ k: 'throw', x: from.x, z: from.z, how: mine ? 'you' : 'foe' }); }
  private fly(dt: number) {
    const y = this.you, g = this.ground;
    /* time stands still: walk into a bullet and it turns round */ if (this.stopped > 0) { for (const b of this.bullets) if (!b.mine && Math.hypot(b.x - y.x, b.z - y.z) < 1.1) { const f = this.foe(b.by), a = f ? Math.atan2(f.x - b.x, f.z - b.z) : this.yaw, v = T.foe.shot * 1.3; b.vx = Math.sin(a) * v; b.vz = Math.cos(a) * v; b.vy = 0; b.mine = true; this.stat.turned++; this.ev.push({ k: 'turn', x: b.x, z: b.z }); } return; }
    for (const b of this.bullets) { const x1 = b.x + b.vx * dt, y1 = b.y + b.vy * dt, z1 = b.z + b.vz * dt; b.t += dt; const u = g.ray(b.x, b.y, b.z, x1, y1, z1); if (u < 1 && b.t > 0.03) { this.ev.push({ k: 'wall', x: b.x + (x1 - b.x) * u, y: b.y, z: b.z + (z1 - b.z) * u }); b.t = 99; continue; }
      const pass = (p: P) => { const lx = x1 - b.x, lz = z1 - b.z, L = lx * lx + lz * lz || 1, k = clamp(((p.x - b.x) * lx + (p.z - b.z) * lz) / L, 0, 1); return Math.hypot(p.x - b.x - lx * k, p.z - b.z - lz * k); };
      if (b.mine) { for (const f of this.foes) if (f.state !== 'dead' && pass(f) < 0.5) { this.hit(f, 100, b, 'turned'); b.t = 99; break; } } else { const d = pass(y); if (d < 0.36 && b.y < this.height + 0.25) { if (y.roll > T.roll - T.rollSafe) { this.stat.dodged++; b.near = true; } else { this.hurt(b.hurt, { x: b.x - b.vx, z: b.z - b.vz }, b.by ? 'shot' : 'iron'); b.t = 99; } } else if (d < 1.3 && !b.near) { b.near = true; this.ev.push({ k: 'whiz' }); } }
      b.x = x1; b.y = y1; b.z = z1; if (b.y < 0) b.t = 99; } this.bullets = this.bullets.filter((b) => b.t < 1.6);
    for (const b of this.bombs) { b.t += dt; const u = Math.min(1, b.t / b.fly); b.x = b.x0 + (b.tx - b.x0) * u; b.z = b.z0 + (b.tz - b.z0) * u; b.y = 1.5 * (1 - u) + Math.sin(u * Math.PI) * (1.6 + b.fly * 1.6); if (b.t < b.fuse) continue; b.t = 99; const at = { x: b.x, z: b.z }; this.ev.push({ k: 'boom', x: b.x, z: b.z }); this.noise(at, 40);
      const harm = (p: P) => { const d = dist(p, at); return d < T.bombR && (d < 1 || g.sees(at, 0.8, p, 1.1)) ? 1 - d / T.bombR / 1.6 : 0; }; if (b.mine || this.R() < 1) for (const f of this.foes) if (f.state !== 'dead') { const h = harm(f); if (h) this.hit(f, 170 * h, at, 'bomb'); } if (!b.mine) { const h = harm(y); if (h) { this.stat.bombed++; this.hurt(60 * h, at, 'bomb'); } } else if (!this.nest.broke && dist(at, this.area.nest) < 2.6) this.crack(3); }
    this.bombs = this.bombs.filter((b) => b.t < 90);
  }
  private crack(n: number) { this.nest.hp -= n; if (this.nest.hp <= 0 && !this.nest.broke) { this.nest.broke = true; this.ev.push({ k: 'nest', x: this.area.nest.x, z: this.area.nest.z }); } }
  /** the iron gun on the church steps: it sweeps the street, so you go from cover to cover while it loads, or round by the lane */
  private iron(dt: number) {
    const n = this.nest, y = this.you; if (n.broke || !this.awake[2] || !dt || this.over) return; n.t -= dt; const d = dist(y, this.area.nest), a = Math.atan2(y.x - this.area.nest.x, y.z - this.area.nest.z);
    /* behind its bags you silence it with your hands */ if (d < 1.9) { this.crack(3); return; }
    if (n.state === 'rest') { if (n.t <= 0) { n.state = 'warn'; n.t = 0.9; } } else if (n.state === 'warn') { n.a += clamp(turnTo(n.a, a), -2 * dt, 2 * dt); if (n.t <= 0) { n.state = 'sweep'; n.t = T.nest.sweep; n.gap = 0; } }
    else { n.a += clamp(turnTo(n.a, a), -0.5 * dt, 0.5 * dt); n.gap -= dt; if (n.gap <= 0 && d < T.nest.reach && Math.cos(turnTo(this.area.nest.a, n.a)) > 0.2) { n.gap = T.nest.gap; const s = n.a + (this.R() - 0.5) * 0.045, v = 55; this.bullets.push({ x: this.area.nest.x + Math.sin(s), y: 1.5, z: this.area.nest.z + Math.cos(s), vx: Math.sin(s) * v, vy: (-0.45 / Math.max(6, d)) * v, vz: Math.cos(s) * v, by: 0, mine: false, t: 0, hurt: T.nest.hurt, near: false }); this.ev.push({ k: 'foeshot', x: this.area.nest.x, z: this.area.nest.z, how: 'iron' }); } if (n.t <= 0) { n.state = 'rest'; n.t = T.nest.rest; } }
  }
  /** where to go next: the way round the houses, not through them */ private wayT = -9; private wayP: P[] = [];
  get way(): P { const last = this.goal && this.nest.broke ? this.foes.filter((f) => f.state !== 'dead' && f.state !== 'idle').sort((a, b) => dist(a, this.you) - dist(b, this.you))[0] : null, to = last ?? this.goal === 0 ? this.area.goals[0].at : this.area.goals[1].at; if (this.t - this.wayT > 0.7 || this.t < this.wayT) { this.wayT = this.t; this.wayP = this.ground.path(this.you, to); } return this.wayP.find((p, i) => i === this.wayP.length - 1 || dist(p, this.you) > 5) ?? to; }
  private story() {
    this.area.parties.forEach((p: Party, i) => { if (this.awake[i] && !this.more[i] && p.more && this.alive(i) <= Math.floor(p.men.length / 2)) { this.more[i] = true; p.more.men.forEach((k, n) => { const f = this.add({ x: p.more!.from.x + (n % 2 ? 0.9 : -0.5), z: p.more!.from.z + n * 0.8, kind: k, a: this.area.nest.a }, i, k === 'rush' ? 'rush' : 'hide'); f.t = n * 0.7; this.ground.push(f, 0.34); }); this.ev.push({ k: 'wake', n: i, how: 'more' }); } });
    if (this.goal === 0 && dist(this.you, this.area.goals[0].at) < 2.2 && this.alive(1) === 0) { this.goal = 1; this.freed = true; this.you.bombs = Math.min(3, this.you.bombs + 1); this.save = { x: this.you.x, z: this.you.z, a: this.yaw }; this.ev.push({ k: 'goal', n: 0 }); }
    if (this.nest.broke && this.goal === 1 && !this.fighting && this.alive(2) === 0 && !this.over) { this.over = 'won'; this.ev.push({ k: 'won' }); }
  }
}
