import { arm, type Plan } from './rival';
import * as THREE from 'three';
import { GATE, LIFT, Sim, type Body } from './sim';
import { world } from './world';

// A robot player with a human's limits, for balance. skill 0..1 = how quickly it sees things and how well it aims. mash = random pokes.
export interface Result { won: boolean; lost: boolean; secs: number; steals: number; panes: number; gate: number; firstHurt: number; held: boolean; log: string[] }
export function play(skill: number, seed: number, mash = false, limit = 150, late = 0.5, easy = false, stacks = false): Result {
  let s = seed * 7919 + 17; const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const cam = new THREE.PerspectiveCamera(57, 390 / 844, 0.5, 2400); cam.position.set(0, 31, 50); cam.lookAt(0, 15.2, -50); cam.updateMatrixWorld();
  const w = world(cam, () => ({ w: 390, h: 844 }), R), S = new Sim(w, true, easy, stacks), dt = 1 / 30, log: string[] = [];
  let wait = 0.8, act: { t: number; x: number; y: number; tx: number; ty: number; dur: number } | null = null, first = -1, el = 0;
  while (!S.over && el < limit) {
    el += dt; S.step(dt);
    for (const e of S.events.splice(0)) { if (e.k === 'pane') { if (first < 0) first = S.t; log.push(`${S.t.toFixed(1)} pane ${e.i} ${e.dmg.toFixed(2)}`); } if (e.k === 'call') log.push(`${S.t.toFixed(1)} ${e.text}`); }
    if (act) {
      act.t += dt; const k = Math.min(1, act.t / act.dur), q = k * (2 - k), x = act.x + (act.tx - act.x) * q, y = act.y + (act.ty - act.y) * q; if (S.stroke) S.aim(x, y);
      if (k >= 1 || !S.stroke) { S.up(); act = null; wait = mash ? 0.15 + R() * 0.4 : 0.25 + (1 - skill) * 1.1 * (0.6 + R() * 0.8); } continue;
    }
    if ((wait -= dt) > 0 || S.charge < 0.35) continue;
    if (mash) { const x = 40 + R() * 310, y = 250 + R() * 450; if (S.down(x, y)) act = { t: 0, x, y, tx: x + (R() - 0.5) * 200, ty: y + (R() - 0.5) * 300, dur: 0.12 + R() * 0.3 }; continue; }
    const lag = (1 - skill) * 0.35 * R(), th = S.threats().filter((q) => q.eta < 0.35 + late * 4 + lag); if (!th.length || (S.charge < 0.9 && th[0].eta > 2)) continue;
    if (R() < (1 - skill) * 0.4) { wait = 0.5 + R() * 0.6; continue; }   /* eyes somewhere else */
    const b = th[0].b, group = S.bodies.filter((q) => q.group === b.group && !q.pull), m: Body = group[Math.floor(group.length / 2)], p = w.project(m.p.clone().setY(m.p.y + (m.kind === 'train' ? 3 : 0))), sd = 8 + (1 - skill) * 34, N = () => Math.sqrt(-2 * Math.log(R() + 1e-9)) * Math.cos(6.283 * R()) * sd;
    if (p.back || p.x < 5 || p.x > 385 || p.y < 40 || p.y > 830) continue; const x = p.x + N(), y = p.y + N(); if (!S.down(x, y)) continue;
    const next = S.threats().map((q) => q.b).find((q) => q.kind === 'jet' || q.kind === 'train'), ship = S.ship(), gun = S.guns.find((g) => g.how === 'still'); let aim = GATE;
    if (R() < 0.25 + skill * 0.75) aim = next ? next.p : ship && !ship.open ? ship.p : gun && R() < 0.4 ? gun.p : GATE; if (b.kind === 'tower') aim = GATE;
    const g = w.project(aim); act = { t: 0, x, y, tx: g.x + N() * 0.8, ty: g.y + LIFT + N() * 0.8, dur: 0.35 + (1 - skill) * 0.7 };
  }
  return { won: S.over === 'won', lost: S.over === 'lost', held: S.held, secs: +S.t.toFixed(1), steals: S.steals, panes: S.panes.reduce((a, q) => a + (q < 1 ? 1 : 0), 0), gate: +S.gate.toFixed(2), firstHurt: +first.toFixed(1), log };
}
export function row(name: string, n: number, f: (i: number) => Result) {
  const r = Array.from({ length: n }, (_, i) => f(i + 1)), av = (k: 'secs' | 'steals' | 'panes' | 'gate' | 'firstHurt') => +(r.reduce((a, q) => a + q[k], 0) / n).toFixed(2);
  return { name, won: r.filter((q) => q.won).length, lost: r.filter((q) => q.lost).length, held: r.filter((q) => q.held).length, secs: av('secs'), steals: av('steals'), panes: av('panes'), gate: av('gate'), firstHurt: av('firstHurt') };
}
export function table(n = 10) {
  return [...[0.5, 0.8, 1].flatMap((k) => [0.1, 0.8].map((l) => row(`third battle on ${k} ${l < 0.5 ? 'middling' : 'early'}`, n, (i) => play(k, i, false, 150, l, false, true)))), ...[0.2, 0.35, 0.5].map((k) => row(`first battle ${k}`, n, (i) => play(k, i, false, 150, 0.1, true))), row('first battle mash', n, (i) => play(0, i, true, 150, 0.5, true)), row('idle', 2, (i) => play(0, i, false, 150, -9)), row('mash', n, (i) => play(0, i, true)), ...[0.2, 0.5, 0.8, 1].flatMap((k) => [0.1, 0.8].map((l) => row(`skill ${k} ${l < 0.1 ? 'late' : l < 0.5 ? 'middling' : 'early'}`, n, (i) => play(k, i, false, 150, l))))];
}

