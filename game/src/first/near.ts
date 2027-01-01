import type { Sim, Foe } from './sim';
/* WHO STANDS BESIDE YOU SAYS SOMETHING, for every mission (Raju, 1 Jan). A mission calls near(S, 'p_9_', LINES) once, after its parts are made.
   LINES: by the person's `own` name, '' = everybody without one. Lines of at most about 90 letters. Nobody chats while something flies, somebody shoots close by or another line is still up.
   not: parts in which talking is the game itself. He turns to you while he speaks, unless his own mind turns him elsewhere or he sits. */
export type Lines = Record<string, string[]>;
const out = (f: Foe) => f.st === 'dead' || f.st === 'fly';
export function near(S: Sim, prefix: string, lines: Lines, not: string[] = [], sits: string[] = []) {
  let last = -99, who: Foe | null = null, px = 0, pz = 0, whoT = 0, mine = false; const when = new WeakMap<Foe, number>(), turn: Record<string, number> = {}, say = S.say.bind(S), step = S.step.bind(S);
  S.say = (s) => { if (s) { last = S.t; if (!mine) whoT = 0; } say(s); };
  S.step = (dt, i) => { step(dt, i); const p = String(S.phase); if (!p.startsWith(prefix) || S.dead) { who = null; return; } if (S.t < last) last = S.t - 2; const y = S.you;
    if (who && whoT > 0) { whoT -= dt; if (!out(who) && !sits.includes(who.own ?? '') && Math.hypot(who.x - px, who.z - pz) < 0.02) { const a = Math.atan2(y.x - who.x, y.z - who.z) - who.yaw; who.yaw += Math.atan2(Math.sin(a), Math.cos(a)) * Math.min(1, dt * 4); } px = who.x; pz = who.z; }
    if (S.t - last < 5.5 || S.busy || not.includes(p) || S.shots.length || S.danger()) return;
    if (S.foes.some((f) => !out(f) && Math.hypot(f.x - y.x, f.z - y.z) < 30)) return;
    let b: Foe | null = null, d = 3; for (const f of S.pals) { if (out(f) || Math.abs(f.y - y.y) > 1.9 || !lines[f.own ?? '']) continue; const x = f.x - y.x, z = f.z - y.z, q = Math.hypot(x, z); if (q >= d || (x * Math.sin(y.yaw) + z * Math.cos(y.yaw)) / (q || 1) < 0.55 || S.t - (when.get(f) ?? -99) < 24 && S.t >= (when.get(f) ?? 0)) continue; b = f; d = q; }
    if (!b) return; const k = b.own ?? '', l = lines[k], n = turn[k] ??= Math.floor(b.seed * l.length); turn[k] = n + 1; when.set(b, S.t); who = b; px = b.x; pz = b.z; whoT = 3; mine = true; S.say(l[n % l.length]); mine = false; };
}
