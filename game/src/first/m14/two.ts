import type { Part } from '../part';
import type { Foe, P3 } from '../sim';
import { floorY, foot, head, LIFT, ROOMS, VZ, X } from './plan';
import { hyp, type Inn, P } from './inn';
/* The second half: the cage lift in the open middle, the wrong man, salt under the roof, and the longest hour. */
const PI = Math.PI;
export const WINCH = { x: X + 3.1, y: floorY(3), z: -4.5 };
/** where one of them stands on the gallery, and who they are */
export interface Suspect { f: Foe; name: string; dry: string; at: P3; asked: boolean }
export const CLUES: { id: string; at: P3; s: string; say: string; sign: string }[] = [
  { id: 'prints', at: P(X + 6.6, floorY(3), 3.4), s: 'LOOK AT THE PRINTS', sign: 'wet prints', say: 'Wet prints, up the stairs and down again. Always the same shoes. They never dry.' },
  { id: 'tea', at: P(X + 4.2, floorY(3), -4.75), s: 'FEEL THE TEA', sign: 'his tray', say: 'The tea he brought an hour ago. Ice cold, all of it. It never was warm.' },
  { id: 'book', at: P(X - 4.6, floorY(3), 4.75), s: 'OPEN HIS BOOK', sign: 'his book', say: 'The guest book, thirty years, one neat hand. Food bought: for sixty, for forty, for nine. A year ago the line “bread for myself” stops.' },
];
export function late(T: Inn & { suspects?: Suspect[] }): Record<string, Part> {
  const S = T.S, L = T.late, y = S.you; let ev = 0, next = 0, last = '', wound: Foe | null = null, wind = 0, scene = 0, sceneT = 0, trials = 0, pushed = 0, carry = false, sacks = 0, phase = 0, phaseT = 0, sent = 0, used: string[] = [];
  const doors = (k: number) => ROOMS.filter((r) => r.k === k).map((r) => T.doors[`door_${r.id}`]), at = (id: string) => T.place(id)!;
  return {
    /* the innkeeper stands at the winch, you in the cage: up and down the open middle, and they come along every gallery to the doors behind which people sit */
    p_14_lift: T.part('p_14_wet', {
      hurt: 0.8, start: () => {
        T.begin(P(LIFT.x, floorY(2), LIFT.z), PI, { fog: floorY(1) + 0.7, broken: 2, lift: 2, pool: 60 }); T.lift.on = true; T.settle(ROOMS.filter((r) => r.k >= 2).map((r) => r.id), 5); for (const r of ROOMS) if (r.k >= 2) T.slide(T.doors[`door_${r.id}`], true); ev = 0; next = 4; last = ''; wound = null; wind = 0; T.keeper.x = X + 3.1; T.keeper.y = floorY(3); T.keeper.z = -4.15; T.duty = [{ at: P(X + 3.1, floorY(3), -4.15), yaw: PI, }];
        S.say('“Shut your doors, please, and into the luggage lift with you. I’ll wind. Say where.”');
      },
      step: (_s, dt) => {
        const A = T.lift, stopped = Math.abs(A.y - floorY(A.to)) < 0.02; if (A.sink <= 0) { if (A.to < 3 && stopped) T.offer('UP', () => { A.to++; }); if (A.to > 2 && stopped) T.offer('DOWN', () => { A.to--; }); }
        if ((next -= dt) < 0 && T.t < 108) { ev++; next = 11.5; const k = ev % 2 ? 2 : 3, side = S.R() < 0.5 ? 'w' : 'e', a = ev === 1 ? 'e2' : last[0] === 'w' ? 'e2' : last ? 'w2' : `${side}2`; last = a; const n = 3 + Math.min(4, Math.floor(ev / 2)); for (const kind of T.mix(n, ev / 9)) { const l = doors(ev > 2 ? k : 2).filter((d) => d.shut), d = l[Math.floor(S.R() * l.length)]; if (d) T.coming.push({ t: S.R() * 4, kind: kind === 'caller' ? 'slow' : kind, from: a, to: P(d.d.x, floorY(d.d.k), d.d.z + d.d.s * 0.6) }); } S.say([`Up the ${a[0] === 'w' ? 'west' : 'east'} stairs, out of the fog!`, `${a[0] === 'w' ? 'West' : 'East'} stairs!`, `The top floor. They’re at the doors!`][ev % 3]); }
        /* they go for the doors, not for him in his cage */ L.o.hunt = false; for (const f of L.all) { const l = f.late!, g = f as Foe & { door?: P3 }; if (!g.door && l.to) g.door = { ...l.to }; if (f === wound) continue; if (l.doing === 'walk' || l.doing === 'stand' || l.doing === 'turn') { let to = g.door; const d = to && T.doors[ROOMS.filter((r) => Math.abs(floorY(r.k) - to!.y) < 1 && Math.abs(r.x - to!.x) < 1 && r.s * to!.z > 0).map((r) => `door_${r.id}`)[0]]; if (d && !d.shut) { /* it's open: whoever is inside */ let b: P3 | null = null, m = 9; for (const q of T.guests) { const e = hyp(q.f.x - f.x, q.f.z - f.z); if (Math.abs(q.f.y - f.y) < 1 && e < m) { m = e; b = q.f; } } if (b) to = { ...b }; else { const l2 = doors(S.R() < 0.5 ? 2 : 3).filter((q) => q.shut); if (l2.length) g.door = P(l2[0].d.x, floorY(l2[0].d.k), l2[0].d.z + l2[0].d.s * 0.6); } } if (to) { l.to = { ...to }; l.sure = 1; if (l.doing === 'stand') l.doing = 'walk'; } } }
        /* one of them takes the winch */ if (T.t > 46 && !wound && T.once('winch')) { wound = T.spawn('heavy', 'e2', { ...WINCH }); if (wound) { wound.hp = 820; } T.duty = [{ at: P(X - 1.6, floorY(3), -4.3), yaw: PI / 2 }]; S.say('The innkeeper steps back from the winch. Somebody big is coming for the chain.'); }
        if (wound) { if (!L.all.includes(wound)) { wound = null; A.sink = 0; A.to = 2; T.duty = [{ at: P(X + 3.1, floorY(3), -4.15), yaw: PI }]; S.say('“Thank you. That chain is new.” The cage climbs again.'); } else { wound.late!.to = P(WINCH.x, WINCH.y, WINCH.z + 0.5); wound.late!.sure = 1; const h = hyp(wound.x - WINCH.x, wound.z - WINCH.z - 0.5) < 0.85 && Math.abs(wound.y - WINCH.y) < 0.6; if (h) { wound.late!.doing = 'stand'; wound.yaw = PI; if (A.sink <= 0) { S.say('He’s letting the chain run. The cage is going down into the fog!'); S.ev.push({ k: 'shake', n: 0.8 }); } A.sink = 0.42; } } }
        T.fogTo = floorY(1) + 0.7 + 0.35 * Math.sin(T.t * 0.4); const broken = doors(2).concat(doors(3)).filter((d) => !d.shut).length; S.goal = wound && A.sink > 0 ? { s: 'The big one at the winch, top floor!', at: P(WINCH.x, WINCH.y + 1.5, WINCH.z + 0.5) } : { s: 'Keep them off the doors', at: null, n: 12 - broken, of: 12 }; const b = doors(2).concat(doors(3)).filter((d) => d.shut && d.hit > 0.1).sort((a, c) => a.hp - c.hp)[0]; if (b && !(wound && A.sink > 0)) S.goal.at = P(b.d.x, floorY(b.d.k) + 1.7, b.d.z); S.hint = T.t < 7 ? 'UP and DOWN move the cage.' : '';
        if (T.t > 108 && !T.coming.length && L.all.length <= 1 || T.t > 150) T.go('p_14_wet', { lost: 0 });
      }, end: () => { T.lift.on = false; },
    }),
    /* quiet: they have found the one who is wet. It's the wrong one */
    p_14_wet: T.part('p_14_salt', {
      start: () => {
        T.begin(P(X - 3.0, floorY(3), -4.1), PI / 2, { fog: floorY(2) - 0.9, broken: 3, lift: 3 }); L.o.hunt = false; scene = 0; sceneT = 0; trials = 0; pushed = 0; if (!S.fails) T.keep.clues = T.keep.clues.filter((c) => c === 'past' || c === 'last'); T.settle(['3N0', '3N2', '3S0', '3S2'], 9); T.settle(['3S1'], 8);
        const who: [string, string, number][] = [['Corin the salt carter', '“Salt? I’ve had it in my boots for forty years, friend.”', 0.3], ['the widow Aude', 'She licks it off her palm. “There. Are you happy?”', 1.45], ['the notary', '“Ridiculous.” But he takes it, and it stays dry in his hand.', 2.5], ['the fiddler', 'He throws it over his shoulder. For luck.', -0.9]]; T.suspects = who.map(([name, dry, x], i) => { const g = T.guest(P(X + x, floorY(3), i === 0 ? -4.72 : -4.0 - (i % 2) * 0.55), null); g.st = 'stand'; g.f.yaw = Math.atan2(X + 0.3 - g.f.x, -4.72 - g.f.z); g.f.mind = (f) => { f.clip = i === 0 ? 'Cower' : ['', 'Stand', 'IdleB', 'IdleC'][i]; return true; }; return { f: g.f, name, dry, at: P(g.f.x, g.f.y, g.f.z), asked: false }; });
        T.keeper.x = X + 8.5; T.keeper.y = floorY(2); T.keeper.z = -3.4; T.duty = []; for (let i = 0; i < 14; i++) T.prints.push({ x: X + 6.4 + (i % 2 ? 0.1 : -0.1) + Math.max(0, i - 6) * 0.05, y: floorY(3), z: 3.9 - i * 0.42, yaw: PI, t: 0, l: i % 2 ? 1 : -1 }); S.say('It’s quiet. Too many people stand round one man. “He’s wet! Feel his sleeve. He’s one of them!”');
      },
      step: (_s, dt) => {
        const clue = T.keep.clues.filter((c) => CLUES.some((q) => q.id === c)).length, k = T.keeper; sceneT += dt; S.hint = '';
        if (scene === 0) { S.goal = { s: 'Find out who has the fog in him', at: null, n: trials + clue, of: 4 }; if (T.t > 5 && T.once('tip')) S.say('Salt drinks them. Whoever is alive can hold it in his hand.');
          for (const q of T.suspects!) if (!q.asked && T.near(q.at, 1.75)) { T.offer(`SALT FOR ${(/^the /.test(q.name) ? q.name.split(' ').slice(0, 2).join(' ') : q.name.split(' ')[0]).toUpperCase()}`, () => { q.asked = true; trials++; S.say(q.dry); T.snd('cloth', 0.6); }); break; }
          for (const c of CLUES) if (!T.keep.clues.includes(c.id) && T.near(c.at, 1.5)) T.offer(c.s, () => { T.keep.clues.push(c.id); S.say(c.say); T.snd('cloth', 0.5); });
          if (T.t > 34 && pushed === 0) { pushed = 1; S.say('“Put him out on the stairs! Let the fog have him!”'); } if (trials + clue >= 4 || clue === 3 || T.t > 75) { scene = 1; sceneT = 0; T.tray = true; T.duty = [{ at: P(X + 6.5, floorY(3), 3.6), s: 1.5, stay: 0 }, { at: P(X + 6.4, floorY(3), -3.3), s: 1.5, stay: 0 }, { at: P(X + 3.4, floorY(3), -4.1), s: 1.4, yaw: -PI / 2 }]; k.x = X + 8.5; k.y = S.solids.floor(X + 8.5, -1.7, floorY(2) + 0.6); k.z = -1.7; S.lead = { p: P(X + 5.0, floorY(3) + 1.75, 2.75), to: P(k.x, k.y + 1.1, k.z) }; S.say('Somebody is coming up the stairs. Out of the fog.'); } }
        else if (scene === 1) { S.goal = { s: 'Look', at: null }; if (S.lead) S.lead.to = P(k.x, k.y + 1.15, k.z); if (sceneT > 4 && T.once('tea')) S.say('“Tea,” says the innkeeper. “It’s late for all this shouting.” Sixty cups, and he has walked up two floors that are under the fog.'); if (sceneT > 8.5) S.lead = null; if (T.duty.length <= 1 && hyp(k.x - X - 3.4, k.z + 4.1) < 0.5 || sceneT > 22) { S.lead = null; scene = 2; sceneT = 0; } }
        else if (scene === 2) { S.goal = { s: 'Go to the innkeeper', at: P(k.x, k.y + 1.6, k.z) }; if (T.by(2.4)) T.offer('SALT FOR THE INNKEEPER', () => { scene = 3; sceneT = 0; S.say('He looks at the salt. He takes half a step back. “Not while I’m working,” he says, very low.'); }); if (sceneT > 40) { scene = 3; sceneT = 0; S.say('“Leave that man alone,” says the innkeeper to all of them. “It’s me you’re looking for.”'); } }
        else if (scene === 3) { S.goal = { s: 'It is him', at: P(k.x, k.y + 1.6, k.z) }; const end = (told: 'told' | 'asked' | 'kept', s: string) => { scene = 4; sceneT = 0; T.keep.told = told; S.say(s); T.snd('bell', 0.4); };
          if (sceneT > 3.2 && T.once('year')) S.say('A year, then. The fog took him last winter, and he came back in and lit the stove. Nobody noticed. He never stopped working.'); if (sceneT > 4.5 || T.said.has('year')) { T.offer('ASK HIM HOW', () => end('asked', '“How do I stay? I don’t know. There’s always one more cup. If I sat down, I think I would go.” He gives you his second key ring.')); T.offer('KEEP HIS SECRET', () => end('kept', '“Wrong man,” you say, loud, to all of them. “Drink your tea.” The innkeeper fills your cartridge box without a word.')); T.offer('TELL THEM ALL', () => end('told', 'They move back until the wall stops them. He puts the tray down, straightens the cups, and goes downstairs into the fog.')); } if (sceneT > 45) end('kept', 'You say nothing. He nods, and pours.'); }
        else { S.goal = { s: 'The bells again', at: null }; if (T.once('w')) { if (T.keep.told === 'told') T.duty = [{ at: P(X + 6.4, floorY(3), 3.6), s: 1.6, stay: 0 }, { at: P(X + 8.5, floorY(3), 3.2), s: 1.6, stay: 0 }, { at: foot(1, 2), s: 1.6 }]; if (T.keep.told === 'kept') T.S.pool = (T.S.pool ?? 0) + 30; if (T.keep.told === 'asked') { T.pouch += 3; T.keep.keys = 1; } } if (sceneT > 7) T.go('p_14_salt'); }
      },
    }),
    /* four sacks for six ways in: read the bells, choose */
    p_14_salt: T.part('p_14_hold', {
      start: () => {
        T.keep.lines = []; T.begin(P(X, floorY(3), 4.3), PI / 2, { fog: floorY(2) + 0.4, broken: 3, lift: 3, hp: 85 }); L.o.hunt = false; T.crowd3(); sacks = 4; carry = false; T.keep.boards = 3; const l = ['3n0', '3n2', '3s0', '3s2'].sort(() => S.R() - 0.5); T.keep.shake = l.slice(0, 2); T.fogTo = floorY(3) - 0.7; T.fogV = 0.045; if (T.keep.told === 'told') { T.keeper.x = X + 8.5; T.keeper.y = floorY(0); T.keeper.z = -3.1; T.duty = [{ at: foot(1, 0) }]; } else { T.keeper.x = X - 1.6; T.keeper.z = 4.6; T.keeper.y = floorY(3); T.duty = [{ at: P(X - 1.6, floorY(3), 4.6), yaw: PI / 2 }]; }
        S.say(T.keep.told === 'told' ? 'Four sacks of salt in the lift. There’s nobody left to tell you where they’ll come.' : '“Four sacks,” says the innkeeper, from well back. “I’d sooner not touch them. The bells will tell you where.”');
      },
      step: () => {
        for (const id of T.keep.shake) if (T.leaves[id].ring <= 0) T.ring(id, 3); const store = P(X, floorY(3), VZ + 0.5); y.full = carry; const todo = ['3n0', '3n2', '3s0', '3s2', 'w3', 'e3'].filter((id) => !T.lines.some((l) => l.id === id && l.left > 0)); S.goal = { s: carry ? 'Pour it where they will come' : sacks ? 'Take a sack of salt from the lift' : 'Ready', at: carry ? null : P(store.x, store.y + 1, store.z), n: 4 - sacks - (carry ? 1 : 0), of: 4 };
        S.hint = carry ? 'Two bells shake: those windows come first. The stairs come later.' : ''; if (carry) for (const id of todo) { const q = at(id); if (T.near(q, 1.35)) { T.offer(`POUR IT HERE`, () => { carry = false; y.full = false; T.pour(id, id[0] === '3' ? 8 : 11); S.say(id[0] === '3' ? 'A white line under the window.' : 'A white line at the head of the stairs.'); }); break; } } else { if (sacks > 0 && T.near(store, 1.4)) T.offer('TAKE A SACK', () => { sacks--; carry = true; T.snd('cloth', 1); }); T.mend(); }
        if (!sacks && !carry && T.once('done')) S.say('That’s all the salt on the salt road.'); if (!sacks && !carry && T.t > 12 && !T.said.has('g')) T.offer('READY', () => { T.said.add('g'); }); if (T.said.has('g') || T.t > 95) T.go('p_14_hold');
      },
    }),
    /* the last hour: windows, then the stairs, then the ceiling, then everything */
    p_14_hold: T.part('p_14_down', {
      hurt: 0.9, start: () => {
        T.begin(P(X, floorY(3), 4.2), PI, { fog: floorY(3) - 0.7, broken: 3, lift: 3, hp: 85, pool: 70 }); T.crowd3(); phase = 0; phaseT = 0; sent = 0; used = []; const h = T.keep.told !== 'told'; if (h) { T.keeper.x = X - 1.6; T.keeper.z = 4.6; T.keeper.y = floorY(3); T.duty = [{ at: P(X - 1.6, floorY(3), 4.6), yaw: PI }]; } else { T.keeper.x = X + 8.5; T.keeper.y = floorY(0); T.keeper.z = -3.1; T.duty = [{ at: foot(1, 0) }]; } S.say('The fog is up to the top floor. There is nowhere higher to go.');
      },
      step: (_s, dt) => {
        T.mend(); phaseT += dt; const sh = T.keep.shake, WAVES: { s: string; go: () => void }[] = [
          { s: 'The two windows that shook', go: () => { for (const id of sh) { T.ring(id, 8); T.send(T.mix(7, 0.5), id, 1 + S.R() * 3, 1.3); } } },
          { s: 'Both stairs', go: () => { T.send(['heavy', ...T.mix(7, 1)], 'w3', 0.5, 1.3); T.send(['helmet', ...T.mix(6, 1)], 'e3', 4, 1.4); S.say('Both stairs at once!'); } },
          { s: 'Look up!', go: () => { T.send(Array.from({ length: 9 }, () => 'hang' as const), 'roof', 0.3, 0.9); T.send(T.mix(5, 1), ['3n0', '3n2', '3s0', '3s2'].filter((q) => !sh.includes(q))[0], 7, 1.2); S.say('They’re under the roof. Look up!'); } },
          { s: 'Everywhere', go: () => { for (const id of ['3n0', '3n2', '3s0', '3s2', 'w3', 'e3']) T.send(T.mix(4, 1.4), id, S.R() * 5, 1.9); S.say('Everywhere. All the bells at once.'); T.bell = 12; for (const id of ['3n0', '3n2', '3s0', '3s2']) T.ring(id, 10); } }];
        if (sent === phase) { sent++; WAVES[phase].go(); phaseT = 0; if (phase && T.keep.told !== 'told') { S.pool = (S.pool ?? 0) + 15; } } const left = L.all.length + T.coming.length; S.goal = { s: WAVES[phase].s, at: null, n: phase + 1, of: 4 }; const l = Object.values(T.leaves).filter((q) => q.up && q.hit > 0.2)[0]; if (l) S.goal.at = P(l.g.x, floorY(3) + 1.5, l.g.z); void used;
        if (T.keep.told !== 'told' && T.by(1.8) && (S.pool ?? 0) < 45 && !S.foeNear(2.1)) T.offer('CARTRIDGES', () => { S.pool = (S.pool ?? 0) + 25; S.ev.push({ k: 'take' }); S.say('“On the house,” says the innkeeper.'); });
        if (phase < 3 ? left <= 1 && phaseT > 8 || phaseT > 42 : left <= 3 || phaseT > 48) { if (phase < 3) phase++; else T.go('p_14_down'); }
      },
    }),
  };
  void head;
}
