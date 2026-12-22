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

/* ---- plans 4 to 10 for the tap control: the same ladder, each with ONE new idea a player can see. No gap over ~3 s after the first 5 s; volleys only as extra pressure ---- */
const pair = (at: number): [number, Card, number?][] => [[at, 'jet', 1], [at, 'jet', -1]];
/** the same plan, played faster: every card after the first 3 s comes sooner by this factor */
const tempo = (p: Plan, c: number): Plan => ({ ...p, gate: GATES[p.name] ?? p.gate, beats: p.beats.map(([t, k, x]) => [t < 3 ? t : 3 + (t - 3) * c, k, x] as [number, Card, number?]) });
/** their gate gets stronger up the ladder, so a round can't be won by throwing everything at it early */
export const GATES: Record<string, number> = { Pincer: 1.5, 'Iron column': 1.6, 'Falling tower': 1.8, 'Airship siege': 2, 'Human wave': 2.1, Feint: 2.3, 'Last stand': 2.5, Crossfire: 1.6, 'Sky falls': 2, March: 1.3, 'Rail and boot': 1.7, Unstoppable: 2.2 };
export const TEMPO: Record<string, number> = { Pincer: 0.5, 'Iron column': 0.5, 'Falling tower': 0.48, 'Airship siege': 0.45, 'Human wave': 0.45, Feint: 0.4, 'Last stand': 0.38, Crossfire: 0.55, 'Sky falls': 0.45, March: 0.7, 'Rail and boot': 0.5, Unstoppable: 0.42 };
const LADDER0: Plan[] = [
  /* 4: jets come from both sides at once, so you have to choose which to catch first */
  { name: 'Pincer', gate: 1, beats: [...pair(3), [5, 'charge'], ...pair(7), [9, 'train'], ...pair(11), [13, 'charge'], ...pair(15), [17, 'volley'], ...pair(18), [20, 'train'], ...pair(22), [24, 'charge'], ...pair(26), ...pair(28)] },
  /* 5: trains nose to tail. Stop the first and the second smashes into it (the dead train is a wall) */
  { name: 'Iron column', gate: 1, beats: [[3, 'train'], [5.5, 'train'], ...wing(8, 3, 0.6), [11, 'train'], [13.5, 'train'], [15, 'charge'], ...wing(17, 4, 0.5), [20, 'train'], [22.5, 'train'], ...wing(24, 5, 0.45), [27, 'train'], [29.5, 'train']] },
  /* 6: a tower falls on you, twice. Catch it and it is the biggest thing you will ever throw */
  { name: 'Falling tower', gate: 1, beats: [...wing(3, 3, 0.6), [6, 'charge'], [8, 'tower'], ...wing(11, 4, 0.5), [14, 'train'], [16, 'charge'], ...wing(18, 5, 0.45), [21, 'tower'], ...wing(24, 6, 0.4), [27, 'train']] },
  /* 7: his airship hangs over you dropping bombs: bring it down or it keeps coming */
  { name: 'Airship siege', gate: 1, beats: [[3, 'bombs'], ...wing(4, 3, 0.6), [6, 'bombs'], [8, 'charge'], [9, 'bombs'], ...wing(10, 4, 0.5), [12, 'bombs'], [14, 'train'], [15, 'bombs'], ...wing(17, 5, 0.45), [18, 'bombs'], [21, 'bombs'], [22, 'charge'], ...wing(23, 5, 0.4), [24, 'bombs'], [27, 'bombs']] },
  /* 8: three battalions at a run, one behind the other; jets cover them */
  { name: 'Human wave', gate: 1, beats: [[3, 'charge'], ...wing(4, 3, 0.6), [6.5, 'charge'], ...wing(8, 3, 0.5), [10, 'charge'], [12, 'train'], ...wing(13, 4, 0.45), [16, 'charge'], [18.5, 'charge'], ...wing(20, 5, 0.4), [22, 'charge'], [24, 'train'], ...wing(25, 6, 0.36), [28, 'charge']] },
  /* 9: a decoy. A flight of jets from one side while a train comes on the other */
  { name: 'Feint', gate: 1, beats: [...wing(3, 2, 0.6), [3.2, 'jet', 1], [3.9, 'jet', 1], [4.6, 'train'], [7, 'charge'], [8, 'jet', -1], [8.6, 'jet', -1], [9.2, 'jet', -1], [10, 'train'], ...pair(13), [14, 'charge'], [16, 'jet', 1], [16.5, 'jet', 1], [17, 'train'], ...wing(19, 6, 0.4), [22, 'charge'], [23, 'train'], ...pair(25), [27, 'tower']] },
  /* 10: his last stand, everything at once */
  { name: 'Last stand', gate: 1, beats: [...pair(3), [3.5, 'train'], [4, 'charge'], [6, 'volley'], ...pair(8), [9, 'tower'], [11, 'charge'], [11.5, 'train'], ...pair(13), [15, 'bombs'], ...wing(16, 6, 0.35), [19, 'train'], [19.5, 'charge'], ...pair(21), [22, 'tower'], [24, 'volley'], ...wing(25, 8, 0.3), [28, 'charge'], [28.5, 'train']] },
];
export const LADDER: Plan[] = [...TAP, ...LADDER0.map((p) => tempo(p, TEMPO[p.name] ?? 1))];

