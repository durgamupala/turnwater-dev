import type { Part } from '../part';
import type { P3 } from '../sim';
import { floorY, foot, HZ, head, inside, level, ROOMS, X } from './plan';
import { hyp, type Inn, P } from './inn';
/* The first half of the night: the yard, the bells, the fog in the house. */
const PI = Math.PI;
export function early(T: Inn): Record<string, Part> {
  const S = T.S, L = T.late, y = S.you; let inn = 0, went = 0, alarm = 0, wait = 0, order: string[] = [], shut = false, groups: { id: string; name: string; st: 'wait' | 'led' | 'up' }[] = [], from: string[] = [], next = 0;
  const NAME: Record<string, string> = { '0s0': 'the parlour', '0n0': 'the dining room, left window', '0n1': 'the dining room, right window', '0n2': 'the back door', '0s1': 'the front door', well: 'the well in the kitchen' };
  const spotOf = (id: string): P3 => (id === 'well' ? P(X + 4.6, floorY(0) + 1, -7.4) : { x: T.leaves[id].g.x, y: floorY(T.leaves[id].g.k) + 1.2, z: T.leaves[id].g.z - T.leaves[id].g.s * 0.9 });
  return {
    /* the coach has arrived, and something behind it: hold the yard until fourteen people are inside */
    p_14_road: T.part('p_14_bells', {
      start: () => {
        if (!S.fails) T.keep = (T.constructor as typeof Inn).fresh(); T.begin(P(X - 1.2, 0, 15.2), 0.12, { open: ['0s1'], pool: 40 }); inn = 0; shut = false; went = 0; next = 14; const at: P3[] = []; for (let r = 0; at.length < 14 && r < 60; r++) { const p = P(X + 1.6 + (r % 6) * 0.95, 0, 19.2 + Math.floor(r / 6) * 1.05); if (!S.solids.touches(p.x, p.z, 0, 0.3)) at.push(p); }
        at.forEach((p, i) => { const g = T.guest(p, null, { st: 'wait', led: 0.5 + i * 1.5 }); g.f.yaw = PI; g.to = P(X + (i % 2 ? 1.6 : -1.6), floorY(0), 2 - Math.floor(i / 6) * 0.2); g.spot = P(X - 4.2 + (i % 7) * 1.4, floorY(0), -0.2 - Math.floor(i / 7) * 1.0); }); T.settle(['1N0', '1N2', '1S0', '1S2', '2N0', '2N2'], 6); T.keeper.x = X + 1.35; T.keeper.z = 9.3; T.keeper.y = floorY(0); T.keeper.yaw = 0; T.duty = [{ at: P(X + 1.35, floorY(0), 9.3), yaw: 0, clip: 'Wave' }];
        for (const [x, z] of [[-3.4, 25.5], [0.4, 27.5], [-7, 27]]) { const f = L.add('slow', X + x, 0, z, { to: { ...y }, yaw: PI }); f.own = 'yard'; } T.send(['quick', 'slow', 'slow', 'heavy', 'slow', 'quick', 'slow', 'helmet', 'slow', 'slow', 'quick', 'slow', 'caller', 'slow', 'slow', 'quick', 'slow', 'slow'], 'yard', 2.5, 1.75);
        S.say('The coach has stopped too far out. Fourteen people have to get to that door.');
      },
      step: () => {
        const home = T.guests.filter((g) => g.n < 14 && g.f.z < HZ - 0.3).length, all = T.guests.filter((g) => g.n < 14).length; if (home > inn) { inn = home; if (inn === 5) S.say('The innkeeper stands in the door and counts them in, like any other evening.'); } went = all;
        if (home < all && T.t < 75) { S.goal = { s: 'Hold the yard until they are inside', at: null, n: home, of: all }; if (T.t < 5) S.hint = 'They pull, they don’t bite. Shoot, or HIT.'; else S.hint = ''; return; }
        const in_ = inside(y.x, y.z); S.goal = { s: in_ ? 'Shut the doors' : 'Now you. Inside!', at: P(X, 1.5, HZ - 1.6) }; if (T.once('in')) { S.say('“That’s all of them. Now you, please. You’re letting the fog in.”'); T.coming = T.coming.slice(0, 5); }
        if (in_ && y.z < HZ - 0.6 && !shut) { const mine = L.all.filter((f) => inside(f.x, f.z)); if (mine.length) S.goal = { s: 'Not with them in here', at: null }; else if (![...L.all, ...S.pals].some((f) => Math.abs(f.z - HZ) < 0.6 && Math.abs(f.x - X) < 1.2)) T.offer('SHUT THE DOORS', () => { shut = true; T.leaves['0s1'].up = true; T.built.gap['0s1'].off = false; T.snd('door', 1); T.go('p_14_bells'); }); }
      },
    }),
    /* a board with a bell for every room: it rings where somebody touches a shutter */
    p_14_bells: T.part('p_14_fog', {
      start: () => {
        T.begin(P(X, floorY(0), 6.7), PI, { hp: 60 }); for (let i = 0; i < 14; i++) T.guest(P(X - 4.2 + (i % 7) * 1.4, floorY(0), -0.2 - Math.floor(i / 7) * 1.0), null); T.settle(['1N0', '1N2', '1S0', '1S2', '2N0', '2N2'], 6); T.duty = [{ at: P(X, floorY(0), -4.5), yaw: 0 }]; T.keep.boards = 4;
        const l = ['0s0', '0n0', '0n1', '0n2', 'well'].sort(() => S.R() - 0.5); order = [...l.slice(0, 3), l[3] === 'well' ? l[4] : l[3], '0s1']; if (!order.includes('well')) order[1 + Math.floor(S.R() * 2)] = 'well'; alarm = -1; wait = 7; S.say('“Good evening. Sixty tonight, we’re full. Rooms are upstairs, and the bells over my desk ring when somebody touches a window.”');
      },
      step: (_s, dt) => {
        T.mend(); S.hint = alarm < 0 ? 'Look at the board behind him.' : ''; if (T.t > 3.6 && T.once('usual')) S.say('“They come every time the fog does. Most only want to get dry.”'); wait -= dt; const left = L.all.length + T.coming.length;
        if (alarm < 0 ? wait < 0 : alarm < order.length && (left <= 1 && wait < 16 || wait < 0)) { alarm++; wait = 34; if (alarm < order.length) { const at = order[alarm], n = 5 + alarm, hard = alarm > 2 ? 1 : 0; T.ring(at === 'well' ? '0n2' : at, 8); T.send(at === 'well' ? T.mix(n, 0).map((k) => (k === 'heavy' ? 'slow' : k)) : T.mix(n, hard), at, 1.5, 0.9); if (alarm >= 2) { const o = order[(alarm + 2) % 4]; if (o !== at) T.send(T.mix(3), o, 9, 1.2); } S.say([`A bell: ${NAME[at]}.`, `“That will be ${NAME[at]},” says the innkeeper, and goes on writing.`, `There: ${NAME[at]}.`, `Two bells. ${NAME[at][0].toUpperCase()}${NAME[at].slice(1)} first.`, `The big bell. ${NAME[at][0].toUpperCase()}${NAME[at].slice(1)}!`][alarm]); } }
        const id = order[alarm]; if (alarm >= 0 && alarm < order.length) S.goal = { s: `The bell rang: ${NAME[id].replace(/^the /, '')}`, at: spotOf(id), n: alarm + 1, of: order.length };
        else if (alarm < 0) S.goal = { s: 'Wait for the bells', at: P(X, floorY(0) + 1.9, -4.8) }; else { S.goal = { s: 'Stop the last of them', at: null }; if (left <= 0 || wait < -22) T.go('p_14_fog'); }
        if (alarm === 2 && T.once('walks')) { /* the first hint: they walk past him */ S.say('One of them went by the innkeeper, close enough to touch. It didn’t even turn its head.'); T.keep.clues.push('past'); }
      },
    }),
    /* the fog has found the cracks: it fills the house from below. Everybody up two floors, on the stairs, behind his lantern */
    p_14_fog: T.part('p_14_lift', {
      start: () => {
        T.begin(P(X, floorY(0), 1.0 - 1.2), PI, { fog: floorY(0) + 0.05 }); T.fogTo = floorY(1) + 1.2; T.fogV = 0.027; for (let i = 0; i < 14; i++) T.guest(P(X - 4.2 + (i % 7) * 1.4, floorY(0), -1.4 - Math.floor(i / 7) * 0.9), null, { st: 'stand' }); T.settle(['1N0', '1N2', '1S0', '1S2'], 8); T.settle(['2N1', '2S1'], 7); groups = [{ id: '', name: 'the people in the hall', st: 'wait' }, ...['1N0', '1N2', '1S0', '1S2'].map((id) => ({ id, name: ROOMS.find((r) => r.id === id)!.name, st: 'wait' as const }))]; from = []; next = 9;
        T.duty = [{ at: P(X, floorY(0), -4.5), yaw: 0 }]; S.say('“Oh dear,” says the innkeeper. “It’s coming under the doors. It will want the ground floor. It usually stops there.”');
      },
      step: (_s, dt) => {
        T.mend(); const k = level(y.y), led = groups.filter((g) => g.st === 'led'), of = (g: { id: string }) => T.guests.filter((q) => (g.id ? q.room?.id === g.id : !q.room)); if (T.t > 4.5 && T.once('up')) S.say('Hold up your lantern. They’ll follow it. Two floors up!');
        for (const g of groups) if (g.st === 'wait') { const r = ROOMS.find((q) => q.id === g.id), l = of(g); if (!l.length) { g.st = 'up'; continue; } const by = l.some((q) => hyp(q.f.x - y.x, q.f.z - y.z) < 2.2 && Math.abs(q.f.y - y.y) < 1); if (by && led.length < 2) { S.offers = S.offers.filter((o) => !/DOOR/.test(o.s)); T.offer('FOLLOW MY LIGHT', () => { g.st = 'led'; for (const q of l) q.st = 'follow'; T.snd('cloth', 1); S.say(r ? ['“Is it the bells again?”', '“My boots. Where are my boots?”', '“Don’t look down the stairs, Ada.”', '“We paid for two nights.”'][r.i + (r.s > 0 ? 1 : 0)] : '“Stay close to the light.”'); }); } }
        /* on the second floor they find a room by themselves */ if (k >= 2) for (const g of led) { const l = of(g).filter((q) => q.f.y > floorY(2) - 0.4 || hyp(q.f.x - y.x, q.f.z - y.z) < 9); if (l.length) { g.st = 'up'; const all = of(g), room = ['2N0', '2N2', '2S0', '2S2', '2N0'][groups.indexOf(g)]; T.toRoom(all, room); S.say(T.once('first') ? 'Safe, for now. Back down for the others.' : 'And back.'); } }
        const up = groups.filter((g) => g.st === 'up').length, rest = groups.filter((g) => g.st === 'wait'); if (led.length) { const side = hyp(y.x - X + 8.5, y.z) < hyp(y.x - X - 8.5, y.z) ? -1 : 1, a = k < 2 ? (hyp(y.x - foot(side, k).x, y.z - foot(side, k).z) < 1.7 || Math.abs(y.x - X) > 7.7 && Math.abs(y.z) < 2.6 ? head(side, k) : foot(side, k)) : P(X, floorY(2), 4.2); S.goal = { s: k < 1 ? 'Up the stairs with them' : 'One floor more', at: P(a.x, a.y + 1.2, a.z), n: up, of: groups.length }; }
        else if (rest.length) { let b = rest[0], m = 1e9; for (const g of rest) { const p = of(g)[0]?.f; if (!p) continue; const d = hyp(p.x - y.x, p.z - y.z) + Math.abs(p.y - y.y) * 4; if (d < m) { m = d; b = g; } } const r = ROOMS.find((q) => q.id === b.id); S.goal = { s: `Fetch ${b.name}`, at: r ? P(r.x, floorY(1) + 1.2, r.s * 5.6) : P(X, floorY(0) + 1.2, -1.6), n: up, of: groups.length }; }
        /* they come out of the fog, up the stairs, and over it through the windows */ if ((next -= dt) < 0 && T.t < 165) { next = 10 + S.R() * 4; const l = ['w1', 'e1', ...(T.t > 24 ? ['1n1', '1s1', '1n0', '1s2'] : [])].filter((q) => !from.slice(-2).includes(q)), at = l[Math.floor(S.R() * l.length)]; from.push(at); if (T.leaves[at]) { T.outside = 1; T.ring(at, 7); S.say(`A bell: the ${T.leaves[at].g.name}. On the first floor!`); if (T.once('walkfog')) T.snd('lateCall', 0.8, P(T.leaves[at].g.x, floorY(1) + 1.5, T.leaves[at].g.z)); } T.send(T.mix(3 + Math.floor(T.t / 40)), at, 0.5, 1.1); }
        if (T.t > 40 && T.once('outside')) S.say('Look out of the window. They’re walking on the fog.');
        const done = !rest.length && !led.length; if (done || T.fogY > floorY(1) + 1.1 || T.t > 185) { if (T.once('end')) { const n = rest.concat(led).reduce((a, g) => a + of(g).length, 0) + T.bring(); T.keep.clues.push('last'); T.fogV = 1.2; S.say(n ? `The innkeeper comes up out of the fog with the last ${T.count(n)}. “You missed some,” he says. Water runs out of his sleeves.` : '“All up?” The innkeeper comes up last, out of the fog, and shuts his book. Water runs out of his sleeves.'); went = T.t; T.coming = []; T.keeper.x = X + 8.5; T.keeper.z = 1.6; T.keeper.y = S.solids.floor(X + 8.5, 1.6, floorY(2) - 0.4); T.duty = [{ at: P(X + 6.4, floorY(2), 3.9), s: 1.4 }]; } S.goal = { s: 'Up', at: null }; if (T.t > went + 4.5) T.go('p_14_lift'); }
        if (y.y < floorY(1) - 0.5 && T.fogY > y.y + 0.6) S.hint = 'The fog is over your knees. Up!'; else S.hint = '';
      },
    }),
  };
}
