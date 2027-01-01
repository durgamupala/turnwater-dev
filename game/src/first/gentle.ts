import type { P3, Sim } from './sim';
/* NOBODY LOSES A SCENE BEFORE HE HAS LOOKED ROUND. In the first seconds of a part of this mission, and until he has gone a few steps, what hits him hurts and shows, but never takes the last of his strength. One line in a mission's rules, after its parts are in: gentle(S, 'p_45_') */
export function gentle(S: Sim, prefix: string, o: { secs?: number; steps?: number; left?: number } = {}) { const { secs = 20, steps = 4, left = 45 } = o; let part = '', t0 = 0, x = 0, z = 0, free = false;
  const start = S.start.bind(S), hurt = S.hurt.bind(S); S.start = (p) => { start(p); if (!String(p).startsWith(prefix)) { part = ''; return; } part = String(p); t0 = S.t; x = S.you.x; z = S.you.z; free = false; };
  S.hurt = (n: number, from: P3) => { if (part && !free && String(S.phase) === part) { if (S.t - t0 > secs || Math.hypot(S.you.x - x, S.you.z - z) > steps && !carried(S)) free = true; else n = Math.min(n, Math.max(0.4, (S.you.hp - left) * 0.7)); } hurt(n, from); }; }
/** on a horse, a winch or a raft he moves without having done anything */ const carried = (S: Sim) => S.you.speed < 0.4 || !!(S.part as { perch?: boolean } | null)?.perch;