/* ---- two more rivals, each with a style you can see coming (ours, labelled so) ---- */
export const RIVALS_TAP: Rival[] = [
  { id: 'iron_marshal', name: 'The Iron Marshal', ours: true, tag: 'Practice rival, played by the game', motto: 'Every gun I own is pointed at your bridge.', skill: 0.5, late: 0.3, plans: LADDER },
  { id: 'sky_admiral', name: 'The Sky Admiral', ours: true, tag: 'Practice rival, played by the game', motto: 'Nothing I send touches the ground.', skill: 0.55, late: 0.3,
    /* air: jets, bombs, towers; no trains */
    plans: ([
      { name: 'Contrails', gate: 1, beats: [...wing(3, 4, 0.6), [6, 'bombs'], ...wing(8, 5, 0.5), [11, 'bombs'], ...wing(13, 6, 0.45), [17, 'bombs'], ...wing(19, 6, 0.4), [23, 'bombs'], ...wing(25, 7, 0.38)] },
      { name: 'Crossfire', gate: 1, beats: [...pair(3), ...pair(5), [6, 'bombs'], ...pair(8), ...pair(10), [11, 'bombs'], ...pair(13), ...pair(15), [16, 'bombs'], ...pair(18), ...pair(20), [21, 'bombs'], ...pair(23), ...pair(25), [26, 'bombs'], ...pair(28)] },
      { name: 'Sky falls', gate: 1, beats: [...wing(3, 4, 0.5), [6, 'tower'], ...pair(9), [10, 'bombs'], ...wing(12, 5, 0.42), [15, 'tower'], ...pair(18), [19, 'bombs'], ...wing(20, 6, 0.38), [24, 'tower'], ...pair(27)] },
    ] as Plan[]).map((p) => tempo(p, TEMPO[p.name] ?? 1)) },
  { id: 'steel_horde', name: 'The Steel Horde', ours: true, tag: 'Practice rival, played by the game', motto: 'We do not stop. We only arrive.', skill: 0.45, late: 0.3,
    /* ground: battalions and trains; jets only to cover them */
    plans: ([
      { name: 'March', gate: 1, beats: [[3, 'charge'], [5, 'train'], [7, 'charge'], [9.5, 'train'], [11, 'charge'], ...wing(12, 2, 0.6), [14, 'train'], [15.5, 'charge'], [18, 'train'], [19.5, 'charge'], ...wing(21, 3, 0.5), [23, 'train'], [24.5, 'charge'], [27, 'train'], [28.5, 'charge']] },
      { name: 'Rail and boot', gate: 1, beats: [[3, 'train'], [3.6, 'charge'], [6, 'train'], [6.6, 'charge'], ...wing(8, 3, 0.5), [10, 'train'], [10.6, 'charge'], [13, 'train'], [13.6, 'charge'], ...wing(15, 4, 0.45), [18, 'train'], [18.6, 'charge'], [21, 'train'], [21.6, 'charge'], ...wing(23, 5, 0.4), [26, 'train'], [26.6, 'charge']] },
      { name: 'Unstoppable', gate: 1, beats: [[3, 'charge'], [4, 'charge'], [5, 'train'], [6.5, 'train'], [8, 'charge'], ...wing(9, 3, 0.45), [11, 'train'], [12, 'charge'], [13, 'charge'], [14.5, 'train'], [16, 'train'], ...wing(17, 4, 0.4), [19, 'charge'], [20, 'charge'], [21.5, 'train'], [23, 'tower'], [25, 'charge'], [26, 'train'], [27, 'charge']] },
    ] as Plan[]).map((p) => tempo(p, TEMPO[p.name] ?? 1)) },
];

/** load a plan into a battle: its cards replace the fixed script, and nothing more comes once they run out. Returns the time of the last card. */
export function arm(S: Sim, plan: Plan): number {
  const s = S as unknown as Record<string, (...a: unknown[]) => void> & { beats: [number, () => void][]; gate: number };
  const run: Record<Card, (side: number) => void> = { train: () => s.train(), volley: () => s.volley(), jet: (k) => s.jet(k || ((S.w.random ?? Math.random)() < 0.5 ? -1 : 1)), bombs: () => s.bombs(), charge: () => s.charging(), tower: () => s.uproot() };
  /* the attack repeats until the 90 s hold, a little faster each time round, so the pressure never lets up */
  const one = plan.beats.slice().sort((a, b) => a[0] - b[0]), span = one[one.length - 1][0] + 5, all: [number, () => void][] = [];
  const quick = (n: number) => Math.max(0.55, Math.pow(plan.ramp ?? 0.85, n));   // never below: a short attack would otherwise shrink for ever and not reach the end
  for (let n = 0, t0 = 0; t0 < 88; n++, t0 += span * quick(n)) for (const [t, c, k] of one) { const at = t0 + t * quick(n); if (at < 88) all.push([at, () => run[c](k ?? 0)]); }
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

/** the campaign: whose attack comes next. Ordered by how often the tapping robot of middling skill wins it, easiest first */
const ORDER = ['First strike', 'Contrails', 'March', 'Guns and battalions', 'Crossfire', 'Rail and boot', 'Iron column', 'Falling tower', 'Unstoppable', 'Hammer and anvil', 'Feint', 'Sky falls', 'Human wave', 'Pincer', 'Airship siege', 'Last stand'];
export const ROUNDS: { rival: Rival; plan: Plan }[] = ORDER.map((n) => { for (const rival of RIVALS_TAP) { const plan = rival.plans.find((p) => p.name === n); if (plan) return { rival, plan }; } throw new Error('no plan ' + n); });
