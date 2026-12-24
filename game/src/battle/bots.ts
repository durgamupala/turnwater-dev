import type { Battle } from './rules';
import { Onward } from './onward';
/** players made of code: idle does nothing, random taps, sloppy and new play like people in their first minutes, expert late and exact */
export function bot(b: Battle, kind: 'idle' | 'random' | 'sloppy' | 'new' | 'expert', R = Math.random) {
  const skill = { idle: 0, random: 0, sloppy: .35, new: .65, expert: 1 }[kind]; let wait = 1, act = 0; const seen = new Map<number | string, number>();
  return (dt: number) => { if (b.over || kind === 'idle') return; wait -= dt; act -= dt;
    if (kind === 'random') { if (wait <= 0) { wait = .5 + R() * .6; const v = b.F.volleys[0]; if (b.hanging) b.send((R() - .5) * 90); else if (v && R() < .3) b.catchVolley(v); else b.fire(Math.floor(R() * 3), (R() - .5) * 110); } return; }
    /* a man on the wall: the slower you are, the later you see him */ for (const c of b.climbers) { const key = 'c' + c.id; if (!seen.has(key)) seen.set(key, .55 + (1 - skill) * 1.9 * (.5 + R()) + (b.hanging ? .3 : 0)); if (c.t > seen.get(key)!) { b.strike(c.id); return; } }
    if (b instanceof Onward && b.ready) { b.go(); return; }
    if (b.hanging) { if (act < -4) act = .4 + (1 - skill) * 1.2; if (act <= 0) { const g = b.hanging === 'shell' ? b.guns.find((o) => !o.down) : undefined; b.send((b.urgent && (b.hanging !== 'shell' || b.urgent.k > .4) ? b.worst!.x : g?.x ?? b.thickest().x) + (R() - .5) * (1 - skill) * 22); act = -9; } return; } act = -9;
    for (const v of b.F.volleys) if (!v.frozen && !v.done) { if (!seen.has(v.id)) seen.set(v.id, R() < (1 - skill) * .5 ? 9 : .6 + .3 * skill + R() * .1); if (v.t / v.dur > seen.get(v.id)!) { if (R() < .5 + skill / 2) b.catchVolley(v); else seen.set(v.id, 9); return; } }
    for (const w of ['shell', 'bomb'] as const) { const o = b[w]; if (o.on && !o.frozen && !o.thrown && o.k > .62 + (1 - skill) * .2) { const key = w + Math.round(b.F.t - o.k * o.dur); if (!seen.has(key)) seen.set(key, R() < (1 - skill) * .5 ? 1 : 0); if (!seen.get(key)) { b.catchThreat(w); return; } } }
    if (b.big === 'ready' && b.F.t > 8 + (1 - skill) * 20) b.fireBig();
    if (wait <= 0) { wait = .5 + (1 - skill) * 1.6 + R() * .5; for (const w of [2, 1, 0]) if (w < b.open && b.cd[w] <= 0) { b.fire(w, R() < 1 - skill ? (R() - .5) * 90 : undefined); break; } } };
}
