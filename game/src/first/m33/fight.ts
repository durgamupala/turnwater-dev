import type { Nav } from '../m2/nav';
import type { Part } from '../part';
import type { Foe } from '../sim';
import { COVERS, DOOR, ground, POST } from './plan';
import { hyp, out, PALE, V, type Again, type Spot } from './state';
/* 3. All right then, with a rifle. A whole battle in the rain, and it changes nothing: whoever stops the eight stops the door, and the evening won't have that. */
const WAVES = [9, 11, 13], NEED = WAVES.reduce((a, b) => a + b, 0);
/** behind each thing, on the side away from the town; both sides of the road */ const SPOTS: Spot[] = COVERS.filter((c) => c.x < -26).flatMap((c) => { const o: Spot[] = []; for (const e of [-0.5, 0.5]) { const t = c.turn, u = e * c.hx * 1.2; o.push([c.x + Math.cos(t) * u - 0.9 - 0.25 * Math.abs(Math.sin(t)), c.z - Math.sin(t) * u, c.h < 1.2]); } return o; });
export function fight(M: Again, nav: Nav): Record<string, Part> {
  const { S } = M; let wave = 0, left = 0, due = 0, rest = 0, old: Foe | null = null, end = -1, fell = 0, base = 0; void nav;
  const ok = (q: Spot) => !S.solids.touches(q[0], q[1], ground(q[0], q[1]), 0.32);
  /** out of the rain, two by two, white as milk */ const come = (n: number) => { const a = S.you.x - 24 - 12 * (n % 3), all = SPOTS.filter(ok), l = all.filter((q) => q[0] < a + 14 && q[0] > a - 26 && Math.abs(q[0] - S.you.x) > 13), x = Math.max(-108, S.you.x - 52 - (n % 4) * 3), z = (n % 2 ? 1 : -1) * (4 + (n * 2.7) % 9), f = S.foe('part', x, ground(x, z), z, 'run', { dress: PALE(n + 1) as never, spots: l.length > 2 ? l : all.slice(-8) }); S.spot(f); f.s = 3.6 + S.R() * 0.8; return f; };
  const rifle: Part = { hurt: 0.85, field: true, palm: true, note: () => M.note(), only: true,
    start() { const done = S.fails ? Math.min(NEED - 8, S.kills - base) : 0; M.reset(138); S.unseen = false; if (!S.fails) { base = S.kills; fell = 0; } else base = S.kills - done; fell = done; S.postern.want = 1; S.postern.k = 1; M.rate = 0; wave = 0; let k = done; while (wave < WAVES.length && k >= WAVES[wave]) k -= WAVES[wave++]; left = (WAVES[wave] ?? 0) - k; due = 0; rest = 0; end = -1; const at = S.fails ? M.free2(-18, 5.2) : [-12.6, -3.0]; M.put(at[0], at[1], -Math.PI / 2, 'rifle'); S.you.ammo = S.mag(); old = S.foe('part', DOOR.x + 1, ground(DOOR.x + 1, DOOR.z), DOOR.z, 'aim', { side: 0, own: 'old', bare: true, dress: PALE(7) as never, yaw: Math.PI / 2 }); M.still_(old, 'IdleB'); M.frame.up = 1; S.say(S.fails ? 'Four minutes to. Same rain. Fewer of them, or so you tell yourself.' : 'All right. With a rifle, then. You shoot the eight, the door stays shut, and nobody’s evening is ruined. It sounds so simple.'); },
    step(_S, dt0) { const dt = dt0 * S.slow, y = S.you, hot = S.foes.filter((f) => f.side === 1 && !out(f) && f.st !== 'yield'); fell = Math.max(fell, Math.min(NEED, S.kills - base)); M.T = 138 + 98 * fell / NEED; M.next -= dt; if (M.next > 12) M.next = 4; if (M.next < 0) { M.next = 5 + S.R() * 6; M.flash(0.5); }
      if (y.x > -11.2 && end < 0) { /* the town has shut its door behind him */ S.solids.move(y, 0.3, Math.min(0, -11.2 - y.x), 0); }
      due -= dt; if (left > 0 && hot.length < 6 + Math.round(2 * S.level) && due <= 0) { come(NEED - left + wave * 3); left--; due = 0.7; if (S.R() < 0.6 && left > 0) { come(NEED - left + wave * 3 + 1); left--; } }
      S.goal = { s: end < 0 ? 'Shoot your way to the door' : 'Go to the door', at: V(DOOR.x + 1.4, ground(DOOR.x, DOOR.z) + 1.5, DOOR.z), name: 'The door', n: fell, of: NEED };
      if (!hot.length && left <= 0 && wave < WAVES.length) { rest += dt; if (rest > 2.5) { wave++; rest = 0; left = WAVES[wave] ?? 0; if (left) S.say(wave === 1 ? 'They go down without a word. And out of the rain come more, and every one of them looks a little familiar.' : 'How many coats has somebody sewn? They come from both sides of the road now.'); } }
      if (S.back > 0 && M.once('back', 'You hold one up and send it home. Their own bullets don’t know them.')) void 0;
      if (wave >= WAVES.length && end < 0 && hyp(y.x - DOOR.x, y.z - DOOR.z) < 6) { end = 0; S.say('The last one’s left. An old man with a door handle in his fist. He looks at all of it, and then at you. “You’ve done that before,” he says. “It doesn’t help.”'); }
      if (end >= 0) { end += dt; S.goal = { s: 'Wait for nothing to four', at: null }; M.T = Math.min(240, 236 + end * 0.55); if (old) M.face(old, y.x, y.z, dt); if (end > 7.5 && M.once('zero', 'Nothing to four. Nobody opens. Nothing flies. Up on your wall she’s waiting for a shell that isn’t coming.')) S.ev.push({ k: 'sound', s: 'bell', n: 1 }); if (end > 12 && M.once('undo', 'Then nobody stops it. Then nobody finds out what her hands can do. Then you were never here. The rain runs upwards, and it’s four minutes to.')) { M.still = true; M.flash(); } if (end > 17.5) { S.coins += 8; M.round++; S.start('p_33_twice'); } } },
    end() { S.hint = ''; S.postern.want = 0; } };
  void POST; return { p_33_rifle: rifle };
}
