import * as THREE from 'three';
import { GATE, LIFT, Sim, type Body } from './sim';
import { world } from './world';

/* RIVAL ROUND. A named rival sends an attack built from cards. You stop it and throw it back; whatever lands on
   their gate counts. Then you pick an attack to send back, and a robot playing the rival defends it, so you see how it did.
   Rivals here are ours (played by the game), and always labelled so. Players' own attacks need the raids server, later.
   Hook into sim.ts: nothing changes in its stroke code. arm() replaces the fixed
   beats with a plan and turns on the rule that a battalion reaching the glass breaks 2 panes per 100 soldiers. */

export type Card = 'volley' | 'charge' | 'train' | 'jet' | 'bombs' | 'tower';
export interface CardInfo { cost: number; name: string; line: string }
/** what each card costs, and a one-line reason to send it (or not): the strongest things are also the defender's best ammunition */
export const CARDS: Record<Card, CardInfo> = {
  volley: { cost: 3, name: 'Gun volley', line: 'A sky full of shells. Cheap, but one stroke takes them all.' },
  charge: { cost: 5, name: 'Battalion charge', line: 'Three hundred soldiers at a run. They break the glass if they reach it.' },
  train: { cost: 6, name: 'Armoured train', line: 'Hits hardest. Stopped, it becomes their best shot at you.' },
  jet: { cost: 4, name: 'Jet', line: 'Fast and hard to catch, light to throw back.' },
  bombs: { cost: 2, name: 'Airship bombs', line: 'Only while their airship flies.' },
  tower: { cost: 10, name: 'Tower drop', line: 'Huge. Whoever catches it wins the round.' },
};
export const BUDGET = 60;
export interface Plan { name: string; gate: number; beats: [number, Card, number?][]; /** each repeat comes this much faster (1 = same pace) */ ramp?: number }
export const cost = (p: Plan) => p.beats.reduce((a, [, c]) => a + CARDS[c].cost, 0) + Math.round((p.gate - 1) * 20);

export interface Rival { id: string; name: string; ours: true; tag: string; motto: string; skill: number; late: number; plans: Plan[] }
const T = (n: number, a: number, step: number, c: Card, k?: number): [number, Card, number?][] => Array.from({ length: n }, (_, i) => [a + i * step, c, k === undefined ? undefined : i % 2 ? -k : k]);

/** the first rival, for a player who only knows "catch it, throw it back": one thing at a time, guns and a battalion from the first seconds */
export const FIRST: Plan = { name: 'First contact', gate: 1, ramp: 1, beats: [[3, 'volley'], [8, 'charge'], [14, 'volley'], [20, 'train'], [27, 'volley'], [33, 'charge'], [40, 'volley'], [47, 'train'], [55, 'volley'], [62, 'charge']] };

export const RIVALS: Rival[] = [{
  id: 'iron_marshal', name: 'The Iron Marshal', ours: true, tag: 'Practice rival, played by the game', motto: 'Every gun I own is pointed at your bridge.', skill: 0.5, late: 0.3,
  plans: [
    FIRST,
    { name: 'Guns and battalions', gate: 1.2, beats: [[3, 'volley'], [5, 'charge'], [9, 'volley'], [14, 'train'], [18, 'charge'], [22, 'volley'], [27, 'jet', 1], [31, 'volley'], [36, 'charge'], [41, 'volley'], [46, 'train'], [52, 'volley']] },
    { name: 'Rails and guns', gate: 1.1, beats: [[4, 'volley'], [8, 'train'], [12, 'volley'], [20, 'train'], [24, 'volley'], [32, 'train'], [36, 'volley'], [44, 'train'], [48, 'volley']] },
    /* stacked: cards land together so one thumb cannot answer them all, the attacker's own skill */
    { name: 'Hammer and anvil', gate: 1.2, beats: [[4, 'volley'], [4.3, 'charge'], [5, 'jet', 1], [18, 'volley'], [18.3, 'charge'], [19, 'jet', -1], [32, 'volley'], [32.3, 'charge'], [33, 'jet', 1], [46, 'volley'], [46.3, 'bombs']] },
  ],
}];

/** attacks the player can send back after a battle: pick one (building your own from cards comes with the deck screen) */
export const SEND: Plan[] = [
  { name: 'Battalion waves', gate: 1, beats: [[4, 'charge'], [7, 'volley'], [16, 'charge'], [19, 'volley'], [28, 'charge'], [31, 'volley'], [40, 'charge'], [43, 'volley'], [52, 'charge']] },
  { name: 'Hammer and anvil', gate: 1, beats: RIVALS[0].plans[3].beats },
  { name: 'All the jets', gate: 1, beats: [...T(8, 5, 5, 'jet', 1), [20, 'bombs']] },
  { name: 'Tower gamble', gate: 1, beats: [[6, 'volley'], [11, 'jet', 1], [16, 'volley'], [22, 'train'], [28, 'volley'], [40, 'tower']] },
];

