import type { Foe, P3, Sim } from '../sim';
import type { Part } from '../part';
import { BARREL, D, DOOR, EAST, GRATES, OIL, ROOM, UP, WELL, YARD } from './map';
/* "They've got the workshop!" Up the street, a look through the gate, the old drain, twelve people out from under Bolat's nose, and then his lantern. */
const hyp = Math.hypot, V = (x = 0, y = 0, z = 0): P3 => ({ x, y, z });
export interface Guard { x: number; z: number; t: number; away: number; over: number; on: number; angry: number; f?: Foe }
/** everything the look file has to know */
export class Luz { guards: Guard[] = []; time = 240; alarms = 0; out = 0; people: Foe[] = []; barrel = true; oil = true; gate = 0; door = 0; bolat: Foe | null = null; luz: Foe | null = null; shot = 0; fire = 0; groups: { l: Foe[]; run: boolean; seen: boolean; done: boolean }[] = []; stop = false; sami: Foe | null = null; inside = 0 }
export const clock = (s: number) => { s = Math.max(0, Math.ceil(s)); let q = s % 60; if (q === 12 + 1) q = 12; return `${Math.floor(s / 60)}:${String(q).padStart(2, '0')}`; };
export const BOLAT = { coat: 0x6a4527, gear: 0x3f3324, man: 0, scale: 1.12, beard: 2, tone: 1, hat: 'cap' }, TEMIR = { coat: 0x55606b, gear: 0x4a3f30, man: 1, beard: 1, tone: 1, hat: 'slouch' };
/** the twelve in the workshop, Luz first */
const WHO: { folk?: boolean; dress: Record<string, unknown> }[] = [{ folk: true, dress: { kin: 2, coat: 0x2f5d6b, scale: 0.96 } }, { dress: { coat: 0x7a5b3c, gear: 0x6d5a40, man: 0, tone: 0, beard: 2, hat: 'slouch', scale: 0.98 } }, { folk: true, dress: { kin: 2, coat: 0x5b4a5e, scale: 0.93 } }, { dress: { coat: 0x5d5a48, gear: 0x4d4434, man: 1, tone: 2, hat: 'cap' } }, { dress: { coat: 0x6e4f38, gear: 0x5a4a36, man: 2, tone: 3, beard: 1, hat: 'slouch' } }, { folk: true, dress: { kin: 2, coat: 0x4c5d45, scale: 0.98 } }, { dress: { coat: 0x8b7a5a, gear: 0x6d5a40, man: 1, tone: 1, beard: 2, hat: 'cap' } }, { dress: { coat: 0x4f5560, gear: 0x4d4434, man: 0, tone: 2, hat: 'slouch' } }, { folk: true, dress: { kin: 2, coat: 0x6b5a40, scale: 0.95 } }, { dress: { coat: 0x75604a, gear: 0x5a4a36, man: 2, tone: 0, hat: 'cap', scale: 0.97 } }, { dress: { coat: 0x5a4433, gear: 0x4a3a2a, man: 0, tone: 3, beard: 2, hat: 'cap' } }, { dress: { coat: 0x6a6b52, gear: 0x4d4434, man: 1, tone: 0, beard: 1, hat: 'slouch' } }];
/** where they wait in the workshop: x, z, which way */
const WAIT: [number, number, number][] = [[52.6, -19.5, 2.6], [51.0, -18.6, 1.2], [51.9, -18.5, 2.4], [52.9, -18.55, 3.4], [51.0, -21.4, 1.5], [51.1, -23.1, 1.0], [51.7, -22.3, 1.2], [53.0, -22.4, 0.3], [53.9, -23.7, -0.4], [53.1, -23.7, 0.2], [51.0, -19.5, 1.6], [53.6, -20.0, 1.8]];
const still = (f: Foe, clip?: string) => { f.mind = () => true; f.st = 'yield'; f.bare = true; f.clip = clip; return f; };
export const person = (S: Sim, k: number, x: number, z: number, yaw: number, clip?: string) => { const w = WHO[k % WHO.length], f = S.foe('part', x, 0, z, 'yield', { side: 0, yaw, dress: w.dress, folk: w.folk, bare: true, own: k ? 'town' : 'luz' }); f.y = S.solids.ground(x, z); return still(f, clip ?? (w.folk ? 'Stand' : f.id % 2 ? 'IdleA' : 'IdleB')); };
/** walk along points at a pace; true when he's there */
export const stroll = (S: Sim, f: Foe, dt: number, pace: number) => { f.s = pace; const [x, z] = f.path[0] ?? [f.tx, f.tz]; if (!S.go(f, x, z, dt)) return false; if (f.path.length) { f.path.shift(); return false; } return true; };
const men = (S: Sim, l: Foe[], spots: [number, number, boolean?][]) => { for (const f of l) { f.spots = spots; S.spot(f); f.s = 3.8 + S.R() * 0.8; f.own = S.R() < 0.18 ? 'rush' : undefined; } };
const alive = (S: Sim) => S.foes.filter((f) => f.zone === 'part' && !f.mind && f.st !== 'dead' && f.st !== 'fly');
const clear = (S: Sim) => { S.foes = S.foes.filter((f) => f.zone === 'field'); if (S.foes.length > 60) S.foes.length = 60; S.pals = []; S.nest.on = false; S.ladders.forEach((l) => { l.on = false; l.up = 0; }); };
/** he stands over a grating and looks down, goes away, comes back: 0..1 how far he's over it */
const guard = (g: Guard, dt: number) => { g.t += dt; g.angry = Math.max(0, g.angry - dt); const T = g.over + g.away, u = g.t % T; g.on = g.angry > 0 ? 1 : u < g.over ? 1 : 0; const f = g.f!, k = u < g.over ? 0 : Math.min(1, Math.min(u - g.over, T - u) / 1.1), w = 2.4 * k * k * (3 - 2 * k), q = g.angry > 0 ? 0 : w; f.x = g.x + 0.1 + q; const move = u > g.over && (u - g.over < 1.1 || T - u < 1.1) && g.angry <= 0; f.yaw = move ? (u - g.over < 1.1 ? Math.PI / 2 : -Math.PI / 2) : -1.2; f.clip = move ? (f.folk ? 'Walk' : 'March') : 'IdleB'; };
const setGuards = (S: Sim, L: Luz, from: number, to: number, away: number, over: number) => { S.foes = S.foes.filter((f) => f.own !== 'guard'); L.guards = GRATES.slice(from, to).map((q, i) => { const f = still(S.foe('part', q.x, 3.2, q.z, 'yield', { own: 'guard' })); f.bare = false; f.y = 3.2; const g: Guard = { ...q, t: i * 2.3, away, over, on: 0, angry: 0, f }; guard(g, 0); return g; }); };
const shootDown = (S: Sim, g: Guard, at: P3) => { S.shootAt(g.f!, V(g.x + 0.05, 2.9, g.z), at, 0.25, 40, 16); g.angry = 1.4; };

