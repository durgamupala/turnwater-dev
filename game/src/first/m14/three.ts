import type { Part } from '../part';
import type { Foe, P3 } from '../sim';
import { floorY, foot, head, X } from './plan';
import { hyp, type Inn, P } from './inn';
/* The end of the night: he shows them to their rooms. And the morning. */
const PI = Math.PI;
export interface Lost { f: Foe; name: string; room: number; done: boolean; at: P3; k: number }
const NAMES = ['Ivo Tarn', 'Selma Rook', 'Oskar Lind', 'Petra Voss', 'Dunya Hale', 'Emil Stroh', 'Greta Munn', 'Tobias Kerr', 'Nadja Pohl', 'Anselm Roy', 'Berta Quill', 'Mirek Dorn'];
export function end(T: Inn & { lost?: Lost[] }): Record<string, Part> {
  const S = T.S, L = T.late, y = S.you; let k = 3, leg = 0, legT = 0, wrong = 0, read = 0, chosen = '', page: Lost[] = [], ask = 0, still = 0;
  return {
    /* a dinner bell under the fog. All of them stop. He goes down through them, floor by floor, and gives everyone a room */
    p_14_down: T.part('p_14_dawn', {
      bare: true, start: () => {
        T.keep.lines = []; T.begin(P(X + 6.4, floorY(3), 1.2), PI, { fog: floorY(3) - 0.6, broken: 4, lift: 0 }); L.o.hunt = false; L.o.ears = 0; T.crowd3(false); T.lamp = true; k = 3; leg = 0; legT = 0; wrong = 0; ask = 0; still = 0; const names = [...NAMES].sort(() => S.R() - 0.5), nums = [2, 4, 5, 7, 9, 11, 3, 8].sort(() => S.R() - 0.5); T.lost = [];
        for (let f = 3; f >= 0; f--) { const l: P3[] = [], yy = floorY(f), c = (x: number, z: number) => { const p = P(X + x, yy, z); if (!S.solids.touches(p.x, p.z, yy, 0.3) && Math.abs(S.solids.floor(p.x, p.z, yy) - yy) < 0.1) l.push(p); }; for (let i = 0; i < 8; i++) { c(-4.9 + i * 1.4, 3.55); } for (const z of [-2.4, -0.8, 0.8, 2.4]) { c(5.75, z); c(-5.75, z); } if (!f) for (let i = 0; i < 9; i++) c(-4 + (i % 3) * 4, -1.6 + Math.floor(i / 3) * 0.9 - 0.9);
          for (const p of l) { const q = L.add(S.R() < 0.75 ? 'slow' : 'helmet', p.x, p.y, p.z, { doing: 'stand', yaw: Math.atan2(X - p.x, -4 - p.z) }); q.own = 'locked'; q.s = 0.7; } if (f < 3) for (const i of [0, 1]) { const p = P(X + (i ? 1.5 : -1.5), yy, -3.75), q = L.add('slow', p.x, p.y, p.z, { doing: 'stand', yaw: 0, folk: true, name: names[f * 2 + i] }); q.own = 'locked'; T.lost.push({ f: q, name: names[f * 2 + i], room: nums[f * 2 + i], done: false, at: p, k: f }); } }
        T.keeper.x = X + 6.4; T.keeper.y = floorY(3); T.keeper.z = -2.4; T.duty = [{ at: P(X + 6.4, floorY(3), -2.4), yaw: 0 }]; T.bell = 6; T.snd('bell', 1); S.say('A small bell, the one for supper. And all of them stop.');
      },
      step: (_s, dt) => {
        legT += dt; const K = T.keeper, here = T.lost!.filter((q) => q.k === k && !q.done); T.fogTo = floorY(k) - 0.6; T.fogV = 0.7; S.hint = T.t < 12 ? 'Stay near him. Touch nobody. Don’t run.' : '';
        if (T.t > 3.5 && T.once('a')) S.say(T.keep.told === 'told' ? 'The innkeeper. He has come back up, with his lantern. “They aren’t here to hurt anybody,” he says. “They’ve arrived late, that’s all. Nobody has shown them to their rooms.”' : '“They’ve only arrived late,” says the innkeeper. “Nobody has shown them to their rooms. Would you carry the keys?”');
        /* whoever is touched, or hears him run, reaches for him */ if (y.speed > 4.4) { still += dt; if (still > 0.8) { still = -4; const n = L.all.filter((f) => hyp(f.x - y.x, f.z - y.z) < 5 && Math.abs(f.y - y.y) < 1 && !T.lost!.some((q) => q.f === f))[0]; if (n) { n.late!.to = { ...y }; n.late!.sure = 1; n.late!.doing = 'walk'; S.say('“Slowly. You’d run from a guest?”'); } } } else still = Math.max(0, still - dt);
        for (const f of L.all) { const l = f.late!, d = hyp(f.x - y.x, f.z - y.z); if (l.doing === 'walk' && (hyp(f.x - K.x, f.z - K.z) < 2.6 && Math.abs(f.y - K.y) < 1 || d > 7)) { l.to = null; l.doing = 'stand'; } if (l.doing === 'stand') { const a = Math.atan2(K.x - f.x, K.z - f.z); if (Math.abs(f.y - K.y) < 1) f.yaw += Math.atan2(Math.sin(a - f.yaw), Math.cos(a - f.yaw)) * Math.min(1, dt * 0.8); } }
        if (k === 3) { S.goal = { s: 'Go down with him', at: P(K.x, K.y + 1.6, K.z) }; if (T.t > 8 && T.by(2.6) || T.t > 22) { k = 2; leg = 0; down(3); } return; }
        const seat = P(X, floorY(k), -4.35), there = hyp(K.x - seat.x, K.z - seat.z) < 0.6 && Math.abs(K.y - seat.y) < 0.5; if (!there) { S.goal = { s: 'Stay behind the lantern', at: P(K.x, K.y + 1.6, K.z) }; if (hyp(K.x - y.x, K.z - y.z) > 7 && T.by(99) === false && T.once('w' + k)) S.say('He waits for you at the turn of the stairs.'); return; }
        if (!here.length) { if (k > 0) { k--; down(k + 1); leg = 0; page = []; } else { if (T.once('z')) { S.say('The last of them takes the key, and looks at the number, and smiles a little. And it’s only rain on the floorboards.'); legT = 0; for (const f of [...L.all]) L.call(f); } S.goal = { s: 'Listen', at: null }; if (legT > 5) T.go('p_14_dawn'); } return; }
        if (page !== here && read !== k + 10 && T.by(3.4)) { read = k + 10; page = here; legT = 0; S.say(`He reads from his book: “${here.map((q) => `${q.name}, room ${T.count(q.room)}`).join('. ')}.”`); }
        S.goal = { s: 'Give them their keys', at: null, n: 6 - T.lost!.filter((q) => !q.done).length, of: 6 }; if (!T.by(6)) S.goal = { s: 'Go to him', at: P(K.x, K.y + 1.6, K.z) };
        const q = here.filter((o) => T.near(o.at, 1.9)).sort((a, b) => hyp(a.at.x - y.x, a.at.z - y.z) - hyp(b.at.x - y.x, b.at.z - y.z))[0]; if (!q) { S.goal.at = P(here[0].at.x, here[0].at.y + 1.7, here[0].at.z); return; } S.goal = { s: `${q.name} holds out a hand. Which key?`, at: null };
        const keys = [...new Set([q.room, ...here.map((o) => o.room), ...T.lost!.map((o) => o.room)])].slice(0, 3).sort((a, b) => a - b); if ((ask -= dt) < 0) for (const n of keys) T.offer(`KEY ${n}`, () => { ask = 0.8; if (n === q.room) { q.done = true; L.call(q.f); T.snd('metal', 0.7); S.say([`“${q.name}. That’s me. That was my name.”`, '“Is there still soup?”', '“I only wanted to sit down for a moment.”', '“Thank you. It’s been a long road.”', '“Room… yes. With the window to the road.”', '“Oh. It’s warm.”'][T.lost!.filter((o) => o.done).length % 6]); for (const f of L.all.filter((f) => Math.abs(f.y - y.y) < 1 && !T.lost!.some((o) => o.f === f)).slice(0, 6)) L.call(f); } else { wrong++; S.say(`“Not that one,” says the innkeeper. “${q.name} has ${q.room}.”`); S.hurt(9, { x: q.f.x, y: q.f.y + 1, z: q.f.z }); } }); void leg; void wrong; void head;
      }, end: () => { T.lamp = false; L.o.ears = 1; },
    }),
    /* morning: sixty breakfasts */
    p_14_dawn: T.part(null, {
      bare: true, start: () => {
        T.begin(P(X, floorY(0), 6.8), PI, { fog: -2, broken: 4, lift: 0 }); L.o.hunt = false; T.dawn = 1; chosen = ''; const l: P3[] = []; for (let z = -9.6; z < 4.8; z += 0.72) for (let x = -8.8; x < 8.8; x += 0.72) { const p = P(X + x, floorY(0), z); if (!S.solids.touches(p.x, p.z, p.y, 0.3) && Math.abs(S.solids.floor(p.x, p.z, p.y) - p.y) < 0.1 && !(Math.abs(x) < 1.6 && z > -3) && Math.abs(x) < 7.4 && !(Math.abs(z + 5.1) < 0.6)) l.push(p); } const pick = l.sort(() => S.R() - 0.5).slice(0, Math.min(44, 60 - Math.floor(T.keep.taken * 0.2))); for (const p of pick) T.guest(p, null); T.keeper.x = X; T.keeper.z = -4.5; T.keeper.y = floorY(0); T.duty = [{ at: P(X, floorY(0), -4.5), yaw: 0 }];
        S.say('Morning. The fog has gone out of the house the way it came. Somebody has washed the stairs.');
      },
      step: () => {
        const K = T.keeper; S.goal = { s: 'Speak to the innkeeper', at: P(K.x, K.y + 1.6, K.z) }; if (T.t > 5 && T.once('b')) S.say(T.keep.taken ? `He brought back everyone the fog had pulled away. ${T.count(T.keep.taken)[0].toUpperCase()}${T.count(T.keep.taken).slice(1)}. They’re sitting by the stove.` : 'Sixty people, sixty cups. Nobody is missing.');
        if (!T.near(P(X, floorY(0), -3.0), 2.3)) return; if (T.once('c')) { S.say('“If the fog has somebody of yours,” he says, “give her something to do. It’s what I would try.”'); } S.goal = { s: 'What shall the inn be for you?', at: null };
        if (!chosen) { const c = (id: string, s: string) => { chosen = id; T.keep.use = id; (S.tale as Record<string, unknown>).inn = { use: id, told: T.keep.told, taken: T.keep.taken }; S.say(s); T.dawn = 1; setTimeout_(3.8); }; T.offer('BEDS FOR THE ROAD', () => c('beds', '“Beds. Yes. There’s always somebody who comes late.”')); T.offer('A STORE FOR SALT', () => c('salt', '“You’ll have to carry it in yourselves,” he says. He almost smiles.')); T.offer('A WATCH ON THE ROOF', () => c('watch', '“You see the whole salt road from up there. I look, sometimes. When I’ve done the rooms.”')); }
      },
    }),
  };
  function down(f: number) { const side = f % 2 ? -1 : 1, n = f - 1, s = 1.25; T.duty = [{ at: P(X + side * 6.5, floorY(f), side < 0 ? -4.0 : 4.0), s, stay: 0 }, { at: P(head(side, n).x, floorY(f), head(side, n).z), s, stay: 0 }, { at: foot(side, n), s, stay: 0 }, { at: P(X + side * 6.5, floorY(n), -side * 3.6), s, stay: 0 }, ...(side < 0 ? [{ at: P(X - 6.4, floorY(n), 3.0), s, stay: 0 }, { at: P(X - 6.4, floorY(n), -3.9), s, stay: 0 }] : []), { at: P(X, floorY(n), -4.35), yaw: 0 }]; }
  function setTimeout_(s: number) { const t = T.t + s, h = () => { if (S.phase !== ('p_14_dawn' as string)) return true; if (T.t > t) { finish(); return true; } return false; }; T.later = h; }
  function finish() { T.k.done('The inn on the salt road is yours', `${T.keep.taken ? `The fog took ${T.count(T.keep.taken)} of sixty. He brought them all back.` : 'The fog took nobody.'} ${T.keep.told === 'told' ? 'They know what he is now. Most of them stayed for breakfast.' : 'Nobody knows what he is but you.'} A man has been in the fog for a year and is still himself. So it can be done.`); }
}
