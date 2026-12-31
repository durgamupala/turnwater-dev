import type { Foe, P3, Sim } from '../sim';
import type { Part } from '../part';
import { pick } from './finds';
import { HIDE, NEST } from './places';
import { ang } from './ride';
import { hyp, live, neighbour, said, SAMI, TEMIR, V, wrap, type Road } from './state';
/* One man on the rock holds up everybody. He needs time to aim: when it glints up there you stand still behind something, when it's dark you run. Three ways: his own bullet back, a shot through the sights, or up the steep path behind him. */
const NESTS: [number, number][] = [[NEST.x + 0.6, NEST.z], [2098.4, 30.0], [2081, 36.9]], AIM = 1.7, REST = 2.7;
export const rim = (M: Road): Record<string, Part> => {
  const L = said(); let f: Foe | null = null, at = 0, hits = 0, t = 0, st: 'rest' | 'aim' | 'move' = 'rest', idle = 0, bored = 0, over = 0, px = 0, pz = 0, vx = 0, vz = 0, path = false, loud = 0, long = AIM, by = '';
  const eye = (S: Sim) => { const q = f!; const y = S.you, d = hyp(y.x - q.x, y.z - q.z) || 1; return V(q.x + (y.x - q.x) / d * 1.6, q.y + 1.25, q.z + (y.z - q.z) / d * 1.6); };
  const beaten = (S: Sim, how: string) => { over = 0.01; by = how; M.glint = null; const q = f!; q.mind = () => true; q.st = 'yield'; q.clip = 'Stand'; S.say(how === 'path' ? 'You take the rifle out of his hands. He never heard you.' : '“Enough! I’m coming down!”'); };
  return { p_2_rim: { get hurt() { return M.thick ? 0.36 : 0.5; }, only: true,
    start(S) { const y = S.you; M.clear(S); M.loose2 = 1; M.open = 0; M.glint = null; if (!S.fails) { L.reset(); hits = 0; at = 0; } over = 0; st = 'rest'; t = 2.4; idle = bored = 0; path = false; loud = 0;
      Object.assign(y, { x: 2026.4, z: 2.6, yaw: Math.PI / 2 - 0.42, pitch: 0.06, gun: 'rifle', ammo: 10 }); y.y = S.solids.ground(y.x, y.z); px = y.x; pz = y.z;
      for (const [key, dress, x, z] of [['sami', SAMI, 2022.4, 7.8], ['temir', TEMIR, 2022.2, 3.4]] as const) { const q = S.foe('part', x, 0, z, 'aim', { side: 0, own: key, dress: { ...dress }, yaw: Math.PI / 2, low: true }); q.y = S.solids.ground(x, z); q.mind = () => !live(S).some((o) => o !== f); }
      for (const [i, d] of [0, 13].entries()) { const x = 2031 + d, w = M.wagon(x, 7.4 - M.g.mid(x), 'people'); w.yaw = Math.PI / 2; M.drive(w, 0.001, 0, 1); w.yaw = Math.PI / 2; for (let k = 0; k < 4; k++) { const q = neighbour(S, i * 4 + k, x - 2.4 + k * 0.9, 9.4, Math.PI, 'Cower'); if (!q.folk) { q.clip = 'LowA'; q.clipT = 9; } } }
      f = S.foe('part', NESTS[at][0], 0, NESTS[at][1], 'aim', { own: 'rim', low: true, yaw: -Math.PI / 2 }); f.y = S.solids.ground(f.x, f.z); f.hp = 1e5; f.mind = (_q, dt) => mind(S, dt);
      if (!S.fails) { S.ev.push({ k: 'sound', s: 'wood', n: 1 }); S.say('Sami: “Down! Somebody’s shooting from the rock!”'); } },
    step(S, dt0) { const dt = dt0 * S.slow, y = S.you, q = f!; vx += ((y.x - px) / Math.max(dt, 0.001) - vx) * Math.min(1, dt * 6); vz += ((y.z - pz) / Math.max(dt, 0.001) - vz) * Math.min(1, dt * 6); px = y.x; pz = y.z; S.offers = []; pick(S, M, dt);
      if (over) { over += dt; S.hint = ''; S.goal = { s: 'The way home is free', at: null }; if (over > 2.5) L.once(S, by === 'path' ? 'Temir: “How did you get up there?”' : 'Temir: “He’s throwing it away. Go, go!”'); if (over > 4) S.offers = [{ s: 'ALL WAGONS, GO!', go: () => S.start('p_2_bridge') }]; if (over > 25) S.start('p_2_bridge'); return; }
      if (S.pt > 4) L.once(S, 'Temir: “When it glints he’s aiming. When it’s dark, run!”'); if (S.pt > 11) L.once(S, M.cook === 'go' ? 'The cook was right: he’ll change his place after every hit.' : 'His bullet, your sights, or the steep path at the rock wall. All three will do.');
      const under = y.x > 2064 && y.z > 23 || y.y > 2; if (under && !path) { path = true; S.say('Under the rock he can’t see you. Up, but slowly: loose stones.'); }
      const d = hyp(q.x - y.x, q.z - y.z); if (d < 2.6 && Math.abs(q.y - y.y) < 1.3) S.offers = [{ s: 'TAKE HIS RIFLE', go: () => { S.ev.push({ k: 'swing' }, { k: 'thud', p: S.chest(q) }); beaten(S, 'path'); } }];
      S.goal = { s: st === 'aim' ? 'It glints! Behind something!' : st === 'move' ? 'He’s changing his place' : under ? 'Up the steep path' : 'Dark. Run!', at: st === 'aim' ? eye(S) : under && y.y < 7 ? V(2081, 6.6, 36.6) : V(q.x, q.y + 1.9, q.z), n: hits, of: 3 };
      S.hint = st === 'aim' && t < 0.7 ? 'HOLD the hand, or stay behind something' : ''; if (S.pt > 200) beaten(S, 'tired'); },
    target(S, e, d): P3 | null { const c = S.chest(f!); return ang(e, d, c) < 0.5 ? c : null; },
    end(S) { S.hint = ''; M.glint = null; S.offers = []; } } };
  /** what the man up there does */ function mind(S: Sim, dt: number) { const q = f!, y = S.you, k = eye(S); if (over) return true;
    if (q.st === 'hit') { q.st = 'aim'; if (st !== 'move') { hits++; M.glint = null; if (hits >= 3) { beaten(S, 'shot'); return true; } at = (at + 1) % NESTS.length; st = 'move'; S.say(['Got him in the arm. He’s moving!', '“He’s tough!” Sami shouts. “Once more!”'][hits - 1]); if (hits === 1) { for (let i = 0; i < 3; i++) { const m = S.foe('part', 2108, 0, 6 - i * 3, 'run'); m.y = S.solids.ground(m.x, m.z); m.spots = HIDE.front; S.spot(m); m.s = 4; } S.say('Temir: “Three more at the barricade! They want to help him!”'); } } }
    if (st === 'move') { q.low = false; q.clip = 'RunA'; q.clipT = undefined; q.s = 4.4; if (S.go(q, NESTS[at][0], NESTS[at][1], dt, true)) { st = 'rest'; t = REST; q.low = true; } q.y = S.solids.ground(q.x, q.z); return true; }
    q.yaw += wrap(Math.atan2(y.x - q.x, y.z - q.z) - q.yaw) * Math.min(1, dt * (path && loud < 0 ? 0.5 : 4)); t -= dt; { /* he rises to aim: then he sees, and then one sees him */ const up = st === 'aim'; q.low = !up; q.clip = up ? 'Ready' : 'LowA'; q.clipT = 9; } loud -= dt; const under = y.x > 2064 && y.z > 23 || y.y > 2; if (under && y.speed > 3.6 && hyp(q.x - y.x, q.z - y.z) < 13) { if (loud < 0) S.say('A stone rolls away under your foot. “Who’s there?”'); if (loud < 0 && st === 'rest') t = Math.min(t, 0.5); loud = 2.5; } const see = under && loud < 0 ? null : S.sees(k, 140);
    if (st === 'rest') { if (t < 0) { if (see || idle > 4) { st = 'aim'; long = t = AIM - Math.min(0.5, hits * 0.2) + Math.min(1.6, S.fails * 0.8); idle = 0; } else idle += dt; } return true; }
    M.glint = { p: k, k: 1 - Math.max(0, t) / long }; if (t < 0) { M.glint = null; st = 'rest'; t = REST + S.R() * 0.8 - hits * 0.3; if (see) { bored = 0; const D = hyp(see.x - k.x, see.z - k.z), l = D / 95 * (0.2 + 0.5 * S.R()); S.shootAt(q, k, V(see.x + vx * l, see.y, see.z + vz * l), 0.14, 95, 74); } else { bored++; const w = M.wagons[bored % 2]; S.shootAt(q, k, V(w.x + 1, 0.9, w.z - 0.7), 0.3, 95, 40); S.ev.push({ k: 'sound', s: 'wood', n: 0.9, p: V(w.x, 1, w.z) }); if (bored === 2) S.say('Sami: “He’s shooting at the wagons now! Show him something else to aim at!”'); if (bored === 5) { M.folk.hurt++; S.say('Somebody cries out under the wagon. Hurry!'); } } } return true; }
};
