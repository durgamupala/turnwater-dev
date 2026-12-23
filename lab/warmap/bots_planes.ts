// who wins the planes of day 5: bash lab/warmap/bots_planes.sh
import { along, cross, END, Planes, TOP, type Line } from '../../game/src/war/planes_rules';
type Skill = { name: string; see: number; slip: number; greedy: boolean; idle?: boolean; pairs?: boolean };
const WHO: Skill[] = [{ name: 'nothing', see: 9, slip: 0, greedy: false, idle: true }, { name: 'first time', see: 1.5, slip: 1.3, greedy: false }, { name: 'slow', see: 1.1, slip: 1.0, greedy: true }, { name: 'middle', see: .7, slip: .6, greedy: true }, { name: 'good', see: .45, slip: .3, greedy: true, pairs: true }];
const val = (g: Planes, l: Line, greedy: boolean) => { const h = g.hitsOf(l); return h.foes.reduce((a, e) => a + (e.state === 'lead' ? 2.5 : 1), 0) * (greedy ? 1 : .3) - h.folk.length * 4; };
function play(k: Skill, level: number, seed: number) {
  const g = new Planes(level, seed); let T = 0, s = seed * 77 + 5; const r = () => ((s = s * 48271 % 2147483647) / 2147483647); const seen = new Map<number, number>(), done = new Map<number, number>(); let plan: { l: Line; z: number; x: number; to: number; t: number } | null = null; const dt = 1 / 30, log: Record<string, number> = {};
  while (!g.over && T < 240) { T += dt; g.step(dt); for (const e of g.ev.splice(0)) log[e.k] = (log[e.k] ?? 0) + 1; if (k.idle) continue;
    if (plan) { if (plan.l.t <= 0) { g.drop(); plan = null; } else { plan.t += dt; const u = Math.min(1, plan.t / .55); g.move(plan.x + (plan.to - plan.x) * u); if (plan.t > .65) { g.drop(); done.set(plan.l.id, T); plan = null; } } continue; }
    for (const l of g.lines) if (l.t > 0) { if (!seen.has(l.id)) seen.set(l.id, T + k.see * (.7 + r() * .6)); if (T < seen.get(l.id)! || (done.has(l.id) && T < done.get(l.id)! + .5)) continue;
      const was = val(g, l, k.greedy); let best = was + .5, to: { z: number; x: number; to: number } | null = null; const { a, b } = l;
      for (const z of [-24, -13, -5]) for (let x = -5; x <= 5; x += .5) { if (!g.take(along(l, z), z)) continue; const at = along(l, z); g.held = l; g.move(x); let v = val(g, l, k.greedy); const m = l.pair ? g.lines.find((q) => q !== l && q.pair === l.pair) : null; if (k.pairs && m && cross(l, m)) v += 3; l.a = a; l.b = b; g.drop(); if (v > best) { best = v; to = { z, x: at, to: x }; } }
      if (to) { g.take(to.x, to.z); g.held = l; plan = { l, z: to.z, x: to.x, to: to.to + (r() - .5) * 2 * k.slip, t: 0 }; break; } else done.set(l.id, T); } }
  return { g, T, log };
}
if (process.argv[2]) { const { g, T, log } = play(WHO[Number(process.argv[2])], 0, 3); console.log(g.over, T, g.t, log, g.folk.map((f) => f.name + ':' + f.state).join(' ')); }
for (const level of [-1, 0, 2, 5]) for (const k of WHO) { const N = 40, all = Array.from({ length: N }, (_, i) => play(k, level, i * 31 + 7)), m = (f: (o: (typeof all)[0]) => number) => (all.reduce((a, o) => a + f(o), 0) / N).toFixed(1); console.log(`level ${level} ${k.name.padEnd(11)} won ${all.filter((o) => o.g.over === 'won').length}/${N}  3 stars ${all.filter((o) => o.g.over === 'won' && o.g.stars === 3).length}  lost ${m((o) => o.g.lost)} (hurt ${m((o) => o.log.hurt ?? 0)} taken ${m((o) => o.log.taken ?? 0)})  freed ${m((o) => o.log.freed ?? 0)}  soldiers ${m((o) => o.g.stopped)}  planes down ${m((o) => o.g.downed)}  passes ${m((o) => o.g.passes)}  seconds ${m((o) => o.T)}`); }