/** the first battles: tap the danger, tap where it goes. skill = how quickly it reacts and how well it hits; mash = taps anywhere */
export function playSimple(skill: number, seed: number, o: { mash?: boolean; teach?: boolean; easy?: boolean; stacks?: boolean; plan?: Plan; perks?: Sim['perks']; might?: number; holdOut?: number } = {}): Result {
  let s = seed * 7919 + 17; const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const cam = new THREE.PerspectiveCamera(57, 390 / 844, 0.5, 2400); cam.position.set(0, 31, 50); cam.lookAt(0, 15.2, -50); cam.updateMatrixWorld();
  const w = world(cam, () => ({ w: 390, h: 844 }), R), S = new Sim(w, o.teach ?? false, o.easy ?? false, o.stacks ?? false, true), dt = 1 / 30, log: string[] = []; if (o.plan) { arm(S, o.plan); S.gate = o.plan.gate; S.hold = 0.1; S.perks = o.perks ?? {}; S.mercy = o.might ?? 1; if (o.holdOut) { S.towerCap = 0.3; S.without('train'); S.without('airship'); S.holdOut = o.holdOut; } } let wait = 1, first = -1, el = 0; const sd = 6 + (1 - skill) * 40, N = () => Math.sqrt(-2 * Math.log(R() + 1e-9)) * Math.cos(6.283 * R()) * sd, lag = () => 0.3 + (1 - skill) * 1.5 * (0.5 + R());
  while (!S.over && el < 240) {
    el += dt; S.step(dt); for (const e of S.events.splice(0)) { if (e.k === 'pane' && first < 0) first = S.t; if (e.k === 'call') log.push(`${S.t.toFixed(1)} ${e.text}`); if (e.k === 'gate') log.push(`${S.t.toFixed(1)} gate ${e.hp.toFixed(2)}`); }
    if ((wait -= dt) > 0) continue; if (o.mash) { wait = 0.12 + R() * 0.25; if (S.down(R() * 390, 100 + R() * 700)) S.up(); continue; }
    if (S.latched) { const C = S.choices(), c = C[C.length > 1 && R() < 0.45 ? 1 + Math.floor(R() * (C.length - 1)) : 0], g = w.project(c.p); if (S.down(g.x + N(), g.y + N())) S.up(); wait = lag(); continue; }
    const q = S.threats()[0]; if (!q || q.eta > 3.2) continue; const p = w.project(q.b.p); if (S.down(p.x + N(), p.y + N())) S.up(); wait = lag();
  }
  return { won: S.over === 'won', lost: S.over === 'lost', secs: +S.t.toFixed(1), steals: S.steals, panes: S.panes.reduce((a, q) => a + (q < 1 ? 1 : 0), 0), gate: +S.gate.toFixed(2), firstHurt: +first.toFixed(1), held: S.held, stars: S.stars, log } as Result;
}

/** the tapping robot as something you can fight: give it a little time each frame */
export class Thumb {
  private wait = 1; constructor(private S: Sim, private w: ReturnType<typeof world>, public skill: number, private R: () => number) {}
  private n() { return Math.sqrt(-2 * Math.log(this.R() + 1e-9)) * Math.cos(6.283 * this.R()) * (6 + (1 - this.skill) * 40); }
  private lag() { return 0.3 + (1 - this.skill) * 1.5 * (0.5 + this.R()); }
  tick(dt: number) {
    const { S, R, w } = this; if (S.over || (this.wait -= dt) > 0) return;
    if (S.latched) { const C = S.choices(), c = C[C.length > 1 && R() < 0.45 ? 1 + Math.floor(R() * (C.length - 1)) : 0], g = w.project(c.p); if (S.down(g.x + this.n(), g.y + this.n())) S.up(); this.wait = this.lag(); return; }
    const q = S.threats()[0]; if (!q || q.eta > (q.b.kind === 'tower' ? 0.4 : 1.15)) return; const p = w.project(q.b.p); if (S.down(p.x + this.n(), p.y + this.n())) S.up(); this.wait = this.lag();
  }
}
