import type { Foe, Sim } from './sim';
/* NOBODY IS FURNITURE, for every mission: whoever he comes close to and looks at has something to say, once in a while, and never over somebody else.
   A mission makes one with `chatter(S, who, calm)` and calls it after each step. `who` names the people and which lines are theirs; the lines of one list come one after the other, so nobody says what the last one said. */
export interface Talker { f: Foe; lines: string[] }
export function chatter(S: Sim, /** who could speak now; an empty list while he mustn't be disturbed */ who: () => Talker[], /** nobody's fighting: they speak more often */ calm: () => boolean) {
  const told = new Map<Foe, number>(), at = new Map<string[], number>(), say = S.say.bind(S); let quiet = 3, t = 0, phase = ''; S.say = (s: string) => { quiet = 0; say(s); };
  return (dt: number) => { t += dt; quiet += dt; if (S.phase !== phase) { phase = S.phase as string; quiet = Math.min(quiet, 0); told.clear(); } const easy = calm(), y = S.you; if (quiet < (easy ? 4.5 : 11) || S.dead || S.lead || S.busy || S.shots.some((s) => !s.sent)) return;
    let b: Talker | null = null, m = easy ? 2.7 : 3.2; for (const q of who()) { const f = q.f; if (!q.lines.length || f.st === 'dead' || f.st === 'fly' || f.st === 'yield' || Math.abs(f.y - y.y) > 1.5 || (told.get(f) ?? -99) > t - 50) continue; const x = f.x - y.x, z = f.z - y.z, d = Math.hypot(x, z); if (d < m && (d < 1.2 || (x * Math.sin(y.yaw) + z * Math.cos(y.yaw)) / d > 0.45)) { m = d; b = q; } } if (!b) return;
    const n = at.get(b.lines) ?? Math.floor(S.R() * b.lines.length); at.set(b.lines, n + 1); told.set(b.f, t); S.say(b.lines[n % b.lines.length]); S.ev.push({ k: 'sound', s: 'grunt', n: 0.12, p: { x: b.f.x, y: b.f.y + 1.6, z: b.f.z } }); };
}
