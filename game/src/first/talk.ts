import type { Foe, Sim } from './sim';
/* Whoever stands by the way has something to say when he comes close (Raju, 1 Jan: "no one talking if some one is there"). One line, never the same twice in a row, and never over something the part itself says or while anybody shoots. Lines are kept by a person's own name (own), by part ('p_8_shift'), and under '*' for everybody else. */
export function talk(S: Sim, prefix: string, lines: Record<string, string[]>, free: () => boolean = () => true, close = 2.3, danger = 26) {
  let quiet = 4, near: Foe | null = null; const nth = new Map<string, number>();
  S.hooks.push((_S, dt) => { const p = String(S.phase), y = S.you; if (!p.startsWith(prefix) || S.dead) return; quiet -= dt; if (S.ev.some((e) => e.k === 'say')) quiet = Math.max(quiet, 5.5); if (quiet > 0 || S.busy || S.unseen || S.lead || !free()) return;
    const dist = (f: Foe) => Math.hypot(f.x - y.x, f.z - y.z), up = (f: Foe) => f.st !== 'dead' && f.st !== 'fly' && Math.abs(f.y - y.y) < 1.6; if (S.shots.length || S.foes.some((f) => up(f) && f.st !== 'yield' && f.side !== 0 && dist(f) < danger)) return;
    const f = [...S.pals, ...S.foes].filter((q) => up(q) && (q.side === 0 || q.st === 'yield' || S.pals.includes(q)) && dist(q) < close).sort((a, b) => dist(a) - dist(b))[0]; if (!f) { near = null; return; } if (f === near) return;
    const k = [f.own ?? '', p, '*'].find((q) => q && lines[q]?.length); if (!k) return; near = f; const l = lines[k], n = nth.get(k) ?? Math.floor(Math.random() * l.length); nth.set(k, n + 1); S.say(l[n % l.length]); quiet = 9; });
}