/* ---- rounds for the tap control: tap it, it stops; tap where it goes. Dense, because every catch is quick, and big things you can read at a glance ---- */
const wing = (at: number, n: number, gap: number): [number, Card, number?][] => T(n, at, gap, 'jet', 1);
export const TAP: Plan[] = [
  { name: 'First strike', gate: 1, beats: [...wing(3, 3, 0.8), [5, 'charge'], [9, 'train'], ...wing(12, 4, 0.6), [17, 'volley'], [18, 'charge'], ...wing(20, 5, 0.5), [25, 'train'], ...wing(27, 6, 0.45)] },
  { name: 'Guns and battalions', gate: 1, beats: [[3, 'charge'], [3.5, 'volley'], ...wing(6, 4, 0.5), [10, 'train'], [11, 'volley'], [13, 'charge'], ...wing(14, 5, 0.42), [19, 'volley'], ...wing(20, 6, 0.4), [24, 'charge'], [25, 'train'], ...wing(26, 7, 0.36)] },
  { name: 'Hammer and anvil', gate: 1, beats: [...wing(3, 5, 0.4), [4, 'train'], [5, 'charge'], [8, 'volley'], ...wing(9, 7, 0.34), [13, 'train'], [14, 'charge'], [15, 'volley'], ...wing(17, 8, 0.3), [21, 'tower'], ...wing(23, 9, 0.28)] },
];
/** what the player can send back, for the same control */
export const TAP_SEND: Plan[] = [
  { name: 'All the jets', gate: 1, beats: [...wing(3, 6, 0.4), ...wing(9, 8, 0.35), ...wing(15, 9, 0.3)] },
  { name: 'Battalion waves', gate: 1, beats: [[3, 'charge'], ...wing(6, 4, 0.5), [11, 'volley'], [13, 'charge'], ...wing(15, 5, 0.4), [20, 'volley'], [22, 'charge'], ...wing(24, 6, 0.4)] },
  { name: 'Tower gamble', gate: 1, beats: [...wing(3, 4, 0.4), [6, 'train'], [8, 'tower'], ...wing(14, 7, 0.3), [18, 'train'], [20, 'tower'], ...wing(25, 8, 0.3)] },
];

/** load a plan into a battle: its cards replace the fixed script, and nothing more comes once they run out. Returns the time of the last card. */
export function arm(S: Sim, plan: Plan): number {
  const s = S as unknown as Record<string, (...a: unknown[]) => void> & { beats: [number, () => void][]; gate: number };
  const run: Record<Card, (side: number) => void> = { train: () => s.train(), volley: () => s.volley(), jet: (k) => s.jet(k || ((S.w.random ?? Math.random)() < 0.5 ? -1 : 1)), bombs: () => s.bombs(), charge: () => s.charging(), tower: () => s.uproot() };
  /* the attack repeats until the 90 s hold, a little faster each time round, so the pressure never lets up */
  const one = plan.beats.slice().sort((a, b) => a[0] - b[0]), span = one[one.length - 1][0] + 5, all: [number, () => void][] = [];
  for (let n = 0, t0 = 0; t0 < 88; n++, t0 += span * Math.pow(plan.ramp ?? 0.85, n)) for (const [t, c, k] of one) { const at = t0 + t * Math.pow(plan.ramp ?? 0.85, n); if (at < 88) all.push([at, () => run[c](k ?? 0)]); }
  s.beats = all.sort((a, b) => a[0] - b[0]); s.beats.push([1e9, () => {}]);
  s.gate = plan.gate; S.arrive = 2;
  return 88;
}

export interface Report { plan: string; held: boolean; broke: boolean; gate: number; panes: number; steals: number; perfect: number; secs: number; stars: number; line: string }