export const luz = (L: Luz): Record<string, Part> => {
  let n = 0, said = 0, cool = 0, wave = 0, t1 = 0; const once = (S: Sim, k: number, s: string) => { if (said < k) { said = k; S.say(s); } };
  const bolat = (S: Sim, x: number, z: number, yaw: number) => { const b = S.foe('part', x, 0, z, 'yield', { dress: BOLAT, own: 'bolat', yaw }); return (L.bolat = still(b, 'IdleA')); };
  return {
    // ---------- up the street ----------
    p_call: {
      hurt: 0.6,
      start(S) { const y = S.you; clear(S); said = wave = 0; L.gate = 0; if (S.fails) Object.assign(y, { x: y.x > 47 ? 43.6 : 24, y: 0, z: y.x > 47 ? 3.6 : 0.5, yaw: Math.PI / 2, pitch: 0 }); y.gun = 'rifle'; y.ammo = 10;
        for (let i = 0; i < 5; i++) { const f = S.foe('part', y.x + 2 + i * 0.9, 0, [-3.4, 3.4, -1.9, 4.6, -4.9][i], 'run', { side: 0, own: i === 1 ? 'sami' : undefined, tx: [40.8, 42.6, 42.6, 36.4, 36.6][i], tz: [-3.3, 4.6, -4.4, 2.6, -2.6][i], low: i > 2 }); f.s = 3.4 + i * 0.12; f.yaw = Math.PI / 2; }
        const l = [0, 1, 2, 3, 4, 5, 6].map((i) => S.foe('part', 66 + (i % 3), 0, -3 + i, 'run')); men(S, l, EAST.slice(0, 6)); if (!S.fails) S.say('Sami: “They’ve got the workshop! Luz is in there!”'); },
      step(S, dt) { void dt; const y = S.you, l = alive(S); S.goal = { s: 'To the workshop', at: V(62.4, 1.2, -9) }; if (S.pt > 5) once(S, 1, 'Sami: “Luz and eleven others. They were hiding from the shells.”');
        if (wave === 0 && (y.x > 43 || l.length < 3)) { wave = 1; men(S, [0, 1, 2, 3, 4].map((i) => S.foe('part', 62 + (i % 2), 0, -9.5 - i * 0.9, 'run', { path: [[62.4, -6.8]] })), EAST.slice(3)); S.say('More of them, out of the passage!'); }
        if (wave === 1 && (y.x > 51 || l.length < 2 && S.pt > 12)) { wave = 2; men(S, [0, 1, 2, 3, 4].map((i) => S.foe('part', 72, 0, -4 + i * 1.6, 'run')), EAST.slice(5)); }
        if (y.x > 60.6 && y.x < 64.2 && y.z < -8) { if (l.length > 2 && S.pt < 150) { S.goal.s = 'Not with all of them behind you'; y.z = Math.max(y.z, -9.5); } else S.start('p_gate'); }
        if (y.z < -15.2) y.z = -15.2; },
    },
    // ---------- through a gap in the gate ----------
    p_gate: {
      still: true, ui: ['pz'],
      start(S) { clear(S); n = 0; said = 0; L.time = 240; L.alarms = 0; L.out = 0; L.barrel = L.oil = true; L.fire = 0; L.door = 0; Object.assign(S.you, { x: 62.0, y: 0, z: -14.6, yaw: Math.PI, pitch: 0 }); bolat(S, 59.6, -23.2, -Math.PI / 2 - 0.1);
        [[61.6, -25.9, -1.4], [58.4, -26.2, -0.9], [62.5, -22.6, -1.7], [57.4, -24.2, -1.0], [60.9, -20.2, -1.8], [58.6, -19.1, -2.0], [61.4, -28.4, -1.2], [57.0, -27.6, -0.4]].forEach(([x, z, w], i) => { const f = S.foe('part', x, 0, z, 'aim', { yaw: w, low: i % 3 === 0 }); f.mind = () => true; f.st = 'aim'; f.clip = i % 3 === 0 ? 'LowA' : i % 3 === 1 ? 'AimB' : 'Ready'; f.clipT = 9; });
        const t = S.foe('part', 61.1, 0, -13.4, 'yield', { side: 0, dress: TEMIR, own: 'temir', yaw: Math.PI - 0.5 }); still(t, 'IdleA'); person(S, 0, 54.0, -23.0, 1.5); },
      step(S) { const t = S.pt; S.goal = { s: '', at: null }; const cams: [number, P3, P3, number][] = [[0, V(62.2, 1.62, -16.2), V(59, 0.9, -23), 52], [3.4, V(61.6, 1.72, -21.2), V(59.6, 1.6, -23.2), 40], [7.6, V(58.9, 1.35, -20.9), V(54.9, 0.95, -20.6), 44], [11.6, V(62.9, 1.6, -14.9), V(61.1, 1.45, -13.3), 44]]; let c = cams[0]; for (const q of cams) if (t >= q[0]) c = q; const u = (t - c[0]) * 0.06; S.lead = { p: V(c[1].x - u, c[1].y, c[1].z - u * 0.3), to: c[2], fov: c[3] };
        const b = L.bolat!; b.clip = t > 3.4 && t < 7 ? 'Wave' : 'IdleA'; if (t > 0.6) once(S, 1, 'Through a gap in the gate'); if (t > 3.6) once(S, 2, 'Bolat: “Temir for all of them! You’ve got four minutes!”'); if (t > 7.8) once(S, 3, 'Lamp oil. Right in front of their door.'); if (t > 11.8) once(S, 4, 'Temir: “That’s my brother. He’ll do it.”');
        if (t > 15) { once(S, 5, 'Sami: “The old drain. It comes up through the workshop floor.”'); S.offers = [{ s: 'DOWN INTO THE DRAIN', go: () => S.start('p_drain') }]; } },
      end(S) { S.lead = null; },
    },
    // ---------- under the street ----------
    p_drain: {
      hurt: 0.7, ui: ['x', 'mark', 'top', 'hp', 'stick', 'duck', 'stop', 'fire', 'use', 'pz'],
      start(S) { const far = S.fails && S.you.x > D + 20; clear(S); said = 0; n = 0; cool = 0; t1 = 0; if (S.fails) L.time = Math.max(L.time, 90); Object.assign(S.you, { x: far ? D + 22 : D - 1, y: 0, z: far ? -6 : 0, yaw: far ? Math.PI : Math.PI / 2, pitch: 0, gun: 'rifle' }); setGuards(S, L, 0, 5, 3.6, 2.4);
        if (!far || !S.fails) { S.ev.push({ k: 'fade', n: 0 }); }
        for (const [x, z, w] of [[D + 23.4, -14.6, 1.0], [D + 20.6, -13.4, -2.2]]) { const f = S.foe('part', x, 0, z, 'yield', { yaw: w, own: 'deep' }); f.mind = (q, dt) => deep(S, q, dt); f.clip = 'IdleB'; } },
      step(S, dt) { const y = S.you; L.time -= dt; cool -= dt; const k = y.x < D + 21 ? 0 : 1; S.goal = { s: `The old drain   ${clock(L.time)}`, at: k === 0 ? V(D + 22, 1.2, -1) : y.z > -10.5 && y.x < D + 24 ? V(D + 22, 1.2, -11) : y.x < D + 44 ? V(D + 45, 1.2, -13) : V(UP.x, 1.2, UP.z) };
        for (const g of L.guards) { guard(g, dt); const q = hyp(y.x - g.x, y.z - g.z); S.hint = S.hint || ''; if (q < 1.05 && g.on && g.t % (g.over + g.away) > 0.35 && cool <= 0) { cool = 2.2; L.alarms++; L.time -= 8; shootDown(S, g, V(y.x, y.y + 1, y.z)); S.say(L.alarms === 1 ? '“There’s something down there!”' : '“There it is again!”'); } }
        const near = L.guards.find((g) => hyp(y.x - g.x, y.z - g.z) < 4.2 && (y.x < g.x || g.x > D + 25)); S.hint = near ? (near.on ? 'Boots over the grating. Wait.' : 'He’s gone. Now!') : '';
        if (S.pt > 2) once(S, 1, 'Don’t stand under a grating while somebody’s on it.'); if (y.x > D + 21 && y.z < -4) once(S, 2, 'Two of them are down here too. They haven’t seen you.');
        for (const f of S.foes) if (f.own === 'deep' && f.st === 'yield' && hyp(f.x - y.x, f.z - y.z) < 1.9 && Math.abs(f.y - y.y) < 1) S.offers = [{ s: 'KNOCK HIM OUT', go: () => { S.you.swing = 0; S.ev.push({ k: 'swing' }, { k: 'thud', p: S.chest(f) }); f.mind = undefined; f.st = 'run'; f.clip = undefined; S.kill(f, V(Math.sin(y.yaw), 0, Math.cos(y.yaw)), 0.4); S.say('One less.'); } }];
        if (hyp(y.x - UP.x, y.z - UP.z) < 1.7) S.offers = [{ s: 'CLIMB UP', go: () => S.start('p_room') }]; if (L.time <= 0) { if (!t1) { t1 = 1; L.time = 45; S.say('Bolat: “One more minute! Because she’s asking so nicely!”'); } else { L.inside = 12; S.say('He isn’t waiting any longer.'); S.start('p_out'); } } },
      end(S) { S.hint = ''; },
    },
    // ---------- through the floor ----------
    p_room: {
      ui: ['mark', 'top', 'stick', 'use', 'pz'], hurt: 0, bare: true,
      start(S) { clear(S); said = 0; n = 0; Object.assign(S.you, { x: 52.5, y: 0, z: -21.1, yaw: 0, pitch: 0 }); L.people = WAIT.map(([x, z, w], i) => person(S, i, x, z, w, i === 5 || i === 8 ? (i === 5 ? 'Cower' : 'Stand') : undefined)); L.luz = L.people[0]; bolat(S, 59.6, -23.2, -1.6); S.ev.push({ k: 'fade', n: 0 }); yard(S); },
      step(S, dt) { L.time -= dt * 0.25; for (const f of L.people) if (f.own === 'luz') f.yaw = Math.atan2(S.you.x - f.x, S.you.z - f.z); const t = S.pt; S.goal = { s: `Twelve people   ${clock(Math.max(75, L.time))}`, at: null }; if (t > 0.4) once(S, 1, 'Luz: “You’re late. Mind the hole.”'); if (t > 3.8) once(S, 2, 'Luz: “Out through the drain. But somebody’s got to keep him talking.”');
        if (t > 7) S.offers = [{ s: 'LUZ TALKS TO HIM', go: () => pick(S, 'luz') }, { s: 'SAMI TALKS TO HIM', go: () => pick(S, 'sami') }]; if (t > 40) pick(S, 'luz'); },
    },
    // ---------- your hand is the signal ----------
    p_walk: {
      bare: true, hurt: 0.3, ui: ['mark', 'top', 'stick', 'stop', 'pz'],
      start(S) { clear(S); said = 0; cool = 0; L.alarms = 0; L.out = 0; L.stop = false; const sami = S.tale.talk === 'sami'; L.time = sami ? 95 : 130; Object.assign(S.you, { x: ROOM.x1 + 1.2, y: 0, z: -13.45, yaw: Math.PI / 2, pitch: -0.05 }); setGuards(S, L, 3, 5, sami ? 5.2 : 4.0, 2.4); L.guards[1].t += 1.5; L.groups = []; n = 0; t1 = 2.5; S.ev.push({ k: 'fade', n: 0 }); S.say('Hold your hand up: they stand still. Let go: they walk.'); },
      step(S, dt, i) { const y = S.you; L.time -= dt; cool -= dt; y.x = Math.min(Math.max(y.x, D + 25.4), D + 28); y.z = Math.min(-13.2, Math.max(y.z, -13.7)); L.stop = i.hold; y.energy = 1; y.holding = false; const sami = S.tale.talk === 'sami', left = 12 - L.out; S.goal = { s: `${left} still inside   ${clock(L.time)}`, at: null }; for (const g of L.guards) guard(g, dt);
        const lines: [number, string][] = sami ? [[5, 'Sami, up at the window: “Is that your real beard?”'], [14, 'Bolat: “What?” Somebody’s laughing.'], [24, 'Sami: “I only ask because it’s crooked.”'], [36, 'Now they’re all looking at the window.'], [50, 'Sami: “I can do a duck. Do you want to hear a duck?”'], [66, 'Bolat: “I want my brother!”']] : [[5, 'Luz, up at the window: “Your brother’s eaten nothing for three days.”'], [16, 'Bolat: “Is that my fault?”'], [28, 'Luz: “Whose, then? You could bring him soup instead of a barrel.”'], [44, 'Nobody’s saying anything up there.'], [58, 'Bolat, quietly: “What sort of soup?”'], [76, 'Luz: “The sort your mother made.”']]; for (let k = 0; k < lines.length; k++) if (S.pt > lines[k][0]) once(S, k + 1, lines[k][1]);
        t1 -= dt; const last = L.groups[L.groups.length - 1]; if (n < 12 && (t1 <= 0 && !last || last && (last.done || last.l[last.l.length - 1].x < D + 33.5))) { const g = { l: [] as Foe[], run: false, seen: false, done: false }; for (let k = 0; k < (n >= 9 ? 12 - n : 3); k++) { const f = person(S, n + k === 0 ? 11 : n + k, UP.x, UP.z - 0.2 + k * 1.25 - 1.4, 0); f.clip = f.folk ? 'Walk' : 'March'; f.path = [[D + 45, -13 + 0.3], [D + 29, -13 + 0.5], [ROOM.x1, -12.4], [ROOM.x1 - 4, -12]]; f.tx = D + 22; f.tz = -4; f.y = 0; g.l.push(f); } n += g.l.length; L.groups.push(g); }
        for (const g of L.groups) { if (g.done) continue; const halt = L.stop && !g.run; g.l.forEach((f, k) => { const before = g.l[k - 1], gap = before ? hyp(before.x - f.x, before.z - f.z) : 9; if (halt || gap < 1.05) { f.clip = f.folk ? (halt && k === 1 ? 'Cower' : 'Stand') : 'IdleB'; return; } if (f.mind) stroll(S, f, dt, g.run ? 3.6 : 1.75); f.clip = f.folk ? (g.run ? 'Run' : 'Walk') : g.run ? 'Jog' : 'March'; });
          for (const q of L.guards) if (q.on && cool <= 0 && !g.run) { const f = g.l.find((p) => hyp(p.x - q.x, p.z - q.z) < 0.85); if (f) { cool = 2; g.run = g.seen = true; L.alarms++; shootDown(S, q, V(f.x + 0.9, 0.1, f.z + 0.7)); S.say(L.alarms > 2 ? 'Now they know.' : ['“Did you hear that?”', '“There’s somebody down there!”'][L.alarms - 1]); } }
          if (g.l.every((f) => f.x < D + 23.5)) { g.done = true; L.out += g.l.length; S.ev.push({ k: 'sound', s: 'bell', n: 0.4 }); const ids = new Set(g.l); S.pals = S.pals.filter((f) => !ids.has(f)); } }
        if (L.out >= 12 || L.time <= 0 || L.alarms > 2) { L.inside = 12 - L.out; S.tale.out = L.out; S.tale.seen = L.alarms; S.start('p_out'); } },
    },
    // ---------- his lantern ----------
    p_out: {
      hurt: 0.6,
      start(S) { clear(S); said = 0; wave = 0; n = 0; L.barrel = L.oil = true; L.fire = 0; L.door = 0; L.shot = 0; Object.assign(S.you, { x: 53.3, y: 0, z: -21.05, yaw: Math.PI / 2, pitch: 0, gun: 'rifle', ammo: 10 }); S.ev.push({ k: 'fade', n: 0 }); yard(S); bolat(S, 59.6, -22.6, -1.5); L.luz = person(S, 0, 51.4, -19.0, 1.8); for (let i = 1; i < Math.min(6, L.inside); i++) person(S, i, WAIT[i][0], WAIT[i][1], WAIT[i][2], WHO[i].folk ? 'Cower' : undefined); if (!S.fails) S.say(L.inside ? 'Bolat: “Somebody’s in the drain. You lied to me!”' : 'Luz: “That was the last one. Now he’ll notice.”'); },
      step(S, dt) { const y = S.you, b = L.bolat!; L.door = Math.min(1, L.door + (S.pt > 1.2 ? dt * 2.5 : 0)); const door = S.solids.list.find((q) => q.id === 'workshop_door'); if (door) door.off = L.door > 0.8; const l = alive(S);
        if (S.pt > 2.6 && !L.shot) { L.shot = 1; b.clip = 'Throw'; b.clipT = 0; S.say('He’s thrown his lantern!'); S.hint = 'HOLD the hand: stop it'; const o = V(b.x - 0.4, 2.0, b.z + 0.1); S.shots.push({ p: { ...o }, o, v: V(), held: false, sent: false, t: 0, T: 3.0, from: 0, seat: V(), dead: false, to: V(BARREL.x, 0.95, BARREL.z), arc: 2.4, kind: 'lamp', r: 0 }); }
        if (L.shot === 1) { b.clipT = (b.clipT ?? 0) + dt; if (S.pt < 14 && (y.x > 54.2)) y.x = 54.2; const s = S.shots[0]; if (s?.held) S.hint = 'LET GO: send it to their oil'; if (S.shots.length) { S.goal = { s: 'His lantern!', at: null }; return; } L.shot = 2; S.hint = ''; go(S); }
        if (L.shot === 2) { S.goal = { s: 'Out into the yard', at: l.length ? V(60.4, 1.2, -23) : null }; if (b.tx && b.path.length + 1 && b.own !== 'gone') { b.clip = 'Run' + 'A'; b.clipT = S.t; if (stroll(S, b, dt, 5)) { b.own = 'gone'; S.foes = S.foes.filter((f) => f !== b); } }
          if (wave === 0 && (l.length < 4 || S.pt > 45)) { wave = 1; men(S, Array.from({ length: 7 }, (_, i) => S.foe('part', 61.4 + (i % 3) * 0.9, 0, -10 - i * 0.8 + 6, 'run', { path: [[62.4, -15.2], [62.2, -17.8]] })), YARD); S.say('More of them, through the gate!'); L.gate = 1; }
          if (wave === 1 && (l.length < 4 && S.pt > 12 || S.pt > 90)) { wave = 2; men(S, Array.from({ length: 6 }, (_, i) => S.foe('part', 61.4 + (i % 3) * 0.9, 0, -4 - i * 0.8, 'run', { path: [[62.4, -15.2], [62.2, -17.8]] })), YARD); }
          if (wave === 2 && !l.length) { wave = 3; t1 = S.pt; S.say(L.inside ? 'Luz: “Out. All of you. Out!”' : 'Luz: “They’re all out. Every single one.”'); } if (wave === 3 && S.pt > t1 + 3) { wave = 4; S.ev.push({ k: 'shake', n: 1.2 }, { k: 'sound', s: 'hum' }); S.say('The sky’s humming. The storm’s opening wider.'); } if (wave === 4) { S.goal = { s: 'Back to the street', at: V(62.4, 1.2, -6) }; if (y.z > -10.5 && y.x > 60 || S.pt > t1 + 40) S.start('p_iron'); } } },
      target(S, e, d, s) { void e; void d; return s.kind === 'lamp' ? V(OIL.x, 0.9, OIL.z) : null; }, only: true,
      blast(S, p, mine) { if (S.phase !== 'p_out' || hyp(p.x - OIL.x, p.z - OIL.z) > 0.6 && hyp(p.x - BARREL.x, p.z - BARREL.z) > 0.6) return; if (mine && L.oil) { L.oil = false; L.fire = 1; S.blast(V(OIL.x, 0.05, OIL.z), 4.6, true); S.say('It’s come back to him.'); } else if (!mine && L.barrel) { L.barrel = false; L.fire = 2; S.tale.roof = true; S.ev.push({ k: 'blast', p: V(BARREL.x, 0, BARREL.z), n: 4 }); S.hurt(40, V(BARREL.x, 1, BARREL.z)); S.say('The door’s on fire. Out, before the roof comes down!'); } },
      end(S) { S.hint = ''; },
    },
  };
  function pick(S: Sim, w: 'sami' | 'luz') { S.tale.talk = w; if (w === 'sami') S.say('Sami: “Me? What do I say?”'); S.start('p_walk'); }
  /** the men in the yard before it starts */ function yard(S: Sim) { [[61.6, -25.9, -1.4], [58.4, -26.2, -0.9], [62.4, -22.4, -1.7], [58.0, -24.6, -1.0], [61.9, -20.2, -1.8], [60.4, -18.4, -2.0], [61.4, -28.4, -1.2], [58.6, -28.6, -0.4], [62.6, -19.0, -1.7]].forEach(([x, z, w], i) => { const f = S.foe('part', x, 0, z, 'aim', { yaw: w, low: i % 3 === 0 }); f.mind = () => true; f.clip = i % 3 === 0 ? 'LowA' : 'Ready'; f.clipT = 9; f.own = 'waits'; }); }
  function go(S: Sim) { const l = S.foes.filter((f) => f.own === 'waits' && f.st !== 'dead' && f.st !== 'fly'); for (const f of l) { f.mind = undefined; f.clip = undefined; f.st = 'aim'; f.t = -S.R(); f.own = undefined; f.spots = YARD; f.tx = f.x; f.tz = f.z; } const b = L.bolat!; b.path = [[61.2, -21.4], [62.4, -16.5]]; b.tx = 62.4; b.tz = -3; b.clip = undefined; }
  /** the two down there: they stand with their backs to you, hear you if you run, and then they turn round */ function deep(S: Sim, f: Foe, dt: number) { const y = S.you, l = hyp(y.x - f.x, y.z - f.z); if (f.st === 'dead') return true; const loud = y.speed > 4.6 && l < 9 || !!S.ev.find((v) => v.k === 'myshot'), a = Math.abs(((Math.atan2(y.x - f.x, y.z - f.z) - f.yaw + 9.4248) % 6.2832) - 3.1416), seen = l < 7 && a < 0.9 && y.z < -8.6; f.reload -= dt; if (loud || seen && (f.seen += dt) > 0.7 || S.foes.some((q) => q.own === 'deep' && !q.mind && q.st !== 'dead' && hyp(q.x - f.x, q.z - f.z) < 8)) { f.mind = undefined; f.clip = undefined; f.st = 'aim'; f.t = 0.2; f.spots = [[f.x, f.z]]; f.tx = f.x; f.tz = f.z; S.say('“Who’s there?”'); return false; } return true; }
  void DOOR; void WELL;
};
