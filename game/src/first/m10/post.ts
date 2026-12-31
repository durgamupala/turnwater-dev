import type { Part } from '../part';
import type { Foe, Sim } from '../sim';
import { still, turn } from '../m1/luz';
import { Fight, aimAt } from './fight';
import { hyp, live, NAME, neighbour, once, PLACES, post, SAMI, STAND, theirs, V, type Night, type Place } from './state';
/* Three of them are already inside when it begins. Then you send your four men to two of three places, and the attack comes to the one that's left. */
export const PLAY = ['far', 'x', 'mark', 'top', 'hp', 'stick', 'duck', 'stop', 'fire', 'use', 'pz'], WALK = ['far', 'mark', 'top', 'stick', 'duck', 'use', 'pz'], TALK = ['top', 'use', 'pz'], ROAM = ['far', 'mark', 'top', 'stick', 'use', 'pz'];
export const sami = (S: Sim, x: number, z: number, yaw: number): Foe => { const f = S.foe('part', x, 0, z, 'yield', { side: 0, own: 'sami', yaw, dress: { ...SAMI }, bare: true }); f.y = S.solids.ground(x, z); f.mind = (q, dt) => { const y = S.you; if (hyp(y.x - q.x, y.z - q.z) < 9) turn(q, Math.atan2(y.x - q.x, y.z - q.z), dt, 2.4); q.clip = 'IdleB'; return true; }; return f; };
export const begin = (M: Night): Record<string, Part> => {
  const L = once(); let sent: Place[] = [], t1 = 0, over = 0, wait: Foe[] = [], choose: Place[] = []; const POOL: Place[] = ['wall', 'gate', 'lane'];
  return {
    p_10_post: { ui: PLAY, hurt: 0.8,
      start(S) { M.fresh(S); L.reset(); sent = []; t1 = 0; choose = [...POOL]; Object.assign(S.you, { x: 15.5, y: 0, z: 0.3, yaw: -Math.PI / 2, pitch: 0, gun: 'rifle', ammo: S.mag() }); S.goal = { s: '', at: null }; for (const h of M.town?.houses ?? []) { h.open = false; h.said = true; }
        [[1.6, 5.2], [-2.6, -4.4], [4.6, 0.6]].forEach(([x, z], k) => { const f = theirs(S, x, z, { yaw: Math.PI / 2 }); f.spots = [[7.4, 1.6, true], [6.4, -5.2], [9.8, 4.8]]; S.spot(f); if (k === 2) f.own = 'rush'; f.s = 3.4; }); S.ev.push({ k: 'fade', n: 0 }); },
      step(S, dt) { const y = S.you, t = S.pt, l = live(S); if (t > 0.5) L.say(S, '“Behind the gate! They’re inside!”'); if (S.fails && t > 5 && l.length && S.R() < dt * 0.5) S.kill(l[0], V(-1, 0, 0), 0.5, 0, false); if (l.length && !t1) { S.goal = { s: 'Three of them are inside the wall', at: null }; return; }
        if (!t1) { sami(S, y.x > 20 ? 17.4 : 19.4, 1.6, -Math.PI / 2); wait = [0, 1, 2, 3].map((k) => neighbour(S, k, 21.2 + (k % 2) * 0.9, -2.6 + Math.floor(k / 2) * 0.95, -Math.PI / 2)); for (const f of wait) { still(f, k(f)); } } t1 += dt;
        if (t1 > 0.8) L.say(S, 'Sami: “Three men, on the one stretch where nobody stood. How did they know that?”'); if (t1 < 4.4) { S.goal = { s: '', at: null }; return; } L.say(S, 'Sami: “We’ve got four men awake. Two here, two there. One place stays bare.”');
        const send = (p: Place) => { sent.push(p); choose = choose.filter((q) => q !== p); S.ev.push({ k: 'take' }); const two = wait.splice(0, 2); two.forEach((f, n) => { const q = STAND[p][n]; f.mind = undefined; f.st = 'run'; f.bare = false; f.clip = undefined; f.s = 4.6; f.path = p === 'wall' ? [[-1.7, 5.4]] : []; f.tx = p === 'wall' ? -1.7 : q.p[0]; f.tz = p === 'wall' ? 5.4 : q.p[2]; f.zone = 'part'; }); S.say(`Two men to ${NAME[p].s}.`); };
        if (sent.length < 2) { S.goal = { s: sent.length ? 'And the other two?' : 'Send two men where you think they’ll come', at: null, n: sent.length, of: 2 }; S.offers = choose.map((p) => ({ s: `TWO TO\n${NAME[p].big}`, go: () => send(p) })); if (t1 > 26) send(choose[Math.floor(S.R() * choose.length)]); return; }
        over += dt; M.bare = choose[0]; S.goal = { s: '', at: null }; if (over < dt * 2) S.say(`Sami: “Then ${NAME[M.bare].s} is bare. Nobody knows that but us.”`); if (over > 4.2) { over = 0; M.place = M.bare; S.start('p_10_first'); } },
      end() { over = 0; } },
    p_10_first: again10(M, () => 1, (S) => { M.been = [M.place]; S.start('p_10_window'); }, () => PLACES.filter((p) => p !== M.bare && p !== 'houses')) };
  function k(f: Foe) { return f.id % 2 ? 'IdleA' : 'IdleB'; }
};
/** the same fight in another part */
export const again10 = (M: Night, strong: () => number, then: (S: Sim) => void, guard: () => Place[]): Part => { let F: Fight | null = null, over = 0; return { ui: PLAY, hurt: 0.8, target: (S, e, d, s) => (F ? aimAt(F)(S, e, d, s) : null), blast: (S, p, mine) => F?.blast(S, p, mine), spots: (S) => F?.spots(S) ?? [],
  start(S) { const y = S.you; if (S.fails) { M.clean(S); Object.assign(y, { x: M.place === 'lane' ? 24 : 15.5, y: 0, z: 0.3, yaw: -Math.PI / 2, pitch: 0 }); } else { S.foes = []; S.pals = []; } y.gun = 'rifle'; y.ammo = S.mag(); post(S, M, guard()); F = new Fight(M, M.place); F.start(S, strong()); over = 0; },
  step(S, dt, i) { if (!F) return; if (F.step(S, dt, i)) { over += dt; S.goal = { s: '', at: null }; if (over > 2.2) then(S); } }, end(S) { F?.end(S); over = 0; } }; };