/** a robot defender with a human's limits (the same one as bot.ts): skill 0..1, late 0.05 waits for the last moment, 0.8 stops things early; mash = random pokes */
export function robot(plan: Plan, skill: number, seed: number, late = 0.3, mash = false): Report {
  let s = seed * 7919 + 17; const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const cam = new THREE.PerspectiveCamera(57, 390 / 844, 0.5, 2400); cam.position.set(0, 31, 50); cam.lookAt(0, 15.2, -50); cam.updateMatrixWorld();
  const w = world(cam, () => ({ w: 390, h: 844 }), R), S = new Sim(w, false), dt = 1 / 30;
  const last = arm(S, plan), g0 = S.gate;
  let wait = 0.8, act: { t: number; x: number; y: number; tx: number; ty: number; dur: number } | null = null, el = 0, quiet = 0, perfect = 0;
  while (!S.over && el < 150) {
    el += dt; S.step(dt); for (const e of S.events.splice(0)) if (e.k === 'perfect') perfect++;
    quiet = S.t > last && !S.threats().length && !S.bodies.some((b) => b.how === 'thrown') ? quiet + dt : 0; if (quiet > 4) break;
    if (act) {
      act.t += dt; const k = Math.min(1, act.t / act.dur), q = k * (2 - k), x = act.x + (act.tx - act.x) * q, y = act.y + (act.ty - act.y) * q; if (S.stroke) S.aim(x, y);
      if (k >= 1 || !S.stroke) { S.up(); act = null; wait = mash ? 0.15 + R() * 0.4 : 0.25 + (1 - skill) * 1.1 * (0.6 + R() * 0.8); } continue;
    }
    if ((wait -= dt) > 0 || S.charge < 0.35) continue;
    if (mash) { const x = 40 + R() * 310, y = 250 + R() * 450; if (S.down(x, y)) act = { t: 0, x, y, tx: x + (R() - 0.5) * 200, ty: y + (R() - 0.5) * 300, dur: 0.12 + R() * 0.3 }; continue; }
    const lag = (1 - skill) * 0.35 * R(), th = S.threats().filter((q) => q.eta < 0.35 + late * 4 + lag); if (!th.length || (S.charge < 0.9 && th[0].eta > 2)) continue;
    if (R() < (1 - skill) * 0.4) { wait = 0.5 + R() * 0.6; continue; }
    const b = th[0].b, group = S.bodies.filter((q) => q.group === b.group && !q.pull), m: Body = group[Math.floor(group.length / 2)], p = w.project(m.p.clone().setY(m.p.y + (m.kind === 'train' ? 3 : 0))), sd = 8 + (1 - skill) * 34, N = () => Math.sqrt(-2 * Math.log(R() + 1e-9)) * Math.cos(6.283 * R()) * sd;
    if (p.back || p.x < 5 || p.x > 385 || p.y < 40 || p.y > 830) continue; const x = p.x + N(), y = p.y + N(); if (!S.down(x, y)) continue;
    const next = S.threats().map((q) => q.b).find((q) => q.kind === 'jet' || q.kind === 'train'), ship = S.ship(), gun = S.guns.find((g) => g.how === 'still'); let aim = GATE;
    if (R() < 0.25 + skill * 0.75) aim = next ? next.p : ship && !ship.open ? ship.p : gun && R() < 0.4 ? gun.p : GATE; if (b.kind === 'tower') aim = GATE;
    const g = w.project(aim); act = { t: 0, x, y, tx: g.x + N() * 0.8, ty: g.y + LIFT + N() * 0.8, dur: 0.35 + (1 - skill) * 0.7 };
  }
  return report(S, plan, g0, perfect);
}

/** what a finished battle comes to, from the defender's side */
export function report(S: Sim, plan: Plan, g0: number, perfect: number): Report {
  const held = S.over !== 'lost', broke = S.over === 'won' && !(S as unknown as { held?: boolean }).held, gate = +(Math.max(0, S.gate) / g0).toFixed(2), panes = S.panes.reduce((a, q) => a + (q < 1 ? 1 : 0), 0);
  const stars = !held ? 0 : broke ? 1 + (panes >= 8 ? 1 : 0) + (perfect >= 3 ? 1 : 0) : 1;
  const line = !held ? 'The bridge broke.' : broke ? 'Their gate is down.' : `The bridge held. Their gate at ${Math.round(gate * 100)}%.`;
  return { plan: plan.name, held, broke, gate, panes, steals: S.steals, perfect, secs: +S.t.toFixed(1), stars, line };
}

/** after a battle: the player sends an attack back, and the rival's robot defends it. Seeded by the day, so a retry shows the same answer */
export function sendBack(plan: Plan, rival = RIVALS[0], seed = Math.floor(Date.now() / 864e5)): Report & { theirs: string } {
  const r = robot(plan, rival.skill, seed, rival.late);
  const theirs = !r.held ? `${rival.name}'s bridge broke under your ${plan.name.toLowerCase()}.` : r.broke ? `${rival.name} broke your gate with your own attack.` : `${rival.name} held. You took ${12 - r.panes} of their 12 panes.`;
  return { ...r, theirs };
}

/** the rival's next attack: the first one until you have beaten it, then the next plan, and back to the start */
export function nextPlan(rival = RIVALS[0], beaten = 0) { return rival.plans[Math.min(beaten, rival.plans.length - 1)]; }

/* saved: rounds won against each rival, and the last report each way (localStorage tw.rival) */
export interface Saved { beaten: Record<string, number>; last?: { got: Report; sent?: Report & { theirs: string } } }
export function load(): Saved { try { return JSON.parse(localStorage.getItem('tw.rival') ?? '') as Saved; } catch { return { beaten: {} }; } }
export function save(s: Saved) { try { localStorage.setItem('tw.rival', JSON.stringify(s)); } catch { /* private mode: rounds still play */ } }
